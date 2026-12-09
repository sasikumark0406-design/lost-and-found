"""Pydantic models and schemas for items and health diagnostics."""

from datetime import datetime
from enum import Enum
import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class ItemType(str, Enum):
    """Classification of a reported item."""

    LOST = "lost"
    FOUND = "found"


class ItemStatus(str, Enum):
    """Lifecycle status of an item (extensible in Part 3)."""

    OPEN = "open"
    MATCHED = "matched"
    RECOVERED = "recovered"


class ItemCategory(str, Enum):
    """Supported item categories."""

    ELECTRONICS = "electronics"
    DOCUMENTS = "documents"
    ACCESSORIES = "accessories"
    BAGS = "bags"
    KEYS = "keys"
    CLOTHING = "clothing"
    JEWELRY = "jewelry"
    OTHER = "other"


class FutureMatchMetadata(BaseModel):
    """Metadata reflecting AI embedding readiness and match candidate counts."""

    matching_status: str = Field(
        default="embeddings_pending",
        description="Current AI indexing/matching pipeline state.",
    )
    embedding_ready: bool = Field(
        default=False,
        description="Whether semantic text/image embeddings have been generated.",
    )
    image_embedding_ready: bool = Field(
        default=False,
        description="Whether CLIP image embedding is available.",
    )
    text_embedding_ready: bool = Field(
        default=False,
        description="Whether SentenceTransformer text embedding is available.",
    )
    match_candidates_count: int = Field(
        default=0,
        ge=0,
        description="Number of stored match records associated with this item.",
    )


class ItemCreate(BaseModel):
    """Validated input schema for reporting a lost or found item."""

    item_name: str = Field(..., min_length=2, max_length=120)
    category: ItemCategory
    description: str = Field(..., min_length=5, max_length=2000)
    event_date: str = Field(..., description="Date item was lost or found (YYYY-MM-DD).")
    event_time: str = Field(..., description="Time item was lost or found (HH:MM).")
    location: str = Field(..., min_length=2, max_length=200)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    additional_details: Dict[str, Any] = Field(default_factory=dict)
    confidential_details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Private verification clues stored server-side only; never returned publicly.",
    )
    user_id: Optional[str] = Field(default=None, max_length=100)
    reporter_name: Optional[str] = Field(default=None, max_length=100)
    reporter_email: Optional[str] = Field(default=None, max_length=150)

    @field_validator("item_name", "description", "location", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        """Trim surrounding whitespace on text fields."""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("event_date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        """Validate ISO calendar date format YYYY-MM-DD."""
        cleaned = value.strip()
        try:
            datetime.strptime(cleaned, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("Date must be in YYYY-MM-DD format.") from exc
        return cleaned

    @field_validator("event_time")
    @classmethod
    def validate_time(cls, value: str) -> str:
        """Validate 24-hour time format HH:MM or HH:MM:SS."""
        cleaned = value.strip()
        if not re.match(r"^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$", cleaned):
            raise ValueError("Time must be in HH:MM (24-hour) format.")
        return cleaned[:5]

    @field_validator("reporter_email")
    @classmethod
    def validate_optional_email(cls, value: Optional[str]) -> Optional[str]:
        """Validate optional reporter email format."""
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cleaned):
            raise ValueError("Reporter email must be a valid email address.")
        return cleaned


class ItemResponse(BaseModel):
    """Public-safe item representation returned by the API (confidential_details omitted)."""

    id: str
    item_type: ItemType
    status: ItemStatus = ItemStatus.OPEN
    item_name: str
    category: ItemCategory
    description: str
    event_date: str
    event_time: str
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    additional_details: Dict[str, Any] = Field(default_factory=dict)
    user_id: Optional[str] = None
    reporter_name: Optional[str] = None
    reporter_email: Optional[str] = None
    image_url: Optional[str] = None
    image_filename: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    extension_metadata: FutureMatchMetadata = Field(default_factory=FutureMatchMetadata)


class ItemStats(BaseModel):
    """Summary counts across stored items and matches."""

    total: int
    lost_count: int
    found_count: int
    potential_matches_count: int = 0
    recovered_count: int


class ItemsListResponse(BaseModel):
    """List response containing items and aggregate counts."""

    items: List[ItemResponse]
    stats: ItemStats


class HealthResponse(BaseModel):
    """Backend health check payload."""

    status: str
    service: str
    version: str
    phase: str
    storage_mode: str
    supabase_configured: bool
    ai_models: Dict[str, Any]
    timestamp: datetime
    items_count: int
    matches_count: int = 0
