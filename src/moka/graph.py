import logging
import re
from collections.abc import Callable
from typing import Literal

from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import ToolException
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode
from langgraph.prebuilt.tool_node import ToolCallRequest
from langgraph.types import Command, interrupt

from moka.config import POLZA_BASE_URL, Settings
from moka.prompts import SYSTEM_PROMPT
from moka.state import State
from moka.storage import Store
from moka.tools import EMPTY_CART, cart_tools, checkout_tool, get_menu, menu_revision

logger = logging.getLogger(__name__)

MENU_UNAVAILABLE = "Сейчас меню недоступно. Попробуйте чуть позже."
RESPONSE_UNAVAILABLE = "Не удалось получить ответ. Попробуйте чуть позже."
CART_UPDATED = "Корзина обновлена. Вы можете спросить, что сейчас в заказе."
CART_MUTATIONS = {"add_to_order", "clear_order"}
ADD_NEXT_STEP = "Хотите добавить что-нибудь ещё или перейти к оформлению?"
FINISH_ADDING = "finish_adding"


def create_model(settings: Settings) -> ChatOpenAI:
    """Configure the Polza chat model with the selected model, timeout and retry limit."""
    return ChatOpenAI(
        model=settings.llm.model,
        base_url=POLZA_BASE_URL,
        api_key=settings.polza_api_key,
        timeout=settings.llm.timeout_seconds,
        max_retries=settings.llm.max_retries,
        use_responses_api=False,
    )


def _current_menu_history(history: list[AnyMessage]) -> tuple[list[AnyMessage], bool]:
    """Mask stale menu content for the model and report whether a current result exists."""
    includes_menu = False
    messages = []
    for message in history:
        if (
            isinstance(message, ToolMessage)
            and message.name == get_menu.name
            and message.status == "success"
        ):
            try:
                current = message.artifact == menu_revision()
            except OSError:
                current = False
            if current:
                includes_menu = True
            else:
                message = message.model_copy(
                    update={"content": "This menu result is no longer current."}
                )
        messages.append(message)
    return messages, includes_menu


def _current_turn_tools(history: list[AnyMessage]) -> set[str]:
    """Collect tool names from results after the latest customer message."""
    used = set()
    for message in reversed(history):
        if isinstance(message, HumanMessage):
            break
        if isinstance(message, ToolMessage) and message.name:
            used.add(message.name)
    return used


def _awaiting_more_items(state: State) -> bool:
    """Recover the post-add state from tool results in older checkpoints."""
    if "awaiting_more_items" in state:
        return state["awaiting_more_items"]
    for message in reversed(state["messages"]):
        if (
            isinstance(message, ToolMessage)
            and message.status == "success"
            and message.name in {"add_to_order", "clear_order", "confirm_order"}
        ):
            return message.name == "add_to_order"
    return False


def _normalize_response(
    response: AIMessage, available_tools: set[str], fallback: str
) -> AIMessage:
    """Accept usable text or one allowed tool call and replace invalid responses."""
    if response.invalid_tool_calls or response.additional_kwargs.get("function_call"):
        return AIMessage(content=fallback)

    if not response.tool_calls:
        if response.text.strip() and not response.additional_kwargs.get("tool_calls"):
            return response
        return AIMessage(content=fallback)

    if not available_tools:
        return AIMessage(content=fallback)
    if len(response.tool_calls) > 1:
        return AIMessage(content="Уточните, пожалуйста, какое действие выполнить первым.")
    call = response.tool_calls[0]
    if call["id"] and call["name"] in available_tools:
        return response
    return AIMessage(content=fallback)


def _with_add_next_step(reply: AIMessage) -> AIMessage:
    """Replace model questions with the standard follow-up after a cart addition."""
    sentences = re.split(r"(?<=[.!?])(?=\s)|(?=\n)", reply.text)
    summary = "".join(sentence for sentence in sentences if "?" not in sentence).strip()
    content = f"{summary or CART_UPDATED} {ADD_NEXT_STEP}"
    return reply.model_copy(update={"content": content})


def _tool_error(error: Exception) -> str:
    """Show tool validation messages and log only the type of unexpected errors."""
    if isinstance(error, ToolException):
        return str(error)
    logger.debug("Tool invocation failed (%s)", type(error).__name__)
    return "Не удалось выполнить действие. Проверьте запрос и попробуйте снова."


