from app.core.config import settings
from app.core.redis_url import redis_settings_from_url
from app.db.session import SessionLocal, engine
from app.workers.tasks import alertar_estoque_baixo


async def startup(ctx: dict) -> None:
    ctx["session_factory"] = SessionLocal


async def shutdown(ctx: dict) -> None:
    await engine.dispose()


class WorkerSettings:
    """O healthcheck do container chama `arq ... --check`, que lê health_check_key no Redis."""
    functions = [alertar_estoque_baixo]
    redis_settings = redis_settings_from_url(settings.redis_url)
    on_startup = startup
    on_shutdown = shutdown
    health_check_interval = 30
    health_check_key = "arq:queue:health-check"
