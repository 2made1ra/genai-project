import re
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace
from threading import Lock
from time import monotonic
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, LLMResult
from langgraph.types import Command

_MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}")


@dataclass(frozen=True)
class Span:
    kind: str
    name: str
    status: str
    seconds: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    decision: str | None = None
    call_id: str | None = None


@dataclass(frozen=True)
class TurnTrace:
    spans: tuple[Span, ...]
    seconds: float | None = None
    total_cents: int | None = None


def model_identifier(*values: object) -> str:
    """Return the first candidate that fits the display format for a model ID."""
    return next(
        (value for value in values if isinstance(value, str) and _MODEL_ID.fullmatch(value)),
        "",
    )


def _token_count(*values: object) -> int | None:
    """Return the first nonnegative integer token count, when available."""
    return next((value for value in values if type(value) is int and value >= 0), None)


class TerminalActivity(BaseCallbackHandler):
    def __init__(
        self, activity: Callable[[str], None], tool_names: Collection[str], model: str = ""
    ) -> None:
        """Connect animation cues and initialize the thread-safe callback state."""
        self._activity = activity
        self._tool_names = tool_names
        self._model = model
        self._lock = Lock()
        self._active = False
        self._runs: dict[UUID, tuple[Span, float]] = {}
        self._root: tuple[UUID, float] | None = None
        self._seconds: float | None = None
        self._placement: UUID | None = None
        self._placed = False

    def start(self) -> None:
        """Reset recorded spans and timers for one graph invocation."""
        with self._lock:
            self._runs.clear()
            self._root = self._seconds = self._placement = None
            self._placed = False
            self._active = True

    def snapshot(self) -> TurnTrace | None:
        """Read the active trace so the screen can render calls in progress."""
        with self._lock:
            return self._snapshot() if self._active else None

    def finish(self) -> TurnTrace:
        """Stop collecting callbacks and return the invocation trace."""
        with self._lock:
            self._active = False
            return self._snapshot()

    def _snapshot(self) -> TurnTrace:
        """Build an immutable trace in the order callbacks started."""
        return TurnTrace(tuple(span for span, _ in self._runs.values()), self._seconds)

    def _complete(self, run_id: UUID, status: str, **details: Any) -> None:
        """Close a running span with its elapsed time and result fields."""
        if run_id in self._runs:
            span, started = self._runs[run_id]
            if span.status == "running":
                self._runs[run_id] = (
                    replace(span, status=status, seconds=monotonic() - started, **details),
                    started,
                )

    def on_chat_model_start(
        self,
        serialized: dict[str, Any] | None,
        messages: list[list[BaseMessage]],
        *,
        run_id: UUID,
        metadata: dict[str, Any] | None = None,
        invocation_params: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Start timing a chat call and signal the thinking animation."""
        params = invocation_params or {}
        name = model_identifier(
            (metadata or {}).get("ls_model_name"),
            params.get("model"),
            params.get("model_name"),
            self._model,
        )
        with self._lock:
            if self._active:
                self._runs[run_id] = (Span("llm", name, "running"), monotonic())
        self._activity("think")

    def on_llm_end(self, response: LLMResult, *, run_id: UUID, **kwargs: Any) -> None:
        """Record the model decision and any reported token counts."""
        generation = next((group[0] for group in response.generations if group), None)
        if not isinstance(generation, ChatGeneration) or not isinstance(generation.message, AIMessage):
            with self._lock:
                self._complete(run_id, "error", decision="error")
            return
        message = generation.message
        output = response.llm_output or {}
        usage = message.usage_metadata or {}
        raw_usage = output.get("token_usage")
        if not isinstance(raw_usage, dict):
            raw_usage = {}
        if message.invalid_tool_calls or message.additional_kwargs.get("function_call"):
            decision = "error"
        elif message.tool_calls:
            names = [call["name"] for call in message.tool_calls if call["name"] in self._tool_names]
            decision = f"tool_call → {', '.join(names)}" if names else "tool_call"
        else:
            decision = "final_answer"
        with self._lock:
            entry = self._runs.get(run_id)
            if entry is not None:
                self._complete(
                    run_id,
                    "error" if decision == "error" else "success",
                    name=model_identifier(
                        message.response_metadata.get("model_name"),
                        output.get("model_name"),
                        output.get("model"),
                        entry[0].name,
                    ),
                    input_tokens=_token_count(
                        usage.get("input_tokens"), raw_usage.get("prompt_tokens")
                    ),
                    output_tokens=_token_count(
                        usage.get("output_tokens"), raw_usage.get("completion_tokens")
                    ),
                    decision=decision,
                )

    def on_llm_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        """Mark the model span as failed and signal the error animation."""
        with self._lock:
            self._complete(run_id, "error", decision="error")
        self._activity("error")

    def on_tool_start(
        self,
        serialized: dict[str, Any] | None,
        input_str: str,
        *,
        run_id: UUID,
        tool_call_id: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Track the tool by run ID and signal its animation."""
        name = (serialized or {}).get("name")
        if isinstance(name, str):
            with self._lock:
                if self._active:
                    self._runs[run_id] = (
                        Span("tool", name, "running", call_id=tool_call_id), monotonic()
                    )
            self._activity(name)

    def on_tool_end(self, output: Any, *, run_id: UUID, **kwargs: Any) -> None:
        """Close the tool span using its tool message status when available."""
        if isinstance(output, Command) and isinstance(output.update, dict):
            output = next(iter(output.update.get("messages", ())), None)
        with self._lock:
            if isinstance(output, ToolMessage):
                self._complete(run_id, output.status, call_id=output.tool_call_id)
            else:
                self._complete(run_id, "success")

    def on_tool_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        """Mark a raised tool invocation as failed."""
        with self._lock:
            self._complete(run_id, "error")

    def on_chain_start(
        self,
        serialized: dict[str, Any] | None,
        inputs: Any,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        name: str | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Start timing the graph invocation or its order-placement node."""
        with self._lock:
            if not self._active:
                return
            if parent_run_id is None:
                self._root = (run_id, monotonic())
            elif (
                name == (metadata or {}).get("langgraph_node") == "place_order"
                and self._placement is None
            ):
                self._placement = run_id
                self._placed = False
                self._runs[run_id] = (Span("graph", name, "running"), monotonic())

    def order_placed(self) -> None:
        """Record the commit signal that confirms successful placement."""
        with self._lock:
            self._placed = True

    def _finish_chain(self, run_id: UUID) -> None:
        """Stop the matching graph timer and apply any placement result."""
        with self._lock:
            if self._root is not None and self._root[0] == run_id:
                self._seconds = monotonic() - self._root[1]
                self._root = None
            if self._placement == run_id:
                self._complete(run_id, "success" if self._placed else "error")
                self._placement = None

    def on_chain_end(self, outputs: Any, *, run_id: UUID, **kwargs: Any) -> None:
        """Record elapsed graph or placement time when its chain returns."""
        self._finish_chain(run_id)

    def on_chain_error(self, error: BaseException, *, run_id: UUID, **kwargs: Any) -> None:
        """Close any tracked graph or placement timer when its chain raises."""
        self._finish_chain(run_id)
