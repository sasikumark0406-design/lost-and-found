"""Item reporting orchestration combining image processing, AI embeddings, and DB storage."""

from datetime import datetime, timezone
import json
from typing import Any, Dict, Optional
import uuid

from fastapi import UploadFile

from app.models import (
    FutureMatchMetadata,
    ItemCategory,
    ItemCreate,
    ItemResponse,
    ItemsListResponse,
    ItemStatus,
    ItemType,
)
from app.services.database_service import (
    DatabaseService,
    get_database_service,
    redact_item_for_viewer,
)
from app.services.image_embedding_service import (
    ImageEmbeddingService,
    get_image_embedding_service,
)
from app.services.image_processing_service import (
    ImageProcessingService,
    get_image_processing_service,
)
from app.services.text_embedding_service import (
    TextEmbeddingService,
    get_text_embedding_service,
)


def parse_additional_details(raw: Optional[str]) -> Dict[str, Any]:
    """Parse optional JSON additional_details form field safely."""
    if not raw or not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {"notes": str(parsed)}
    except json.JSONDecodeError:
        return {"notes": raw.strip()}


class ItemService:
    """Part 2 item service backed by DatabaseService + CLIP & SentenceTransformer embeddings."""

    def __init__(
        self,
        db_service: Optional[DatabaseService] = None,
        image_processor: Optional[ImageProcessingService] = None,
        image_ai: Optional[ImageEmbeddingService] = None,
        text_ai: Optional[TextEmbeddingService] = None,
    ) -> None:
        self._db = db_service or get_database_service()
        self._image_processor = image_processor or get_image_processing_service()
        self._image_ai = image_ai or get_image_embedding_service()
        self._text_ai = text_ai or get_text_embedding_service()

    async def create_item(
        self,
        item_type: ItemType,
        payload: ItemCreate,
        image: Optional[UploadFile] = None,
    ) -> ItemResponse:
        """Validate image, generate CLIP & text embeddings, upload image, and persist item."""
        processed_image = await self._image_processor.process_upload(image)

        image_url: Optional[str] = None
        image_filename: Optional[str] = None
        image_embedding = None

        if processed_image is not None:
            image_url = self._db.upload_image(
                raw_bytes=processed_image.raw_bytes,
                stored_filename=processed_image.stored_filename,
                content_type=processed_image.content_type,
            )
            image_filename = processed_image.original_filename
            image_embedding = self._image_ai.generate_embedding(processed_image.pil_image)

        text_embedding = self._text_ai.generate_embedding(
            item_name=payload.item_name,
            category=payload.category.value,
            description=payload.description,
        )

        resolved_user_id = self._db.ensure_user(
            user_id=payload.user_id,
            full_name=payload.reporter_name,
            email=payload.reporter_email,
        )

        now = datetime.now(timezone.utc)
        item_id = f"{item_type.value[:1].upper()}-{uuid.uuid4().hex[:8].upper()}"

        item = ItemResponse(
            id=item_id,
            item_type=item_type,
            status=ItemStatus.OPEN,
            item_name=payload.item_name,
            category=payload.category,
            description=payload.description,
            event_date=payload.event_date,
            event_time=payload.event_time,
            location=payload.location,
            latitude=payload.latitude,
            longitude=payload.longitude,
            additional_details=payload.additional_details,
            user_id=resolved_user_id or payload.user_id,
            reporter_name=payload.reporter_name,
            reporter_email=payload.reporter_email,
            image_url=image_url,
            image_filename=image_filename,
            created_at=now,
            updated_at=now,
            extension_metadata=FutureMatchMetadata(
                matching_status="ai_indexed",
                embedding_ready=True,
                image_embedding_ready=image_embedding is not None,
                text_embedding_ready=text_embedding is not None,
                match_candidates_count=0,
            ),
        )

        self._db.save_item(
            item=item,
            image_embedding=image_embedding,
            text_embedding=text_embedding,
            confidential_details=payload.confidential_details,
        )
        return item

    def list_items(
        self,
        item_type: Optional[ItemType] = None,
        category: Optional[ItemCategory] = None,
        item_status: Optional[ItemStatus] = None,
        search: Optional[str] = None,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> ItemsListResponse:
        """List items with private field protection applied per viewer."""
        records, stats = self._db.list_item_records(
            item_type=item_type,
            category=category,
            item_status=item_status,
            search=search,
        )
        safe_items = [
            redact_item_for_viewer(r.item, viewer_user_id, viewer_email)
            for r in records
        ]
        return ItemsListResponse(items=safe_items, stats=stats)

    def get_item_by_id(
        self,
        item_id: str,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> Optional[ItemResponse]:
        """Look up a single item and protect private reporter contact details."""
        record = self._db.get_item_record(item_id)
        if record is None:
            return None
        return redact_item_for_viewer(record.item, viewer_user_id, viewer_email)

    def count(self) -> int:
        return self._db.count_items()

    def clear(self) -> None:
        self._db.clear_in_memory()


_item_service = ItemService()


def get_item_service() -> ItemService:
    """Dependency provider for the item service."""
    return _item_service
