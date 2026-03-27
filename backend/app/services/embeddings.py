from openai import AsyncOpenAI

from app.services.ai_provider import active_embedding_model


async def embed_texts(client: AsyncOpenAI, texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    resp = await client.embeddings.create(
        model=active_embedding_model(),
        input=texts,
    )
    return [d.embedding for d in resp.data]


async def embed_single(client: AsyncOpenAI, text: str, embedding_dimension: int) -> list[float]:
    vecs = await embed_texts(client, [text])
    return vecs[0] if vecs else [0.0] * embedding_dimension
