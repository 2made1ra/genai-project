import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

from moka.menu import load_menu
from moka.state import OrderItem, OrderSnapshot

SCHEMA = """
BEGIN IMMEDIATE;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS conversations (
    thread_id TEXT PRIMARY KEY NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed'))
);

CREATE UNIQUE INDEX IF NOT EXISTS one_active_conversation_per_user
ON conversations(user_id) WHERE status = 'active';

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    thread_id TEXT NOT NULL UNIQUE REFERENCES conversations(thread_id),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed'))
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    drink TEXT NOT NULL,
    milk TEXT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price > 0)
);

COMMIT;
"""


class Store:
    def __init__(self, path: Path) -> None:
        """Initialize the SQLite schema at the given path."""
        self.path = path
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Enable foreign keys and close the connection after commit or rollback."""
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection

    def active_thread(self, user_id: int) -> str:
        """Return the user's active conversation ID or create a conversation atomically."""
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "INSERT INTO users (id) VALUES (?) ON CONFLICT(id) DO NOTHING",
                (user_id,),
            )
            row = connection.execute(
                """
                SELECT thread_id FROM conversations
                WHERE user_id = ? AND status = 'active'
                """,
                (user_id,),
            ).fetchone()
            if row is not None:
                return row[0]

            thread_id = str(uuid4())
            connection.execute(
                "INSERT INTO conversations (thread_id, user_id) VALUES (?, ?)",
                (thread_id, user_id),
            )
            return thread_id

    def get_order(self, thread_id: str) -> OrderSnapshot | None:
        """Read a consistent snapshot of the conversation's active cart, if one exists."""
        with self._connect() as connection:
            connection.execute("BEGIN")
            order_id = self._active_order_id(connection, thread_id)
            if order_id is None:
                return None
            return self._snapshot(connection, order_id)

    def add_to_order(
        self, thread_id: str, items: list[tuple[str, str | None, int]]
    ) -> OrderSnapshot:
        """Validate and price the full batch, then add it in one transaction."""
        if not items:
            raise ValueError("At least one order item is required")
        menu, _ = load_menu()
        priced_items = []
        for drink, milk, quantity in items:
            if type(quantity) is not int or quantity < 1:
                raise ValueError("Quantity must be a positive integer")
            selected_milk, unit_price = menu.resolve_drink(drink, milk)
            priced_items.append((drink, selected_milk, quantity, unit_price))

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                INSERT INTO orders (thread_id)
                SELECT thread_id FROM conversations
                WHERE thread_id = ? AND status = 'active'
                ON CONFLICT(thread_id) DO NOTHING
                """,
                (thread_id,),
            )
            order_id = self._active_order_id(connection, thread_id)
            if order_id is None:
                raise ValueError("No active cart for the conversation")
            connection.executemany(
                """
                INSERT INTO order_items (order_id, drink, milk, quantity, unit_price)
                VALUES (?, ?, ?, ?, ?)
                """,
                [(order_id, *item) for item in priced_items],
            )
            return self._snapshot(connection, order_id)

    def clear_order(self, thread_id: str) -> OrderSnapshot | None:
        """Remove all items from the active cart while keeping its order ID."""
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            order_id = self._active_order_id(connection, thread_id)
            if order_id is None:
                return None
            connection.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
            return {"order_id": order_id, "items": [], "total": 0}

    def place_order(self, thread_id: str, snapshot: OrderSnapshot) -> bool:
        """Complete the order and conversation atomically if the approved cart still matches."""
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            order_id = self._active_order_id(connection, thread_id)
            if order_id is None:
                return False
            current = self._snapshot(connection, order_id)
            if not current["items"] or current != snapshot:
                return False
            connection.execute(
                "UPDATE orders SET status = 'completed' WHERE id = ?", (order_id,)
            )
            connection.execute(
                "UPDATE conversations SET status = 'completed' WHERE thread_id = ?",
                (thread_id,),
            )
            return True

    @staticmethod
    def _active_order_id(connection: sqlite3.Connection, thread_id: str) -> int | None:
        """Find an order ID only when both the order and conversation are active."""
        row = connection.execute(
            """
            SELECT orders.id FROM orders
            JOIN conversations USING (thread_id)
            WHERE thread_id = ?
              AND orders.status = 'active'
              AND conversations.status = 'active'
            """,
            (thread_id,),
        ).fetchone()
        return row[0] if row is not None else None

    @staticmethod
    def _snapshot(connection: sqlite3.Connection, order_id: int) -> OrderSnapshot:
        """Read items in insertion order and total their saved prices in USD cents."""
        rows = connection.execute(
            """
            SELECT drink, milk, quantity, unit_price FROM order_items
            WHERE order_id = ? ORDER BY id
            """,
            (order_id,),
        )
        items = [
            OrderItem(drink=drink, milk=milk, quantity=quantity, unit_price=unit_price)
            for drink, milk, quantity, unit_price in rows
        ]
        return {
            "order_id": order_id,
            "items": items,
            "total": sum(item["unit_price"] * item["quantity"] for item in items),
        }
