from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_session
from app.models.alerta import AlertaEstoque
from app.models.usuario import Usuario
from app.schemas.alerta import AlertaOut

router = APIRouter(prefix="/alertas", tags=["alertas"])


@router.get("", response_model=list[AlertaOut])
async def listar(
    session: Annotated[AsyncSession, Depends(get_session)],
    _: Annotated[Usuario, Depends(get_current_user)],
) -> list[AlertaOut]:
    resultado = await session.scalars(
        select(AlertaEstoque).order_by(AlertaEstoque.criado_em.desc()).limit(50)
    )
    return [AlertaOut.model_validate(alerta) for alerta in resultado.all()]
