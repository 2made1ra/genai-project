import json
import re
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from itertools import zip_longest
from typing import TYPE_CHECKING

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage
from rich.text import Text

from moka.menu import MenuLabels, load_menu
from moka.state import OrderItem, OrderSnapshot
from moka.terminal.activity import model_identifier

if TYPE_CHECKING:
    from moka.terminal.activity import Span, TurnTrace

_INK = "#f4e7d2"
_MUTED = "#b69e87"
_GOLD = "#f4be72"
_GREEN = "#a8d09d"
_RED = "#f8907d"
_PURPLE = "#c5a5eb"
_PRICE_WIDTH = 68
_PRICE_GUTTER = "    "
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_CONFIRMATION_UPDATES = {"pending", "approved", "declined", "stale"}
_CART_TOOLS = {"add_to_order", "get_order", "clear_order"}
_TOOLS = _CART_TOOLS | {"get_menu", "confirm_order"}
_MODEL_DECISIONS = {"final_answer", "error", "tool_call"}
_GRAPH_INTERRUPT = "Graph interrupt → awaiting approval"
_RECORDED_INTERRUPT = "Graph interrupt → awaited approval"
_STATES = {
    "requested": ("Вызов", _GOLD),
    "running": ("Выполняется", _GOLD),
    "success": ("Готово", _GREEN),
    "error": ("Ошибка", _RED),
    "prepared": ("Запрос подготовлен", _MUTED),
    "pending": ("Ожидает ответа", _GOLD),
    "approved": ("Подтверждено", _GREEN),
    "declined": ("Отклонено", _MUTED),
    "stale": ("Корзина изменилась", _GOLD),
}
_FULL_MENU = re.compile(
    r"\s*(?:(?:пожалуйста|будьте добры)\s*,?\s+)?"
    r"(?:"
    r"(?:(?:покажи(?:те)?|открой(?:те)?|можно|дайте)(?:,\s*пожалуйста,)?\s+)?"
    r"(?:(?:вс[её]|полное)\s+)?меню(?:\s+с ценами)?"
    r"|(?:покажи(?:те)?\s+)?(?:весь ассортимент|ассортимент|все напитки|прайс)"
    r"|какие\s+(?:напитки(?:\s+у вас)?(?:\s+есть)?|у вас\s+(?:есть\s+)?напитки)"
    r"|что\s+(?:у вас\s+)?есть(?:\s+в меню)?"
    r")"
    r"(?:\s*,?\s+пожалуйста)?[\s.!?…]*",
    re.IGNORECASE,
)
_MENU_COLUMNS = {"напиток", "цена", "цена, $", "категория", "стоимость"}


@dataclass
class _Receipt:
    name: str
    status: str
    args: dict | None = None
    result: ToolMessage | None = None
    payload: dict = field(default_factory=dict)
    call_id: str | None = None


@dataclass
class MenuHistory:
    _menu: _Receipt | None = None

    def record(self, receipt: _Receipt) -> None:
        """Track the last menu receipt until checkout completes."""
        if receipt.name == "get_menu":
            self._menu = receipt
        elif receipt.name == "place_order" and receipt.status == "success":
            self._menu = None

    def for_reply(self, reply: str) -> dict:
        """Reuse the saved menu only when its revision matches and the reply succeeded."""
        menu = self._menu
        if menu is None or menu.result is None or "menu" not in menu.payload:
            return {}

        from moka.graph import MENU_UNAVAILABLE, RESPONSE_UNAVAILABLE
        from moka.tools import menu_revision

        if reply.strip() in {MENU_UNAVAILABLE, RESPONSE_UNAVAILABLE}:
            return {}
        try:
            return menu.payload if menu.result.artifact == menu_revision() else {}
        except OSError:
            return {}


def _money(cents: int) -> str:
    """Format integer cents as a dollar amount with two decimal places."""
    dollars, remainder = divmod(cents, 100)
    return f"${dollars}.{remainder:02}"


