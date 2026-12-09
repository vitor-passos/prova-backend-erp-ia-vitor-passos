from .dados import PRODUTOS


def consultar_estoque(
    quantidade_maxima: int | None = None,
    nome: str | None = None,
    preco_min: float | None = None,
    preco_max: float | None = None,
) -> list[dict]:
    """Estoque abaixo de quantidade_maxima é estrito. Preço mínimo e máximo são inclusivos."""
    encontrados = []
    nome_busca = nome.casefold() if nome else None
    for produto in PRODUTOS:
        if quantidade_maxima is not None and produto["quantidade_em_estoque"] >= quantidade_maxima:
            continue
        if nome_busca and nome_busca not in produto["nome"].casefold():
            continue
        if preco_min is not None and produto["preco"] < preco_min:
            continue
        if preco_max is not None and produto["preco"] > preco_max:
            continue
        encontrados.append(dict(produto))
    return encontrados
