"""Agent 1: Coordinator Agent orchestrating the complete Part 3 recovery workflow."""

from datetime import datetime, timezone
from typing import List, Optional
import uuid

from app.agents.description_intelligence_agent import DescriptionIntelligenceAgent
from app.agents.image_intelligence_agent import ImageIntelligenceAgent
from app.agents.location_time_agent import LocationTimeAgent
from app.agents.notification_agent import NotificationAgent
from app.agents.ownership_verification_agent import OwnershipVerificationAgent
from app.config import Settings, get_settings
from app.models import (
    AgentEvidenceItem,
    ItemStatus,
    MatchStatus,
    VerificationAnswerInput,
    VerificationRecommendation,
    VerificationSessionResponse,
    WorkflowStage,
)
from app.services.database_service import (
    DatabaseService,
    StoredVerificationSession,
    get_database_service,
)


class CoordinatorAgent:
    """Central multi-agent orchestration service coordinating Agents 2-6."""

    AGENT_NAME = "Coordinator Agent"

    def __init__(
        self,
        db_service: Optional[DatabaseService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._db = db_service or get_database_service()
        self._settings = settings or get_settings()
        self._image_agent = ImageIntelligenceAgent(settings=self._settings)
        self._description_agent = DescriptionIntelligenceAgent()
        self._location_time_agent = LocationTimeAgent(settings=self._settings)
        self._verification_agent = OwnershipVerificationAgent(settings=self._settings)
        self._notification_agent = NotificationAgent(
            db_service=self._db, settings=self._settings
        )

    def start_workflow_for_match(
        self,
        match_id: str,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> VerificationSessionResponse:
        """STEP 1-6: Collect specialist evidence, create verification session, generate questions & notify."""
        match = self._db.get_match_by_id(
            match_id,
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )
        if match is None:
            raise LookupError(f"Match '{match_id}' not found.")

        existing = self._db.get_verification_session_by_match(match_id)
        if existing is not None:
            hydrated = self._db.hydrate_session_response(
                existing,
                viewer_user_id=viewer_user_id,
                viewer_email=viewer_email,
            )
            if hydrated is not None:
                return hydrated

        lost_record = self._db.get_item_record(match.lost_item_id)
        found_record = self._db.get_item_record(match.found_item_id)
        if lost_record is None or found_record is None:
            raise LookupError("Associated lost or found item could not be located.")

        # STEP 3 & 4: Dispatch specialized evidence agents
        img_evidence = self._image_agent.analyze(
            lost_record,
            found_record,
            precomputed_similarity_pct=match.component_scores.image_similarity,
        )
        desc_evidence = self._description_agent.analyze(
            lost_record,
            found_record,
            precomputed_similarity_pct=match.component_scores.text_similarity,
        )
        loc_time_evidence = self._location_time_agent.analyze(lost_record, found_record)

        coordinator_log = AgentEvidenceItem(
            agent_name=self.AGENT_NAME,
            role="Workflow Orchestration",
            status="completed",
            score_pct=match.overall_score,
            summary=(
                f"Collected multimodal evidence from Image, Description, and Location/Time agents "
                f"(Part 2 overall match score: {match.overall_score:.1f}%)."
            ),
            findings=[
                "Autonomous ownership confirmation blocked by policy.",
                "Initiating confidential ownership verification questionnaire.",
            ],
            timestamp=datetime.now(timezone.utc),
        )

        # STEP 5 & 6: Generate verification questions (confidential answers stay hidden)
        questions = self._verification_agent.generate_questions(found_record)
        low_similarity = match.overall_score < self._settings.verification_min_match_score
        initial_stage = (
            WorkflowStage.MANUAL_REVIEW_REQUIRED
            if low_similarity
            else WorkflowStage.QUESTIONS_GENERATED
        )
        initial_rec = (
            VerificationRecommendation.MANUAL_REVIEW
            if low_similarity
            else VerificationRecommendation.PENDING
        )

        session = StoredVerificationSession(
            id=str(uuid.uuid4()),
            match_id=match_id,
            lost_item_id=lost_record.item.id,
            found_item_id=found_record.item.id,
            claimant_user_id=viewer_user_id or lost_record.item.user_id,
            finder_user_id=found_record.item.user_id,
            workflow_stage=initial_stage,
            recommendation=initial_rec,
            confidence_score=match.overall_score,
            agent_evidence=[coordinator_log, img_evidence, desc_evidence, loc_time_evidence],
            questions=questions,
        )
        persisted = self._db.save_verification_session(session)

        # Notify both lost-item claimant & found-item reporter (no private info exposed)
        self._notification_agent.notify(
            title=f"Verification Ready: {lost_record.item.item_name}",
            message=(
                f"A multi-agent verification session has been prepared for your lost item report "
                f"({lost_record.item.id}). Please answer the ownership verification questions."
            ),
            item_id=lost_record.item.id,
            match_id=match_id,
            user_id=lost_record.item.user_id,
            recipient_email=lost_record.item.reporter_email,
            notification_type="verification_started_claimant",
            dedupe=True,
        )
        self._notification_agent.notify(
            title=f"Claim Initiated for Found Item ({found_record.item.id})",
            message=(
                f"An ownership verification claim has been initiated against your found item report "
                f"'{found_record.item.item_name}'. No private contact details have been shared."
            ),
            item_id=found_record.item.id,
            match_id=match_id,
            user_id=found_record.item.user_id,
            recipient_email=found_record.item.reporter_email,
            notification_type="verification_started_finder",
            dedupe=True,
        )

        hydrated = self._db.hydrate_session_response(
            persisted,
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )
        assert hydrated is not None
        return hydrated

    def submit_answers(
        self,
        session_id: str,
        answers: List[VerificationAnswerInput],
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> VerificationSessionResponse:
        """STEP 7: Evaluate claimant responses and recommend verification or manual review."""
        session = self._db.get_verification_session(session_id)
        if session is None:
            raise LookupError(f"Verification session '{session_id}' not found.")

        found_record = self._db.get_item_record(session.found_item_id)
        lost_record = self._db.get_item_record(session.lost_item_id)
        if found_record is None or lost_record is None:
            raise LookupError("Associated items no longer exist.")

        report = self._verification_agent.evaluate_responses(
            found_record=found_record,
            questions=session.questions,
            answers=answers,
        )

        if report.recommendation == VerificationRecommendation.RECOMMENDED_VERIFIED:
            new_stage = WorkflowStage.VERIFIED_RECOMMENDED
            notif_title = f"Ownership Recommended Verified: {lost_record.item.item_name}"
            notif_msg = (
                f"Ownership verification answers passed ({report.overall_confidence_pct:.1f}% confidence). "
                f"You may now schedule recovery handover."
            )
        elif report.recommendation == VerificationRecommendation.MANUAL_REVIEW:
            new_stage = WorkflowStage.MANUAL_REVIEW_REQUIRED
            notif_title = f"Manual Review Required: {lost_record.item.item_name}"
            notif_msg = (
                f"Verification confidence was {report.overall_confidence_pct:.1f}%. "
                f"An administrator review has been requested before authorizing recovery."
            )
        else:
            new_stage = WorkflowStage.VERIFICATION_REJECTED
            notif_title = f"Verification Insufficient: {lost_record.item.item_name}"
            notif_msg = (
                f"Submitted answers did not sufficiently match confidential item details "
                f"({report.overall_confidence_pct:.1f}% confidence). Escalated for manual review."
            )

        verification_log = AgentEvidenceItem(
            agent_name=self._verification_agent.AGENT_NAME,
            role=self._verification_agent.ROLE,
            status="completed",
            score_pct=report.overall_confidence_pct,
            summary=report.explanation,
            findings=report.inconsistencies
            or [
                f"{report.consistent_answers_count}/{report.questions_evaluated} verification answers aligned."
            ],
            timestamp=datetime.now(timezone.utc),
        )

        # Replace previous verification log if re-submitted
        filtered_evidence = [
            e for e in session.agent_evidence if e.agent_name != self._verification_agent.AGENT_NAME
        ]
        filtered_evidence.append(verification_log)

        session.submitted_answers = answers
        session.evaluation_report = report
        session.recommendation = report.recommendation
        session.confidence_score = report.overall_confidence_pct
        session.workflow_stage = new_stage
        session.agent_evidence = filtered_evidence

        persisted = self._db.save_verification_session(session)

        self._notification_agent.notify(
            title=notif_title,
            message=notif_msg,
            item_id=lost_record.item.id,
            match_id=session.match_id,
            user_id=lost_record.item.user_id,
            recipient_email=lost_record.item.reporter_email,
            notification_type="verification_result",
        )

        hydrated = self._db.hydrate_session_response(
            persisted,
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )
        assert hydrated is not None
        return hydrated

    def admin_review(
        self,
        session_id: str,
        decision: str,
        notes: Optional[str] = None,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> VerificationSessionResponse:
        """Handle manual administrator review for uncertain or pending handovers."""
        session = self._db.get_verification_session(session_id)
        if session is None:
            raise LookupError(f"Verification session '{session_id}' not found.")

        lost_record = self._db.get_item_record(session.lost_item_id)
        if decision == "approve_for_recovery":
            session.workflow_stage = WorkflowStage.VERIFIED_RECOMMENDED
            session.recommendation = VerificationRecommendation.RECOMMENDED_VERIFIED
            msg = "Administrator approved ownership claim for coordinated recovery."
        elif decision == "reject":
            session.workflow_stage = WorkflowStage.VERIFICATION_REJECTED
            session.recommendation = VerificationRecommendation.INSUFFICIENT_MATCH
            msg = "Administrator rejected ownership claim after manual review."
        else:
            session.workflow_stage = WorkflowStage.QUESTIONS_GENERATED
            msg = "Administrator requested additional verification answers."

        session.admin_decision = decision
        session.admin_notes = notes
        persisted = self._db.save_verification_session(session)

        self._notification_agent.notify(
            title=f"Admin Review Update ({session.lost_item_id})",
            message=f"{msg}{f' Notes: {notes}' if notes else ''}",
            item_id=session.lost_item_id,
            match_id=session.match_id,
            user_id=lost_record.item.user_id if lost_record else None,
            notification_type="admin_review",
        )

        hydrated = self._db.hydrate_session_response(
            persisted,
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )
        assert hydrated is not None
        return hydrated

    def coordinate_recovery(
        self,
        session_id: str,
        pickup_location: str,
        pickup_time: str,
        instructions: str,
        mark_recovered: bool = False,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> VerificationSessionResponse:
        """STEP 8 & 9: Coordinate physical handover and update item recovery status."""
        session = self._db.get_verification_session(session_id)
        if session is None:
            raise LookupError(f"Verification session '{session_id}' not found.")

        if session.workflow_stage not in (
            WorkflowStage.VERIFIED_RECOMMENDED,
            WorkflowStage.RECOVERY_SCHEDULED,
            WorkflowStage.RECOVERED,
        ):
            raise ValueError(
                "Recovery can only be scheduled after verification passes or is approved by an administrator."
            )

        lost_record = self._db.get_item_record(session.lost_item_id)
        found_record = self._db.get_item_record(session.found_item_id)

        session.recovery_details = {
            "pickup_location": pickup_location.strip(),
            "pickup_time": pickup_time.strip(),
            "instructions": instructions.strip(),
            "completed": bool(mark_recovered),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        if mark_recovered:
            session.workflow_stage = WorkflowStage.RECOVERED
            self._db.update_item_status(session.lost_item_id, ItemStatus.RECOVERED)
            self._db.update_item_status(session.found_item_id, ItemStatus.RECOVERED)
            self._db.update_match_status(session.match_id, MatchStatus.VERIFIED_PART_3)
            notif_title = f"Item Recovered: {lost_record.item.item_name if lost_record else session.lost_item_id}"
            notif_msg = (
                f"Recovery completed at {pickup_location}. Both lost and found reports are now marked recovered."
            )
        else:
            session.workflow_stage = WorkflowStage.RECOVERY_SCHEDULED
            notif_title = f"Recovery Scheduled: {lost_record.item.item_name if lost_record else session.lost_item_id}"
            notif_msg = (
                f"Pickup scheduled at {pickup_location} ({pickup_time}). Instructions: {instructions}"
            )

        persisted = self._db.save_verification_session(session)

        self._notification_agent.notify(
            title=notif_title,
            message=notif_msg,
            item_id=session.lost_item_id,
            match_id=session.match_id,
            user_id=lost_record.item.user_id if lost_record else None,
            recipient_email=lost_record.item.reporter_email if lost_record else None,
            notification_type="recovery_update",
        )
        if found_record is not None:
            self._notification_agent.notify(
                title=f"Recovery Update for Found Item ({found_record.item.id})",
                message=notif_msg,
                item_id=found_record.item.id,
                match_id=session.match_id,
                user_id=found_record.item.user_id,
                recipient_email=found_record.item.reporter_email,
                notification_type="recovery_update_finder",
            )

        hydrated = self._db.hydrate_session_response(
            persisted,
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )
        assert hydrated is not None
        return hydrated


_coordinator_agent = CoordinatorAgent()


def get_coordinator_agent() -> CoordinatorAgent:
    """Dependency provider for the Coordinator Agent."""
    return _coordinator_agent

