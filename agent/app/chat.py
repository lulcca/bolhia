from pydantic_ai import Agent, RunContext
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIResponsesModel
from pydantic_ai.providers.openai import OpenAIProvider

from .agents import AgentConfig
from .config import settings

# One agent for every customer: what changes per request (instructions, docs, model)
# arrives as `deps`, the run's dependencies.
chat_agent = Agent(deps_type=AgentConfig)


@chat_agent.instructions
def build_instructions(ctx: RunContext[AgentConfig]) -> str:
    agent = ctx.deps
    # Step 1: the whole documentation goes in the prompt. Step 2 (RAG) sends only the relevant sections.
    return f"""{agent.instructions}

Answer using only the documentation below. If the answer is not there, say you don't know.
Never make up information.

<documentation>
{agent.documentation}
</documentation>"""


class ProviderNotConfiguredError(Exception):
    """The agent's AI provider has no API key (or isn't supported yet)."""


def build_model(agent: AgentConfig) -> Model:
    """Turns the provider + model saved on the platform into a Pydantic AI model."""
    if agent.model_provider != "openai":
        raise ProviderNotConfiguredError(f"Provider not supported yet: {agent.model_provider}")
    if settings.openai_api_key is None:
        raise ProviderNotConfiguredError("OPENAI_API_KEY is not set")
    provider = OpenAIProvider(api_key=settings.openai_api_key)
    return OpenAIResponsesModel(agent.model_name, provider=provider)


async def answer(agent: AgentConfig, message: str) -> str:
    result = await chat_agent.run(message, deps=agent, model=build_model(agent))
    return result.output
