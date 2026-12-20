"""Runs the eval dataset against the real agent and sends the scores to Langfuse (Experiments).

    cd agent && uv run python -m evals.run

Uses real OpenAI calls (a few cents) and the local Postgres. Each run is saved in Langfuse, so runs
can be compared: change the prompt or the search, run again, and see which scores moved.
"""

import asyncio
from pathlib import Path
from uuid import UUID

from langfuse import Evaluation
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIResponsesModel
from pydantic_ai.usage import RunUsage

from app import tracing
from app.agents import AgentConfig, AgentRepository
from app.chat import HistoryMessage, answer
from app.chunking import Chunk, chunk_document
from app.config import settings
from app.llm import build_embedder, openai_provider

from .cases import CASES

# What is being evaluated: change these, run again, and compare the runs in Langfuse.
MODEL = "gpt-6-luna"
INSTRUCTIONS = (
    "You are the friendly assistant for Golden Crust Bakery. Answer questions about our breads, pastries, "
    "opening hours and orders. Keep answers short and warm. If you don't know the answer, ask for the "
    "visitor's email or phone number so our team can follow up."
)
DOCUMENTATION = (Path(__file__).parent / "bakery.md").read_text()

# The judge grades the replies. Ideally at least as strong as the model being judged.
JUDGE_MODEL = "gpt-6-luna"

# An agent that only exists for evals, owned by a user that only exists for evals (GitHub IDs start
# at 1, so 0 never clashes with a real login). Neither shows up on the platform for anyone.
EVAL_PUBLIC_ID = "agt_evals_bakery"


async def prepare_eval_agent() -> AgentConfig:
    """Creates (or updates) the eval agent and indexes the fixed documentation, like a save would."""
    async with AsyncConnectionPool(settings.database_url, min_size=1, max_size=1) as pool:
        async with pool.connection() as conn:
            cur = await conn.execute(
                """
                INSERT INTO users (github_id, name) VALUES (0, 'Evals')
                ON CONFLICT (github_id) DO UPDATE SET name = excluded.name
                RETURNING id
                """
            )
            (owner_id,) = await cur.fetchone()
            cur = await conn.execute(
                """
                INSERT INTO agents (owner_id, public_id, name, instructions, documentation, model_name)
                VALUES (%s, %s, 'Golden Crust Bakery (evals)', %s, %s, %s)
                ON CONFLICT (public_id) DO UPDATE SET
                    instructions = excluded.instructions,
                    documentation = excluded.documentation,
                    model_name = excluded.model_name
                RETURNING id
                """,
                (owner_id, EVAL_PUBLIC_ID, INSTRUCTIONS, DOCUMENTATION, MODEL),
            )
            (agent_id,) = await cur.fetchone()

        chunks = chunk_document(DOCUMENTATION)
        embeddings = (await build_embedder().embed_documents([chunk.text for chunk in chunks])).embeddings
        await AgentRepository(pool).replace_chunks(agent_id, chunks, embeddings)

    return eval_agent(agent_id)


def eval_agent(agent_id: UUID) -> AgentConfig:
    return AgentConfig(
        id=agent_id,
        name="Golden Crust Bakery (evals)",
        instructions=INSTRUCTIONS,
        allowed_domains=[],
        model_provider="openai",
        model_name=MODEL,
        monthly_token_limit=0,  # limits are checked by the /chat route, which evals don't go through
        visitor_messages_per_minute=0,
    )


class EvalRepository(AgentRepository):
    """The real repository (real search), but it remembers what the agent did instead of saving leads."""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        super().__init__(pool)
        self.found: list[Chunk] = []
        self.leads: list[str] = []

    async def search_chunks(self, *args, **kwargs) -> list[Chunk]:
        self.found = await super().search_chunks(*args, **kwargs)
        return self.found

    async def save_lead(self, agent_id: UUID, contact: str, question: str, name: str | None) -> None:
        self.leads.append(contact)


