"""HTTP em volta de responder(). O interpretador continua o mesmo do comando local."""

from fastapi import FastAPI, Query

from .app.agente import responder

app = FastAPI(title="Agente local de consulta")


@app.get("/consulta")
def consulta(pergunta: str = Query(..., description="Pergunta em português sobre produtos")) -> dict:
    return responder(pergunta)
