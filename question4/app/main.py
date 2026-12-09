from fastapi import FastAPI, Query

from app.schemas import ContextoPedido
from app.services.consulta import consultar_contexto
from app.services.fontes import Simulacao

app = FastAPI(title="Contexto do pedido")


@app.get("/api/v1/contexto-pedido", response_model=ContextoPedido)
async def contexto_pedido(
    cliente_id: str = Query(..., description="Identificador do cliente"),
    sku: str = Query(..., description="SKU consultado no estoque"),
    simular: Simulacao | None = Query(
        None,
        description="Força timeout ou falha transitória de uma fonte",
    ),
) -> ContextoPedido:
    return await consultar_contexto(cliente_id, sku, simular=simular)