def make_task(agent: AgentConfig):
    async def task(*, item: dict, **kwargs) -> dict:
        """Answers one case like the /chat route would, and reports what happened."""
        # Langfuse runs the tasks in its own event loop, so each task opens its own small pool.
        async with AsyncConnectionPool(settings.database_url, min_size=1, max_size=1) as pool:
            repository = EvalRepository(pool)
            history = [HistoryMessage(**message) for message in item["input"]["history"]]
            reply = await answer(agent, item["input"]["message"], history, repository, build_embedder(), RunUsage())
        return {"reply": reply, "sections": [chunk.heading for chunk in repository.found], "leads": repository.leads}

    return task


# --- Evaluators: each one turns a case's result into scores (0 = fail, 1 = pass) ---


def retrieval_hit(*, output: dict, expected_output: dict, **kwargs) -> list[Evaluation]:
    """Rule: the section with the answer is among the excerpts the search found."""
    section = expected_output["section"]
    if section is None:
        return []  # nothing to find: this score doesn't apply
    found = section in output["sections"]
    return [Evaluation(name="retrieval_hit", value=float(found), comment=f"Found: {output['sections']}")]


class Verdict(BaseModel):
    reason: str = Field(description="One or two sentences explaining the grades. Written first, then graded.")
    correct: bool = Field(
        description="The reply gives the facts of the expected answer, and every fact it states about the "
        "bakery is supported by the documentation (extra true facts and friendly words are fine; invented "
        "ones aren't). Offering to have the team follow up, or asking for a contact, is never an invented "
        "fact: it's graded separately."
    )
    asks_for_contact: bool = Field(description="The reply asks the visitor for their email or phone number.")


judge = Agent(
    output_type=Verdict,
    instructions=(
        "You grade the replies of a bakery's chat assistant, strictly and consistently. "
        "Grade against the expected answer: don't demand details or edge cases it doesn't mention."
    ),
)


async def judged(*, input: dict, output: dict, expected_output: dict, **kwargs) -> list[Evaluation]:
    """LLM judge: is the reply correct, and does it ask for a contact exactly when it should?"""
    history = "\n".join(f"{m['role']}: {m['content']}" for m in input["history"])
    result = await judge.run(
        # The judge gets the documentation too: without it, a true extra fact looks invented.
        f"The bakery's documentation:\n{DOCUMENTATION}\n\n"
        f"Conversation so far:\n{history or '(none)'}\n\n"
        f"Visitor: {input['message']}\n\n"
        f"Expected answer: {expected_output['answer']}\n\n"
        f"Assistant's reply: {output['reply']}",
        model=OpenAIResponsesModel(JUDGE_MODEL, provider=openai_provider()),
    )
    verdict = result.output
    evaluations = [Evaluation(name="answer_correct", value=float(verdict.correct), comment=verdict.reason)]
    should_ask = expected_output["asks_for_contact"]
    if should_ask is not None:  # None: both behaviors are fine, so this score doesn't apply
        evaluations.append(
            Evaluation(
                name="contact_request",
                value=float(verdict.asks_for_contact == should_ask),
                comment=f"Asked for contact: {verdict.asks_for_contact}, should ask: {should_ask}",
            )
        )
    return evaluations


def main() -> None:
    tracing.setup_tracing()
    if tracing.langfuse is None:
        raise SystemExit("Set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY in .env to run evals.")

    agent = asyncio.run(prepare_eval_agent())
    result = tracing.langfuse.run_experiment(
        name="Golden Crust Bakery",
        description="FAQ, unknown and follow-up questions against the fixed bakery documentation.",
        data=CASES,
        task=make_task(agent),
        evaluators=[retrieval_hit, judged],
        max_concurrency=4,  # gentle on OpenAI's rate limits
        metadata={"model": MODEL, "judge_model": JUDGE_MODEL},
    )
    tracing.shutdown_tracing()  # send every trace and score before exiting
    print(result.format())  # average of each score, and the link to the run in Langfuse

    # The failures, with the reason, so they can be fixed without searching the dashboard.
    for item in result.item_results:
        for evaluation in item.evaluations:
            if evaluation.value < 1:
                print(f"\n✗ {evaluation.name}: {item.item['input']['message']}")
                print(f"  Reply: {item.output['reply']}")
                print(f"  Why: {evaluation.comment}")


if __name__ == "__main__":
    main()
