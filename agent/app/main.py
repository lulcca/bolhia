import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, Field
from pydantic_ai.embeddings import Embedder

from .agents import AgentRepository
from .chat import HistoryMessage, answer
from .chunking import chunk_document
from .config import settings
from .llm import ProviderNotConfiguredError, build_embedder


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # A pool keeps a few connections open and reuses them, instead of connecting on every message.
    async with AsyncConnectionPool(settings.database_url, min_size=1, max_size=10) as pool:
        app.state.pool = pool
        yield


app = FastAPI(title="agent-bubble · agent service", lifespan=lifespan)


@app.exception_handler(ProviderNotConfiguredError)
async def provider_not_configured(request: Request, error: ProviderNotConfiguredError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


# FastAPI dependencies: tests swap them for fakes, so they need neither a database nor OpenAI.
def get_repository(request: Request) -> AgentRepository:
    return AgentRepository(request.app.state.pool)


def get_embedder() -> Embedder:
    return build_embedder()


def require_internal_secret(x_internal_secret: Annotated[str, Header()] = "") -> None:
    """Only the platform may call internal routes. compare_digest takes the same time for any
    wrong guess, so the secret can't be discovered by timing the responses."""
    expected = settings.internal_api_secret
    if expected is None or not secrets.compare_digest(x_internal_secret, expected):
        raise HTTPException(status_code=401, detail="Invalid internal secret")


Repository = Annotated[AgentRepository, Depends(get_repository)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]


class ChatRequest(BaseModel):
    agent_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2_000)
    # The conversation so far, oldest first. Capped so a visitor can't make each request huge (and costly).
    history: list[HistoryMessage] = Field(default=[], max_length=20)


class ChatResponse(BaseModel):
    reply: str


class ChunksResponse(BaseModel):
    chunks: int


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
async def chat(body: ChatRequest, repository: Repository, embedder: EmbedderDep) -> ChatResponse:
    agent = await repository.get_active_by_public_id(body.agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return ChatResponse(reply=await answer(agent, body.message, body.history, repository, embedder))


@app.put("/agents/{agent_id}/chunks", dependencies=[Depends(require_internal_secret)])
async def replace_agent_chunks(agent_id: UUID, repository: Repository, embedder: EmbedderDep) -> ChunksResponse:
    """Replaces all of an agent's chunks with fresh ones built from its documentation (RAG indexing).
    Called by the platform whenever the documentation is saved. No body: the documentation is read
    from the database, so nobody can send chunks that don't match what the owner saved."""
    documentation = await repository.get_documentation(agent_id)
    if documentation is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    chunks = chunk_document(documentation)
    embeddings = (await embedder.embed_documents([chunk.text for chunk in chunks])).embeddings if chunks else []
    await repository.replace_chunks(agent_id, chunks, embeddings)
    return ChunksResponse(chunks=len(chunks))
