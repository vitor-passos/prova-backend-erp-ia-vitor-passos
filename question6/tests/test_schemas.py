import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginIn
from app.schemas.produto import ProdutoIn, ProdutoUpdate


def test_produto_valido_aceita_preco_zero_e_normaliza_nome():
    produto = ProdutoIn(nome="  Caderno  ", preco=0, quantidade_em_estoque=3)

    assert produto.nome == "Caderno"
    assert produto.preco == 0
    assert produto.quantidade_em_estoque == 3


@pytest.mark.parametrize(
    "payload",
    [
        {"nome": "1", "preco": 1, "quantidade_em_estoque": 1},
        {"nome": "a", "preco": 1, "quantidade_em_estoque": 1},
        {"nome": "   ", "preco": 1, "quantidade_em_estoque": 1},
        {"nome": None, "preco": 1, "quantidade_em_estoque": 1},
        {"nome": "Caderno", "preco": -1, "quantidade_em_estoque": 1},
        {"nome": "Caderno", "preco": 1, "quantidade_em_estoque": -1},
    ],
)
def test_produto_rejeita_entrada_invalida(payload):
    with pytest.raises(ValidationError):
        ProdutoIn(**payload)


def test_atualizacao_parcial_e_preco_negativo():
    parcial = ProdutoUpdate(nome="Caneta")
    assert parcial.model_dump(exclude_unset=True) == {"nome": "Caneta"}

    with pytest.raises(ValidationError):
        ProdutoUpdate(preco=-2)
    with pytest.raises(ValidationError):
        ProdutoUpdate(nome="12")


def test_login_normaliza_email():
    login = LoginIn(email=" Admin@erp.local ", senha="admin123")
    assert login.email == "admin@erp.local"

    with pytest.raises(ValidationError):
        LoginIn(email="sem-arroba", senha="admin123")
