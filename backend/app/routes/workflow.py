"""Multi-agent verification and recovery workflow API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.agents import CoordinatorAgent, get_coordinator_agent
from app.models import (
    AdminReviewRequest,
    RecoveryScheduleRequest,
    VerificationAnswersRequest,
    VerificationSessionListResponse,
    VerificationSessionResponse,
)
from app.services import DatabaseService, get_database_service

router = APIRouter(prefix="/workflow", tags=["Multi-Agent Workflow"])


@router.post("/start/{match_id}", response_model=VerificationSessionResponse)
async def start_verification_workflow(
    match_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    coordinator: CoordinatorAgent = Depends(get_coordinator_agent),
) -> VerificationSessionResponse:
    """Coordinator Agent dispatches evidence agents and opens an ownership verification session."""
    try:
        return coordinator.start_workflow_for_match(
            match_id=match_id,
            viewer_user_id=x_user_id,
            viewer_email=x_user_email,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get("/sessions", response_model=VerificationSessionListResponse)
async def list_verification_sessions(
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    db_service: DatabaseService = Depends(get_database_service),
) -> VerificationSessionListResponse:
    """List multi-agent verification and recovery sessions."""
    stored = db_service.list_verification_sessions()
    hydrated = []
    for session in stored:
        item = db_service.hydrate_session_response(
            session,
            viewer_user_id=x_user_id,
            viewer_email=x_user_email,
        )
        if item is not None:
            hydrated.append(item)
    return VerificationSessionListResponse(sessions=hydrated, total=len(hydrated))


@router.get("/sessions/{session_id}", response_model=VerificationSessionResponse)
async def get_verification_session(
    session_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    db_service: DatabaseService = Depends(get_database_service),
) -> VerificationSessionResponse:
    """Retrieve a single multi-agent verification session without confidential answers."""
    session = db_service.get_verification_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification session '{session_id}' not found.",
        )
    hydrated = db_service.hydrate_session_response(
        session,
        viewer_user_id=x_user_id,
        viewer_email=x_user_email,
    )
    if hydrated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated items for this session could not be located.",
        )
    return hydrated


@router.post("/sessions/{session_id}/verify", response_model=VerificationSessionResponse)
async def submit_verification_answers(
    session_id: str,
    body: VerificationAnswersRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    coordinator: CoordinatorAgent = Depends(get_coordinator_agent),
) -> VerificationSessionResponse:
    """Submit claimant responses to the Ownership Verification Agent."""
    try:
        return coordinator.submit_answers(
            session_id=session_id,
            answers=body.answers,
            viewer_user_id=x_user_id,
            viewer_email=x_user_email,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post("/sessions/{session_id}/review", response_model=VerificationSessionResponse)
async def admin_review_session(
    session_id: str,
    body: AdminReviewRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    coordinator: CoordinatorAgent = Depends(get_coordinator_agent),
) -> VerificationSessionResponse:
    """Record manual administrator review decision for uncertain or pending claims."""
    try:
        return coordinator.admin_review(
            session_id=session_id,
            decision=body.decision,
            notes=body.notes,
            viewer_user_id=x_user_id,
            viewer_email=x_user_email,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post("/sessions/{session_id}/recover", response_model=VerificationSessionResponse)
async def coordinate_item_recovery(
    session_id: str,
    body: RecoveryScheduleRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_email: Optional[str] = Header(default=None),
    coordinator: CoordinatorAgent = Depends(get_coordinator_agent),
) -> VerificationSessionResponse:
    """Schedule recovery pickup and optionally mark items as recovered."""
    try:
        return coordinator.coordinate_recovery(
            session_id=session_id,
            pickup_location=body.pickup_location,
            pickup_time=body.pickup_time,
            instructions=body.instructions,
            mark_recovered=body.mark_recovered,
            viewer_user_id=x_user_id,
            viewer_email=x_user_email,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

