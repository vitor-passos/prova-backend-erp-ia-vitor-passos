from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from app.core.config import settings
from app.core.redis_url import redis_settings_from_url
from app.core.security import ALGORITHM, criar_token, hash_senha, ler_usuario_id, verificar_senha


def test_senha_e_token_validos():
    senha_hash = hash_senha("admin123")
    assert verificar_senha("admin123", senha_hash)
    assert not verificar_senha("outra", senha_hash)

    usuario_id = uuid4()
    assert ler_usuario_id(criar_token(usuario_id)) == usuario_id


def test_token_invalido_expirado_ou_sem_uuid():
    assert ler_usuario_id("nao-e-jwt") is None

    expirado = jwt.encode(
        {"sub": str(uuid4()), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm=ALGORITHM,
    )
    assert ler_usuario_id(expirado) is None

    sem_uuid = jwt.encode({"sub": "admin", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, settings.jwt_secret, algorithm=ALGORITHM)
    assert ler_usuario_id(sem_uuid) is None

    outro_segredo = jwt.encode(
        {"sub": str(uuid4()), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "outro-segredo-com-32-bytes-ou-mais",
        algorithm=ALGORITHM,
    )
    assert ler_usuario_id(outro_segredo) is None


def test_redis_settings_a_partir_da_url():
    configuracao = redis_settings_from_url("redis://:senha@redis:6380/2")

    assert configuracao.host == "redis"
    assert configuracao.port == 6380
    assert configuracao.database == 2
    assert configuracao.password == "senha"

    padrao = redis_settings_from_url("redis://localhost")
    assert padrao.port == 6379
    assert padrao.database == 0
