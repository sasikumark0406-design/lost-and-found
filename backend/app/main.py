"""FastAPI application entry point for The Lost & Found Detective (Part 2)."""

from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Ensure Hugging Face / Torch caches write to writable /tmp on Vercel Functions
if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"):
    os.environ.setdefault("HF_HOME", "/tmp/hf_cache")
    os.environ.setdefault("TORCH_HOME", "/tmp/torch_cache")

from app.config import get_settings
from app.routes import (
    health_router,
    items_router,
    matching_router,
    notifications_router,
    workflow_router,
)
from app.services import get_image_embedding_service, get_text_embedding_service


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize local upload dir and optionally preload AI models on startup."""
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    if settings.ai_preload_on_startup:
        get_image_embedding_service().load_model()
        get_text_embedding_service().load_model()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Part 2 AI Intelligence & Matching API for The Lost & Found Detective. "
            "Combines CLIP visual embeddings, SentenceTransformer semantic matching, "
            "geographic/time proximity scoring, and Supabase integration."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.mount(
        "/uploads",
        StaticFiles(directory=str(settings.upload_path)),
        name="uploads",
    )

    app.include_router(health_router, prefix="/api")
    app.include_router(items_router, prefix="/api")
    app.include_router(matching_router, prefix="/api")
    app.include_router(notifications_router, prefix="/api")
    app.include_router(workflow_router, prefix="/api")

    return app


app = create_app()
