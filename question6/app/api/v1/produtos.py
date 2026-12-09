from decimal import Decimal
from typing import Annotated
from uuid import UUID

from arq.connections import ArqRedis
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_fila, get_redis, get_session
from app.models.usuario import Usuario
from app.schemas.produto import PaginaProdutos, ProdutoIn, ProdutoOut, ProdutoUpdate
from app.services import produtos as servico

router = APIRouter(prefix="/produtos", tags=["produtos"])


@router.get("", response_model=PaginaProdutos)
async def listar(
    session: Annotated[AsyncSession, Depends(get_session)],
    _: Annotated[Usuario, Depends(get_current_user)],
    nome: Annotated[str | None, Query()] = None,
    preco_min: Annotated[Decimal | None, Query(ge=0)] = None,
    preco_max: Annotated[Decimal | None, Query(ge=0)] = None,
    estoque_baixo: Annotated[bool, Query()] = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginaProdutos:
    return await servico.listar_produtos(
        session,
        nome=nome,
        preco_min=preco_min,
        preco_max=preco_max,
        estoque_baixo=estoque_baixo,
        page=page,
        page_size=page_size,
    )


@router.get("/{produto_id}", response_model=ProdutoOut)
async def obter(
    produto_id: UUID,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_session)],
    redis: Annotated[Redis, Depends(get_redis)],
    _: Annotated[Usuario, Depends(get_current_user)],
):
    corpo, em_cache = await servico.ler_produto_cacheado(session, redis, produto_id)
    if corpo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="produto não encontrado")
    if em_cache:
        return Response(content=corpo, media_type="application/json", headers={"X-Cache": "HIT"})
    response.headers["X-Cache"] = "MISS"
    return corpo


@router.post("", response_model=ProdutoOut, status_code=status.HTTP_201_CREATED)
async def criar(
    dados: ProdutoIn,
    session: Annotated[AsyncSession, Depends(get_session)],
    _: Annotated[Usuario, Depends(get_current_user)],
) -> ProdutoOut:
    produto = await servico.criar_produto(session, dados)
    return ProdutoOut.model_validate(produto)


@router.patch("/{produto_id}", response_model=ProdutoOut)
async def atualizar(
    produto_id: UUID,
    dados: ProdutoUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
    redis: Annotated[Redis, Depends(get_redis)],
    fila: Annotated[ArqRedis, Depends(get_fila)],
    _: Annotated[Usuario, Depends(get_current_user)],
) -> ProdutoOut:
    alteracoes = dados.model_dump(exclude_unset=True)
    if not alteracoes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="nenhum campo para atualizar")
    if any(valor is None for valor in alteracoes.values()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="campo não pode ser nulo")
    produto = await servico.buscar_produto(session, produto_id)
    if produto is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="produto não encontrado")
    atualizado = await servico.atualizar_produto(session, redis, fila, produto, dados)
    return ProdutoOut.model_validate(atualizado)


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remover(
    produto_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    redis: Annotated[Redis, Depends(get_redis)],
    _: Annotated[Usuario, Depends(get_current_user)],
) -> Response:
    produto = await servico.buscar_produto(session, produto_id)
    if produto is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="produto não encontrado")
    await servico.remover_produto(session, redis, produto)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
