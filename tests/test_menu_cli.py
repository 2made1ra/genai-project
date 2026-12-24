import json
import sqlite3
from collections.abc import Callable
from contextlib import closing, redirect_stderr, redirect_stdout
from functools import partial
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import httpx
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langfuse import Langfuse
from langgraph.checkpoint.sqlite import SqliteSaver
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from pydantic import SecretStr

from moka import cli
from moka.config import LLMSettings, Settings, load_settings
from moka.graph import build_graph, create_model
from moka.menu import load_menu
from moka.storage import Store
from moka.tools import serialize_menu


NEXT_STEP_QUESTION = "Хотите добавить что-нибудь ещё или перейти к оформлению?"


def tool_call(name: str, call_id: str, **args: object) -> AIMessage:
    """Create an assistant message with one tool call and its arguments."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def scripted_model(*responses: AIMessage | Exception) -> tuple[Mock, Mock]:
    """Return a fake model and a spy that records invocations and available tools."""
    reply = Mock(side_effect=responses)
    model = Mock()
    model.invoke.side_effect = lambda messages: reply((), messages)
    model.bind_tools.side_effect = lambda tools, **kwargs: Mock(
        invoke=lambda messages: reply(tuple(tool.name for tool in tools), messages)
    )
    return model, reply


class ScriptedChatModel(GenericFakeChatModel):
    model_name: str = "test-model"

    def bind_tools(self, tools, **kwargs):
        """Bind the allowed tools to the scripted chat model."""
        return self.bind(tools=tools, **kwargs)


def offline_session(test: TestCase) -> tuple[Path, Settings]:
    """Create a temporary database path and offline settings with a dummy API key."""
    db_path = Path(test.enterContext(TemporaryDirectory())) / "test.db"
    test.enterContext(
        patch.dict("os.environ", {"LANGFUSE_MEDIA_UPLOAD_ENABLED": "false"}, clear=True)
    )
    settings = Settings(
        _env_file=None,
        llm=LLMSettings(model="test-model", timeout_seconds=1.0, max_retries=0),
        polza_api_key=SecretStr("test-provider-key"),
        langfuse_public_key=None,
        langfuse_secret_key=None,
    )
    return db_path, settings


class MenuCliTest(TestCase):
    def setUp(self) -> None:
        """Prepare isolated settings and storage for one CLI test."""
        self.db_path, self.settings = offline_session(self)

    def run_cli(
        self,
        model: Mock | ScriptedChatModel | ChatOpenAI,
        *requests: str | Exception | Callable[[], str],
        expected_tool_logs: tuple[str, ...] | None = None,
        settings: Settings | None = None,
    ) -> str:
        """Run the plain CLI with scripted input and optionally check its tool logs."""
        output = StringIO()
        logs = StringIO()
        inputs = iter((*requests, "выход"))

        def next_input(_prompt: str) -> str:
            """Return the next scripted input, resolving hooks and raising scripted exceptions."""
            request = next(inputs)
            if isinstance(request, Exception):
                raise request
            if callable(request):
                return request()
            return request

        with (
            patch("moka.cli.load_settings", return_value=settings or self.settings),
            patch("moka.cli.DB_PATH", self.db_path),
            patch("moka.graph.create_model", return_value=model),
            patch("builtins.input", side_effect=next_input),
            redirect_stdout(output),
            redirect_stderr(logs),
        ):
            exit_code = cli.main()

        self.assertEqual(exit_code, 0)
        if expected_tool_logs is not None:
            self.assertEqual(logs.getvalue().splitlines(), list(expected_tool_logs))
        return output.getvalue()

    def assert_confirmation(self, output: str, milk_label: str, total: str) -> None:
        """Check the localized latte, milk choice, and checkout total."""
        localized = output.casefold()
        self.assertIn("латте", localized)
        self.assertIn(milk_label, localized)
        total_lines = [line for line in localized.splitlines() if "итого" in line]
        self.assertTrue(any(total in line for line in total_lines), total_lines)

    def run_conversation(self, first_response: AIMessage | Exception):
        """Run two turns and verify that the second turn reuses the first menu result."""
        model, reply = scripted_model(
            tool_call("get_menu", "menu-call"),
            first_response,
            AIMessage(content="Латте стоит $4.00."),
        )
        with patch("moka.tools.serialize_menu", wraps=serialize_menu) as serialize:
            output = self.run_cli(
                model,
                "Покажите меню",
                "Сколько стоит латте?",
                expected_tool_logs=("tool=get_menu status=success",),
            )

        self.assertEqual(reply.call_count, 3)
        first_tools, _ = reply.call_args_list[0].args
        self.assertIn("get_menu", first_tools)
        for call in reply.call_args_list[1:]:
            available_tools, _ = call.args
            self.assertNotIn("get_menu", available_tools)
        serialize.assert_called_once()
        self.assertIn("MOKA: Латте стоит $4.00.", output)

        _, follow_up_messages = reply.call_args.args
        results = [
            message for message in follow_up_messages if isinstance(message, ToolMessage)
        ]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].tool_call_id, "menu-call")
        self.assertEqual(results[0].status, "success")
        return output, follow_up_messages, results[0]

    def test_cli_reads_menu_once_and_reuses_it(self):
        """Check reuse of one localized menu result with the expected latte price."""
        output, _, result = self.run_conversation(
            AIMessage(content="В меню есть латте.")
        )

        self.assertIn("MOKA: В меню есть латте.", output)
        payload = json.loads(result.content)
        milk_drinks = payload["menu"]["categories"]["Coffee with Milk"]
        self.assertEqual(payload["currency"], "USD")
        self.assertEqual(milk_drinks["prices_cents"]["Latte"], 400)
        self.assertEqual(payload["labels_ru"]["drinks"]["Latte"], "Латте")

    def test_model_timeout_after_lookup_keeps_menu_in_history(self):
        """Verify a model timeout retains the fetched menu and returns a safe error."""
        output, history, _ = self.run_conversation(TimeoutError("provider timeout"))

        error_reply = "Не удалось получить ответ. Попробуйте чуть позже."
        self.assertIn(f"MOKA: {error_reply}", output)
        self.assertNotIn("provider timeout", output)
        self.assertEqual(history[-2].content, error_reply)

    def test_provider_retries_keep_completed_cart_mutation(self):
        """Check retry limits and cart persistence after provider failures."""
        add_request = "Добавьте латте с овсяным молоком"
        timeout_request = "Покажите меню"
        permanent_error_request = "Что в корзине?"
        cart_reply = f"Корзина обновлена. Вы можете спросить, что сейчас в заказе. {NEXT_STEP_QUESTION}"
        error_reply = "Не удалось получить ответ. Попробуйте чуть позже."
        call_id = "add-latte"
        requests: list[httpx.Request] = []

        def handle_request(request: httpx.Request) -> httpx.Response:
            """Record the HTTP request and return or raise its scripted provider response."""
            requests.append(request)
            last_message = json.loads(request.content)["messages"][-1]
            if last_message["role"] == "tool":
                return httpx.Response(503, json={"error": {"message": "test outage"}})
            if last_message["content"] == timeout_request:
                raise httpx.ReadTimeout("test timeout", request=request)
            if last_message["content"] != add_request:
                return httpx.Response(400, json={"error": {"message": "test bad request"}})

            requested_tool = {
                "id": call_id,
                "type": "function",
                "function": {
                    "name": "add_to_order",
                    "arguments": json.dumps(
                        {"items": [{"drink": "Latte", "milk": "Oat"}]}
                    ),
                },
            }
            choice = {
                "index": 0,
                "finish_reason": "tool_calls",
                "message": {"role": "assistant", "content": None, "tool_calls": [requested_tool]},
            }
            completion = {
                "id": "test-completion",
                "created": 0,
                "object": "chat.completion",
                "model": settings.llm.model,
                "choices": [choice],
            }
            return httpx.Response(200, json=completion)

        offline_settings = partial(
            Settings, _env_file=None, polza_api_key=self.settings.polza_api_key
        )
        with patch("moka.config.Settings", offline_settings):
            settings = load_settings()
        with httpx.Client(transport=httpx.MockTransport(handle_request), trust_env=False) as client:
            with patch("moka.graph.ChatOpenAI", partial(ChatOpenAI, http_client=client)):
                model = create_model(settings)
            with patch.object(model.root_client, "_sleep_for_retry"):
                output = self.run_cli(
                    model,
                    add_request,
                    expected_tool_logs=("tool=add_to_order status=success",),
                    settings=settings,
                )
                resumed = self.run_cli(
                    model,
                    timeout_request,
                    permanent_error_request,
                    expected_tool_logs=(),
                    settings=settings,
                )

        self.assertIn(f"MOKA: {cart_reply}", output)
        self.assertEqual(output.count(NEXT_STEP_QUESTION), 1)
        self.assertEqual(resumed.count(f"MOKA: {error_reply}"), 2)
        histories = [json.loads(request.content)["messages"] for request in requests]
        self.assertEqual(
            [history[-1].get("tool_call_id", history[-1]["content"]) for history in histories],
            [add_request] + [call_id] * 3 + [timeout_request] * 3 + [permanent_error_request],
        )
        for request in requests:
            self.assertEqual(
                request.extensions["timeout"],
                {"connect": 30.0, "read": 30.0, "write": 30.0, "pool": 30.0},
            )
        self.assertIn(cart_reply, [message["content"] for message in histories[-1]])
        self.assertEqual(
            [message["tool_call_id"] for message in histories[-1] if message["role"] == "tool"],
            [call_id],
        )
        store = Store(self.db_path)
        order = store.get_order(store.active_thread(user_id=1))
        self.assertIsNotNone(order)
        self.assertEqual(
            order["items"],
            [{"drink": "Latte", "milk": "Oat", "quantity": 1, "unit_price": 450}],
        )
        self.assertEqual(order["total"], 450)

    def test_cli_restores_conversation_and_cart_across_restarts(self):
        """Check that restarted sessions restore dialogue and the current cart."""
        model, _ = scripted_model(
            tool_call("get_menu", "menu"),
            AIMessage(content="Попробуйте латте с овсяным молоком."),
        )
        self.run_cli(
            model,
            "Что посоветуете?",
            expected_tool_logs=("tool=get_menu status=success",),
        )
        store = Store(self.db_path)
        thread = store.active_thread(user_id=1)
        self.assertIsNone(store.get_order(thread))

        model, reply = scripted_model(
            tool_call("add_to_order", "first-latte", items=[{"drink": "Latte", "milk": "Oat"}]),
            AIMessage(content="Добавил латте."),
        )
        self.run_cli(
            model,
            "Добавьте рекомендованный напиток",
            expected_tool_logs=("tool=add_to_order status=success",),
        )
        _, restored_messages = reply.call_args_list[0].args
        self.assertIn(
            "Попробуйте латте с овсяным молоком.",
            [message.content for message in restored_messages],
        )
        order = store.get_order(thread)
        self.assertIsNotNone(order)
        self.assertEqual(order["total"], 450)

        model, reply = scripted_model(
            tool_call("get_order", "before-repeat"),
            AIMessage(content="В корзине один латте."),
            tool_call("add_to_order", "second-latte", items=[{"drink": "Latte", "milk": "Oat"}]),
            AIMessage(content="Добавил ещё один латте."),
            tool_call("get_order", "after-repeat"),
            AIMessage(content="В корзине два латте за $9.00."),
            tool_call("clear_order", "clear"),
            AIMessage(content="Корзина пуста."),
        )
        output = self.run_cli(
            model,
            "Что в корзине?",
            "Ещё один такой же",
            "Что в корзине?",
            "Очистите корзину",
            expected_tool_logs=(
                "tool=get_order status=success",
                "tool=add_to_order status=success",
                "tool=get_order status=success",
                "tool=clear_order status=success",
            ),
        )
        before_clear, cleared, after_clear = output.partition("MOKA: Корзина пуста.")
        self.assertTrue(cleared)
        self.assertEqual(before_clear.count(NEXT_STEP_QUESTION), 1)
        self.assertNotIn(NEXT_STEP_QUESTION, after_clear)
        self.assertEqual(reply.call_count, 8)
        _, messages = reply.call_args.args
        results = {
            message.tool_call_id: message
            for message in messages
            if isinstance(message, ToolMessage)
        }
        expected_carts = (("before-repeat", 1, 450), ("after-repeat", 2, 900))
        for call_id, quantity, total in expected_carts:
            self.assertEqual(results[call_id].status, "success")
            cart = json.loads(results[call_id].content)
            self.assertEqual(sum(item["quantity"] for item in cart["items"]), quantity)
            self.assertEqual(
                {
                    (item["drink"], item["milk"], item["unit_price"])
                    for item in cart["items"]
                },
                {("Latte", "Oat", 450)},
            )
            self.assertEqual(cart["total"], total)
        self.assertEqual(
            Store(self.db_path).get_order(thread),
            {"order_id": order["order_id"], "items": [], "total": 0},
        )

    def test_cli_adds_all_drinks_after_milk_clarification(self):
        """Verify that the milk choice applies to the batch and produces one follow-up question."""
        store = Store(self.db_path)
        thread = store.active_thread(user_id=1)
        request = "Давай 2 латте и капучино"
        question = "Какое молоко выбрать для латте и капучино?"
        choice = "Все напитки на миндальном"
        model, reply = scripted_model(
            tool_call("get_menu", "menu"),
            AIMessage(content="На миндальном можно заказать латте или капучино."),
            AIMessage(content=question),
            tool_call(
                "add_to_order",
                "drinks",
                items=[
                    {"drink": "Latte", "milk": "Almond", "quantity": 2},
                    {"drink": "Cappuccino", "milk": "Almond"},
                ],
            ),
            AIMessage(content=f"Добавил два латте и капучино. Итого $13.50. {NEXT_STEP_QUESTION}"),
        )

        def choose_milk() -> str:
            """Verify the cart is empty before supplying the requested milk choice."""
            self.assertIsNone(store.get_order(thread))
            return choice

        output = self.run_cli(
            model,
            "Какой кофе есть на миндальном?",
            request,
            choose_milk,
            expected_tool_logs=(
                "tool=get_menu status=success",
                "tool=add_to_order status=success",
            ),
        )
        self.assertIn("Добавил два латте и капучино. Итого $13.50.", output)
        self.assertEqual(output.count(NEXT_STEP_QUESTION), 1)
        _, clarification_history = reply.call_args_list[-2].args
        self.assertEqual(
            [message.content for message in clarification_history[-3:]],
            [request, question, choice],
        )
        _, final_history = reply.call_args.args
        self.assertEqual(json.loads(final_history[-1].content)["total"], 1350)
        cart = store.get_order(thread)
        self.assertEqual(cart["total"], 1350)
        self.assertEqual(
            cart["items"],
            [
                {"drink": "Latte", "milk": "Almond", "quantity": 2, "unit_price": 450},
                {"drink": "Cappuccino", "milk": "Almond", "quantity": 1, "unit_price": 450},
            ],
        )

    def test_cli_rejects_entire_batch_if_later_drink_is_invalid(self):
        """Check that an invalid later item rejects the batch and preserves the cart."""
        store = Store(self.db_path)
        thread = store.active_thread(user_id=1)
        original_cart = store.add_to_order(thread, [("Espresso", None, 1)])
        cases = (
            ({"drink": "Cappuccino"}, "какое молоко"),
            ({"drink": "Espresso", "milk": "Almond"}, "не удалось добавить"),
        )
        for item, expected_message in cases:
            with self.subTest(item=item):
                model, _ = scripted_model(
                    tool_call(
                        "add_to_order",
                        "invalid-batch",
                        items=[{"drink": "Latte", "milk": "Almond"}, item],
                    )
                )
                output = self.run_cli(
                    model,
                    "Добавьте оба напитка",
                    expected_tool_logs=("tool=add_to_order status=error",),
                )
                self.assertIn(expected_message, output.casefold())
                self.assertNotIn(NEXT_STEP_QUESTION, output)
                self.assertEqual(store.get_order(thread), original_cart)

    def test_store_isolates_users_and_preserves_prices_at_addition(self):
        """Check user isolation and that each item retains the price recorded at addition."""
        store = Store(self.db_path)
        thread = store.active_thread(user_id=1)
        other_thread = store.active_thread(user_id=2)
        self.assertNotEqual(thread, other_thread)
        self.assertEqual(Store(self.db_path).active_thread(user_id=1), thread)
        with self.assertRaises(ValueError):
            store.add_to_order(thread, [("Espresso", "Oat", 1)])
        with self.assertRaises(ValueError):
            store.add_to_order(thread, [("Latte", "Oat", 0)])
        self.assertIsNone(store.get_order(thread))

        first = store.add_to_order(thread, [("Latte", "Oat", 2)])
        self.assertEqual(first["total"], 900)
        menu, labels = load_menu()
        changed_menu = menu.model_copy(deep=True)
        changed_menu.categories["Coffee with Milk"].prices_cents["Latte"] = 500
        with patch("moka.storage.load_menu", return_value=(changed_menu, labels)):
            second = store.add_to_order(thread, [("Latte", "Oat", 1)])
        self.assertEqual(second["order_id"], first["order_id"])
        self.assertEqual([item["unit_price"] for item in second["items"]], [450, 550])
        self.assertEqual(second["total"], 1450)
        self.assertIsNone(store.get_order(other_thread))

    def test_cli_logs_tool_errors_without_exposing_arguments(self):
        """Check that tool error logs contain only names and statuses."""
        model, reply = scripted_model(
            tool_call(
                "add_to_order",
                "invalid-cart",
                items=[{"drink": "Latte", "milk": "Oat", "quantity": 0}],
            ),
            tool_call("confirm_order", "empty-cart"),
        )
        output = self.run_cli(
            model,
            "Добавьте ноль латте",
            "Оформить пустую корзину",
            expected_tool_logs=(
                "tool=add_to_order status=error",
                "tool=confirm_order status=error",
            ),
        )
        self.assertEqual(reply.call_count, 2)
        self.assertIn("Корзина пуста.", output)

    def test_demo_traces_each_turn_and_checkout_resume(self):
        """Check that each turn and checkout decision records its expected trace events."""
        thread = Store(self.db_path).active_thread(user_id=1)
        settings = self.settings.model_copy(
            update={
                "langfuse_public_key": SecretStr(f"pk-lf-test-{thread}"),
                "langfuse_secret_key": SecretStr("sk-lf-test-only"),
                "langfuse_base_url": "https://langfuse.test",
            }
        )
        exporter = InMemorySpanExporter()
        provider = TracerProvider()
        self.addCleanup(provider.shutdown)

        def create_langfuse(**kwargs) -> Langfuse:
            """Create a Langfuse client that exports spans to the in-memory collector."""
            client = Langfuse(**kwargs, tracer_provider=provider, span_exporter=exporter)
            self.addCleanup(client.shutdown)
            return client

        responses = (
            tool_call("get_menu", "menu"),
            "В меню есть латте и эспрессо.",
            tool_call("add_to_order", "first-latte", items=[{"drink": "Latte", "milk": "Oat"}]),
            "Латте добавлен.",
            tool_call("add_to_order", "second-latte", items=[{"drink": "Latte", "milk": "Oat"}]),
            "Второй латте добавлен.",
            tool_call("get_order", "cart"),
            "В корзине два латте.",
            tool_call("clear_order", "clear"),
            "Корзина пуста.",
            tool_call("add_to_order", "espresso", items=[{"drink": "Espresso"}]),
            "Эспрессо добавлен.",
            tool_call("confirm_order", "first-checkout"),
            tool_call("confirm_order", "second-checkout"),
        )
        model = ScriptedChatModel(disable_streaming=True, messages=iter(responses))
        turns = (
            ("Какие напитки есть?", 2, (("get_menu", "success"),)),
            ("Добавьте латте с овсяным молоком", 2, (("add_to_order", "success"),)),
            ("И ещё один такой же", 2, (("add_to_order", "success"),)),
            ("Что в моём заказе?", 2, (("get_order", "success"),)),
            ("Очистите заказ", 2, (("clear_order", "success"),)),
            ("Добавьте эспрессо", 2, (("add_to_order", "success"),)),
            ("Оформите заказ", 1, (("confirm_order", "pending"),)),
            ("n", 0, (("confirm_order", "declined"),)),
            ("Оформите заказ", 1, (("confirm_order", "pending"),)),
            ("y", 0, (("confirm_order", "approved"), ("place_order", "success"))),
        )
        expected_logs = tuple(
            f"tool={tool} status={status}"
            for _, _, events in turns
            for tool, status in events
        )
        with patch("moka.tracing.Langfuse", side_effect=create_langfuse):
            output = self.run_cli(
                model,
                *(request for request, _, _ in turns),
                expected_tool_logs=expected_logs,
                settings=settings,
            )

        self.assertIn("Заказ оформлен.", output)
        spans = sorted(exporter.get_finished_spans(), key=lambda span: span.start_time)
        roots = [span for span in spans if span.parent is None]
        self.assertEqual(len(roots), len(turns))
        trace_ids = {root.context.trace_id for root in roots}
        self.assertEqual(len(trace_ids), len(turns))
        self.assertEqual({span.context.trace_id for span in spans}, trace_ids)
        observation_type = "langfuse.observation.type"
        for root, (request, generations, events) in zip(roots, turns, strict=True):
            with self.subTest(request=request):
                self.assertEqual(root.attributes.get("session.id"), thread)
                observations = [
                    span for span in spans if span.context.trace_id == root.context.trace_id
                ]
                types = [span.attributes.get(observation_type) for span in observations]
                self.assertEqual(
                    [
                        span.attributes.get("langfuse.observation.model.name")
                        for span, kind in zip(observations, types, strict=True)
                        if kind == "generation"
                    ],
                    [model.model_name] * generations,
                )
                self.assertEqual(
                    [
                        span.name
                        for span, kind in zip(observations, types, strict=True)
                        if kind == "tool" or span.name == "place_order"
                    ],
                    [tool for tool, status in events if status not in {"declined", "approved"}],
                )

    def test_finish_adding_after_restart_prepares_checkout(self):
        """Restore the post-add context and show the cart for approval in one model call."""
        model, reply = scripted_model(
            tool_call("finish_adding", "no-context"),
            tool_call("add_to_order", "add", items=[{"drink": "Latte", "milk": "Oat"}]),
            AIMessage(content="Добавил латте."),
        )
        output = self.run_cli(
            model,
            "Нет",
            "Латте на овсяном",
            expected_tool_logs=("tool=add_to_order status=success",),
        )
        self.assertIn(NEXT_STEP_QUESTION, output)
        self.assertNotIn("finish_adding", reply.call_args_list[0].args[0])

        store = Store(self.db_path)
        thread = store.active_thread(user_id=1)
        original_order = store.get_order(thread)
        self.assertIsNotNone(original_order)

        model, reply = scripted_model(tool_call("finish_adding", "finished"))
        output = self.run_cli(
            model,
            "Не хочу добавлять ничего",
            "n",
            expected_tool_logs=(
                "tool=confirm_order status=pending",
                "tool=confirm_order status=declined",
            ),
        )
        self.assert_confirmation(output, "овсяное", "$4.50")
        self.assertIn("Заказ не оформлен. Корзина сохранена.", output)
        self.assertEqual(reply.call_count, 1)
        self.assertIn("finish_adding", reply.call_args.args[0])
        self.assertEqual(store.active_thread(user_id=1), thread)
        self.assertEqual(store.get_order(thread), original_order)

        model, reply = scripted_model(AIMessage(content="Хорошо."))
        self.run_cli(model, "Спасибо", expected_tool_logs=())
        self.assertNotIn("finish_adding", reply.call_args.args[0])

    def test_checkout_resume_decline_then_complete_and_start_new_thread(self):
        """Verify that resumed checkout keeps the cart on decline and starts a new thread on approval."""
        model, reply = scripted_model(
            tool_call("add_to_order", "add", items=[{"drink": "Latte", "milk": "Oat"}]),
            AIMessage(content="Добавил латте."),
            tool_call("place_order", "forged-placement"),
            tool_call("confirm_order", "confirmation-before-restart"),
        )
        output = self.run_cli(
            model,
            "Латте на овсяном",
            "Оформи без подтверждения",
            "Оформить",
            EOFError(),
            expected_tool_logs=(
                "tool=add_to_order status=success",
                "tool=confirm_order status=pending",
            ),
        )
        self.assert_confirmation(output, "овсяное", "$4.50")
        self.assertEqual(reply.call_count, 4)
        for binding in model.bind_tools.call_args_list:
            self.assertNotIn("place_order", {tool.name for tool in binding.args[0]})

        store = Store(self.db_path)
        thread = store.active_thread(user_id=1)
        original_order = store.get_order(thread)
        self.assertIsNotNone(original_order)
        model, reply = scripted_model()
        output = self.run_cli(
            model, "да", "n", expected_tool_logs=("tool=confirm_order status=declined",)
        )
        self.assert_confirmation(output, "овсяное", "$4.50")
        self.assertIn("Заказ не оформлен. Корзина сохранена.", output)
        reply.assert_not_called()
        self.assertEqual(store.active_thread(user_id=1), thread)
        self.assertEqual(store.get_order(thread), original_order)

        model, reply = scripted_model(
            tool_call("confirm_order", "confirmation-after-decline"),
            tool_call("get_order", "fresh-cart"),
            AIMessage(content="Корзина пуста."),
        )
        output = self.run_cli(
            model,
            "Оформить снова",
            "y",
            "Что в корзине?",
            expected_tool_logs=(
                "tool=confirm_order status=pending",
                "tool=confirm_order status=approved",
                "tool=place_order status=success",
                "tool=get_order status=success",
            ),
        )
        self.assertIn("Заказ оформлен.", output)
        self.assertIn("Корзина пуста.", output)
        self.assertEqual(reply.call_count, 3)
        _, messages = reply.call_args.args
        self.assertNotIn("Латте на овсяном", [message.content for message in messages])
        self.assertIsInstance(messages[-1], ToolMessage)
        self.assertEqual(json.loads(messages[-1].content)["items"], [])
        self.assertIsNone(store.get_order(thread))
        self.assertNotEqual(store.active_thread(user_id=1), thread)

        with closing(sqlite3.connect(self.db_path)) as connection:
            saved = connection.execute(
                """
                SELECT conversations.status, orders.status, drink, milk, quantity, unit_price
                FROM conversations
                JOIN orders USING (thread_id)
                JOIN order_items ON orders.id = order_items.order_id
                WHERE thread_id = ?
                """,
                (thread,),
            ).fetchall()
        self.assertEqual(saved, [("completed", "completed", "Latte", "Oat", 1, 450)])

        with (
            SqliteSaver.from_conn_string(str(self.db_path)) as checkpointer,
            patch("moka.graph.create_model", return_value=model),
        ):
            graph = build_graph(Mock(), checkpointer, store)
            checkpoint = graph.get_state({"configurable": {"thread_id": thread}})
        self.assertTrue(checkpoint.values["confirmed"])
        self.assertFalse(checkpoint.interrupts)
        old_messages = checkpoint.values["messages"]
        self.assertIn("Латте на овсяном", [message.content for message in old_messages])
        confirmation_results = [
            message.tool_call_id
            for message in old_messages
            if isinstance(message, ToolMessage) and message.name == "confirm_order"
        ]
        self.assertEqual(
            confirmation_results,
            ["confirmation-before-restart", "confirmation-after-decline"],
        )

    def test_checkout_requires_new_approval_when_cart_changes(self):
        """Require a fresh checkout decision after the cart contents or total changes."""
        store = Store(self.db_path)
        changes = (("Almond", "миндальное", "$4.50"), ("Whole", "цельное", "$4.00"))
        for milk, label, price in changes:
            with self.subTest(milk=milk):
                thread = store.active_thread(user_id=1)
                store.add_to_order(thread, [("Latte", "Oat", 1)])
                model, reply = scripted_model(tool_call("confirm_order", "checkout"))
                output = self.run_cli(
                    model,
                    "Оформить",
                    EOFError(),
                    expected_tool_logs=("tool=confirm_order status=pending",),
                )
                self.assert_confirmation(output, "овсяное", "$4.50")
                self.assertEqual(reply.call_count, 1)

                store.clear_order(thread)
                fresh_order = store.add_to_order(thread, [("Latte", milk, 1)])
                model, reply = scripted_model()

                def approve_old_prompt() -> str:
                    """Refresh a stale prompt in a second session before approving the original prompt."""
                    refreshed = self.run_cli(
                        model,
                        "y",
                        EOFError(),
                        expected_tool_logs=(
                            "tool=confirm_order status=stale",
                            "tool=confirm_order status=pending",
                        ),
                    )
                    self.assert_confirmation(refreshed, "овсяное", "$4.50")
                    self.assert_confirmation(refreshed, label, price)
                    self.assertEqual(store.get_order(thread), fresh_order)
                    return "y"

                output = self.run_cli(
                    model, approve_old_prompt, EOFError(), expected_tool_logs=()
                )
                self.assert_confirmation(output, "овсяное", "$4.50")
                self.assert_confirmation(output, label, price)
                self.assertNotIn("Заказ оформлен.", output)
                self.assertEqual(store.get_order(thread), fresh_order)
                reply.assert_not_called()

                output = self.run_cli(
                    model,
                    "y",
                    expected_tool_logs=(
                        "tool=confirm_order status=approved",
                        "tool=place_order status=success",
                    ),
                )
                self.assert_confirmation(output, label, price)
                self.assertIsNone(store.get_order(thread))
                self.assertNotEqual(store.active_thread(user_id=1), thread)
                reply.assert_not_called()
