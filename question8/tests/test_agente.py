from app.agente import responder


def test_estoque_abaixo_de_10():
    resposta = responder("quais produtos estão com estoque abaixo de 10 unidades?")

    assert resposta["acao"] == {
        "ferramenta": "consultar_estoque",
        "argumentos": {"quantidade_maxima": 10},
    }
    nomes = {produto["nome"] for produto in resposta["resultado"]}
    assert nomes == {"Caneta", "Monitor", "Mouse"}
    assert all(produto["quantidade_em_estoque"] < 10 for produto in resposta["resultado"])
    assert resposta["resposta"] == "3 produtos com estoque abaixo de 10."
    assert "erro" not in resposta


def test_filtro_por_nome():
    resposta = responder("tem produto caderno?")

    assert resposta["acao"]["argumentos"] == {"nome": "caderno"}
    assert [produto["nome"] for produto in resposta["resultado"]] == ["Caderno"]


def test_faixa_de_preco():
    resposta = responder("produtos com preço entre 10 e 20")

    assert resposta["acao"]["argumentos"] == {"preco_min": 10.0, "preco_max": 20.0}
    assert [produto["nome"] for produto in resposta["resultado"]] == ["Caderno"]


def test_pergunta_nao_interpretada():
    resposta = responder("qual o cliente com maior limite de crédito?")

    assert resposta["acao"] is None
    assert resposta["erro"] == "nao_interpretada"
    assert resposta["resultado"] == []
