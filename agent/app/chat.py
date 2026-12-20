from dataclasses import dataclass

from pydantic_ai import Agent, RunContext
from pydantic_ai.embeddings import Embedder

from .agents import AgentConfig, AgentRepository
from .chunking import Chunk
from .llm import build_chat_model


@dataclass
class ChatContext:
    agent: AgentConfig
    chunks: list[Chunk]  # the documentation excerpts found for this question


# One agent for every customer: what changes per request (instructions, excerpts, model)
# arrives as `deps`, the run's dependencies.
chat_agent = Agent(deps_type=ChatContext)


@chat_agent.instructions
def build_instructions(ctx: RunContext[ChatContext]) -> str:
    excerpts = "\n".join(f"<excerpt>\n{chunk.text}\n</excerpt>" for chunk in ctx.deps.chunks)
    return f"""{ctx.deps.agent.instructions}

Answer using only the documentation excerpts below. If the answer is not in them, say you don't know.
Never make up information.

<documentation>
{excerpts or "No relevant documentation was found for this question."}
</documentation>"""


async def answer(agent: AgentConfig, message: str, repository: AgentRepository, embedder: Embedder) -> str:
    model = build_chat_model(agent)  # first, so a missing key fails before we pay for an embedding
    # Retrieval: turn the question into numbers and fetch the 5 closest chunks.
    query = await embedder.embed_query(message)
    chunks = await repository.search_chunks(agent.id, message, query.embeddings[0])
    result = await chat_agent.run(message, deps=ChatContext(agent, chunks), model=model)
    return result.output
