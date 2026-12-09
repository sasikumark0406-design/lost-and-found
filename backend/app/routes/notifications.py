"""Notifications routes for potential match alerts."""

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from app.models import NotificationListResponse, NotificationResponse
from app.services import DatabaseService, get_database_service

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=NotificationListResponse)
async def get_notifications(
    unread_only: bool = Query(default=False),
    x_user_id: Optional[str] = Header(default=None),
    db_service: DatabaseService = Depends(get_database_service),
) -> NotificationListResponse:
    """List match notifications for the current session or global feed."""
    notifications = db_service.list_notifications(
        user_id=x_user_id,
        unread_only=unread_only,
    )
    unread_count = sum(1 for n in notifications if not n.is_read)
    return NotificationListResponse(
        notifications=notifications,
        total=len(notifications),
        unread_count=unread_count,
    )


@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_as_read(
    notification_id: str,
    db_service: DatabaseService = Depends(get_database_service),
) -> NotificationResponse:
    """Mark a notification as read."""
    updated = db_service.mark_notification_read(notification_id)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Notification '{notification_id}' not found.",
        )
    return updated

