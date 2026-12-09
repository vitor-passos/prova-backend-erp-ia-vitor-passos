from typing import Annotated
from uuid import UUID

from arq.connections import ArqRedis
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import ler_usuario_id
from app.db.session import SessionLocal
from app.models.usuario import Usuario

bearer = HTTPBearer(auto_error=False)


async def get_session():
    async with SessionLocal() as session:
        yield session


def get_redis(request: Request) -> Redis:
    return request.app.state.redis


def get_fila(request: Request) -> ArqRedis:
    return request.app.state.arq


async def get_current_user(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Usuario:
    if credenciais is None or credenciais.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="não autenticado")
    usuario_id: UUID | None = ler_usuario_id(credenciais.credentials)
    if usuario_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido")
    usuario = await session.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido")
    return usuario
