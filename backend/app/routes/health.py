"""Health check API route."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.models import HealthResponse
from app.services import (
    DatabaseService,
    ImageEmbeddingService,
    TextEmbeddingService,
    get_database_service,
    get_image_embedding_service,
    get_text_embedding_service,
)

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def get_health(
    settings: Settings = Depends(get_settings),
    db_service: DatabaseService = Depends(get_database_service),
    image_ai: ImageEmbeddingService = Depends(get_image_embedding_service),
    text_ai: TextEmbeddingService = Depends(get_text_embedding_service),
) -> HealthResponse:
    """Return service health, storage backend status, and AI model status."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        phase="part-3-multi-agent-workflow",
        storage_mode=db_service.storage_mode_label,
        supabase_configured=settings.supabase_configured,
        ai_models={
            "image_model": image_ai.status_summary,
            "text_model": text_ai.status_summary,
            "email_notifications_configured": settings.email_configured,
        },
        timestamp=datetime.now(timezone.utc),
        items_count=db_service.count_items(),
        matches_count=db_service.count_matches(),
    )
