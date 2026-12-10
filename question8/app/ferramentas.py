from .dados import PRODUTOS


def consultar_estoque(
    quantidade_maxima: int | None = None,
    nome: str | None = None,
    preco_min: float | None = None,
    preco_max: float | None = None,
) -> list[dict]:
    """quantidade_maxima é exclusiva ("abaixo de 10" não inclui 10). A faixa de preço é inclusiva."""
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
