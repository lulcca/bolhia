import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, Field
from pydantic_ai.embeddings import Embedder
from pydantic_ai.usage import RunUsage
from redis.asyncio import Redis

from .agents import AgentRepository
from .chat import HistoryMessage, answer
from .chunking import chunk_document
from .config import settings
from .llm import ProviderNotConfiguredError, build_embedder
from .rate_limit import RateLimiter
from .tracing import setup_tracing, shutdown_tracing, trace_chat


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_tracing()
    # A pool keeps a few connections open and reuses them, instead of connecting on every message.
    async with (
        AsyncConnectionPool(settings.database_url, min_size=1, max_size=10) as pool,
        Redis.from_url(settings.redis_url) as redis,
    ):
        app.state.pool = pool
        app.state.redis = redis
        yield
    shutdown_tracing()


app = FastAPI(title="Bolhia · agent service", lifespan=lifespan)


@app.exception_handler(ProviderNotConfiguredError)
async def provider_not_configured(request: Request, error: ProviderNotConfiguredError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


# FastAPI dependencies: tests swap them for fakes, so they need neither a database nor OpenAI.
def get_repository(request: Request) -> AgentRepository:
    return AgentRepository(request.app.state.pool)


def get_embedder() -> Embedder:
    return build_embedder()


def get_rate_limiter(request: Request) -> RateLimiter:
    return RateLimiter(request.app.state.redis)


def require_internal_secret(x_internal_secret: Annotated[str, Header()] = "") -> None:
    """Only the platform may call internal routes. compare_digest takes the same time for any
    wrong guess, so the secret can't be discovered by timing the responses."""
    expected = settings.internal_api_secret
    if expected is None or not secrets.compare_digest(x_internal_secret, expected):
        raise HTTPException(status_code=401, detail="Invalid internal secret")


Repository = Annotated[AgentRepository, Depends(get_repository)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]

# What visitors see once the agent used up its monthly tokens. No LLM call: it costs nothing.
LIMIT_REACHED_REPLY = "This assistant is unavailable right now. Please try again later."


class ChatRequest(BaseModel):
    agent_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2_000)
    # The conversation so far, oldest first. Capped so a visitor can't make each request huge (and costly).
    history: list[HistoryMessage] = Field(default=[], max_length=20)
    # Random ID the widget creates per conversation: groups its messages into one Langfuse session.
    conversation_id: str | None = Field(default=None, max_length=64)


class ChatResponse(BaseModel):
    reply: str


class ChunksResponse(BaseModel):
    chunks: int


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def visitor_ip(request: Request) -> str:
    """The visitor's IP address, for the per-visitor rate limit (see settings.client_ip_header)."""
    if settings.client_ip_header and (forwarded := request.headers.get(settings.client_ip_header)):
        return forwarded.strip()
    return request.client.host if request.client else "unknown"


@app.post("/chat")
async def chat(
    body: ChatRequest, request: Request, repository: Repository, embedder: EmbedderDep, rate_limiter: RateLimiterDep
) -> ChatResponse:
    agent = await repository.get_active_by_public_id(body.agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    # 1. Per visitor: one person (an IP address) can't flood the agent. The limit is per agent.
    if not await rate_limiter.allow(f"{agent.id}:{visitor_ip(request)}", agent.visitor_messages_per_minute):
        raise HTTPException(status_code=429, detail="Too many messages. Please wait a minute and try again.")

    # 2. Per agent: the hard cap on the bill. Checked before answering, so the last answer of the
    # month can go a little over the limit (we only know its size after it's paid for).
    if await repository.get_monthly_tokens(agent.id) >= agent.monthly_token_limit:
        return ChatResponse(reply=LIMIT_REACHED_REPLY)

    usage = RunUsage()
    with trace_chat(agent, body.message, body.conversation_id) as trace:
        try:
            reply = await answer(agent, body.message, body.history, repository, embedder, usage)
        finally:
            # `finally` runs even if answering failed: tokens spent before the error are still counted.
            if usage.requests:
                await repository.record_usage(agent.id, agent.model_name, usage.input_tokens, usage.output_tokens)
        if trace is not None:
            trace.update(output=reply)
    return ChatResponse(reply=reply)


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


# --- The chat bubble: what the agent owner's site loads ---

WIDGET_DIR = Path(__file__).parent / "widget"
templates = Jinja2Templates(directory=WIDGET_DIR)


def text_color_on(background: str) -> str:
    """White on the agent's color, unless it's too light to read: then near-black.

    "Too light" is a WCAG contrast under 3:1, the minimum for icons and large text.
    """
    channels = [int(background[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    # Relative luminance: how bright the color looks to the eye, from 0 (black) to 1 (white).
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    contrast_with_white = 1.05 / (luminance + 0.05)
    return "#ffffff" if contrast_with_white >= 3 else "#18181b"


def frame_ancestors(allowed_domains: list[str]) -> str:
    """The sites allowed to show the chat in an iframe, as a CSP `frame-ancestors` value.

    The browser enforces it: on any other site, the chat page refuses to load. A domain without a
    port matches any port (`localhost` allows `localhost:5500`). The platform is always allowed, for
    its Playground; with no domains, that's the only place the chat shows up.
    """
    sites = [domain if ":" in domain else f"{domain}:*" for domain in allowed_domains]
    return " ".join([settings.platform_url, *sites])


@app.get("/widget.js")
def widget_script() -> FileResponse:
    """The script owners paste into their site: draws the bubble and opens the chat frame."""
    # Short cache: owners get fixes within minutes, and browsers don't re-download it on every page.
    return FileResponse(
        WIDGET_DIR / "widget.js", media_type="text/javascript", headers={"Cache-Control": "public, max-age=300"}
    )


class WidgetConfig(BaseModel):
    active: bool
    color: str | None = None
    text_color: str | None = None


@app.get("/widget/{public_id}/config")
async def widget_config(public_id: str, repository: Repository, response: Response) -> WidgetConfig:
    """Asked by widget.js before drawing the bubble: whether to show it (a paused or unknown agent
    shows nothing at all), and in which color."""
    agent = await repository.get_active_by_public_id(public_id)
    # widget.js runs on the owner's site, another origin: without this header (CORS), the browser
    # makes the request but won't let the script read the answer. Nothing here is private.
    response.headers["Access-Control-Allow-Origin"] = "*"
    if agent is None:
        return WidgetConfig(active=False)
    return WidgetConfig(active=True, color=agent.color, text_color=text_color_on(agent.color))


@app.get("/frame/{public_id}", response_class=HTMLResponse)
async def chat_frame(request: Request, public_id: str, repository: Repository) -> HTMLResponse:
    """The chat itself, opened by widget.js in an iframe, only on the agent's allowed domains."""
    agent = await repository.get_active_by_public_id(public_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    response = templates.TemplateResponse(
        request,
        "frame.html",
        {
            "agent_name": agent.name,
            "public_id": public_id,
            "color": agent.color,
            "text_color": text_color_on(agent.color),
        },
    )
    response.headers["Content-Security-Policy"] = f"frame-ancestors {frame_ancestors(agent.allowed_domains)}"
    return response
