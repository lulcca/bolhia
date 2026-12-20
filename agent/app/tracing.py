"""Langfuse tracing: a timeline of every chat message, to see what the agent did and why.

Pydantic AI already describes each run in OpenTelemetry, the open standard for traces: one span
per LLM call and per tool, with the messages, tokens and timings. The Langfuse SDK collects those
spans and sends them to Langfuse in the background, so tracing never slows down a reply.
"""

import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from langfuse import Langfuse, LangfuseSpan, propagate_attributes
from langfuse.types import MaskOtelSpansParams, MaskOtelSpansResult, OtelSpanPatch
from pydantic_ai import Agent

from .agents import AgentConfig
from .chunking import Chunk
from .config import settings

# Contacts inside free text. Phones: 7 to 15 digits with spaces, dashes or brackets. Dots aren't
# allowed in phones here, so prices like "12.50 - 15.00" aren't mistaken for one.
EMAIL_IN_TEXT = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_IN_TEXT = re.compile(r"\+?\(?\d[\d\s()\-]{5,}\d")


def mask_contacts(text: str) -> str:
    """Replaces emails and phone numbers with [email] and [phone]."""
    text = EMAIL_IN_TEXT.sub("[email]", text)

    def phone(match: re.Match[str]) -> str:
        digits = sum(char.isdigit() for char in match.group())
        return "[phone]" if 7 <= digits <= 15 else match.group()

    return PHONE_IN_TEXT.sub(phone, text)


def mask_contacts_in_spans(*, params: MaskOtelSpansParams) -> MaskOtelSpansResult:
    """Runs just before spans leave the server: visitors' contacts never reach Langfuse.

    Masks every text attribute (messages, tool arguments, outputs), so new attributes from a future
    Pydantic AI version are covered too. IDs are skipped: a long run of digits there isn't a phone.
    """
    patches = {}
    for identifier, span in params.spans.items():
        masked = {
            key: mask_contacts(value)
            for key, value in span.attributes.items()
            if isinstance(value, str) and not key.endswith("id")
        }
        changed = {key: value for key, value in masked.items() if value != span.attributes[key]}
        if changed:
            patches[identifier] = OtelSpanPatch(set_attributes=changed)
    return MaskOtelSpansResult(span_patches=patches)


# None until setup_tracing() runs with keys: without them (tests, a fresh clone) tracing is off.
langfuse: Langfuse | None = None


def setup_tracing() -> None:
    global langfuse
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        return
    langfuse = Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
        environment=settings.langfuse_environment,
        mask_otel_spans=mask_contacts_in_spans,
    )
    # Every Pydantic AI agent (chat and question rewrite) now emits spans, which Langfuse picks up.
    Agent.instrument_all()


def shutdown_tracing() -> None:
    """Sends the spans still waiting in the background queue, so the last messages aren't lost."""
    if langfuse is not None:
        langfuse.shutdown()


@contextmanager
def trace_chat(agent: AgentConfig, message: str, conversation_id: str | None = None) -> Iterator[LangfuseSpan | None]:
    """Groups everything one visitor message triggers (question rewrite, answer, tools) into one
    Langfuse trace, tagged with the agent so traces can be filtered per agent. Traces with the same
    conversation_id form a Langfuse session: the whole conversation, message by message."""
    if langfuse is None:
        yield None
        return
    with (
        # The message is masked on export by mask_contacts_in_spans, like everything else.
        langfuse.start_as_current_observation(name="chat", input=message) as span,
        propagate_attributes(
            trace_name="chat", session_id=conversation_id, tags=[agent.name], metadata={"agent_id": str(agent.id)}
        ),
    ):
        yield span


@contextmanager
def trace_retrieval(query: str) -> Iterator[Callable[[list[Chunk]], None]]:
    """Shows the RAG search as its own step in the trace: the query searched and the excerpts found.
    So a bad answer can be blamed on the right step: the search (wrong excerpts) or the model.
    Yields a function to call with the excerpts found; it does nothing when tracing is off."""
    if langfuse is None:
        yield lambda chunks: None
        return
    with langfuse.start_as_current_observation(name="retrieve", as_type="retriever", input=query) as span:
        yield lambda chunks: span.update(output=[chunk.text for chunk in chunks])
