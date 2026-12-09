from uuid import UUID

from redis.asyncio import Redis

from app.core.config import settings


def chave_produto(produto_id: UUID) -> str:
    return f"produto:{produto_id}"


async def obter_produto(redis: Redis, produto_id: UUID) -> str | None:
    return await redis.get(chave_produto(produto_id))


async def gravar_produto(redis: Redis, produto_id: UUID, payload: str) -> None:
    await redis.set(chave_produto(produto_id), payload, ex=settings.cache_ttl_seconds)


async def invalidar_produto(redis: Redis, produto_id: UUID) -> None:
    await redis.delete(chave_produto(produto_id))
