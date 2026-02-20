"""OpenAI LLM Provider — embeddings (Milestone 5), completions (Milestone 7)."""

from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.llm.base import LLMProvider

logger = get_logger(__name__)

# OpenAI embeddings API accepts up to 2048 inputs per request
_OPENAI_EMBED_BATCH = 2048


class OpenAIProvider(LLMProvider):
    def __init__(self):
        from openai import AsyncOpenAI

        self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Batch-embed texts using text-embedding-3-large.

        Splits into batches of up to 2048 and concatenates results.
        """
        embeddings: list[list[float]] = []
        for i in range(0, len(texts), _OPENAI_EMBED_BATCH):
            batch = texts[i : i + _OPENAI_EMBED_BATCH]
            resp = await self._client.embeddings.create(
                input=batch,
                model=settings.OPENAI_EMBEDDING_MODEL,
            )
            embeddings.extend(item.embedding for item in resp.data)
            logger.debug(
                "Embedded batch %d-%d (%d tokens used)",
                i,
                i + len(batch),
                resp.usage.total_tokens,
            )
        return embeddings

    async def complete(self, system_prompt: str, user_message: str, context: str = "") -> str:
        """Generate a factual answer using GPT-4o.

        Temperature is 0.1 for grounded, reproducible responses.
        Context (retrieved chunks + graph relationships) is injected as
        a final system message before the user question.
        """
        messages = [{"role": "system", "content": system_prompt}]
        if context:
            messages.append({"role": "system", "content": f"Context:\n{context}"})
        messages.append({"role": "user", "content": user_message})

        resp = await self._client.chat.completions.create(
            model=settings.OPENAI_COMPLETION_MODEL,
            messages=messages,
            temperature=0.1,
            max_tokens=1000,
        )
        return resp.choices[0].message.content or ""

    async def complete_stream(self, system_prompt: str, user_message: str, context: str = ""):
        """Stream a GPT-4o completion, yielding tokens as they arrive.

        Yields: str tokens (individual content deltas from the API stream).
        """
        messages = [{"role": "system", "content": system_prompt}]
        if context:
            messages.append({"role": "system", "content": f"Context:\n{context}"})
        messages.append({"role": "user", "content": user_message})

        stream = await self._client.chat.completions.create(
            model=settings.OPENAI_COMPLETION_MODEL,
            messages=messages,
            temperature=0.1,
            max_tokens=1000,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta

    async def extract_entities(self, text: str) -> dict:
        """Extract entities and relationships from text using GPT-4o JSON mode.

        Returns:
            {
                "entities": [{"text": str, "type": str}, ...],
                "relationships": [{"source": str, "target": str, "type": str}, ...]
            }

        Entity types: person, organization, location, date, concept, technology, product
        Relationship types: RELATES_TO, AUTHORED_BY, CITES, REFERENCES, PRECEDES, CONFLICTS_WITH
        """
        system_prompt = (
            "You are an information extraction system. "
            "Extract named entities and relationships from the provided text. "
            "Return ONLY valid JSON with this exact structure:\n"
            '{"entities": [{"text": "<entity text>", "type": "<entity type>"}], '
            '"relationships": [{"source": "<entity text>", "target": "<entity text>", '
            '"type": "<relationship type>"}]}\n'
            "Entity types: person, organization, location, date, concept, technology, product\n"
            "Relationship types: RELATES_TO, AUTHORED_BY, CITES, REFERENCES, PRECEDES, CONFLICTS_WITH\n"
            "Include only entities clearly present in the text. "
            "Keep entity text concise (1-5 words). "
            "Only add relationships when the connection is explicit in the text."
        )

        resp = await self._client.chat.completions.create(
            model=settings.OPENAI_COMPLETION_MODEL,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text[:4000]},  # cap at 4k chars per chunk
            ],
            temperature=0.0,
            max_tokens=800,
            timeout=10.0,
        )

        import json

        raw = resp.choices[0].message.content or "{}"
        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("extract_entities: JSON parse failed; returning empty result")
            result = {}

        return {
            "entities": result.get("entities", []),
            "relationships": result.get("relationships", []),
        }

    async def health_check(self) -> dict:
        try:
            await self._client.models.list()
            return {"status": "connected", "model": settings.OPENAI_EMBEDDING_MODEL}
        except Exception as e:
            return {"status": "disconnected", "error": str(e)}
