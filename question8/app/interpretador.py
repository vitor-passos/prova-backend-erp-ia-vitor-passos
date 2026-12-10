"""Regras no lugar de um LLM. Sem correspondência, devolve None em vez de inventar um filtro.

Preço é avaliado antes de estoque: "preço abaixo de 10" também contém "abaixo de".
"""

import re
import unicodedata


def interpretar(pergunta: str) -> dict | None:
    texto = _normalizar(pergunta)
    if not texto:
        return None

    if "preco" in texto:
        return _interpretar_preco(texto)

    estoque = re.search(r"(?:abaixo|menor|menos)\s+de\s+(\d+)", texto)
    if estoque and ("estoque" in texto or "unidade" in texto):
        return _acao(quantidade_maxima=int(estoque.group(1)))

    if "estoque baixo" in texto:
        return _acao(quantidade_maxima=10)

    nome = re.search(r"\bproduto\s+([a-z]+)\b", texto)
    if nome is None:
        nome = re.search(r"\bcontem\s+([a-z]+)\b", texto)
    if nome and nome.group(1) not in {"com", "esta", "estao"}:
        return _acao(nome=nome.group(1))
    return None


def _interpretar_preco(texto: str) -> dict | None:
    entre = re.search(
        r"preco\s+entre\s+(\d+(?:[.,]\d+)?)\s+e\s+(\d+(?:[.,]\d+)?)",
        texto,
    )
    if entre:
        return _acao(preco_min=_numero(entre.group(1)), preco_max=_numero(entre.group(2)))

    acima = re.search(r"preco\s+(?:acima|maior)\s+(?:de|que)\s+(\d+(?:[.,]\d+)?)", texto)
    if acima:
        return _acao(preco_min=_numero(acima.group(1)))

    abaixo = re.search(
        r"preco\s+(?:abaixo|menor|menos)\s+(?:de|que)\s+(\d+(?:[.,]\d+)?)",
        texto,
    )
    if abaixo:
        return _acao(preco_max=_numero(abaixo.group(1)))
    return None


def _acao(**argumentos: float | int | str) -> dict:
    return {"ferramenta": "consultar_estoque", "argumentos": argumentos}


def _numero(valor: str) -> float:
    return float(valor.replace(",", "."))


def _normalizar(texto: str) -> str:
    """Tira acento para a regra de "preço" também aceitar "preco"."""
    texto = texto.strip().lower()
    sem_acento = unicodedata.normalize("NFD", texto)
    return "".join(caractere for caractere in sem_acento if unicodedata.category(caractere) != "Mn")
