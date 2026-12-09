"""Pydantic models for Part 3 multi-agent verification & recovery workflows."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.item import ItemResponse
from app.models.matching import MatchResponse


class WorkflowStage(str, Enum):
    """Lifecycle stages orchestrated by the Coordinator Agent."""

    EVIDENCE_COLLECTED = "evidence_collected"
    QUESTIONS_GENERATED = "questions_generated"
    ANSWERS_SUBMITTED = "answers_submitted"
    VERIFIED_RECOMMENDED = "verified_recommended"
    MANUAL_REVIEW_REQUIRED = "manual_review_required"
    VERIFICATION_REJECTED = "verification_rejected"
    RECOVERY_SCHEDULED = "recovery_scheduled"
    RECOVERED = "recovered"


class VerificationRecommendation(str, Enum):
    """AI recommendation outcomes (final handover requires human/admin approval)."""

    PENDING = "pending"
    RECOMMENDED_VERIFIED = "recommended_verified"
    MANUAL_REVIEW = "manual_review"
    INSUFFICIENT_MATCH = "insufficient_match"


class AgentEvidenceItem(BaseModel):
    """Structured analysis returned by a specialized agent."""

    agent_name: str
    role: str
    status: str = "completed"
    score_pct: Optional[float] = None
    summary: str
    findings: List[str] = Field(default_factory=list)
    timestamp: datetime


class VerificationQuestion(BaseModel):
    """Verification prompt generated without revealing confidential answers."""

    question_id: str
    attribute_key: str
    prompt: str
    hint: Optional[str] = None


class VerificationAnswerInput(BaseModel):
    """Claimant's response to a single verification question."""

    question_id: str
    answer: str = Field(..., min_length=1, max_length=500)


class VerificationAnswersRequest(BaseModel):
    """Submission payload containing answers to all verification questions."""

    answers: List[VerificationAnswerInput] = Field(..., min_length=2)


class QuestionEvaluation(BaseModel):
    """Evaluation breakdown for a single verification question (never leaks ground truth)."""

    question_id: str
    attribute_key: str
    similarity_pct: float = Field(..., ge=0.0, le=100.0)
    consistent: bool
    assessment: str


class VerificationEvaluationReport(BaseModel):
    """Aggregated evaluation produced by the Ownership Verification Agent."""

    overall_confidence_pct: float = Field(..., ge=0.0, le=100.0)
    recommendation: VerificationRecommendation
    questions_evaluated: int
    consistent_answers_count: int
    inconsistencies: List[str] = Field(default_factory=list)
    question_breakdown: List[QuestionEvaluation] = Field(default_factory=list)
    explanation: str
    requires_manual_review: bool


class AdminReviewRequest(BaseModel):
    """Manual administrator review decision for uncertain or verified cases."""

    decision: str = Field(..., pattern="^(approve_for_recovery|reject|request_more_info)$")
    notes: Optional[str] = Field(default=None, max_length=1000)


class RecoveryScheduleRequest(BaseModel):
    """Recovery handover coordination payload."""

    pickup_location: str = Field(..., min_length=2, max_length=200)
    pickup_time: str = Field(..., min_length=2, max_length=120)
    instructions: str = Field(..., min_length=5, max_length=1000)
    mark_recovered: bool = False


class VerificationSessionResponse(BaseModel):
    """Complete multi-agent workflow session exposed safely to clients."""

    id: str
    match_id: str
    lost_item_id: str
    found_item_id: str
    lost_item: ItemResponse
    found_item: ItemResponse
    match_summary: Optional[MatchResponse] = None
    workflow_stage: WorkflowStage
    recommendation: VerificationRecommendation
    confidence_score: float = Field(..., ge=0.0, le=100.0)
    agent_evidence: List[AgentEvidenceItem] = Field(default_factory=list)
    questions: List[VerificationQuestion] = Field(default_factory=list)
    submitted_answers: List[VerificationAnswerInput] = Field(default_factory=list)
    evaluation_report: Optional[VerificationEvaluationReport] = None
    admin_decision: Optional[str] = None
    admin_notes: Optional[str] = None
    recovery_details: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class VerificationSessionListResponse(BaseModel):
    """List wrapper for verification & recovery sessions."""

    sessions: List[VerificationSessionResponse]
    total: int

