from contextlib import asynccontextmanager

from arq import create_pool
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy import text

from app.api.v1.router import router
from app.core.config import settings
from app.core.redis_url import redis_settings_from_url
from app.db.session import SessionLocal

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    app.state.arq = await create_pool(redis_settings_from_url(settings.redis_url))
    yield
    await app.state.arq.close()
    await app.state.redis.aclose()


app = FastAPI(title="Produtos e estoque", lifespan=lifespan)
app.include_router(router)


@app.get("/health", tags=["health"])
async def health():
    postgres = "ok"
    redis_status = "ok"
    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        postgres = "erro"
    try:
        if not await app.state.redis.ping():
            redis_status = "erro"
    except Exception:
        redis_status = "erro"
    corpo = {"status": "ok" if postgres == "ok" and redis_status == "ok" else "erro", "postgres": postgres, "redis": redis_status}
    if corpo["status"] != "ok":
        return JSONResponse(status_code=503, content=corpo)
    return corpo
