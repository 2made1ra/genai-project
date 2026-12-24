import os
import sys
import termios
import tty
from codecs import getincrementaldecoder
from collections import deque
from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass, replace
from threading import Lock
from time import monotonic
from typing import Self

from langchain_core.messages import AnyMessage, HumanMessage
from rich.cells import cell_len, chop_cells
from rich.console import Console
from rich.live import Live
from rich.text import Text

from moka.state import OrderSnapshot
from moka.terminal.activity import TerminalActivity, TurnTrace
from moka.terminal.art import mascot, portrait
from moka.terminal.receipts import MenuHistory, cart, transcript

INK = "#f6ebdc"
MUTED = "#baa999"
GOLD = "#f1bb78"
BORDER = "#514238"
CHROME = "#2b2420"
SIDEBAR = "#292320"
GREEN = "#9fd1a9"
RED = "#f2ab98"

TOOL_SCENES = {
    "get_menu": "menu",
    "add_to_order": "brew",
    "get_order": "order",
    "clear_order": "clear",
    "confirm_order": "confirm",
    "place_order": "brew",
}
STATUS = {
    "idle": ("Готов к диалогу", MUTED),
    "working": ("Выполняю запрос", GOLD),
    "think": ("Обдумываю запрос", GOLD),
    "menu": ("Открываю меню", GOLD),
    "brew": ("Работаю с заказом", GOLD),
    "order": ("Проверяю корзину", GOLD),
    "clear": ("Очищаю корзину", GOLD),
    "confirm": ("Ожидаю подтверждения", GOLD),
    "decline": ("Заказ отклонён", MUTED),
    "success": ("Заказ оформлен", GREEN),
    "error": ("Ошибка", RED),
}
FINAL_SCENES = {"confirm", "decline", "success", "error"}
GESTURE_SECONDS = 1.6
ASCII_GESTURE_SECONDS = 0.45
PAGE_KEYS = {"\x1b[5~": 1, "\x1b[6~": -1, "\x02": 1, "\x06": -1}
CONFIRM_PROMPT = "Подтвердить заказ? [y/n] › "
RETRY_CONFIRM_PROMPT = "Введите y или n › "
CONFIRMATION_PENDING = ("confirm_order", "pending")
COMPACT_CONFIRM_PROMPTS = {
    CONFIRM_PROMPT: "Заказ? [y/n] › ",
    RETRY_CONFIRM_PROMPT: "Нужно [y/n] › ",
}

type ToolEvent = tuple[str, str]


@dataclass(frozen=True)
class Turn:
    messages: list[AnyMessage]
    events: list[ToolEvent]
    trace: TurnTrace | None = None
    restored_pending: bool = False


def _keys(fd: int, encoding: str) -> Iterator[str]:
    """Decode terminal input into characters and recognized escape sequences."""
    decoder = getincrementaldecoder(encoding)(errors="replace")
    escape = ""
    while data := os.read(fd, 256):
        for key in decoder.decode(data):
            if key == "\x1b":
                escape = key
            elif escape == "\x1b" and key not in "[O":
                escape = ""
                yield key
            elif escape:
                escape += key
                if len(escape) > 2 and "@" <= key <= "~":
                    if escape in PAGE_KEYS:
                        yield escape
                    escape = ""
            else:
                yield key


def _fit(text: Text, width: int) -> Text:
    """Copy a styled line and truncate or pad it to the available cells."""
    line = text.copy()
    line.truncate(width, overflow="ellipsis", pad=True)
    return line


def _extend_trace(previous: TurnTrace | None, current: TurnTrace) -> TurnTrace:
    """Merge checkout spans and sum durations when both invocations were measured."""
    if previous is None:
        return current
    seconds = (
        previous.seconds + current.seconds
        if previous.seconds is not None and current.seconds is not None
        else None
    )
    return TurnTrace(previous.spans + current.spans, seconds, current.total_cents)


