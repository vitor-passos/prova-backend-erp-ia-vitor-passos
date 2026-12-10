from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from arq.connections import ArqRedis
from redis.asyncio import Redis
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.produto import Produto
from app.schemas.produto import PaginaProdutos, ProdutoIn, ProdutoOut, ProdutoUpdate
from app.services.cache import gravar_produto, invalidar_produto, obter_produto


def _filtro_nome(nome: str) -> str:
    # % e _ são curingas do LIKE; sem isso a busca do usuário viraria padrão.
    escapado = nome.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escapado}%"


def _consulta(nome: str | None, preco_min: Decimal | None, preco_max: Decimal | None, estoque_baixo: bool):
    consulta = select(Produto)
    if nome:
        consulta = consulta.where(Produto.nome.ilike(_filtro_nome(nome), escape="\\"))
    if preco_min is not None:
        consulta = consulta.where(Produto.preco >= preco_min)
    if preco_max is not None:
        consulta = consulta.where(Produto.preco <= preco_max)
    if estoque_baixo:
        consulta = consulta.where(Produto.quantidade_em_estoque <= settings.estoque_baixo_limite)
    return consulta


async def listar_produtos(
    session: AsyncSession,
    *,
    nome: str | None,
    preco_min: Decimal | None,
    preco_max: Decimal | None,
    estoque_baixo: bool,
    page: int,
    page_size: int,
) -> PaginaProdutos:
    consulta = _consulta(nome, preco_min, preco_max, estoque_baixo)
    total = await session.scalar(select(func.count()).select_from(consulta.subquery()))
    resultado = await session.scalars(
        consulta.order_by(Produto.data_criacao.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    items = [ProdutoOut.model_validate(produto) for produto in resultado.all()]
    return PaginaProdutos(items=items, total=total or 0, page=page, page_size=page_size)


async def buscar_produto(session: AsyncSession, produto_id: UUID) -> Produto | None:
    return await session.get(Produto, produto_id)


async def ler_produto_cacheado(
    session: AsyncSession, redis: Redis, produto_id: UUID
) -> tuple[str | ProdutoOut | None, bool]:
    em_cache = await obter_produto(redis, produto_id)
    if em_cache is not None:
        return em_cache, True
    produto = await buscar_produto(session, produto_id)
    if produto is None:
        return None, False
    saida = ProdutoOut.model_validate(produto)
    await gravar_produto(redis, produto_id, saida.model_dump_json())
    return saida, False


async def criar_produto(session: AsyncSession, dados: ProdutoIn) -> Produto:
    produto = Produto(
        nome=dados.nome,
        preco=dados.preco,
        quantidade_em_estoque=dados.quantidade_em_estoque,
    )
    session.add(produto)
    await session.commit()
    await session.refresh(produto)
    return produto


async def atualizar_produto(
    session: AsyncSession,
    redis: Redis,
    fila: ArqRedis,
    produto: Produto,
    dados: ProdutoUpdate,
) -> Produto:
    quantidade_anterior = produto.quantidade_em_estoque
    alteracoes = dados.model_dump(exclude_unset=True)
    for campo, valor in alteracoes.items():
        setattr(produto, campo, valor)
    produto.data_atualizacao = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(produto)
    await invalidar_produto(redis, produto.id)

    # Só avisa na descida: já estava acima do limite e a quantidade nova ficou nele ou abaixo.
    limite = settings.estoque_baixo_limite
    cruzou_limite = (
        "quantidade_em_estoque" in alteracoes
        and quantidade_anterior > limite
        and produto.quantidade_em_estoque <= limite
    )
    if cruzou_limite:
        await fila.enqueue_job("alertar_estoque_baixo", str(produto.id))
    return produto


async def remover_produto(session: AsyncSession, redis: Redis, produto: Produto) -> None:
    produto_id = produto.id
    await session.delete(produto)
    await session.commit()
    await invalidar_produto(redis, produto_id)
