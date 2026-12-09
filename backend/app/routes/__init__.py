"""API route modules."""

from app.routes.health import router as health_router
from app.routes.items import router as items_router
from app.routes.matching import router as matching_router
from app.routes.notifications import router as notifications_router
from app.routes.workflow import router as workflow_router

__all__ = [
    "health_router",
    "items_router",
    "matching_router",
    "notifications_router",
    "workflow_router",
]