class Terminal:
    def __init__(self, mode: str, model: str = "") -> None:
        """Set up the terminal view, animation state, and callback collector."""
        self.callback = TerminalActivity(self.activity, TOOL_SCENES.keys() - {"place_order"}, model)
        self._ascii = mode == "ascii"
        self._details = False
        self._turns: list[Turn] = []
        self._events: list[ToolEvent] = []
        self._request: str | None = None
        self._resume = False
        self._resume_total: int | None = None
        self._snapshot: OrderSnapshot | None = None
        self._approval: OrderSnapshot | None = None
        self._fd: int | None = None
        self._prompt = ""
        self._input = ""
        self._scroll = 0
        self._maximum_scroll = 0
        self._page_size = 1
        self._revision = 0
        self._content_key: tuple[int, bool, bool, int, int, TurnTrace | None] | None = None
        self._content: tuple[list[Text], list[Text]] = ([], [])
        self._scene = "idle"
        self._scene_since = monotonic()
        self._gesture: tuple[str, float] | None = None
        self._gestures: deque[str] = deque()
        self._lock = Lock()
        self._console = Console(markup=False, highlight=False)
        self._live = Live(
            console=self._console,
            screen=True,
            refresh_per_second=12,
            redirect_stderr=False,
            get_renderable=self._render,
        )

    def __enter__(self) -> Self:
        """Enable character-by-character input and start the live terminal display."""
        fd = sys.stdin.fileno()
        original = termios.tcgetattr(fd)
        settings = termios.tcgetattr(fd)
        tty.cfmakecbreak(settings)
        settings[3] &= ~termios.IEXTEN
        with ExitStack() as cleanup:
            cleanup.callback(termios.tcsetattr, fd, termios.TCSANOW, original)
            termios.tcsetattr(fd, termios.TCSANOW, settings)
            self._fd = fd
            cleanup.callback(setattr, self, "_fd", None)
            self._keys = _keys(fd, sys.stdin.encoding or "utf-8")
            cleanup.callback(self._live.stop)
            self._live.start(refresh=True)
            self._cleanup = cleanup.pop_all()
        return self

    def __exit__(self, *exc: object) -> None:
        """Stop the live display and restore the original terminal settings."""
        self._cleanup.close()

    def request(self) -> str:
        """Prompt for and read the next customer request."""
        return self._read("Вы › ")

    def confirm(self, snapshot: OrderSnapshot) -> str:
        """Show the reviewed cart and wait for an explicit y or n answer."""
        prompt = CONFIRM_PROMPT
        with self._lock:
            self._approval = snapshot
            if self._turns:
                turn = self._turns[-1]
                trace = replace(turn.trace or TurnTrace(()), total_cents=snapshot["total"])
                self._turns[-1] = replace(
                    turn, trace=trace, restored_pending=turn.restored_pending or turn.trace is None
                )
            self._prompt = prompt
            self._scroll = 0
            self._revision += 1
            self._set_scene("confirm")
        if self._fd is not None:
            self._live.refresh()
            termios.tcflush(self._fd, termios.TCIFLUSH)
            self._keys = _keys(self._fd, sys.stdin.encoding or "utf-8")
        while True:
            answer = self._read(prompt)
            if answer in {"y", "n"}:
                return answer
            prompt = RETRY_CONFIRM_PROMPT

    def _read(self, prompt: str) -> str:
        """Read an input line while handling view, detail, and scroll keys."""
        with self._lock:
            self._prompt = prompt
            self._input = ""
        for key in self._keys:
            with self._lock:
                if key in {"\r", "\n"}:
                    answer = self._input.strip()
                    self._prompt = self._input = ""
                    return answer
                if key == "\x04":
                    break
                if key == "\x03":
                    raise KeyboardInterrupt
                if key == "\t":
                    self._ascii = not self._ascii
                    self._gesture = None
                    self._gestures.clear()
                elif key == "\x14":
                    self._details = not self._details
                elif key in PAGE_KEYS:
                    scroll = min(self._scroll, self._maximum_scroll)
                    scroll += PAGE_KEYS[key] * self._page_size
                    self._scroll = max(0, min(scroll, self._maximum_scroll))
                elif key in {"\b", "\x7f"}:
                    self._input = self._input[:-1]
                elif key.isprintable():
                    self._input += key
        raise EOFError

    def restore(self, messages: list[AnyMessage], snapshot: OrderSnapshot | None) -> None:
        """Load checkpoint messages and the cart into the terminal view."""
        with self._lock:
            if messages:
                self._turns.append(Turn(messages, []))
            self._snapshot = snapshot
            self._revision += 1

    def start(self, request: str | None) -> None:
        """Start a graph run and retain the reviewed amount when resuming checkout."""
        with self._lock:
            self._request = request
            self._resume = request is None
            self._resume_total = (
                self._approval["total"] if self._resume and self._approval is not None else None
            )
            self._approval = None
            self._scroll = 0
            self._gesture = None
            self._gestures.clear()
            self._set_scene("working")
            self.callback.start()
            self._revision += 1

    def activity(self, name: str) -> None:
        """Turn a model or tool callback into an animation cue."""
        with self._lock:
            if name in {"think", "error"}:
                self._set_scene(name)
                return
            scene = TOOL_SCENES.get(name, "think")
            self._set_scene("working" if name == "confirm_order" else scene)
            if self._ascii:
                self._gesture = (self._scene, self._scene_since)
            elif self._gesture is None:
                self._gesture = (scene, self._scene_since)
            else:
                self._gestures.append(scene)
            self._events.append((name, "running"))
            self._revision += 1

    def event(self, tool: str, status: str) -> None:
        """Record an execution outcome and update the visible status."""
        with self._lock:
            self._events.append((tool, status))
            self._revision += 1
            if status == "error" or (tool == "confirm_order" and status == "stale"):
                if status == "stale":
                    self._resume_total = None
                self._set_scene("error")
            elif tool == "place_order" and status == "success":
                self.callback.order_placed()
                self._set_scene("success")
            elif tool == "confirm_order" and status == "declined":
                self._set_scene("decline")
            elif (tool, status) == CONFIRMATION_PENDING:
                self._set_scene("working" if self._details else "confirm")

    def finish(
        self, messages: list[AnyMessage], snapshot: OrderSnapshot | None, pending: bool
    ) -> None:
        """Save the run details, update the cart, and show any confirmed interrupt."""
        with self._lock:
            trace = self.callback.finish()
            if not pending:
                self._events = [event for event in self._events if event != CONFIRMATION_PENDING]
            total = snapshot["total"] if snapshot is not None else None
            if (
                ("place_order", "success") in self._events
                or ("confirm_order", "declined") in self._events
            ):
                total = self._resume_total
            trace = replace(trace, total_cents=total)
            if messages or self._events or trace.spans:
                self._append_turn(self._turns, messages, self._events, trace)
            self._events = []
            self._request = None
            self._snapshot = snapshot
            self._revision += 1
            if pending:
                self._set_scene("confirm")
            elif self._scene not in FINAL_SCENES:
                self._set_scene("idle")

    def _append_turn(
        self, turns: list[Turn], messages: list[AnyMessage], events: list[ToolEvent],
        trace: TurnTrace | None,
    ) -> None:
        """Append a new turn or merge a checkout resume into its existing turn."""
        if trace is not None and self._resume and turns:
            previous = turns.pop()
            turn = Turn(
                previous.messages + messages,
                previous.events + events,
                _extend_trace(previous.trace, trace),
                previous.restored_pending,
            )
        else:
            turn = Turn(messages, events, trace)
        turns.append(turn)

    def _set_scene(self, scene: str) -> None:
        """Switch animation scenes and clear queued gestures for a final status."""
        self._scene = scene
        self._scene_since = monotonic()
        if scene in FINAL_SCENES:
            self._gesture = None
            self._gestures.clear()

    def _frame(self, now: float) -> tuple[str, int]:
        """Choose the next gesture or scene frame from the elapsed time."""
        if self._gesture is not None:
            gesture, started = self._gesture
            duration = ASCII_GESTURE_SECONDS if self._ascii else GESTURE_SECONDS
            if now - started < duration:
                return gesture, int(40 * (now - started) / duration)
            if self._gestures:
                gesture = self._gestures.popleft()
                self._gesture = (gesture, now)
                return gesture, 0
            self._gesture = None
        scene = "idle" if not self._ascii and self._scene == "working" else self._scene
        duration = GESTURE_SECONDS if scene in TOOL_SCENES.values() and scene != "confirm" else 4
        if scene == "think":
            duration = 6
        elapsed = now - self._scene_since
        if scene in {"idle", "working", "think", "confirm"}:
            elapsed %= duration
        return scene, min(39, int(40 * elapsed / duration))

    def _wrapped(self, text: Text, width: int) -> list[Text]:
        """Wrap a styled line to the current chat width."""
        return list(text.wrap(self._console, width, overflow="fold", no_wrap=False))

    def _render(self) -> Text:
        """Compose the current Rich frame using the viewport and cached transcript."""
        width, height = self._console.size
        with self._lock:
            ascii_mode = self._ascii
            full_tui = not ascii_mode and height > 5
            details = self._details
            side = 0
            if full_tui and width >= 42:
                side = min(68, max(width - 64, width * 39 // 100))
            chat_width = max(1, width - side - bool(side) - 2)
            side_width = max(1, side - 4)
            trace = self.callback.snapshot() if details else None
            key = (self._revision, ascii_mode, details, chat_width, side_width, trace)
            if key != self._content_key:
                turns = list(self._turns)
                events = [
                    event for event in self._events if not details or event != CONFIRMATION_PENDING
                ]
                request = self._request
                approval, snapshot = self._approval, self._snapshot
                if request is not None or events or (trace is not None and trace.spans):
                    messages = [HumanMessage(content=request)] if request is not None else []
                    if trace is not None:
                        trace = replace(trace, total_cents=self._resume_total)
                    self._append_turn(turns, messages, events, trace)
            scene, tick = self._frame(monotonic())
            status, tone = STATUS[self._scene]
            prompt, answer = self._prompt, self._input
            scroll = self._scroll

        if key != self._content_key:
            lines = self._conversation(turns, snapshot, approval, chat_width, details, ascii_mode)
            basket = self._wrapped(cart(snapshot, side_width), side_width) if side else []
            self._content = (lines, basket)
            self._content_key = key

        lines, basket = self._content
        drawing = mascot(scene, tick) if ascii_mode and width >= 48 and height >= 11 else []
        if full_tui:
            footer_height = 3
            body_height = height - footer_height - 2
        else:
            footer_height = len(drawing) + 1 if drawing else min(4, max(1, height - 1))
            body_height = max(0, height - footer_height)
        maximum = max(0, len(lines) - body_height)
        start = maximum - min(scroll, maximum)
        visible = lines[start:start + body_height]
        with self._lock:
            self._page_size = max(1, body_height - 1)
            self._maximum_scroll = maximum

        background = "#11100f" if ascii_mode else "#221d1b"
        divider = Text(("-" if ascii_mode else "─") * width, style=BORDER)
        rows = []
        if full_tui:
            header = Text(" ◆ M O K A ", style=f"bold {GOLD}")
            header.append(f"  • {status}", tone)
            header.append("  ·  TUI", MUTED)
            rows.extend((_fit(Text(style=f"on {CHROME}").append(header), width), divider))

        sidebar = self._sidebar(basket, scene, tick, side, body_height) if side else []
        top = body_height - len(visible) if ascii_mode else 0
        for index in range(body_height):
            message = visible[index - top] if top <= index < top + len(visible) else Text()
            chat = Text(" ").append(_fit(message, chat_width)).append(" ")
            if side:
                rows.append(sidebar[index] + Text("│", style=BORDER) + chat)
            else:
                rows.append(_fit(chat, width))

        controls_width = width - drawing[0].cell_len - 2 if drawing else width
        compact_help = not full_tui and controls_width < (60 if drawing and maximum else 41)
        help_line = Text(" Tab · Ctrl+T" if compact_help else " Tab вид · Ctrl+T детали", style=MUTED)
        if details:
            help_line.append(" вкл.", GOLD)
        help_line.append(" · PgUp/PgDn прокрутка" if full_tui else " · PgUp/PgDn")
        if maximum:
            help_line.append(f" · строки {start + 1}–{start + len(visible)}/{len(lines)}", GOLD)
        elif prompt == "Вы › ":
            help_line.append(" · «выход»", MUTED)
        if drawing:
            controls = (
                Text(),
                Text(),
                Text(),
                _fit(Text(" ").append(status, tone), controls_width),
                self._prompt_line(prompt, answer, controls_width),
                _fit(help_line, controls_width),
            )
            rows.append(divider)
            for art, control in zip(drawing, controls, strict=True):
                rows.append(_fit(Text(" ").append(art).append(" ").append(control), width))
        else:
            if full_tui or footer_height == 4:
                rows.append(divider)
            if not full_tui and footer_height >= 2:
                rows.append(_fit(Text(" ").append(status, tone), width))
            rows.append(self._prompt_line(prompt, answer, width))
            if full_tui or footer_height >= 3:
                rows.append(_fit(help_line, width))
        return Text("\n", style=f"{INK} on {background}", no_wrap=True).join(rows)

    def _conversation(
        self,
        turns: list[Turn],
        snapshot: OrderSnapshot | None,
        approval: OrderSnapshot | None,
        width: int,
        details: bool,
        ascii_mode: bool,
    ) -> list[Text]:
        """Lay out transcript blocks with the cart or order preview when needed."""
        blocks = []
        menu_history = MenuHistory()
        if not turns:
            blocks.append(Text("MOKA  Здравствуйте! Чем могу помочь?", style=GOLD))
        for turn in turns:
            events = turn.events
            if details and turn.restored_pending:
                events = [CONFIRMATION_PENDING, *events]
            block = transcript(
                turn.messages, events, details=details, ascii_mode=ascii_mode, width=width,
                menu_history=menu_history, trace=turn.trace if details else None,
            )
            if block.plain:
                blocks.append(block)
        if approval is not None:
            blocks.append(Text("Проверьте ваш заказ\n", style=f"bold {GOLD}").append(cart(approval, width)))
        elif ascii_mode and snapshot is not None and snapshot["items"]:
            blocks.append(Text("Корзина\n", style=f"bold {GOLD}").append(cart(snapshot, width)))
        return self._wrapped(Text("\n\n").join(blocks), width)

    def _sidebar(self, basket: list[Text], scene: str, tick: int, width: int, height: int) -> list[Text]:
        """Fit the portrait and cart summary inside the TUI sidebar."""
        art_width = width - 4
        art_height = max(0, height - 7)
        lines = []
        if art_height:
            drawing = portrait(scene, tick, art_width, art_height).split()
            lines.append(Text(" ╭" + "─" * art_width + "╮ ", style=BORDER))
            for line in drawing:
                lines.append(Text(" │", style=BORDER) + self._center(line, art_width) + Text("│ ", style=BORDER))
            lines.append(Text(" ╰" + "─" * art_width + "╯ ", style=BORDER))
            lines.append(Text())
        lines.append(Text("  Корзина", style=f"bold {GOLD}"))
        room = height - len(lines)
        if len(basket) > room and room >= 2:
            basket = [*basket[:room - 2], Text("…", style=MUTED), basket[-1]]
        lines.extend(Text("  ").append(line) for line in basket[:max(0, room)])
        lines.extend(Text() for _ in range(height - len(lines)))
        return [_fit(Text(style=f"on {SIDEBAR}").append(line), width) for line in lines[:height]]

    @staticmethod
    def _center(line: Text, width: int) -> Text:
        """Center a styled line within the available terminal cells."""
        left = max(0, (width - line.cell_len) // 2)
        return _fit(Text(" " * left).append(line), width)

    @staticmethod
    def _prompt_line(prompt: str, answer: str, width: int) -> Text:
        """Fit the prompt and input cursor in the footer, shortening long input."""
        if width < cell_len(CONFIRM_PROMPT) + 4 and prompt in COMPACT_CONFIRM_PROMPTS:
            prompt = COMPACT_CONFIRM_PROMPTS[prompt]
            if width < cell_len(prompt) + 4:
                prompt = "[y/n] › "
        line = Text(" ", style=f"on {CHROME}")
        line.append(prompt, f"bold {GOLD}")
        if prompt:
            room = max(1, width - line.cell_len - 2)
            if cell_len(answer) > room:
                tail = chop_cells(answer, room)[-1:]
                answer = "…" + "".join(tail)
            line.append(answer)
            line.append(" ", "reverse")
        return _fit(line, width)
