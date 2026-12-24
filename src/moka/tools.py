import json
from functools import cache
from pathlib import Path
from typing import Annotated

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool, ToolException, tool
from langgraph.prebuilt import ToolRuntime
from langgraph.types import Command
from pydantic import BaseModel, ConfigDict, Field

from moka.menu import MilkChoiceRequired, load_menu, serialize_menu
from moka.state import OrderSnapshot
from moka.storage import Store

EMPTY_CART = "Корзина пуста. Добавьте напиток перед оформлением заказа."


class DrinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    drink: str
    milk: str | None = None
    quantity: int = Field(default=1, gt=0)


@cache
def menu_revision() -> str:
    """Cache a menu revision based on both YAML files' timestamps and sizes."""
    files = (Path("config/menu.yaml"), Path("config/menu.ru.yaml"))
    stats = [path.stat() for path in files]
    return ":".join(f"{stat.st_mtime_ns}/{stat.st_size}" for stat in stats)


@tool(response_format="content_and_artifact")
def get_menu() -> tuple[str, str]:
    """Return available drinks, prices in USD cents, milk options and Russian labels."""
    revision = menu_revision()
    menu, labels = load_menu()
    return serialize_menu(menu, labels), revision


def _canonical_key(value: str, labels: dict[str, str]) -> str:
    """Match menu keys and Russian labels case-insensitively or pass unknown values through."""
    normalized = value.strip().casefold()
    for key, label in labels.items():
        if normalized in (key.casefold(), label.casefold()):
            return key
    return value.strip()


def _order_result(order: OrderSnapshot | None) -> str:
    """Return cart JSON with Russian item names and USD totals in cents."""
    items = []
    if order and order["items"]:
        _, labels = load_menu()
        for item in order["items"]:
            milk = item["milk"]
            items.append(
                {
                    **item,
                    "drink_ru": labels.drinks.get(item["drink"], "Напиток из прежнего меню"),
                    "milk_ru": (
                        labels.milk.get(milk, "Молоко из прежнего меню")
                        if milk is not None
                        else None
                    ),
                }
            )
    return json.dumps(
        {"currency": "USD", "items": items, "total": order["total"] if order else 0},
        ensure_ascii=False,
    )


def _thread_id(runtime: ToolRuntime) -> str:
    """Read the conversation ID from the graph configuration supplied to the tool."""
    return runtime.config["configurable"]["thread_id"]


def cart_tools(store: Store) -> list[BaseTool]:
    """Build the model's add, read and clear cart tools around the shared store."""
    @tool
    def add_to_order(
        items: Annotated[list[DrinkRequest], Field(min_length=1)],
        runtime: ToolRuntime,
    ) -> str:
        """Add all requested items together and return the updated cart.

        Use menu keys for each drink and its chosen milk if the drink has a milk choice.
        Omit milk for other drinks. Quantity defaults to one per item.
        """
        _, labels = load_menu()
        order_items = [
            (
                _canonical_key(item.drink, labels.drinks),
                _canonical_key(item.milk, labels.milk) if item.milk is not None else None,
                item.quantity,
            )
            for item in items
        ]
        try:
            order = store.add_to_order(_thread_id(runtime), order_items)
        except MilkChoiceRequired:
            raise ToolException(
                "Уточните, пожалуйста, какое молоко выбрать для напитков, где оно не указано."
            ) from None
        except ValueError:
            raise ToolException(
                "Не удалось добавить напитки. Проверьте названия, виды молока и количество."
            ) from None
        return _order_result(order)

    @tool
    def get_order(runtime: ToolRuntime) -> str:
        """Return the current cart and total in USD cents."""
        return _order_result(store.get_order(_thread_id(runtime)))

    @tool
    def clear_order(runtime: ToolRuntime) -> str:
        """Empty the current cart when the customer explicitly asks. Return the empty cart."""
        return _order_result(store.clear_order(_thread_id(runtime)))

    return [add_to_order, get_order, clear_order]


def checkout_tool(store: Store) -> BaseTool:
    """Build the tool that saves a cart snapshot in graph state for approval."""
    @tool
    def confirm_order(runtime: ToolRuntime) -> Command:
        """Show the cart for explicit customer approval before placing an order."""
        if runtime.tool_call_id is None:
            raise ValueError("Confirmation requires a tool call ID")
        snapshot = store.get_order(_thread_id(runtime))
        if snapshot is not None and not snapshot["items"]:
            snapshot = None
        result = ToolMessage(
            content="Корзина подготовлена к подтверждению." if snapshot else EMPTY_CART,
            status="success" if snapshot else "error",
            tool_call_id=runtime.tool_call_id,
        )
        return Command(
            update={
                "awaiting_more_items": False,
                "order_snapshot": snapshot,
                "confirmed": False,
                "messages": [result],
            }
        )

    return confirm_order