def build_graph(
    settings: Settings,
    checkpointer: BaseCheckpointSaver,
    store: Store,
    *,
    on_tool_event: Callable[[str, str], None] | None = None,
) -> CompiledStateGraph:
    """Compile the model, tools and checkout nodes into a checkpointed graph."""
    model = create_model(settings)
    confirm_order = checkout_tool(store)
    finish_adding = confirm_order.model_copy(
        update={
            "name": FINISH_ADDING,
            "description": (
                "Гость ответил на вопрос о продолжении заказа и больше ничего "
                "не хочет добавлять. Перейди к показу корзины для подтверждения."
            ),
        }
    )
    cart = cart_tools(store)
    order_tools = [*cart, confirm_order]
    ordinary_tools = [get_menu, *cart]
    tools = [*ordinary_tools, confirm_order]
    tool_bindings = {
        (include_menu, awaiting_more_items): (
            model.bind_tools(toolset),
            {tool.name for tool in toolset},
        )
        for include_menu, base_tools in ((True, tools), (False, order_tools))
        for awaiting_more_items, toolset in (
            (False, base_tools),
            (True, [*base_tools, finish_adding]),
        )
    }
    system_message = SystemMessage(content=SYSTEM_PROMPT)

    def emit(tool: str, status: str) -> None:
        """Forward a tool status when an event callback is configured."""
        if on_tool_event is not None:
            on_tool_event(tool, status)

    def observe_tool_call(
        request: ToolCallRequest,
        execute: Callable[[ToolCallRequest], ToolMessage | Command],
    ) -> ToolMessage | Command:
        """Report tool outcomes and mark successful checkout preparation as pending."""
        if request.tool is None:
            return execute(request)
        name = request.tool.name
        try:
            result = execute(request)
        except Exception:
            emit(name, "error")
            raise
        message = (
            result if isinstance(result, ToolMessage) else result.update["messages"][0]
        )
        status: str = message.status
        if name == confirm_order.name and status == "success":
            status = "pending"
        emit(name, status)
        return result

    def agent(state: State) -> dict[str, list[AIMessage] | bool]:
        """Choose the model's tool access for this turn and return its reply or a fallback."""
        history = state["messages"]
        last = history[-1]
        if isinstance(last, ToolMessage) and last.status == "error":
            error_reply = MENU_UNAVAILABLE if last.name == get_menu.name else last.text
            return {"messages": [AIMessage(content=error_reply)]}

        model_history, has_menu = _current_menu_history(history)
        used_tools = _current_turn_tools(history)
        cart_updated = bool(CART_MUTATIONS & used_tools)
        fallback = CART_UPDATED if cart_updated else RESPONSE_UNAVAILABLE
        if cart_updated:
            active_model = model
            available_tools = set()
        else:
            include_menu = not (has_menu or get_menu.name in used_tools)
            active_model, bound_tools = tool_bindings[include_menu, _awaiting_more_items(state)]
            available_tools = bound_tools - used_tools
        try:
            response = active_model.invoke([system_message, *model_history])
        except Exception as error:
            logger.debug("Model invocation failed (%s)", type(error).__name__)
            reply = AIMessage(content=fallback)
        else:
            reply = _normalize_response(response, available_tools, fallback)
        if reply.tool_calls and reply.tool_calls[0]["name"] == FINISH_ADDING:
            call = reply.tool_calls[0]
            reply = reply.model_copy(
                update={
                    "tool_calls": [{**call, "name": confirm_order.name}],
                    "additional_kwargs": {
                        key: value
                        for key, value in reply.additional_kwargs.items()
                        if key != "tool_calls"
                    },
                }
            )
        if isinstance(last, ToolMessage) and last.status == "success":
            if last.name == "add_to_order":
                return {"messages": [_with_add_next_step(reply)], "awaiting_more_items": True}
            if last.name == "clear_order":
                return {"messages": [reply], "awaiting_more_items": False}
        return {"messages": [reply]}

    def route_agent(state: State) -> Literal["prepare_confirmation", "tools", "__end__"]:
        """Send tool requests to checkout preparation or ordinary tools, or end the turn."""
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            if last.tool_calls[0]["name"] == confirm_order.name:
                return "prepare_confirmation"
            return "tools"
        return END

    def route_confirmation(state: State) -> Literal["await_confirmation", "agent"]:
        """Pause for approval when checkout has a snapshot or return to the agent."""
        last = state["messages"][-1]
        if (
            isinstance(last, ToolMessage)
            and last.status == "success"
            and state.get("order_snapshot")
        ):
            return "await_confirmation"
        return "agent"

    def _await_confirmation(state: State) -> Command[Literal["place_order", "__end__"]]:
        """Pause the graph for approval and keep the cart if the customer declines."""
        decision = interrupt(state["order_snapshot"])
        if decision == "approve":
            return Command(goto="place_order")
        if decision == "disapprove":
            emit(confirm_order.name, "declined")
        return Command(
            goto=END,
            update={
                "confirmed": False,
                "order_snapshot": None,
                "messages": [AIMessage(content="Заказ не оформлен. Корзина сохранена.")],
            },
        )

    def place_order(
        state: State, config: RunnableConfig
    ) -> Command[Literal["await_confirmation", "__end__"]]:
        """Complete checkout for the approved cart or request approval for a changed cart."""
        thread_id = config["configurable"]["thread_id"]
        approved = state["order_snapshot"]
        current = store.get_order(thread_id)
        if approved is not None and approved["items"] and approved == current:
            try:
                placed = store.place_order(thread_id, approved)
            except Exception:
                emit("place_order", "error")
                raise
            if placed:
                emit(confirm_order.name, "approved")
                emit("place_order", "success")
                return Command(
                    goto=END,
                    update={
                        "confirmed": True,
                        "messages": [AIMessage(content="Заказ оформлен.")],
                    },
                )
            emit("place_order", "error")
            current = store.get_order(thread_id)

        emit(confirm_order.name, "stale")
        if current is None or not current["items"]:
            return Command(
                goto=END,
                update={
                    "confirmed": False,
                    "order_snapshot": None,
                    "messages": [AIMessage(content=EMPTY_CART)],
                },
            )
        emit(confirm_order.name, "pending")
        return Command(
            goto="await_confirmation",
            update={"confirmed": False, "order_snapshot": current},
        )

    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node(
        "tools",
        ToolNode(
            ordinary_tools,
            handle_tool_errors=_tool_error,
            wrap_tool_call=observe_tool_call,
        ),
    )
    builder.add_node(
        "prepare_confirmation",
        ToolNode(
            [confirm_order],
            handle_tool_errors=_tool_error,
            wrap_tool_call=observe_tool_call,
        ),
    )
    builder.add_node("await_confirmation", _await_confirmation)
    builder.add_node("place_order", place_order)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route_agent)
    builder.add_edge("tools", "agent")
    builder.add_conditional_edges("prepare_confirmation", route_confirmation)
    return builder.compile(checkpointer=checkpointer)
