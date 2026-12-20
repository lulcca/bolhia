from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, Field

from .agents import AgentRepository
from .chat import ProviderNotConfiguredError, answer
from .config import settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # A pool keeps a few connections open and reuses them, instead of connecting on every message.
    async with AsyncConnectionPool(settings.database_url, min_size=1, max_size=10) as pool:
        app.state.pool = pool
        yield


app = FastAPI(title="agent-bubble · agent service", lifespan=lifespan)


def get_repository(request: Request) -> AgentRepository:
    """FastAPI dependency: tests swap it for a fake, so they don't need a database."""
    return AgentRepository(request.app.state.pool)


class ChatRequest(BaseModel):
    agent_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2_000)


class ChatResponse(BaseModel):
    reply: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
async def chat(
    body: ChatRequest,
    repository: Annotated[AgentRepository, Depends(get_repository)],
) -> ChatResponse:
    agent = await repository.get_active_by_public_id(body.agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    try:
        reply = await answer(agent, body.message)
    except ProviderNotConfiguredError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return ChatResponse(reply=reply)
