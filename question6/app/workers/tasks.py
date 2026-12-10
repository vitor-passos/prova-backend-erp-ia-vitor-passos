from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.alerta import AlertaEstoque
from app.models.produto import Produto


async def alertar_estoque_baixo(ctx: dict, produto_id: str) -> None:
    session_factory = ctx["session_factory"]
    async with session_factory() as session:
        await _gravar_alerta(session, UUID(produto_id))


async def _gravar_alerta(session: AsyncSession, produto_id: UUID) -> None:
    # Relê o produto: a fila pode atrasar e o estoque já ter voltado ao normal.
    produto = await session.get(Produto, produto_id)
    if produto is None or produto.quantidade_em_estoque > settings.estoque_baixo_limite:
        return
    session.add(AlertaEstoque(produto_id=produto.id, quantidade=produto.quantidade_em_estoque))
    await session.commit()
