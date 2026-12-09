from uuid import uuid4

from httpx import AsyncClient

from app.main import app
from app.workers.tasks import alertar_estoque_baixo
from tests.conftest import auth


async def criar(client: AsyncClient, token: str, **dados) -> dict:
    corpo = {"nome": "Caderno", "preco": "15.90", "quantidade_em_estoque": 20, **dados}
    resposta = await client.post("/api/v1/produtos", json=corpo, headers=auth(token))
    assert resposta.status_code == 201
    return resposta.json()


async def test_login_rejeita_senha_errada_e_rota_sem_token(client: AsyncClient, token: str):
    errado = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@erp.local", "senha": "nao-e-a-senha"},
    )
    assert errado.status_code == 401

    sem_token = await client.get("/api/v1/produtos")
    assert sem_token.status_code == 401

    invalido = await client.get("/api/v1/produtos", headers=auth("token-invalido"))
    assert invalido.status_code == 401
    assert token


async def test_crud_validacao_filtro_e_paginacao(client: AsyncClient, token: str):
    cabecalho = auth(token)
    invalido = await client.post(
        "/api/v1/produtos",
        json={"nome": "123", "preco": -1, "quantidade_em_estoque": 1},
        headers=cabecalho,
    )
    assert invalido.status_code == 422

    caderno = await criar(client, token, nome="Caderno", preco="15.90", quantidade_em_estoque=20)
    caneta = await criar(client, token, nome="Caneta azul", preco="3.50", quantidade_em_estoque=4)
    monitor = await criar(client, token, nome="Monitor", preco="899.00", quantidade_em_estoque=8)

    por_nome = await client.get("/api/v1/produtos", params={"nome": "can"}, headers=cabecalho)
    assert por_nome.status_code == 200
    assert [item["nome"] for item in por_nome.json()["items"]] == ["Caneta azul"]

    por_preco = await client.get(
        "/api/v1/produtos",
        params={"preco_min": "10", "preco_max": "20"},
        headers=cabecalho,
    )
    assert [item["id"] for item in por_preco.json()["items"]] == [caderno["id"]]

    baixo = await client.get("/api/v1/produtos", params={"estoque_baixo": True}, headers=cabecalho)
    assert [item["id"] for item in baixo.json()["items"]] == [caneta["id"]]

    pagina = await client.get("/api/v1/produtos", params={"page": 1, "page_size": 2}, headers=cabecalho)
    corpo = pagina.json()
    assert corpo["total"] == 3
    assert corpo["page"] == 1
    assert len(corpo["items"]) == 2

    pagina_grande = await client.get("/api/v1/produtos", params={"page_size": 101}, headers=cabecalho)
    assert pagina_grande.status_code == 422

    vazio = await client.patch(f"/api/v1/produtos/{monitor['id']}", json={}, headers=cabecalho)
    assert vazio.status_code == 400

    nulo = await client.patch(
        f"/api/v1/produtos/{monitor['id']}",
        json={"nome": None},
        headers=cabecalho,
    )
    assert nulo.status_code == 400

    ausente = await client.patch(f"/api/v1/produtos/{uuid4()}", json={"nome": "Outro"}, headers=cabecalho)
    assert ausente.status_code == 404

    removido = await client.delete(f"/api/v1/produtos/{monitor['id']}", headers=cabecalho)
    assert removido.status_code == 204
    depois = await client.get(f"/api/v1/produtos/{monitor['id']}", headers=cabecalho)
    assert depois.status_code == 404
    tambem_ausente = await client.delete(f"/api/v1/produtos/{monitor['id']}", headers=cabecalho)
    assert tambem_ausente.status_code == 404


async def test_cache_e_invalidado_no_patch(client: AsyncClient, token: str):
    cabecalho = auth(token)
    produto = await criar(client, token, quantidade_em_estoque=12)
    url = f"/api/v1/produtos/{produto['id']}"

    primeira = await client.get(url, headers=cabecalho)
    segunda = await client.get(url, headers=cabecalho)
    assert primeira.headers["x-cache"] == "MISS"
    assert segunda.headers["x-cache"] == "HIT"
    assert segunda.json()["nome"] == "Caderno"

    atualizado = await client.patch(url, json={"nome": "Caderno novo"}, headers=cabecalho)
    assert atualizado.status_code == 200
    assert atualizado.json()["nome"] == "Caderno novo"
    assert app.state.arq.jobs == []

    terceira = await client.get(url, headers=cabecalho)
    assert terceira.headers["x-cache"] == "MISS"
    assert terceira.json()["nome"] == "Caderno novo"


async def test_patch_enfileira_alerta_so_quando_cruza_o_limite(client: AsyncClient, token: str):
    cabecalho = auth(token)
    produto = await criar(client, token, quantidade_em_estoque=10)
    url = f"/api/v1/produtos/{produto['id']}"

    ainda_alto = await client.patch(url, json={"quantidade_em_estoque": 8}, headers=cabecalho)
    assert ainda_alto.status_code == 200
    assert app.state.arq.jobs == []

    baixo = await client.patch(url, json={"quantidade_em_estoque": 5}, headers=cabecalho)
    assert baixo.status_code == 200
    assert app.state.arq.jobs == [("alertar_estoque_baixo", (produto["id"],))]

    app.state.arq.jobs.clear()
    ja_baixo = await client.patch(url, json={"quantidade_em_estoque": 2}, headers=cabecalho)
    assert ja_baixo.status_code == 200
    assert app.state.arq.jobs == []


async def test_worker_grava_alerta_e_ignora_estoque_normal(client: AsyncClient, token: str):
    cabecalho = auth(token)
    baixo = await criar(client, token, nome="Caneta", quantidade_em_estoque=2)
    normal = await criar(client, token, nome="Monitor", quantidade_em_estoque=20)

    from app.db.session import SessionLocal

    await alertar_estoque_baixo({"session_factory": SessionLocal}, baixo["id"])
    await alertar_estoque_baixo({"session_factory": SessionLocal}, normal["id"])
    await alertar_estoque_baixo({"session_factory": SessionLocal}, str(uuid4()))

    alertas = await client.get("/api/v1/alertas", headers=cabecalho)
    assert alertas.status_code == 200
    corpos = alertas.json()
    assert len(corpos) == 1
    assert corpos[0]["produto_id"] == baixo["id"]
    assert corpos[0]["quantidade"] == 2


async def test_health_ok_e_falha_de_dependencia(client: AsyncClient, monkeypatch):
    ok = await client.get("/health")
    assert ok.status_code == 200
    assert ok.json() == {"status": "ok", "postgres": "ok", "redis": "ok"}

    class RedisRuim:
        async def ping(self):
            raise ConnectionError("redis fora")

    app.state.redis = RedisRuim()
    redis_fora = await client.get("/health")
    assert redis_fora.status_code == 503
    assert redis_fora.json()["redis"] == "erro"

    class SessaoRuim:
        async def __aenter__(self):
            raise RuntimeError("banco fora")

        async def __aexit__(self, *args):
            return False

    monkeypatch.setattr("app.main.SessionLocal", lambda: SessaoRuim())
    banco_fora = await client.get("/health")
    assert banco_fora.status_code == 503
    assert banco_fora.json()["postgres"] == "erro"
