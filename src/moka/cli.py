import sqlite3
import sys
from argparse import ArgumentParser
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext, suppress
from os import getenv
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command
from loguru import logger

from moka.config import load_settings
from moka.graph import build_graph
from moka.menu import load_menu
from moka.state import OrderSnapshot
from moka.storage import Store
from moka.tracing import TraceTurn, tracing

if TYPE_CHECKING:
    from loguru import Message

    from moka.terminal import Terminal

DB_PATH = Path("moka.db")
CHECKOUT_DECISIONS = {"y": "approve", "n": "disapprove"}


@contextmanager
def _tool_logging(
    on_event: Callable[[str, str], None] | None = None,
) -> Iterator[Callable[[str, str], None]]:
    """Provide a scoped tool event logger while the context is open."""
    if getenv("LOGURU_AUTOINIT", "true").lower() in {"1", "true", "yes", "y", "ok", "on"}:
        with suppress(ValueError):
            logger.remove(0)
    scope = object()
    tool_logger = logger.bind(moka_tool_log=scope)
    stderr = sys.stderr
    write_stderr = on_event is None or not stderr.isatty()

    def sink(message: Message) -> None:
        """Send the log line to stderr and the tool status to the UI as configured."""
        if write_stderr:
            stderr.write(message)
            stderr.flush()
        if on_event is not None:
            extra = message.record["extra"]
            on_event(extra["tool"], extra["status"])

    sink_id = logger.add(
        sink,
        level="INFO",
        format="{message}",
        filter=lambda record: record["extra"].get("moka_tool_log") is scope,
        colorize=False,
        serialize=False,
        enqueue=False,
        diagnose=False,
    )

    def emit(tool: str, status: str) -> None:
        """Log a tool name and status as structured event fields."""
        tool_logger.info("tool={tool} status={status}", tool=tool, status=status)

    try:
        yield emit
    finally:
        logger.remove(sink_id)


def _dollars(cents: int) -> str:
    """Format integer USD cents as dollars with two decimal places."""
    dollars, remainder = divmod(cents, 100)
    return f"${dollars}.{remainder:02d}"


def _checkout_answer(snapshot: OrderSnapshot) -> str:
    """Show the localized cart and read a valid y or n response."""
    try:
        _, labels = load_menu()
        drinks, milks = labels.drinks, labels.milk
    except (OSError, ValueError):
        drinks, milks = {}, {}

    print("MOKA: Проверьте ваш заказ.")
    for item in snapshot["items"]:
        drink = drinks.get(item["drink"], "Напиток из прежнего меню")
        milk = item["milk"]
        if milk is not None:
            drink += f" ({milks.get(milk, 'Молоко из прежнего меню')})"
        quantity, price = item["quantity"], item["unit_price"]
        print(
            f"  {quantity} × {drink} по {_dollars(price)} — {_dollars(quantity * price)}"
        )
    print(f"Итого — {_dollars(snapshot['total'])}")

    answer = input("Подтвердить заказ? [y/n] ").strip()
    while answer not in CHECKOUT_DECISIONS:
        answer = input("Введите y или n: ").strip()
    return answer


def _run_session(
    graph: CompiledStateGraph,
    store: Store,
    trace_turn: TraceTurn,
    ui: Terminal | None,
) -> None:
    """Resume the active conversation and process chat turns and checkout decisions."""
    thread_id = store.active_thread(user_id=1)
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}
    messages_seen = 0
    if ui is None:
        print("MOKA: Здравствуйте! Чем могу помочь? Для выхода введите «выход».")
    try:
        checkpoint = graph.get_state(config)
        pending = checkpoint.interrupts
        if ui is not None:
            history = checkpoint.values.get("messages", [])
            messages_seen = len(history)
            ui.restore(history, store.get_order(thread_id))
        while True:
            request = None
            turn: Command | dict[str, list[HumanMessage]]
            if pending:
                confirmation = pending[0]
                confirm = ui.confirm if ui is not None else _checkout_answer
                decision = CHECKOUT_DECISIONS[confirm(confirmation.value)]
                turn = Command(resume={confirmation.id: decision})
            else:
                request = (ui.request() if ui is not None else input("Вы: ")).strip()
                if request.casefold() in {"выход", "quit"}:
                    break
                if not request:
                    continue
                turn = {"messages": [HumanMessage(content=request)]}

            if ui is not None:
                ui.start(request)
            with trace_turn(thread_id) as callbacks:
                if ui is not None:
                    callbacks = [*(callbacks or []), ui.callback]
                state = graph.invoke(turn, config={**config, "callbacks": callbacks})
            pending = state.get("__interrupt__", ())
            complete = state.get("confirmed") is True
            if ui is not None:
                messages = state.get("messages", [])
                snapshot = None if complete else store.get_order(thread_id)
                ui.finish(messages[messages_seen:], snapshot, bool(pending))
                messages_seen = len(messages)
            if pending:
                continue
            if ui is None:
                print(f"MOKA: {state['messages'][-1].text}")
            if complete:
                thread_id = store.active_thread(user_id=1)
                config = {"configurable": {"thread_id": thread_id}}
                messages_seen = 0
    except (EOFError, KeyboardInterrupt):
        if ui is None:
            print()

    if ui is None:
        print("MOKA: До свидания!")


def _terminal(
    mode: Literal["tui", "ascii"] | None, model: str,
) -> AbstractContextManager[Terminal | None]:
    """Open the requested interactive view when both streams are terminals."""
    if mode is None or not (sys.stdin.isatty() and sys.stdout.isatty()):
        return nullcontext()

    from moka.terminal import Terminal

    return Terminal(mode, model)


def main(mode: Literal["tui", "ascii"] | None = None) -> int:
    """Initialize the CLI and run the session, returning a process exit code."""
    try:
        settings = load_settings()
    except (OSError, ValueError):
        print(
            "Не удалось запустить MOKA. Проверьте файл config/config.yaml "
            "и ключ POLZA_API_KEY в .env или в окружении.",
            file=sys.stderr,
        )
        return 1

    try:
        store = Store(DB_PATH)
        with (
            SqliteSaver.from_conn_string(str(DB_PATH)) as checkpointer,
            _terminal(mode, settings.llm.model) as ui,
            _tool_logging(ui.event if ui is not None else None) as on_tool_event,
            tracing(settings) as trace_turn,
        ):
            graph = build_graph(settings, checkpointer, store, on_tool_event=on_tool_event)
            _run_session(graph, store, trace_turn, ui)
    except sqlite3.Error:
        print(
            "Не удалось открыть или сохранить диалог. Проверьте доступ к файлу moka.db.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    parser = ArgumentParser(description="Запустить MOKA.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--tui", dest="mode", action="store_const", const="tui", help="Полноэкранный интерфейс"
    )
    modes.add_argument(
        "--ascii", dest="mode", action="store_const", const="ascii", help="Чат с ASCII-графикой"
    )
    raise SystemExit(main(parser.parse_args().mode))
