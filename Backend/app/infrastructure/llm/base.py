"""LLM Provider abstract base class and factory."""

from abc import ABC, abstractmethod


class LLMProvider(ABC):

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts.

        Returns: list of embedding vectors, one per input text.
        """

    @abstractmethod
    async def complete(self, system_prompt: str, user_message: str, context: str = "") -> str:
        """Generate a completion given system prompt, user message, and optional context.

        Returns: generated text response.
        TODO (Milestone 7 - RAG Query Engine)
        """

    @abstractmethod
    async def complete_stream(self, system_prompt: str, user_message: str, context: str = ""):
        """Stream a completion response token by token.

        Yields: str tokens as they arrive.
        TODO (Milestone 7 - RAG Query Engine)
        """

    @abstractmethod
    async def extract_entities(self, text: str) -> dict:
        """Extract entities and relationships from text using structured output.

        Returns: { entities: [...], relationships: [...] }
        TODO (Milestone 6 - Graph Enrichment)
        """

    @abstractmethod
    async def health_check(self) -> dict:
        """Return { status: 'connected' | 'disconnected', model: str }"""


def get_llm_provider(provider: str | None = None) -> LLMProvider:
    """Factory — returns the configured LLM provider."""
    from app.core.config import settings

    provider = provider or settings.LLM_PROVIDER
    if provider == "openai":
        from app.infrastructure.llm.openai_provider import OpenAIProvider

        return OpenAIProvider()
    # TODO (Milestone 7): "anthropic" -> AnthropicProvider
    # TODO (Milestone 7): "ollama"    -> OllamaProvider
    raise ValueError(f"Unknown LLM provider: {provider}")