def _spaced(left: str, right: str, width: int) -> str:
    """Align a label and its value with at least one space between them."""
    return left + " " * max(1, width - len(left) - len(right)) + right


def _safe(text: str) -> str:
    """Strip control characters that should not reach the terminal display."""
    return _CONTROL.sub("", text)


def _labels() -> MenuLabels:
    """Load Russian menu labels, falling back to empty lookup tables."""
    try:
        _, labels = load_menu()
        return labels
    except (OSError, ValueError):
        return MenuLabels(categories={}, drinks={}, milk={})


def _label(value: object, labels: dict[str, str], fallback: str) -> str:
    """Resolve a menu key or display label to its Russian name."""
    if isinstance(value, str):
        value = value.strip().casefold()
        for key, label in labels.items():
            if value in (key.casefold(), label.casefold()):
                return label
    return fallback


def _item_name(item: OrderItem | dict, labels: MenuLabels) -> str:
    """Format a Russian drink name with its milk choice when present."""
    drink = item.get("drink_ru") or _label(
        item["drink"], labels.drinks, "Напиток из прежнего меню"
    )
    milk = item.get("milk")
    if milk is not None:
        milk_label = item.get("milk_ru") or _label(
            milk, labels.milk, "Молоко из прежнего меню"
        )
        return _safe(f"{drink} ({milk_label})")
    return _safe(drink)


def _cart_rows(items: list[OrderItem], total: int, width: int) -> list[Text]:
    """Lay out quantities, item prices, and the cart total as terminal rows."""
    if not items:
        return [Text("Пусто", style=_MUTED)]
    width = min(width, _PRICE_WIDTH)
    labels = _labels()
    unit_column = any(item["quantity"] > 1 for item in items)
    units = max([6, *(len(_money(item["unit_price"])) for item in items)])
    sums = max([5, *(len(_money(item["unit_price"] * item["quantity"])) for item in items)])
    quantities = max(len(str(item["quantity"])) for item in items)
    rows = []
    if unit_column:
        headings = f"{'за шт.':>{units}}  {'сумма':>{sums}}"
        rows.append(Text(headings.rjust(width), style=_MUTED))
    for item in items:
        quantity, price = item["quantity"], item["unit_price"]
        label = f"{quantity:>{quantities}} × {_item_name(item, labels)}"
        amounts = f"{_money(price * quantity):>{sums}}"
        if unit_column:
            unit = _money(price) if quantity > 1 else ""
            amounts = f"{unit:>{units}}  {amounts}"
        if len(label) + len(amounts) >= width:
            rows.append(Text(label, style=_INK))
            label = "  "
        rows.append(Text(_spaced(label, amounts, width), style=_INK))
    rows.append(Text(_spaced("Итого", _money(total), width), style=f"bold {_GOLD}"))
    return rows


def cart(snapshot: OrderSnapshot | None, width: int) -> Text:
    """Render a cart snapshot, including the empty state."""
    if snapshot is None:
        return Text("Пусто", style=_MUTED)
    return Text("\n").join(_cart_rows(snapshot["items"], snapshot["total"], width))


def _prices(rows: list[tuple[str, str]], width: int) -> list[Text]:
    """Lay out menu prices in one or two columns based on the available width."""
    width = min(width, _PRICE_WIDTH)
    left_column = (width - len(_PRICE_GUTTER)) // 2
    right_column = width - left_column - len(_PRICE_GUTTER)
    fits_left = all(len(label) + len(price) < left_column for label, price in rows)
    if not fits_left or len(rows) < 3:
        column = left_column if fits_left else width
        return [Text(_spaced(label, price, column), style=_INK) for label, price in rows]
    middle = (len(rows) + 1) // 2
    left = [_spaced(label, price, left_column) for label, price in rows[:middle]]
    right = [_spaced(label, price, right_column) for label, price in rows[middle:]]
    return [
        Text(f"{first}{_PRICE_GUTTER}{second}" if second else first, style=_INK)
        for first, second in zip_longest(left, right, fillvalue="")
    ]


