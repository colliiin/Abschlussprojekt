from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.signals import router as signals_router
from app.api.routes.upload import router as upload_router
from app.api.routes.visualization import router as visualization_router


router = APIRouter()
router.include_router(health_router)
router.include_router(upload_router)
router.include_router(signals_router)
router.include_router(visualization_router)
