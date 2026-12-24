import re
import subprocess
import sys
from contextlib import nullcontext, redirect_stderr
from io import StringIO
from unittest import TestCase
from unittest.mock import Mock, patch

from rich.cells import cell_len
from rich.console import Console
from rich.text import Text

from moka import cli
from moka.menu import load_menu
from moka.storage import Store
from moka.terminal import Terminal, screen
from moka.terminal.art import mascot, portrait
from test_menu_cli import NEXT_STEP_QUESTION, ScriptedChatModel, offline_session, tool_call


class TerminalTest(TestCase):
    def test_plain_cli_imports_without_rich(self):
        """Verify plain CLI imports when Rich is unavailable."""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                'import sys; sys.modules["rich"] = None; import moka.cli; '
                'assert "moka.terminal" not in sys.modules',
            ],
            capture_output=True,
            env={"LANGFUSE_MEDIA_UPLOAD_ENABLED": "false"},
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_animated_portraits_distinguish_thinking_from_menu(self):
        """Check distinct poses, bounded geometry, and timely gesture transitions."""
        for ascii_mode in (False, True):
            with self.subTest(ascii_mode=ascii_mode):
                output = StringIO()
                width = 21 if ascii_mode else 32
                console = Console(file=output, width=width, color_system=None)
                frames = []
                for scene in ("think", "menu"):
                    drawing = (
                        Text("\n").join(mascot(scene, 12))
                        if ascii_mode
                        else portrait(scene, 12, width, 14)
                    )
                    with console.capture() as captured:
                        console.print(drawing)
                    frames.append(captured.get())

                self.assertNotEqual(*frames)
                for frame in frames:
                    self.assertTrue(frame.strip())
                    self.assertNotIn("\x1b", frame)
                    self.assertEqual("▀" in frame, not ascii_mode)
                    self.assertTrue(all(len(row) <= width for row in frame.splitlines()))

        alternate_ticks = {
            "idle": 36, "working": 12, "think": 12, "menu": 25, "brew": 25,
            "order": 25, "clear": 25, "confirm": 12, "decline": 12, "success": 12, "error": 12,
        }
        for scene, alternate in alternate_ticks.items():
            with self.subTest(scene=scene):
                first, second = ([row.plain for row in mascot(scene, tick)] for tick in (0, alternate))
                self.assertNotEqual(first, second)
                for pose in (first, second):
                    self.assertEqual([cell_len(row) for row in pose], [21] * 6)
                    self.assertTrue(all(row.isascii() for row in pose))

        with patch.object(screen, "monotonic", return_value=10.0) as clock:
            ui = Terminal("ascii")
            ui._console = Console(width=80, height=24, color_system=None)
            ui.activity("get_menu")
            ui.activity("think")
            reacting = ui._render().plain
            self.assertIn("Обдумываю запрос", reacting)
            pose = [row[1:22] for row in reacting.splitlines()[-6:]]
            self.assertEqual(pose, [row.plain for row in mascot("menu", 0)])
            ui.finish([], None, False)
            finished = ui._render().plain
            self.assertIn("Готов к диалогу", finished)
            self.assertEqual(pose, [row[1:22] for row in finished.splitlines()[-6:]])
            clock.return_value = 11.0
            self.assertNotEqual(pose, [row[1:22] for row in ui._render().plain.splitlines()[-6:]])

    def test_animated_cli_menu_and_checkout_across_views(self):
        """Verify menu reuse, trace rendering, and checkout across TUI and ASCII modes."""
        menu_request = "Покажите, пожалуйста, меню"
        repeat_menu_request = "Какие напитки у вас есть?"
        filtered_menu_request = "Покажите меню без молока"
        add_request = "Добавьте латте на овсяном молоке и эспрессо"
        menu_activity = "● get_menu  ·  Напитки: 17, категории: 5"
        duration = r"(?:<1ms|\d+ms|\d+(?:\.\d+)?s)"
        model_id = "offline/moka-model"
        reasoning_marker = "SYNTHETIC_HIDDEN_REASONING"
        secret_marker = "SYNTHETIC_PRIVATE_METADATA"
        menu_call = tool_call("get_menu", "menu").model_copy(
            update={
                "response_metadata": {"model_name": model_id, "authorization": secret_marker},
                "additional_kwargs": {"reasoning_content": reasoning_marker},
                "usage_metadata": {"input_tokens": 13, "output_tokens": 7, "total_tokens": 20},
            }
        )
        responses = (
            menu_call,
            "Вот меню. Могу помочь с выбором.",
            "Могу предложить эспрессо.",
            "Конечно. Вот полный список напитков.",
            tool_call(
                "add_to_order",
                "add",
                items=[{"drink": "Latte", "milk": "Oat"}, {"drink": "Espresso"}],
            ).model_copy(update={"content": NEXT_STEP_QUESTION}),
            "Добавил латте на овсяном молоке и эспрессо.",
            tool_call("confirm_order", "declined"),
            tool_call("confirm_order", "approved"),
        )
        next_reply = Mock(side_effect=responses)
        model = ScriptedChatModel(disable_streaming=True, messages=iter(next_reply, None))
        console = Console(file=StringIO(), width=204, height=67, color_system=None)
        ui = Terminal("tui")
        ui._console = console
        ui._keys = screen._keys(0, "utf-8")
        db_path, settings = offline_session(self)
        store = Store(db_path)
        thread = store.active_thread(user_id=1)
        _, labels = load_menu()
        self.assertEqual(len(labels.drinks), 17)

        def render() -> str:
            """Capture the current Rich terminal frame as plain text."""
            with console.capture() as captured:
                console.print(ui._render(), crop=False)
            return captured.get()

        def frame() -> str:
            """Check frame dimensions and reject raw payloads and private metadata."""
            rendered = render()
            rows = rendered.splitlines()
            self.assertEqual(len(rows), console.height)
            self.assertTrue(all(cell_len(row) <= console.width for row in rows))
            for raw in ("\x1b", '"categories"', '"labels_ru"', '"items"', reasoning_marker, secret_marker):
                self.assertNotIn(raw, rendered)
            return rendered

        def assert_drinks(rendered: str) -> None:
            """Check that the frame contains every localized drink name."""
            self.assertEqual([name for name in labels.drinks.values() if name not in rendered], [])

        def assert_trace(rendered: str, *patterns: str) -> None:
            """Match trace entries in order, consuming each match before the next."""
            for pattern in patterns:
                match = re.search(pattern, rendered)
                self.assertIsNotNone(match, f"Trace missing {pattern!r} in remaining rows")
                rendered = rendered[match.end():]

        def assert_menu_trace(rendered: str) -> None:
            """Check ordered menu spans, reported token counts, and per-turn metrics."""
            assert_trace(
                rendered,
                rf"● agent\s+{duration}",
                rf"Model:\s+{re.escape(model_id)}",
                r"Input tokens:\s+13",
                r"Output tokens:\s+7",
                r"Decision:\s+tool_call → get_menu",
                rf"● get_menu\s+{duration}",
                r"Status:\s+success",
                r"Arguments:\s+\{\}",
                r"Result:",
                r"Total drinks:\s+17",
                rf"● agent\s+{duration}",
                r"Decision:\s+final_answer",
                rf"2 LLM calls · 1 tool call · {duration}",
                r"Вот меню\.",
            )
            self.assertEqual(rendered.count("Input tokens:"), 1)
            self.assertEqual(rendered.count("Output tokens:"), 1)

        def assert_pending(rendered: str) -> None:
            """Check the current cart total and confirm that checkout awaits approval."""
            for expected in ("confirm_order", "Ожидает ответа", "Подтвердить заказ? [y/n]", "$7.00"):
                self.assertIn(expected, rendered)
            self.assertNotIn("place_order", rendered)
            self.assertNotIn("Заказ оформлен", rendered)

        def assert_added_prompt(rendered: str) -> None:
            """Check that a successful add asks for the next step once before checkout begins."""
            self.assertEqual(rendered.count(NEXT_STEP_QUESTION), 1)
            self.assertNotIn("confirm_order", rendered)
            self.assertNotIn("place_order", rendered)

        def answer_in_compact_view(answer: str):
            """Type and verify a confirmation answer at 22×5 before submitting it."""
            original_size = console.size
            console.size = (22, 5)
            yield answer.encode()
            self.assertIn(f"[y/n] › {answer}", frame())
            console.size = original_size
            yield b"\n"

        def script():
            """Drive a synthetic menu-to-checkout session and verify each rendered stage."""
            menu_bytes = menu_request.encode()
            yield menu_bytes[:1]
            yield menu_bytes[1:] + b"\n"
            tui_menu = frame()
            self.assertIn("▀", tui_menu)
            self.assertIn(menu_activity, tui_menu)
            self.assertRegex(tui_menu, r"Эспрессо {1,20}\$2\.50")
            self.assertNotIn(model_id, tui_menu)
            assert_drinks(tui_menu)
            yield b"\x14"
            assert_menu_trace(frame())
            yield b"\t"
            assert_menu_trace(frame())
            yield b"\x14"
            ascii_menu = frame()
            self.assertIn(menu_activity, ascii_menu)
            self.assertNotIn(model_id, ascii_menu)
            self.assertIn(f"> {menu_request}", ascii_menu)
            self.assertNotIn("└─", ascii_menu)
            self.assertNotIn("▀", ascii_menu)
            ascii_rows = ascii_menu.splitlines()
            art_on_prompt_row, prompt, _ = ascii_rows[-2].partition("Вы ›")
            self.assertTrue(prompt)
            self.assertGreaterEqual(cell_len(art_on_prompt_row), 21)
            self.assertTrue(art_on_prompt_row.strip())
            assert_drinks(ascii_menu)

            console.size = (80, 24)
            lower = frame()
            yield b"\x1b[5~"
            upper = frame()
            self.assertNotEqual(lower, upper)
            assert_drinks(lower + upper)
            console.size = (204, 67)

            yield (filtered_menu_request + "\n").encode()
            _, marker, filtered_menu = frame().partition(f"> {filtered_menu_request}")
            self.assertTrue(marker)
            self.assertIn("Могу предложить эспрессо.", filtered_menu)
            self.assertNotIn("Мокка", filtered_menu)

            yield (repeat_menu_request + "\n").encode()
            _, marker, repeated_menu = frame().partition(f"> {repeat_menu_request}")
            self.assertTrue(marker)
            assert_drinks(repeated_menu)
            self.assertNotIn("get_menu", repeated_menu)

            yield (add_request + "\n").encode()
            added = frame()
            detail = "Запрос: 1 × Латте (Овсяное)"
            self.assertIn("● add_to_order", added)
            self.assertNotIn(detail, added)
            assert_added_prompt(added)
            yield b"\t"
            tui_added = frame()
            self.assertIn("◆ M O K A", tui_added)
            assert_added_prompt(tui_added)
            yield b"\t"
            yield b"\x14"
            _, marker, added_trace = frame().partition(f"> {add_request}")
            self.assertTrue(marker)
            assert_trace(
                added_trace,
                r"Decision:\s+tool_call → add_to_order",
                rf"● add_to_order\s+{duration}",
                r"Status:\s+success",
                r"Arguments:",
                re.escape(detail),
                r"Result:",
                r"Итого\s+\$7\.00",
                r"Decision:\s+final_answer",
                rf"2 LLM calls · 1 tool call · {duration}",
            )
            self.assertNotIn("Input tokens:", added_trace)
            assert_added_prompt(added_trace)
            yield b"\x14"
            cart = store.get_order(thread)
            self.assertIsNotNone(cart)
            self.assertEqual(cart["total"], 700)

            yield "Оформите заказ\n".encode()
            assert_pending(frame())
            yield b"\x14"
            pending_trace = frame()
            assert_trace(
                pending_trace,
                r"Decision:\s+tool_call → confirm_order",
                rf"● confirm_order\s+{duration}",
                r"Status:\s+pending",
                r"Total:\s+\$7\.00",
                r"Graph interrupt → awaiting approval",
            )
            self.assertNotIn("● place_order", pending_trace)
            yield from answer_in_compact_view("n")
            declined_trace = frame()
            self.assertNotRegex(declined_trace, r"Status:\s+(?:approved|declined)\b")
            assert_trace(
                declined_trace,
                rf"● confirm_order\s+{duration}",
                r"Status:\s+prepared",
                r"Graph interrupt → awaited approval",
                r"Confirmation:\s+declined",
            )
            self.assertIn("Заказ не оформлен. Корзина сохранена.", declined_trace)
            self.assertNotIn("Graph interrupt → awaiting approval", declined_trace)
            self.assertNotIn("● place_order", declined_trace)
            yield b"\x14"
            self.assertEqual(store.get_order(thread), cart)

            yield "Оформите заказ\n".encode()
            yield b"\t"
            pending = frame()
            self.assertIn("◆ M O K A", pending)
            assert_pending(pending)
            yield b"\x14"
            unapproved_trace = frame()
            self.assertNotRegex(unapproved_trace, r"Confirmation:\s+approved")
            self.assertNotIn("● place_order", unapproved_trace)
            yield from answer_in_compact_view("y")

            saved_trace = frame()
            self.assertNotRegex(saved_trace, r"Status:\s+(?:approved|declined)\b")
            _, confirm_header, saved_checkout = saved_trace.rpartition("● confirm_order")
            self.assertTrue(confirm_header)
            assert_trace(
                saved_checkout,
                r"Status:\s+prepared",
                r"Graph interrupt → awaited approval",
                r"Confirmation:\s+approved",
                rf"● place_order\s+{duration}",
                r"Status:\s+success",
                r"Trigger:\s+LangGraph",
                r"Snapshot:\s+matched",
                r"SQLite:\s+committed",
                rf"1 LLM call · 1 tool call · {duration}",
            )
            self.assertEqual(len(re.findall(r"Confirmation:\s+approved\b", saved_trace)), 1)
            self.assertEqual(saved_trace.count("● place_order"), 1)
            yield b"\x14"
            finished = frame()
            self.assertIn("place_order", finished)
            self.assertIn("Сохранено", finished)
            self.assertIn("Заказ оформлен.", finished)
            self.assertIsNone(store.get_order(thread))
            yield "выход\n".encode()

        keys = script()
        actual_place_order = Store.place_order
        before_save = []

        def place_order(current_store, thread_id, snapshot):
            """Capture the frame immediately before the real SQLite save."""
            before_save.append(render())
            return actual_place_order(current_store, thread_id, snapshot)

        logs = StringIO()
        with (
            patch("moka.cli.load_settings", return_value=settings),
            patch("moka.cli.DB_PATH", db_path),
            patch("moka.graph.create_model", return_value=model),
            patch("moka.cli._terminal", return_value=nullcontext(ui)),
            patch.object(screen, "os", Mock(read=lambda fd, size: next(keys, b""))),
            patch.object(Store, "place_order", place_order),
            redirect_stderr(logs),
        ):
            self.assertEqual(cli.main("tui"), 0)

        self.assertEqual(len(before_save), 1)
        self.assertEqual(next_reply.call_count, len(responses))
        self.assertNotRegex(before_save[0], r"SQLite:\s+committed")
        self.assertNotIn("Заказ оформлен", before_save[0])
        self.assertNotIn("Сохранено", before_save[0])
        self.assertEqual(
            logs.getvalue().splitlines(),
            [
                "tool=get_menu status=success",
                "tool=add_to_order status=success",
                "tool=confirm_order status=pending",
                "tool=confirm_order status=declined",
                "tool=confirm_order status=pending",
                "tool=confirm_order status=approved",
                "tool=place_order status=success",
            ],
        )