def _menu_rows(payload: dict, width: int) -> list[Text]:
    """Render localized menu categories, prices, and milk surcharges."""
    rows = []
    menu, labels = payload["menu"], payload["labels_ru"]
    for key, category in menu["categories"].items():
        if rows:
            rows.append(Text())
        title = _safe(labels["categories"].get(key, "Напитки"))
        if category["milk_choice"]:
            title += " · выбор молока"
        rows.append(Text(title, style=f"bold {_GOLD}"))
        drinks = [
            (_safe(labels["drinks"].get(drink, "Напиток")), _money(price))
            for drink, price in category["prices_cents"].items()
        ]
        if drinks:
            rows.extend(_prices(drinks, width))
    milk = [
        (_safe(labels["milk"].get(key, "Молоко")), f"+{_money(price)}")
        for key, price in menu["milk"]["surcharges_cents"].items()
    ]
    if milk:
        if rows:
            rows.append(Text())
        rows.append(Text("Молоко · доплата к цене", style=f"bold {_GOLD}"))
        rows.extend(_prices(milk, width))
    return rows


def _payload(result: ToolMessage | None) -> dict:
    """Decode a successful tool message when its JSON payload is an object."""
    if result is None or result.status != "success":
        return {}
    try:
        data = json.loads(result.text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _events(events: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Collapse running and outcome events into compact receipt statuses."""
    outcomes = []
    running = {}
    waiting = None
    for name, status in events:
        if name == "confirm_order" and status in _CONFIRMATION_UPDATES and waiting is not None:
            outcomes[waiting] = (name, status)
            if status != "pending":
                waiting = None
            continue
        index = running.get(name)
        if index is None:
            index = len(outcomes)
            if status == "running":
                running[name] = index
            outcomes.append((name, status))
        elif status != "running":
            outcomes[index] = (name, status)
            del running[name]
        if name == "confirm_order" and status == "pending":
            waiting = index
    return outcomes


def _collect(
    messages: list[AnyMessage], events: list[tuple[str, str]]
) -> tuple[dict[int, list[_Receipt]], list[_Receipt]]:
    """Bind tool calls and results by ID and keep unmatched events as receipts."""
    results = {
        message.tool_call_id: message for message in messages if isinstance(message, ToolMessage)
    }
    bindings = []
    seen = set()
    for index, message in enumerate(messages):
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                call_id = call["id"]
                if call_id not in seen:
                    bindings.append((index, call_id, call["name"], call["args"], results.get(call_id)))
                    seen.add(call_id)
        elif isinstance(message, ToolMessage) and message.name and message.tool_call_id not in seen:
            bindings.append((index, message.tool_call_id, message.name, None, message))
            seen.add(message.tool_call_id)

    unused = _events(events)
    receipts: dict[int, list[_Receipt]] = {}
    for index, call_id, name, args, result in bindings:
        status = result.status if result is not None else "requested"
        confirmation = name == "confirm_order" and status == "success"
        if confirmation:
            status = "prepared"
        for event_index, (event_name, event_status) in enumerate(unused):
            matches = event_status in (status, "running") or (
                confirmation and event_status in _CONFIRMATION_UPDATES
            )
            if event_name == name and (result is None or matches):
                unused.pop(event_index)
                if result is None or (confirmation and event_status in _CONFIRMATION_UPDATES):
                    status = event_status
                break
        receipt = _Receipt(name, status, args, result, _payload(result), call_id)
        receipts.setdefault(index, []).append(receipt)
    return receipts, [_Receipt(name, status) for name, status in unused]


def _arguments(args: dict | None) -> list[Text]:
    """Format recognized order items from tool arguments for display."""
    items = args.get("items") if args else None
    if not isinstance(items, list):
        return []
    labels = _labels()
    rows = []
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("drink"), str):
            quantity = item.get("quantity", 1)
            quantity = str(quantity) if type(quantity) is int and quantity > 0 else "?"
            name = _item_name({"drink": item["drink"], "milk": item.get("milk")}, labels)
            rows.append(Text(f"Запрос: {quantity} × {name}", style=_MUTED))
    return rows


def _receipt_summary(receipt: _Receipt, status: str) -> str:
    """Summarize a tool result with counts, a cart amount, or its outcome."""
    if receipt.status != "success":
        return status
    payload = receipt.payload
    if receipt.name == "get_menu" and "menu" in payload:
        categories = payload["menu"]["categories"]
        count = sum(len(category["prices_cents"]) for category in categories.values())
        return f"Напитки: {count}, категории: {len(categories)}"
    if "items" in payload:
        if not payload["items"]:
            return "Корзина пуста"
        count = sum(item["quantity"] for item in payload["items"])
        return f"В корзине: {count} · {_money(payload['total'])}"
    return "Сохранено" if receipt.name == "place_order" else status


def _render_receipt(receipt: _Receipt) -> list[Text]:
    """Render a single compact line for a tool receipt."""
    status, tone = _STATES.get(receipt.status, _STATES["requested"])
    summary = _receipt_summary(receipt, status)
    return [
        Text.assemble(
            ("● ", tone), (_safe(receipt.name), f"bold {_INK}"),
            ("  ·  ", _MUTED), (summary, tone),
        )
    ]


type _DetailField = str | tuple[str, str | Sequence[str | Text]]


def _duration(seconds: float) -> str:
    """Choose readable millisecond or second precision for an elapsed time."""
    if seconds < 0.001:
        return "<1ms"
    if seconds < 0.01:
        return f"{seconds * 1000:.0f}ms"
    return f"{seconds:.2f}s"


def _span_rows(
    name: str, tone: str, seconds: float | None, body: list[_DetailField], width: int
) -> list[Text]:
    """Draw a timed trace entry with indented fields and branch markers."""
    header = Text.assemble(("● ", tone), (name, f"bold {tone}"))
    if seconds is not None:
        header.append(f" {_duration(seconds)}", _MUTED)
    rows = [header]
    labels = [len(field[0]) for field in body if isinstance(field, tuple)]
    column = max(labels, default=0) if width >= 44 else 0
    for index, field in enumerate(body):
        last = index == len(body) - 1
        line = Text("└─ " if last else "├─ ", style=_MUTED)
        rows.append(line)
        if isinstance(field, str):
            line.append(field, _GOLD if field == _GRAPH_INTERRUPT else _MUTED)
            continue
        label, value = field
        line.append(f"{label}:")
        if isinstance(value, str):
            line.append(" " * max(1, column - len(label) + 1)).append(value)
            continue
        indent = "   " if last else "│  "
        for child_index, child in enumerate(value):
            branch = "└─ " if child_index == len(value) - 1 else "├─ "
            rows.append(Text(indent + branch, style=_MUTED).append(child))
    return rows


def _model_rows(span: Span, width: int) -> list[Text]:
    """Render the model ID, reported token counts, and recognized decision."""
    fields = []
    if model := model_identifier(span.name):
        fields.append(("Model", model))
    if span.input_tokens is not None:
        fields.append(("Input tokens", str(span.input_tokens)))
    if span.output_tokens is not None:
        fields.append(("Output tokens", str(span.output_tokens)))
    decision = span.decision or ""
    prefix = "tool_call → "
    if decision.startswith(prefix):
        names = decision.removeprefix(prefix).split(", ")
        if not all(name in _TOOLS or name == "finish_adding" for name in names):
            decision = "tool_call"
        fields.append(("Decision", decision))
    elif decision in _MODEL_DECISIONS:
        fields.append(("Decision", decision))
    tone = _RED if span.status == "error" else _PURPLE
    return _span_rows("agent", tone, span.seconds, fields, width)


def _menu_counts(payload: dict) -> list[str]:
    """Count drinks by category and available milk options for a trace result."""
    categories = payload["menu"]["categories"]
    labels = payload["labels_ru"]["categories"]
    counts = [
        (labels.get(key, "Напитки"), len(category["prices_cents"]))
        for key, category in categories.items()
    ]
    milk_count = len(payload["menu"]["milk"]["surcharges_cents"])
    return [
        *(f"{_safe(label)}: {count}" for label, count in counts),
        f"Total drinks: {sum(count for _, count in counts)}",
        f"Milk options: {milk_count}",
    ]


def _tool_rows(
    receipt: _Receipt, span: Span | None, width: int, confirmation: list[_DetailField]
) -> list[Text]:
    """Render recognized tool results and checkout status in the expanded trace."""
    if receipt.name not in _TOOLS and receipt.name != "place_order":
        return []
    status = span.status if span is not None else receipt.status
    if receipt.name == "place_order" and status == "running" and receipt.status != "running":
        status = receipt.status
    if receipt.name == "confirm_order" and receipt.status in {"pending", "prepared"}:
        status = receipt.status
    _, tone = _STATES.get(status, _STATES["requested"])
    fields: list[_DetailField] = [("Status", status)]
    if receipt.name == "place_order":
        fields.append(("Trigger", "LangGraph"))
        if status == "success":
            fields.extend((("Snapshot", "matched"), ("SQLite", "committed")))
    elif receipt.name == "add_to_order":
        args = _arguments(receipt.args)
        if args:
            fields.append(("Arguments", args))
    else:
        fields.append(("Arguments", "{}"))

    payload = receipt.payload
    if receipt.name == "get_menu" and "menu" in payload:
        fields.append(("Result", _menu_counts(payload)))
    if receipt.name in _CART_TOOLS and "items" in payload:
        result = _cart_rows(payload["items"], payload["total"], max(1, width - 6))
        if not payload["items"]:
            result.append(Text(f"Итого {_money(payload['total'])}", style=f"bold {_GOLD}"))
        fields.append(("Result", result))
    seconds = span.seconds if span is not None else None
    return _span_rows(receipt.name, tone, seconds, [*fields, *confirmation], width)


def _matching_receipt(receipts: list[_Receipt], span: Span) -> int | None:
    """Match a span by call ID, falling back to the name when an ID is absent."""
    candidates = [
        (index, receipt.call_id) for index, receipt in enumerate(receipts)
        if receipt.name == span.name
        and (span.kind != "graph" or span.status in (receipt.status, "running"))
    ]
    if span.call_id is not None:
        match = next((index for index, call_id in candidates if call_id == span.call_id), None)
        if match is not None:
            return match
    return next((index for index, call_id in candidates if None in (span.call_id, call_id)), None)


def _trace_rows(
    receipts: list[_Receipt], events: list[tuple[str, str]], trace: TurnTrace | None, width: int
) -> list[Text]:
    """Combine callback spans and receipt details in execution order."""
    remaining = [
        receipt for receipt in receipts
        if receipt.call_id is not None or receipt.status not in _CONFIRMATION_UPDATES
    ]
    confirmations = deque(
        status for name, status in events
        if name == "confirm_order" and status in _CONFIRMATION_UPDATES
    )
    cents = trace.total_cents if trace is not None else None
    rows = []
    model_calls = tool_calls = 0

    def confirmation_fields(*statuses: str) -> list[_DetailField]:
        """Consume the next matching confirmation transition and format it."""
        if not confirmations or confirmations[0] not in statuses:
            return []
        status = confirmations.popleft()
        if status != "pending":
            return [("Confirmation", status)]
        fields: list[_DetailField] = []
        if cents is not None and "stale" not in confirmations:
            fields.append(("Total", _money(cents)))
        fields.append(_RECORDED_INTERRUPT if confirmations else _GRAPH_INTERRUPT)
        return fields

    def append_receipt(receipt: _Receipt, span: Span | None = None) -> None:
        """Add a tool receipt with the confirmation transitions it explains."""
        nonlocal tool_calls
        fields = []
        if receipt.name in _TOOLS:
            tool_calls += 1
        if receipt.name == "confirm_order":
            fields = confirmation_fields("pending")
            if fields:
                receipt = replace(receipt, status="prepared" if confirmations else "pending")
            elif receipt.status in _CONFIRMATION_UPDATES:
                receipt = replace(receipt, status="prepared")
        elif receipt.name == "place_order":
            if confirmations and confirmations[0] == "approved":
                confirmations.popleft()
                rows.append(Text("  Confirmation: approved", style=_GREEN))
            fields = confirmation_fields("stale")
            fields.extend(confirmation_fields("pending"))
        rows.extend(_tool_rows(receipt, span, width, fields))

    for span in trace.spans if trace is not None else ():
        if span.kind == "llm":
            model_calls += 1
            rows.extend(_model_rows(span, width))
            continue
        if span.kind == "graph" and span.name == "place_order":
            while remaining and remaining[0].name != "place_order":
                append_receipt(remaining.pop(0))
        match = _matching_receipt(remaining, span)
        if match is None:
            append_receipt(_Receipt(span.name, span.status), span)
        else:
            for receipt in remaining[:match]:
                append_receipt(receipt)
            append_receipt(remaining[match], span)
            remaining = remaining[match + 1:]

    for receipt in remaining:
        append_receipt(receipt)
    while confirmations:
        for field in confirmation_fields(*_CONFIRMATION_UPDATES):
            label = f"{field[0]}: {field[1]}" if isinstance(field, tuple) else field
            rows.append(Text(f"  {label}", style=_MUTED))

    summary = []
    if model_calls:
        summary.append(f"{model_calls} LLM call{'s' if model_calls != 1 else ''}")
    if model_calls or tool_calls:
        summary.append(f"{tool_calls} tool call{'s' if tool_calls != 1 else ''}")
    if trace is not None and trace.seconds is not None:
        summary.append(_duration(trace.seconds))
    if summary:
        rows.append(Text(" · ".join(summary), style=_MUTED))
    return rows


def _markup(line: str) -> tuple[str, bool]:
    """Strip supported heading and emphasis markers and flag headings."""
    line = line.strip()
    heading = line.startswith("#") or (line.startswith("**") and line.endswith("**"))
    line = re.sub(r"^#{1,6}\s+", "", line)
    line = line.replace("**", "").replace("__", "").replace("`", "")
    return line, heading


def _table_cells(line: str) -> list[str]:
    """Split a pipe-separated reply row into cells when it has multiple columns."""
    cells = [cell.strip() for cell in line.strip("|").split("|")]
    return cells if len(cells) > 1 else []


def _reply_rows(reply: str, shown_menu: dict, width: int) -> list[Text]:
    """Format reply lines and remove duplicate entries from the displayed menu."""
    width = min(width, _PRICE_WIDTH)
    known_prices = {}
    categories = set()
    if shown_menu:
        labels = shown_menu["labels_ru"]
        categories = {label.casefold() for label in labels["categories"].values()}
        known_prices = {
            labels["drinks"][key].casefold(): _money(price)
            for section in shown_menu["menu"]["categories"].values()
            for key, price in section["prices_cents"].items()
        }
        known_prices.update({
            labels["milk"][key].casefold(): f"+{_money(price)}"
            for key, price in shown_menu["menu"]["milk"]["surcharges_cents"].items()
        })

    lines = []
    duplicates = set()
    matched_prices = False
    for source in _safe(reply).strip().splitlines():
        line, heading = _markup(source)
        cells = _table_cells(line)
        if cells and all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells):
            continue
        pair = re.fullmatch(r"(?:[-*+] |\d+[.)] )?(.+?)[\s:—–-]+(\+?\$\d+[.,]\d{2})", line)
        if cells and re.search(r"\$\d", cells[-1]):
            name, price = " · ".join(cells[:-1]), cells[-1]
            key = cells[-2].casefold()
            duplicate = known_prices.get(key) == price.replace(",", ".")
            matched_prices |= duplicate
            line = _spaced(name, price, width)
        elif pair:
            name, price = pair.groups()
            key = name.casefold()
            duplicate = known_prices.get(key) == price.replace(",", ".")
            matched_prices |= duplicate
            line = _spaced(name, price, width)
        else:
            duplicate = line.rstrip(":").casefold() in categories or (
                bool(cells) and all(cell.casefold() in _MENU_COLUMNS for cell in cells)
            )
            if cells:
                line = " · ".join(cells)
            else:
                line = re.sub(r"^[-*+] ", "  ", line)
        if duplicate:
            duplicates.add(len(lines))
        lines.append(Text(line, style=f"bold {_GOLD}" if heading else _INK))
    clean = []
    for index, line in enumerate(lines):
        if matched_prices and index in duplicates:
            continue
        if line.plain or (clean and clean[-1].plain):
            clean.append(line)
    if clean and not clean[-1].plain:
        clean.pop()
    return clean


def _render_turn(
    messages: list[AnyMessage],
    events: list[tuple[str, str]],
    menu_history: MenuHistory,
    *,
    details: bool,
    ascii_mode: bool,
    width: int,
    trace: TurnTrace | None,
) -> list[Text]:
    """Combine customer input, execution activity, and the reply for one turn."""
    receipts, unbound = _collect(messages, events)
    request = next((message.text for message in messages if isinstance(message, HumanMessage)), "")
    broad_request = bool(_FULL_MENU.fullmatch(request))
    has_tool_activity = bool(receipts or unbound)
    turn_menu = {}
    activity = (
        _trace_rows(
            [entry for entries in receipts.values() for entry in entries] + unbound,
            events, trace, width,
        )
        if details else []
    )
    rows = []

    def append_group(group: list[Text]) -> None:
        """Add a nonempty block with a separating blank line when needed."""
        if group:
            if rows:
                rows.append(Text())
            rows.extend(group)

    def append_receipts(entries: list[_Receipt]) -> None:
        """Update menu history and add receipt lines in compact view."""
        nonlocal turn_menu
        for entry in entries:
            menu_history.record(entry)
            if not details:
                activity.extend(_render_receipt(entry))
            if entry.name == "get_menu" and "menu" in entry.payload:
                turn_menu = entry.payload

    for index, message in enumerate(messages):
        if isinstance(message, HumanMessage):
            label = "> " if ascii_mode else "ГОСТЬ  "
            append_group([
                Text.assemble((label, f"bold {_MUTED}"), (_safe(message.text), _INK))
            ])
        elif isinstance(message, AIMessage) and not message.tool_calls and message.text.strip():
            append_receipts(unbound)
            unbound = []
            shown_menu = {}
            if broad_request and index == len(messages) - 1:
                shown_menu = turn_menu
                if not has_tool_activity:
                    shown_menu = menu_history.for_reply(message.text)
            append_group(activity)
            activity.clear()
            label = Text("moka" if ascii_mode else "MOKA", style=f"bold {_GOLD}")
            reply = _reply_rows(message.text, shown_menu, width)
            append_group([label, *reply])
            if shown_menu:
                if reply:
                    rows.append(Text())
                rows.extend(_menu_rows(shown_menu, width))
        append_receipts(receipts.get(index, []))
    append_receipts(unbound)
    append_group(activity)
    return rows


def transcript(
    messages: list[AnyMessage],
    events: list[tuple[str, str]],
    *,
    details: bool,
    ascii_mode: bool,
    width: int,
    menu_history: MenuHistory | None = None,
    trace: TurnTrace | None = None,
) -> Text:
    """Render guest turns and attach the supplied events to the latest turn."""
    if menu_history is None:
        menu_history = MenuHistory()
    starts = [
        index for index, message in enumerate(messages)
        if index and isinstance(message, HumanMessage)
    ]
    rows = []
    bounds = [0, *starts, len(messages)]
    for start, end in zip(bounds[:-1], bounds[1:], strict=True):
        last_turn = end == len(messages)
        turn = _render_turn(
            messages[start:end], events if last_turn else [], menu_history,
            details=details, ascii_mode=ascii_mode, width=width,
            trace=trace if last_turn else None,
        )
        if rows and turn:
            rows.append(Text())
        rows.extend(turn)
    result = Text("\n").join(rows)
    result.rstrip()
    return result
