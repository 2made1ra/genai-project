from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langfuse import Langfuse, propagate_attributes
from langfuse.langchain import CallbackHandler

from moka.config import LANGFUSE_CLOUD_URL, Settings

type TraceTurn = Callable[[str], AbstractContextManager[list[BaseCallbackHandler] | None]]


class _LangfuseCallbackHandler(CallbackHandler):
    """Record model error types without exposing provider exception messages."""

    def on_llm_error(self, error: BaseException, **kwargs: Any) -> None:
        """Report the exception type to Langfuse in place of the provider message."""
        super().on_llm_error(RuntimeError(type(error).__name__), **kwargs)


@contextmanager
def tracing(settings: Settings) -> Iterator[TraceTurn]:
    """Enable tracing only with both Langfuse keys and flush traces on exit."""
    public_key = settings.langfuse_public_key
    secret_key = settings.langfuse_secret_key
    if (
        public_key is None
        or not public_key.get_secret_value().strip()
        or secret_key is None
        or not secret_key.get_secret_value().strip()
    ):
        yield lambda _: nullcontext()
        return

    project_key = public_key.get_secret_value().strip()
    client = Langfuse(
        public_key=project_key,
        secret_key=secret_key.get_secret_value().strip(),
        base_url=settings.langfuse_base_url.strip() or LANGFUSE_CLOUD_URL,
    )

    @contextmanager
    def trace_turn(thread_id: str) -> Iterator[list[BaseCallbackHandler] | None]:
        """Group this turn's Langfuse callbacks under the conversation ID."""
        with propagate_attributes(session_id=thread_id):
            yield [_LangfuseCallbackHandler(public_key=project_key)]

    try:
        yield trace_turn
    finally:
        client.flush()
