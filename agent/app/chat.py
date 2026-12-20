import re
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.embeddings import Embedder
from pydantic_ai.models import Model
from pydantic_ai.messages import ModelMessage, ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.usage import RunUsage

from .agents import AgentConfig, AgentRepository
from .chunking import Chunk
from .llm import build_chat_model
from .tracing import trace_retrieval


class HistoryMessage(BaseModel):
    """A previous message of the conversation, kept by the widget in the visitor's browser."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2_000)


@dataclass
class ChatContext:
    agent: AgentConfig
    chunks: list[Chunk]  # the documentation excerpts found for this question
    repository: AgentRepository  # tools use it to write to the database


# One agent for every customer: what changes per request (instructions, excerpts, model)
# arrives as `deps`, the run's dependencies.
chat_agent = Agent(deps_type=ChatContext)


@chat_agent.instructions
def build_instructions(ctx: RunContext[ChatContext]) -> str:
    excerpts = "\n".join(f"<excerpt>\n{chunk.text}\n</excerpt>" for chunk in ctx.deps.chunks)
    return f"""{ctx.deps.agent.instructions}

Answer using only the documentation excerpts below. Never make up information.
If the answer is not in them, say you don't know and offer to have the team follow up:
ask for the visitor's email or phone number. When the visitor gives it, call `save_lead`.

<documentation>
{excerpts or "No relevant documentation was found for this question."}
</documentation>"""


EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_contact(contact: str) -> bool:
    """An email address, or a phone number with 7 to 15 digits (spaces, dashes, dots and brackets allowed)."""
    contact = contact.strip()
    if EMAIL.match(contact):
        return True
    digits = re.sub(r"[\s()+.\-]", "", contact)
    return digits.isdigit() and 7 <= len(digits) <= 15


# retries=2: the model gets two chances to fix invalid arguments before the run fails.
@chat_agent.tool(retries=2)
async def save_lead(ctx: RunContext[ChatContext], contact: str, question: str, name: str | None = None) -> str:
    """Save the visitor's contact and unanswered question so the team can follow up.
    Only call this after the visitor has written their email or phone number.

    Args:
        contact: The visitor's email address or phone number, exactly as they wrote it.
        question: The question the documentation couldn't answer, in the visitor's words.
        name: The visitor's name, only if they said it.
    """
    if not is_valid_contact(contact):
        # ModelRetry goes back to the model as an error message, and the model decides what to do next.
        raise ModelRetry(
            f"{contact!r} is not a valid email address or phone number. "
            "Don't call save_lead again until the visitor gives a valid one: ask them for it."
        )
    await ctx.deps.repository.save_lead(ctx.deps.agent.id, contact.strip(), question, name)
    return "Lead saved. Thank the visitor and tell them the team will get in touch."


# A second, tiny agent: it only turns follow-ups like "and on Sundays?" into a full question,
# so the search has something to look for. Same idea as LangChain's "condense question" step.
rewrite_agent = Agent(
    output_type=str,
    instructions="""Rewrite the visitor's last message as one standalone question that can be understood
without the conversation, to search the business's documentation.
- Bring in what earlier messages refer to: "and on Sundays?" -> "Is the bakery open on Sundays?"
- If the last message is not a question (contact details, thanks), write the question the conversation
  is about.
- Keep the visitor's language. Reply with the question only.""",
)

REWRITE_HISTORY = 6  # the last few messages are enough context, and keep this extra call cheap


async def build_search_query(message: str, history: list[HistoryMessage], model: Model, usage: RunUsage) -> str:
    """The text we search the documentation with. A first message is used as is: no extra call."""
    if not history:
        return message
    transcript = "\n".join(f"{m.role}: {m.content}" for m in history[-REWRITE_HISTORY:])
    result = await rewrite_agent.run(f"{transcript}\nuser: {message}", model=model, usage=usage)
    return result.output.strip() or message


def to_model_messages(history: list[HistoryMessage]) -> list[ModelMessage]:
    """Converts the widget's history into Pydantic AI's message format."""
    return [
        ModelRequest(parts=[UserPromptPart(message.content)])
        if message.role == "user"
        else ModelResponse(parts=[TextPart(message.content)])
        for message in history
    ]


async def answer(
    agent: AgentConfig,
    message: str,
    history: list[HistoryMessage],
    repository: AgentRepository,
    embedder: Embedder,
    usage: RunUsage,
) -> str:
    """Answers the visitor. Every LLM call adds its tokens to `usage`, so the caller can record
    them even if this fails halfway (the calls made before the failure were still paid for)."""
    model = build_chat_model(agent)  # first, so a missing key fails before we pay for anything
    # Retrieval: make the question standalone, turn it into numbers and fetch the 5 closest chunks.
    search_query = await build_search_query(message, history, model, usage)
    with trace_retrieval(search_query) as record_chunks:
        embedding = await embedder.embed_query(search_query)
        chunks = await repository.search_chunks(agent.id, search_query, embedding.embeddings[0])
        record_chunks(chunks)
    result = await chat_agent.run(
        message,
        message_history=to_model_messages(history),
        deps=ChatContext(agent, chunks, repository),
        model=model,
        usage=usage,
    )
    return result.output
