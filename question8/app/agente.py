from .ferramentas import consultar_estoque
from .interpretador import interpretar


def responder(pergunta: str) -> dict:
    """Pergunta, ação escolhida e o que a ferramenta devolveu. Nada é preenchido se a regra não casar."""
    acao = interpretar(pergunta)
    if acao is None:
        return {
            "pergunta": pergunta,
            "acao": None,
            "erro": "nao_interpretada",
            "resultado": [],
            "resposta": "Não consegui interpretar a pergunta.",
        }

    resultado = consultar_estoque(**acao["argumentos"])
    return {
        "pergunta": pergunta,
        "acao": acao,
        "resultado": resultado,
        "resposta": _descrever(acao["argumentos"], len(resultado)),
    }


def _descrever(argumentos: dict, quantidade: int) -> str:
    if quantidade == 0:
        return "Nenhum produto encontrado."
    palavra = "produto" if quantidade == 1 else "produtos"
    if set(argumentos) == {"quantidade_maxima"}:
        return f"{quantidade} {palavra} com estoque abaixo de {argumentos['quantidade_maxima']}."
    if set(argumentos) == {"nome"}:
        return f"{quantidade} {palavra} com nome contendo '{argumentos['nome']}'."
    if "preco_min" in argumentos or "preco_max" in argumentos:
        return f"{quantidade} {palavra} na faixa de preço informada."
    return f"{quantidade} {palavra} encontrado(s)."
