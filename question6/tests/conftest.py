import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

_banco = Path(tempfile.mkdtemp(prefix="question6-")) / "teste.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_banco}"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ["JWT_SECRET"] = "segredo-de-teste-com-pelo-menos-32-bytes"
os.environ["JWT_EXPIRE_MINUTES"] = "60"
os.environ["ADMIN_EMAIL"] = "admin@erp.local"
os.environ["ADMIN_PASSWORD"] = "admin123"
os.environ["CACHE_TTL_SECONDS"] = "60"
os.environ["ESTOQUE_BAIXO_LIMITE"] = "5"

import fakeredis.aioredis
import pytest
from httpx import ASGITransport, AsyncClient
from app.core.security import hash_senha
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app
from app.models import AlertaEstoque, Produto, Usuario  # noqa: F401
from app.models.usuario import Usuario as UsuarioModel

app.dependency_overrides.clear()


class FilaFalsa:
    def __init__(self) -> None:
        self.jobs: list[tuple[str, tuple]] = []

    async def enqueue_job(self, nome: str, *args, **kwargs) -> None:
        self.jobs.append((nome, args))

    async def close(self) -> None:
        return None


@asynccontextmanager
async def lifespan_teste(aplicacao):
    async with engine.begin() as conexao:
        await conexao.run_sync(Base.metadata.drop_all)
        await conexao.run_sync(Base.metadata.create_all)
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    aplicacao.state.redis = redis
    aplicacao.state.arq = FilaFalsa()
    try:
        yield
    finally:
        await redis.aclose()


@pytest.fixture
async def client():
    async with lifespan_teste(app):
        transporte = ASGITransport(app=app)
        async with AsyncClient(transport=transporte, base_url="http://test") as cliente:
            yield cliente


@pytest.fixture
async def token(client: AsyncClient) -> str:
    async with SessionLocal() as session:
        session.add(UsuarioModel(email="admin@erp.local", senha_hash=hash_senha("admin123")))
        await session.commit()
    resposta = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@erp.local", "senha": "admin123"},
    )
    assert resposta.status_code == 200
    return resposta.json()["access_token"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
