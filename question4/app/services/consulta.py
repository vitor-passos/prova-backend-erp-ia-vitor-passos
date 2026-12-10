"""Consulta as três fontes ao mesmo tempo. O timeout é de cada chamada, não do conjunto."""

import asyncio
from collections.abc import Awaitable, Callable

from app.schemas import ContextoPedido, ResultadoFonte
from app.services.fontes import (
    ErroTransitorio,
    Simulacao,
    buscar_cliente,
    buscar_estoque,
    buscar_financeiro,
)

TIMEOUT_PADRAO = 0.4
MAX_TENTATIVAS = 2
BACKOFF_BASE = 0.05

Fabrica = Callable[[int], Awaitable[dict]]


async def executar_com_retry(
    nome: str,
    fabrica: Fabrica,
    *,
    timeout: float = TIMEOUT_PADRAO,
    max_tentativas: int = MAX_TENTATIVAS,
) -> ResultadoFonte:
    """Cada tentativa cria uma corrotina nova: wait_for cancela a anterior."""
    ultimo_erro = "erro desconhecido"
    for tentativa in range(1, max_tentativas + 1):
        try:
            dados = await asyncio.wait_for(fabrica(tentativa), timeout=timeout)
            return ResultadoFonte(ok=True, dados=dados, tentativas=tentativa)
        except TimeoutError:
            ultimo_erro = f"timeout em {nome}-service apos {timeout}s"
        except ErroTransitorio as exc:
            ultimo_erro = str(exc)
        if tentativa < max_tentativas:
            await asyncio.sleep(BACKOFF_BASE * tentativa)
    return ResultadoFonte(ok=False, erro=ultimo_erro, tentativas=max_tentativas)


def _normalizar(resultado: ResultadoFonte | BaseException, nome: str) -> ResultadoFonte:
    if isinstance(resultado, ResultadoFonte):
        return resultado
    return ResultadoFonte(
        ok=False,
        erro=f"{nome}-service: {resultado}",
        tentativas=0,
    )


async def consultar_contexto(
    cliente_id: str,
    sku: str,
    *,
    simular: Simulacao | None = None,
) -> ContextoPedido:
    estoque, financeiro, cliente = await asyncio.gather(
        executar_com_retry(
            "estoque",
            lambda tentativa: buscar_estoque(sku, simular=simular, tentativa=tentativa),
        ),
        executar_com_retry(
            "financeiro",
            lambda tentativa: buscar_financeiro(
                cliente_id, simular=simular, tentativa=tentativa
            ),
        ),
        executar_com_retry(
            "cliente",
            lambda tentativa: buscar_cliente(
                cliente_id, simular=simular, tentativa=tentativa
            ),
        ),
        # Uma exceção que escape do retry vira erro daquela fonte; as outras seguem.
        return_exceptions=True,
    )
    fontes = {
        "estoque": _normalizar(estoque, "estoque"),
        "financeiro": _normalizar(financeiro, "financeiro"),
        "cliente": _normalizar(cliente, "cliente"),
    }
    status = "ok" if all(fonte.ok for fonte in fontes.values()) else "parcial"
    return ContextoPedido(
        status=status,
        cliente_id=cliente_id,
        sku=sku,
        fontes=fontes,
    )
