"""Mocks de estoque, financeiro e cliente. O atraso simula rede; simular força timeout ou falha transitória."""

import asyncio
from typing import Literal

Simulacao = Literal[
    "timeout_estoque",
    "timeout_financeiro",
    "timeout_cliente",
    "instavel_financeiro",
]

ATRASO_PADRAO = 0.15
ATRASO_ACIMA_DO_TIMEOUT = 2.0


class ErroTransitorio(Exception):
    """Falha temporária de uma fonte, elegível a retry."""


async def buscar_estoque(
    sku: str,
    *,
    simular: Simulacao | None = None,
    tentativa: int = 1,
) -> dict:
    del tentativa
    atraso = ATRASO_ACIMA_DO_TIMEOUT if simular == "timeout_estoque" else ATRASO_PADRAO
    await asyncio.sleep(atraso)
    return {"sku": sku, "disponivel": 12, "reservado": 3}


async def buscar_financeiro(
    cliente_id: str,
    *,
    simular: Simulacao | None = None,
    tentativa: int = 1,
) -> dict:
    atraso = ATRASO_ACIMA_DO_TIMEOUT if simular == "timeout_financeiro" else ATRASO_PADRAO
    await asyncio.sleep(atraso)
    if simular == "instavel_financeiro" and tentativa == 1:
        raise ErroTransitorio("financeiro-service indisponivel")
    return {
        "cliente_id": cliente_id,
        "titulos_abertos": 2,
        "valor_em_aberto": 1500.0,
    }


async def buscar_cliente(
    cliente_id: str,
    *,
    simular: Simulacao | None = None,
    tentativa: int = 1,
) -> dict:
    del tentativa
    atraso = ATRASO_ACIMA_DO_TIMEOUT if simular == "timeout_cliente" else ATRASO_PADRAO
    await asyncio.sleep(atraso)
    return {
        "cliente_id": cliente_id,
        "status": "ativo",
        "limite_credito": 10000.0,
    }
