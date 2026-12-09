"""AI matching engine routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

from app.models import MatchCategory, MatchListResponse
from app.services import (
    DatabaseService,
    MatchingEngineService,
    get_database_service,
    get_matching_engine_service,
)

router = APIRouter(prefix="/matching", tags=["Matching"])


@router.post("/find/{lost_item_id}", response_model=MatchListResponse)
async def find_matches_for_lost_item(
    lost_item_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    matching_engine: MatchingEngineService = Depends(get_matching_engine_service),
) -> MatchListResponse:
    """Run multimodal AI matching for a lost item against all found items."""
    try:
        matches = matching_engine.find_matches_for_lost_item(
            lost_item_id=lost_item_id,
            viewer_user_id=x_user_id,
            viewer_email=x_user_email,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return MatchListResponse(
        matches=matches,
        total=len(matches),
        lost_item_id=lost_item_id,
    )


@router.get("/results/{lost_item_id}", response_model=MatchListResponse)
async def get_match_results(
    lost_item_id: str,
    category: Optional[MatchCategory] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    db_service: DatabaseService = Depends(get_database_service),
) -> MatchListResponse:
    """Retrieve stored AI match results for a specific lost item."""
    if db_service.get_item_record(lost_item_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lost item '{lost_item_id}' not found.",
        )
    matches = db_service.list_matches(
        lost_item_id=lost_item_id,
        category=category,
        viewer_user_id=x_user_id,
        viewer_email=x_user_email,
    )
    return MatchListResponse(
        matches=matches,
        total=len(matches),
        lost_item_id=lost_item_id,
    )


@router.get("/all", response_model=MatchListResponse)
async def get_all_matches(
    category: Optional[MatchCategory] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    db_service: DatabaseService = Depends(get_database_service),
) -> MatchListResponse:
    """Retrieve all stored AI matches across lost and found reports."""
    matches = db_service.list_matches(
        category=category,
        viewer_user_id=x_user_id,
        viewer_email=x_user_email,
    )
    return MatchListResponse(
        matches=matches,
        total=len(matches),
        lost_item_id=None,
    )

