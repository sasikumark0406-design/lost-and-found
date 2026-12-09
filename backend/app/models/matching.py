"""Pydantic models for AI matching results and notifications."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.item import ItemResponse


class MatchCategory(str, Enum):
    """Candidate-ranking thresholds (not proof of ownership)."""

    HIGH = "High Potential Match"
    POSSIBLE = "Possible Match"
    LOW = "Low Similarity"


class MatchStatus(str, Enum):
    """Match lifecycle status (verification deferred to Part 3)."""

    PENDING_REVIEW = "pending_review"
    DISMISSED = "dismissed"
    VERIFIED_PART_3 = "verified_part_3"


class MatchComponentScores(BaseModel):
    """Normalized percentage scores (0-100) for each matching signal."""

    image_similarity: float = Field(..., ge=0.0, le=100.0)
    text_similarity: float = Field(..., ge=0.0, le=100.0)
    location_similarity: float = Field(..., ge=0.0, le=100.0)
    time_similarity: float = Field(..., ge=0.0, le=100.0)


class MatchResponse(BaseModel):
    """Full AI match comparison record returned to clients."""

    id: str
    lost_item_id: str
    found_item_id: str
    lost_item: ItemResponse
    found_item: ItemResponse
    overall_score: float = Field(..., ge=0.0, le=100.0)
    component_scores: MatchComponentScores
    match_category: MatchCategory
    match_status: MatchStatus = MatchStatus.PENDING_REVIEW
    explanation: str
    distance_km: Optional[float] = None
    hours_apart: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class MatchListResponse(BaseModel):
    """Response wrapper for matching endpoints."""

    matches: List[MatchResponse]
    total: int
    lost_item_id: Optional[str] = None


class NotificationResponse(BaseModel):
    """User notification generated when a potential match is identified."""

    id: str
    user_id: Optional[str] = None
    item_id: Optional[str] = None
    match_id: Optional[str] = None
    title: str
    message: str
    notification_type: str = "potential_match"
    is_read: bool = False
    created_at: datetime


class NotificationListResponse(BaseModel):
    """List of notifications with unread count."""

    notifications: List[NotificationResponse]
    total: int
    unread_count: int

