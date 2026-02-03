"""
API routes aggregation.
"""
from fastapi import APIRouter

from app.api.customers import router as customers_router
from app.api.users import router as users_router
from app.api.materials import router as materials_router
from app.api.templates import router as templates_router
from app.api.tasks import router as tasks_router
from app.api.products import router as products_router
from app.api.configs import router as configs_router
from app.api.upload import router as upload_router

# Create main API router
api_router = APIRouter()

# Include all routers
api_router.include_router(customers_router)
api_router.include_router(users_router)
api_router.include_router(materials_router)
api_router.include_router(templates_router)
api_router.include_router(tasks_router)
api_router.include_router(products_router)
api_router.include_router(configs_router)
api_router.include_router(upload_router)

__all__ = ["api_router"]
