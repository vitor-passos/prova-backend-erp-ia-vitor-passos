from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def validar_nome(valor: str) -> str:
    nome = valor.strip()
    if len(nome) < 2:
        raise ValueError("nome deve ter ao menos 2 caracteres")
    if nome.isdigit():
        raise ValueError("nome não pode ser numérico")
    return nome


class ProdutoIn(BaseModel):
    nome: str
    preco: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    quantidade_em_estoque: int = Field(ge=0)

    @field_validator("nome")
    @classmethod
    def nome_valido(cls, valor: str) -> str:
        return validar_nome(valor)


class ProdutoUpdate(BaseModel):
    nome: str | None = None
    preco: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    quantidade_em_estoque: int | None = Field(default=None, ge=0)

    @field_validator("nome")
    @classmethod
    def nome_valido(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        return validar_nome(valor)


class ProdutoOut(BaseModel):
    id: UUID
    nome: str
    preco: Decimal
    quantidade_em_estoque: int
    data_criacao: datetime
    data_atualizacao: datetime

    model_config = ConfigDict(from_attributes=True)


class PaginaProdutos(BaseModel):
    items: list[ProdutoOut]
    total: int
    page: int
    page_size: int
