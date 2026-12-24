import sqlite3
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from os import getenv
from pathlib import Path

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

DB_PATH = Path("moka.db")


@contextmanager
def _tool_logging() -> Iterator[Callable[[str, str], None]]:
    if getenv("LOGURU_AUTOINIT", "true").lower() in {"1", "true", "yes", "y", "ok", "on"}:
        with suppress(ValueError):
            logger.remove(0)
    scope = object()
    tool_logger = logger.bind(moka_tool_log=scope)
    sink_id = logger.add(
        sys.stderr,
        level="INFO",
        format="{message}",
        filter=lambda record: record["extra"].get("moka_tool_log") is scope,
        colorize=False,
        serialize=False,
        enqueue=False,
        diagnose=False,
    )

    def emit(tool: str, status: str) -> None:
        tool_logger.info("tool={} status={}", tool, status)

    try:
        yield emit
    finally:
        logger.remove(sink_id)


def _dollars(cents: int) -> str:
    dollars, remainder = divmod(cents, 100)
    return f"${dollars}.{remainder:02d}"


def _checkout_decision(snapshot: OrderSnapshot) -> str:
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

    decisions = {"y": "approve", "n": "disapprove"}
    answer = input("Подтвердить заказ? [y/n] ").strip()
    while answer not in decisions:
        answer = input("Введите y или n: ").strip()
    return decisions[answer]


def _run_session(graph: CompiledStateGraph, store: Store, trace_turn: TraceTurn) -> None:
    config: RunnableConfig = {
        "configurable": {"thread_id": store.active_thread(user_id=1)}
    }
    print("MOKA: Здравствуйте! Чем могу помочь? Для выхода введите «выход».")
    try:
        pending = graph.get_state(config).interrupts
        while True:
            turn: Command | dict[str, list[HumanMessage]]
            if pending:
                confirmation = pending[0]
                decision = _checkout_decision(confirmation.value)
                turn = Command(resume={confirmation.id: decision})
            else:
                request = input("Вы: ").strip()
                if request.casefold() in {"выход", "quit"}:
                    break
                if not request:
                    continue
                turn = {"messages": [HumanMessage(content=request)]}

            with trace_turn(config["configurable"]["thread_id"]) as callbacks:
                state = graph.invoke(turn, config={**config, "callbacks": callbacks})
            pending = state.get("__interrupt__", ())
            if pending:
                continue
            print(f"MOKA: {state['messages'][-1].text}")
            if state.get("confirmed") is True:
                config = {"configurable": {"thread_id": store.active_thread(user_id=1)}}
    except (EOFError, KeyboardInterrupt):
        print()

    print("MOKA: До свидания!")


def main() -> int:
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
            _tool_logging() as on_tool_event,
            tracing(settings) as trace_turn,
        ):
            graph = build_graph(settings, checkpointer, store, on_tool_event=on_tool_event)
            _run_session(graph, store, trace_turn)
    except sqlite3.Error:
        print(
            "Не удалось открыть или сохранить диалог. Проверьте доступ к файлу moka.db.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
