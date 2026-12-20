import re
from collections.abc import Sequence
from typing import Literal
from uuid import UUID

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, field_validator

from .chunking import Chunk


DEFAULT_COLOR = "#ec4899"
HEX_COLOR = re.compile(r"#[0-9a-f]{6}")


class AgentConfig(BaseModel):
    """What the chat needs to know about an agent. Pydantic checks every column's type."""

    id: UUID
    name: str
    instructions: str
    allowed_domains: list[str]
    model_provider: Literal["openai", "anthropic", "google"]
    model_name: str
    monthly_token_limit: int
    visitor_messages_per_minute: int
    color: str = DEFAULT_COLOR

    @field_validator("color")
    @classmethod
    def only_hex_colors(cls, value: str) -> str:
        # It goes into the chat page's CSS. The platform only saves #rrggbb, but if anything else
        # ever reaches the table, the default is used instead of trusting it.
        return value if HEX_COLOR.fullmatch(value) else DEFAULT_COLOR


def to_vector(embedding: Sequence[float]) -> str:
    """pgvector reads vectors as text like '[0.1,0.2,...]'."""
    return "[" + ",".join(map(str, embedding)) + "]"


# Hybrid search: the best 20 by meaning and the best 20 by words, merged with
# Reciprocal Rank Fusion (each list adds 1 / (60 + rank); a chunk in both lists rises to the top).
HYBRID_SEARCH = """
WITH semantic AS (
    SELECT id, row_number() OVER (ORDER BY embedding <=> %(embedding)s::vector) AS rank
    FROM chunks
    WHERE agent_id = %(agent_id)s
    ORDER BY embedding <=> %(embedding)s::vector
    LIMIT 20
),
keyword AS (
    SELECT id, row_number() OVER (ORDER BY ts_rank_cd(search, q.query) DESC) AS rank
    FROM chunks,
         -- Any word may match (OR), not all of them: a question rarely repeats the docs word for word.
         (SELECT replace(plainto_tsquery('english', %(question)s)::text, '&', '|')::tsquery AS query) AS q
    WHERE agent_id = %(agent_id)s AND search @@ q.query
    ORDER BY ts_rank_cd(search, q.query) DESC
    LIMIT 20
),
fused AS (
    SELECT id, sum(1.0 / (60 + rank)) AS score
    FROM (SELECT * FROM semantic UNION ALL SELECT * FROM keyword) AS ranked
    GROUP BY id
)
SELECT chunks.heading, chunks.content
FROM fused JOIN chunks USING (id)
ORDER BY fused.score DESC
LIMIT %(limit)s
"""


class AgentRepository:
    """The only place that knows SQL. The schema itself is owned by the Nuxt platform (Drizzle)."""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def get_active_by_public_id(self, public_id: str) -> AgentConfig | None:
        async with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            # %s is a query parameter: psycopg escapes it, so this is safe from SQL injection.
            await cur.execute(
                """
                SELECT id, name, instructions, allowed_domains, model_provider, model_name,
                       monthly_token_limit, visitor_messages_per_minute, color
                FROM agents
                WHERE public_id = %s AND status = 'active'
                """,
                (public_id,),
            )
            row = await cur.fetchone()
        return AgentConfig.model_validate(row) if row else None

    async def get_documentation(self, agent_id: UUID) -> str | None:
        async with self.pool.connection() as conn:
            cur = await conn.execute("SELECT documentation FROM agents WHERE id = %s", (agent_id,))
            row = await cur.fetchone()
        return row[0] if row else None

    async def replace_chunks(
        self, agent_id: UUID, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]
    ) -> None:
        # One transaction: a visitor never sees the old chunks half-deleted or the new ones half-written.
        async with self.pool.connection() as conn, conn.transaction(), conn.cursor() as cur:
            await cur.execute("DELETE FROM chunks WHERE agent_id = %s", (agent_id,))
            if chunks:
                await cur.executemany(
                    """
                    INSERT INTO chunks (agent_id, position, heading, content, embedding)
                    VALUES (%s, %s, %s, %s, %s::vector)
                    """,
                    [
                        (agent_id, position, chunk.heading, chunk.content, to_vector(embedding))
                        for position, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True))
                    ],
                )

    async def search_chunks(
        self, agent_id: UUID, question: str, embedding: Sequence[float], limit: int = 5
    ) -> list[Chunk]:
        async with self.pool.connection() as conn, conn.cursor() as cur:
            await cur.execute(
                HYBRID_SEARCH,
                {"agent_id": agent_id, "question": question, "embedding": to_vector(embedding), "limit": limit},
            )
            rows = await cur.fetchall()
        return [Chunk(heading, content) for heading, content in rows]

    async def save_lead(self, agent_id: UUID, contact: str, question: str, name: str | None) -> None:
        async with self.pool.connection() as conn:
            await conn.execute(
                "INSERT INTO leads (agent_id, contact, question, name) VALUES (%s, %s, %s, %s)",
                (agent_id, contact, question, name),
            )

    async def get_monthly_tokens(self, agent_id: UUID) -> int:
        """Tokens the agent used this calendar month (UTC), the number the monthly limit is checked against."""
        async with self.pool.connection() as conn:
            cur = await conn.execute(
                """
                SELECT coalesce(sum(input_tokens + output_tokens), 0)
                FROM usage_events
                WHERE agent_id = %s AND created_at >= date_trunc('month', now(), 'UTC')
                """,
                (agent_id,),
            )
            row = await cur.fetchone()
        return row[0]

    async def record_usage(self, agent_id: UUID, model_name: str, input_tokens: int, output_tokens: int) -> None:
        async with self.pool.connection() as conn:
            await conn.execute(
                """
                INSERT INTO usage_events (agent_id, model_name, input_tokens, output_tokens)
                VALUES (%s, %s, %s, %s)
                """,
                (agent_id, model_name, input_tokens, output_tokens),
            )
