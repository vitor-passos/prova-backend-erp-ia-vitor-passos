from typing import Any, Literal

from pydantic import BaseModel, Field


class ResultadoFonte(BaseModel):
    ok: bool
    dados: dict[str, Any] | None = None
    erro: str | None = None
    tentativas: int = Field(ge=0)


class ContextoPedido(BaseModel):
    status: Literal["ok", "parcial"]
    cliente_id: str
    sku: str
    fontes: dict[str, ResultadoFonte]
