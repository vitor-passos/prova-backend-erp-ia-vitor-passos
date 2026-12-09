from fastapi.testclient import TestClient

from app.main import app
from app.services.consulta import consultar_contexto


async def test_sucesso_tres_fontes():
    ctx = await consultar_contexto("C1", "SKU-1")

    assert ctx.status == "ok"
    assert ctx.fontes["estoque"].ok is True
    assert ctx.fontes["estoque"].dados["disponivel"] == 12
    assert ctx.fontes["estoque"].tentativas == 1
    assert ctx.fontes["financeiro"].dados["titulos_abertos"] == 2
    assert ctx.fontes["cliente"].dados["status"] == "ativo"


async def test_timeout_estoque_nao_derruba_as_outras():
    ctx = await consultar_contexto("C1", "SKU-1", simular="timeout_estoque")

    assert ctx.status == "parcial"
    assert ctx.fontes["estoque"].ok is False
    assert "timeout" in (ctx.fontes["estoque"].erro or "")
    assert ctx.fontes["estoque"].tentativas == 2
    assert ctx.fontes["financeiro"].ok is True
    assert ctx.fontes["cliente"].ok is True


async def test_retry_recupera_financeiro():
    ctx = await consultar_contexto("C1", "SKU-1", simular="instavel_financeiro")

    assert ctx.status == "ok"
    assert ctx.fontes["financeiro"].ok is True
    assert ctx.fontes["financeiro"].tentativas == 2
    assert ctx.fontes["estoque"].tentativas == 1
    assert ctx.fontes["cliente"].tentativas == 1


def test_endpoint_timeout_cliente_responde_200():
    client = TestClient(app)
    resposta = client.get(
        "/api/v1/contexto-pedido",
        params={
            "cliente_id": "C1",
            "sku": "SKU-1",
            "simular": "timeout_cliente",
        },
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["status"] == "parcial"
    assert corpo["fontes"]["cliente"]["ok"] is False
    assert corpo["fontes"]["estoque"]["ok"] is True
    assert corpo["fontes"]["financeiro"]["ok"] is True
