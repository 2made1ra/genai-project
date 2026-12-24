from typing import NotRequired, TypedDict

from langgraph.graph import MessagesState


class OrderItem(TypedDict):
    """A cart item with its unit price in integer USD cents."""

    drink: str
    milk: str | None
    quantity: int
    unit_price: int


class OrderSnapshot(TypedDict):
    """The order shown for approval, with its total in integer USD cents."""

    order_id: int
    items: list[OrderItem]
    total: int


class State(MessagesState):
    awaiting_more_items: NotRequired[bool]
    order_snapshot: NotRequired[OrderSnapshot | None]
    confirmed: NotRequired[bool]
