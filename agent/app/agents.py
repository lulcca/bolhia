from typing import Literal
from uuid import UUID

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel


class AgentConfig(BaseModel):
    """What the chat needs to know about an agent. Pydantic checks every column's type."""

    id: UUID
    name: str
    instructions: str
    documentation: str
    allowed_domains: list[str]
    model_provider: Literal["openai", "anthropic", "google"]
    model_name: str


class AgentRepository:
    """The only place that knows SQL. The schema itself is owned by the Nuxt platform (Drizzle)."""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def get_active_by_public_id(self, public_id: str) -> AgentConfig | None:
        async with self.pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            # %s is a query parameter: psycopg escapes it, so this is safe from SQL injection.
            await cur.execute(
                """
                SELECT id, name, instructions, documentation, allowed_domains, model_provider, model_name
                FROM agents
                WHERE public_id = %s AND status = 'active'
                """,
                (public_id,),
            )
            row = await cur.fetchone()
        return AgentConfig.model_validate(row) if row else None
