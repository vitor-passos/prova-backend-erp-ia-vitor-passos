from fastapi import APIRouter

from app.api.v1 import alertas, auth, produtos

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(produtos.router)
router.include_router(alertas.router)
