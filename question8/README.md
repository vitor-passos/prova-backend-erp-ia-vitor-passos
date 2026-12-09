# Questão 8 — Agente local de consulta

Um módulo determinístico que recebe uma pergunta em português sobre produtos e devolve JSON. Não chama OpenAI, Anthropic nem outro provedor. O interpretador é um conjunto de regras; a ferramenta `consultar_estoque` filtra uma base local no mesmo formato da questão 6 (`nome`, `preco`, `quantidade_em_estoque`).

## Executar

Na raiz do repositório (a pasta que contém `question8`):

```bash
python -m question8 "quais produtos estão com estoque abaixo de 10 unidades?"
```

A pergunta também pode vir pelo stdin:

```bash
echo "produto caderno" | python -m question8
```

Exemplo de saída:

```json
{
  "pergunta": "quais produtos estão com estoque abaixo de 10 unidades?",
  "acao": {
    "ferramenta": "consultar_estoque",
    "argumentos": {"quantidade_maxima": 10}
  },
  "resultado": [
    {"id": "2", "nome": "Caneta", "preco": 3.5, "quantidade_em_estoque": 4},
    {"id": "3", "nome": "Monitor", "preco": 899.0, "quantidade_em_estoque": 8},
    {"id": "5", "nome": "Mouse", "preco": 45.0, "quantidade_em_estoque": 2}
  ],
  "resposta": "3 produtos com estoque abaixo de 10."
}
```

`quantidade_maxima` é exclusiva: "abaixo de 10" não inclui quem tem 10. Preço mínimo e máximo são inclusivos.

Outras frases reconhecidas: `estoque baixo` (limite 10), `produto caderno`, `contém caneta`, `preço entre 10 e 20`, `preço acima de 100`. Frase fora desse conjunto devolve `acao: null` e `erro: "nao_interpretada"`.

## Testar

Na pasta `question8`, com pytest instalado:

```bash
python -m pytest tests -q
```
