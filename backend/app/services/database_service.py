"""Database & Storage repository with Supabase integration and in-memory fallback."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import threading
from typing import Any, Dict, List, Optional
import uuid

from app.config import Settings, get_settings
from app.models import (
    AgentEvidenceItem,
    FutureMatchMetadata,
    ItemCategory,
    ItemResponse,
    ItemStats,
    ItemStatus,
    ItemType,
    MatchCategory,
    MatchComponentScores,
    MatchResponse,
    MatchStatus,
    NotificationResponse,
    VerificationAnswerInput,
    VerificationEvaluationReport,
    VerificationQuestion,
    VerificationRecommendation,
    VerificationSessionResponse,
    WorkflowStage,
)

try:
    from supabase import Client, create_client
except ImportError:  # pragma: no cover - optional if supabase not installed
    Client = Any  # type: ignore
    create_client = None  # type: ignore


@dataclass
class StoredItemRecord:
    """Internal representation pairing ItemResponse with embeddings and confidential clues."""

    item: ItemResponse
    image_embedding: Optional[List[float]] = None
    text_embedding: Optional[List[float]] = None
    confidential_details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StoredMatchRecord:
    """Internal match record mirroring the Supabase `matches` table."""

    id: str
    lost_item_id: str
    found_item_id: str
    image_similarity: float
    text_similarity: float
    location_similarity: float
    time_similarity: float
    overall_score: float
    match_category: MatchCategory
    explanation: str
    match_status: MatchStatus = MatchStatus.PENDING_REVIEW
    distance_km: Optional[float] = None
    hours_apart: Optional[float] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class StoredVerificationSession:
    """Internal Part 3 verification & recovery session state."""

    id: str
    match_id: str
    lost_item_id: str
    found_item_id: str
    claimant_user_id: Optional[str] = None
    finder_user_id: Optional[str] = None
    workflow_stage: WorkflowStage = WorkflowStage.EVIDENCE_COLLECTED
    recommendation: VerificationRecommendation = VerificationRecommendation.PENDING
    confidence_score: float = 0.0
    agent_evidence: List[AgentEvidenceItem] = field(default_factory=list)
    questions: List[VerificationQuestion] = field(default_factory=list)
    submitted_answers: List[VerificationAnswerInput] = field(default_factory=list)
    evaluation_report: Optional[VerificationEvaluationReport] = None
    admin_decision: Optional[str] = None
    admin_notes: Optional[str] = None
    recovery_details: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def redact_item_for_viewer(
    item: ItemResponse,
    viewer_user_id: Optional[str] = None,
    viewer_email: Optional[str] = None,
) -> ItemResponse:
    """Protect private reporter contact info from unauthorized callers."""
    if not item.reporter_email:
        return item

    is_owner = False
    if viewer_user_id and item.user_id and viewer_user_id == item.user_id:
        is_owner = True
    if viewer_email and item.reporter_email.lower() == viewer_email.strip().lower():
        is_owner = True

    if is_owner:
        return item

    return item.model_copy(update={"reporter_email": None})


class DatabaseService:
    """Unified database & object storage layer (Supabase primary, in-memory fallback)."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._lock = threading.RLock()
        self._supabase: Optional[Client] = None
        self._supabase_error: Optional[str] = None

        self._mem_users: Dict[str, Dict[str, Any]] = {}
        self._mem_items: Dict[str, StoredItemRecord] = {}
        self._mem_matches: Dict[str, StoredMatchRecord] = {}
        self._mem_notifications: Dict[str, NotificationResponse] = {}
        self._mem_sessions: Dict[str, StoredVerificationSession] = {}

        if self._settings.supabase_configured and create_client is not None:
            try:
                self._supabase = create_client(
                    self._settings.supabase_url.strip(),
                    self._settings.supabase_service_role_key.strip(),
                )
            except Exception as exc:
                self._supabase_error = str(exc)
                self._supabase = None

    @property
    def using_supabase(self) -> bool:
        return self._supabase is not None

    @property
    def storage_mode_label(self) -> str:
        if self.using_supabase:
            return "supabase-postgres+storage"
        if self._settings.supabase_configured and self._supabase_error:
            return f"in-memory-fallback (supabase error: {self._supabase_error})"
        return "in-memory-fallback (supabase unconfigured)"

    # ------------------------------------------------------------------
    # Image Storage
    # ------------------------------------------------------------------
    def upload_image(
        self,
        raw_bytes: bytes,
        stored_filename: str,
        content_type: str,
    ) -> str:
        """Upload image to Supabase Storage (or local fallback dir when unconfigured)."""
        if self._supabase is not None:
            bucket = self._settings.supabase_storage_bucket
            storage_path = f"items/{stored_filename}"
            self._supabase.storage.from_(bucket).upload(
                path=storage_path,
                file=raw_bytes,
                file_options={"content-type": content_type, "upsert": "true"},
            )
            return self._supabase.storage.from_(bucket).get_public_url(storage_path)

        self._settings.upload_path.mkdir(parents=True, exist_ok=True)
        destination = self._settings.upload_path / stored_filename
        destination.write_bytes(raw_bytes)
        return f"/uploads/{stored_filename}"

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    def ensure_user(
        self,
        user_id: Optional[str],
        full_name: Optional[str],
        email: Optional[str],
    ) -> Optional[str]:
        """Upsert user record in Supabase/memory if valid UUID & email exist."""
        if not email:
            return user_id

        clean_email = email.strip().lower()
        clean_name = (full_name or clean_email.split("@")[0]).strip()
        resolved_uuid = self._coerce_uuid(user_id)

        if self._supabase is not None:
            existing = (
                self._supabase.table("users")
                .select("id")
                .eq("email", clean_email)
                .limit(1)
                .execute()
            )
            if existing.data:
                return existing.data[0]["id"]
            payload: Dict[str, Any] = {"full_name": clean_name, "email": clean_email}
            if resolved_uuid:
                payload["id"] = resolved_uuid
            inserted = self._supabase.table("users").insert(payload).execute()
            if inserted.data:
                return inserted.data[0]["id"]
            return resolved_uuid

        with self._lock:
            for existing_id, record in self._mem_users.items():
                if record["email"] == clean_email:
                    return existing_id
            new_id = resolved_uuid or str(uuid.uuid4())
            self._mem_users[new_id] = {
                "id": new_id,
                "full_name": clean_name,
                "email": clean_email,
                "created_at": datetime.now(timezone.utc),
            }
            return new_id

    @staticmethod
    def _coerce_uuid(value: Optional[str]) -> Optional[str]:
        if not value:
            return None
        try:
            return str(uuid.UUID(value))
        except ValueError:
            return None

    # ------------------------------------------------------------------
    # Items CRUD
    # ------------------------------------------------------------------
    def save_item(
        self,
        item: ItemResponse,
        image_embedding: Optional[List[float]],
        text_embedding: Optional[List[float]],
        confidential_details: Optional[Dict[str, Any]] = None,
    ) -> StoredItemRecord:
        """Persist a new item, embeddings, and confidential verification clues."""
        clean_confidential = dict(confidential_details or {})
        if self._supabase is not None:
            row = {
                "id": item.id,
                "user_id": self._coerce_uuid(item.user_id),
                "item_name": item.item_name,
                "category": item.category.value,
                "description": item.description,
                "item_type": item.item_type.value,
                "image_url": item.image_url,
                "image_filename": item.image_filename,
                "location": item.location,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "item_date": item.event_date,
                "item_time": item.event_time,
                "additional_details": {
                    **item.additional_details,
                    "reporter_name": item.reporter_name,
                    "reporter_email": item.reporter_email,
                },
                "confidential_details": clean_confidential,
                "status": item.status.value,
                "image_embedding": image_embedding,
                "text_embedding": text_embedding,
            }
            self._supabase.table("items").upsert(row).execute()
            return StoredItemRecord(
                item=item,
                image_embedding=image_embedding,
                text_embedding=text_embedding,
                confidential_details=clean_confidential,
            )

        with self._lock:
            record = StoredItemRecord(
                item=item,
                image_embedding=image_embedding,
                text_embedding=text_embedding,
                confidential_details=clean_confidential,
            )
            self._mem_items[item.id] = record
            return record

    def _row_to_stored_item(
        self,
        row: Dict[str, Any],
        match_counts: Optional[Dict[str, int]] = None,
    ) -> StoredItemRecord:
        details = dict(row.get("additional_details") or {})
        reporter_name = details.pop("reporter_name", None)
        reporter_email = details.pop("reporter_email", None)
        confidential = dict(row.get("confidential_details") or {})
        img_emb = row.get("image_embedding")
        txt_emb = row.get("text_embedding")
        item_id = row["id"]
        candidates = (match_counts or {}).get(item_id, 0)

        meta = FutureMatchMetadata(
            matching_status="ai_indexed" if txt_emb else "embeddings_pending",
            embedding_ready=bool(txt_emb),
            image_embedding_ready=bool(img_emb),
            text_embedding_ready=bool(txt_emb),
            match_candidates_count=candidates,
        )

        item = ItemResponse(
            id=item_id,
            item_type=ItemType(row["item_type"]),
            status=ItemStatus(row.get("status", "open")),
            item_name=row["item_name"],
            category=ItemCategory(row["category"]),
            description=row["description"],
            event_date=str(row["item_date"]),
            event_time=str(row["item_time"])[:5],
            location=row["location"],
            latitude=row.get("latitude"),
            longitude=row.get("longitude"),
            additional_details=details,
            user_id=row.get("user_id"),
            reporter_name=reporter_name,
            reporter_email=reporter_email,
            image_url=row.get("image_url"),
            image_filename=row.get("image_filename"),
            created_at=datetime.fromisoformat(str(row["created_at"]).replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(str(row["updated_at"]).replace("Z", "+00:00")),
            extension_metadata=meta,
        )
        return StoredItemRecord(
            item=item,
            image_embedding=img_emb,
            text_embedding=txt_emb,
            confidential_details=confidential,
        )

    def get_item_record(self, item_id: str) -> Optional[StoredItemRecord]:
        """Fetch raw StoredItemRecord (including embeddings & confidential clues) by ID."""
        if self._supabase is not None:
            res = (
                self._supabase.table("items")
                .select("*")
                .eq("id", item_id)
                .limit(1)
                .execute()
            )
            if not res.data:
                return None
            return self._row_to_stored_item(res.data[0])

        with self._lock:
            return self._mem_items.get(item_id)

    def list_item_records(
        self,
        item_type: Optional[ItemType] = None,
        category: Optional[ItemCategory] = None,
        item_status: Optional[ItemStatus] = None,
        search: Optional[str] = None,
    ) -> tuple[List[StoredItemRecord], ItemStats]:
        """Return filtered StoredItemRecord list and aggregate statistics."""
        if self._supabase is not None:
            all_rows = (
                self._supabase.table("items")
                .select("*")
                .order("created_at", desc=True)
                .execute()
                .data
                or []
            )
            matches_rows = (
                self._supabase.table("matches")
                .select("lost_item_id, found_item_id, match_category")
                .execute()
                .data
                or []
            )
            match_counts: Dict[str, int] = {}
            potential_matches = 0
            for m in matches_rows:
                match_counts[m["lost_item_id"]] = match_counts.get(m["lost_item_id"], 0) + 1
                match_counts[m["found_item_id"]] = match_counts.get(m["found_item_id"], 0) + 1
                if m.get("match_category") in (
                    MatchCategory.HIGH.value,
                    MatchCategory.POSSIBLE.value,
                ):
                    potential_matches += 1

            all_records = [self._row_to_stored_item(r, match_counts) for r in all_rows]
        else:
            with self._lock:
                all_records = list(self._mem_items.values())
                potential_matches = sum(
                    1
                    for m in self._mem_matches.values()
                    if m.match_category in (MatchCategory.HIGH, MatchCategory.POSSIBLE)
                )

        filtered = all_records
        if item_type is not None:
            filtered = [r for r in filtered if r.item.item_type == item_type]
        if category is not None:
            filtered = [r for r in filtered if r.item.category == category]
        if item_status is not None:
            filtered = [r for r in filtered if r.item.status == item_status]
        if search:
            term = search.strip().lower()
            filtered = [
                r
                for r in filtered
                if term in r.item.item_name.lower()
                or term in r.item.description.lower()
                or term in r.item.location.lower()
            ]

        filtered.sort(key=lambda r: r.item.created_at, reverse=True)

        stats = ItemStats(
            total=len(all_records),
            lost_count=sum(1 for r in all_records if r.item.item_type == ItemType.LOST),
            found_count=sum(1 for r in all_records if r.item.item_type == ItemType.FOUND),
            potential_matches_count=potential_matches,
            recovered_count=sum(
                1 for r in all_records if r.item.status == ItemStatus.RECOVERED
            ),
        )
        return filtered, stats

    def count_items(self) -> int:
        if self._supabase is not None:
            res = self._supabase.table("items").select("id", count="exact").execute()
            return res.count or len(res.data or [])
        with self._lock:
            return len(self._mem_items)

    def update_item_status(self, item_id: str, new_status: ItemStatus) -> None:
        """Update item lifecycle status (e.g. open, matched, recovered)."""
        if self._supabase is not None:
            self._supabase.table("items").update({"status": new_status.value}).eq(
                "id", item_id
            ).execute()
            return

        with self._lock:
            rec = self._mem_items.get(item_id)
            if rec is None:
                return
            rec.item = rec.item.model_copy(
                update={"status": new_status, "updated_at": datetime.now(timezone.utc)}
            )

    def update_item_match_metadata(self, item_id: str, candidates_count: int) -> None:
        """Update item match status & candidate count without overwriting RECOVERED items."""
        if self._supabase is not None:
            current = self.get_item_record(item_id)
            if current and current.item.status == ItemStatus.RECOVERED:
                return
            new_status = ItemStatus.MATCHED if candidates_count > 0 else ItemStatus.OPEN
            self._supabase.table("items").update({"status": new_status.value}).eq(
                "id", item_id
            ).execute()
            return

        with self._lock:
            rec = self._mem_items.get(item_id)
            if rec is None:
                return
            new_status = (
                ItemStatus.RECOVERED
                if rec.item.status == ItemStatus.RECOVERED
                else (ItemStatus.MATCHED if candidates_count > 0 else ItemStatus.OPEN)
            )
            updated_meta = rec.item.extension_metadata.model_copy(
                update={
                    "match_candidates_count": candidates_count,
                    "matching_status": (
                        "matches_found" if candidates_count > 0 else "ai_indexed"
                    ),
                }
            )
            rec.item = rec.item.model_copy(
                update={
                    "status": new_status,
                    "extension_metadata": updated_meta,
                    "updated_at": datetime.now(timezone.utc),
                }
            )

    # ------------------------------------------------------------------
    # Matches CRUD
    # ------------------------------------------------------------------
    def upsert_match(self, record: StoredMatchRecord) -> StoredMatchRecord:
        """Insert or update a match record, avoiding duplicate pairs."""
        if self._supabase is not None:
            payload = {
                "lost_item_id": record.lost_item_id,
                "found_item_id": record.found_item_id,
                "image_similarity": record.image_similarity,
                "text_similarity": record.text_similarity,
                "location_similarity": record.location_similarity,
                "time_similarity": record.time_similarity,
                "overall_score": record.overall_score,
                "match_category": record.match_category.value,
                "explanation": record.explanation,
                "match_status": record.match_status.value,
            }
            res = (
                self._supabase.table("matches")
                .upsert(payload, on_conflict="lost_item_id,found_item_id")
                .execute()
            )
            if res.data:
                row = res.data[0]
                record.id = row["id"]
                record.created_at = datetime.fromisoformat(
                    str(row["created_at"]).replace("Z", "+00:00")
                )
                record.updated_at = datetime.fromisoformat(
                    str(row["updated_at"]).replace("Z", "+00:00")
                )
            return record

        with self._lock:
            for existing in self._mem_matches.values():
                if (
                    existing.lost_item_id == record.lost_item_id
                    and existing.found_item_id == record.found_item_id
                ):
                    existing.image_similarity = record.image_similarity
                    existing.text_similarity = record.text_similarity
                    existing.location_similarity = record.location_similarity
                    existing.time_similarity = record.time_similarity
                    existing.overall_score = record.overall_score
                    existing.match_category = record.match_category
                    existing.explanation = record.explanation
                    existing.distance_km = record.distance_km
                    existing.hours_apart = record.hours_apart
                    existing.updated_at = datetime.now(timezone.utc)
                    return existing

            self._mem_matches[record.id] = record
            return record

    def update_match_status(self, match_id: str, status_value: MatchStatus) -> None:
        if self._supabase is not None:
            self._supabase.table("matches").update(
                {"match_status": status_value.value}
            ).eq("id", match_id).execute()
            return

        with self._lock:
            match = self._mem_matches.get(match_id)
            if match is not None:
                match.match_status = status_value
                match.updated_at = datetime.now(timezone.utc)

    def get_match_by_id(
        self,
        match_id: str,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> Optional[MatchResponse]:
        matches = self.list_matches(
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )
        for m in matches:
            if m.id == match_id:
                return m
        return None

    def list_matches(
        self,
        lost_item_id: Optional[str] = None,
        category: Optional[MatchCategory] = None,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> List[MatchResponse]:
        """Return stored matches joined with their lost and found item records."""
        if self._supabase is not None:
            query = self._supabase.table("matches").select("*").order("overall_score", desc=True)
            if lost_item_id:
                query = query.eq("lost_item_id", lost_item_id)
            if category:
                query = query.eq("match_category", category.value)
            rows = query.execute().data or []
            stored_matches = [
                StoredMatchRecord(
                    id=r["id"],
                    lost_item_id=r["lost_item_id"],
                    found_item_id=r["found_item_id"],
                    image_similarity=r["image_similarity"],
                    text_similarity=r["text_similarity"],
                    location_similarity=r["location_similarity"],
                    time_similarity=r["time_similarity"],
                    overall_score=r["overall_score"],
                    match_category=MatchCategory(r["match_category"]),
                    explanation=r["explanation"],
                    match_status=MatchStatus(r.get("match_status", "pending_review")),
                    created_at=datetime.fromisoformat(str(r["created_at"]).replace("Z", "+00:00")),
                    updated_at=datetime.fromisoformat(str(r["updated_at"]).replace("Z", "+00:00")),
                )
                for r in rows
            ]
        else:
            with self._lock:
                stored_matches = list(self._mem_matches.values())
                if lost_item_id:
                    stored_matches = [
                        m for m in stored_matches if m.lost_item_id == lost_item_id
                    ]
                if category:
                    stored_matches = [m for m in stored_matches if m.match_category == category]
                stored_matches.sort(key=lambda m: m.overall_score, reverse=True)

        responses: List[MatchResponse] = []
        for m in stored_matches:
            lost_rec = self.get_item_record(m.lost_item_id)
            found_rec = self.get_item_record(m.found_item_id)
            if lost_rec is None or found_rec is None:
                continue
            responses.append(
                MatchResponse(
                    id=m.id,
                    lost_item_id=m.lost_item_id,
                    found_item_id=m.found_item_id,
                    lost_item=redact_item_for_viewer(
                        lost_rec.item, viewer_user_id, viewer_email
                    ),
                    found_item=redact_item_for_viewer(
                        found_rec.item, viewer_user_id, viewer_email
                    ),
                    overall_score=m.overall_score,
                    component_scores=MatchComponentScores(
                        image_similarity=m.image_similarity,
                        text_similarity=m.text_similarity,
                        location_similarity=m.location_similarity,
                        time_similarity=m.time_similarity,
                    ),
                    match_category=m.match_category,
                    match_status=m.match_status,
                    explanation=m.explanation,
                    distance_km=m.distance_km,
                    hours_apart=m.hours_apart,
                    created_at=m.created_at,
                    updated_at=m.updated_at,
                )
            )
        return responses

    def count_matches(self) -> int:
        if self._supabase is not None:
            res = self._supabase.table("matches").select("id", count="exact").execute()
            return res.count or len(res.data or [])
        with self._lock:
            return len(self._mem_matches)

    # ------------------------------------------------------------------
    # Part 3 Verification Sessions CRUD
    # ------------------------------------------------------------------
    def save_verification_session(
        self, session: StoredVerificationSession
    ) -> StoredVerificationSession:
        """Upsert a multi-agent verification session by match_id."""
        if self._supabase is not None:
            payload = {
                "id": session.id,
                "match_id": session.match_id,
                "lost_item_id": session.lost_item_id,
                "found_item_id": session.found_item_id,
                "claimant_user_id": self._coerce_uuid(session.claimant_user_id),
                "finder_user_id": self._coerce_uuid(session.finder_user_id),
                "workflow_stage": session.workflow_stage.value,
                "recommendation": session.recommendation.value,
                "confidence_score": session.confidence_score,
                "agent_evidence": [e.model_dump(mode="json") for e in session.agent_evidence],
                "questions": [q.model_dump(mode="json") for q in session.questions],
                "answers": [a.model_dump(mode="json") for a in session.submitted_answers],
                "evaluation_report": (
                    session.evaluation_report.model_dump(mode="json")
                    if session.evaluation_report
                    else {}
                ),
                "admin_decision": session.admin_decision,
                "admin_notes": session.admin_notes,
                "recovery_details": session.recovery_details,
            }
            res = (
                self._supabase.table("verification_sessions")
                .upsert(payload, on_conflict="match_id")
                .execute()
            )
            if res.data:
                row = res.data[0]
                session.id = row["id"]
                session.created_at = datetime.fromisoformat(
                    str(row["created_at"]).replace("Z", "+00:00")
                )
                session.updated_at = datetime.fromisoformat(
                    str(row["updated_at"]).replace("Z", "+00:00")
                )
            return session

        with self._lock:
            for existing in self._mem_sessions.values():
                if existing.match_id == session.match_id and existing.id != session.id:
                    session.id = existing.id
                    session.created_at = existing.created_at
                    break
            session.updated_at = datetime.now(timezone.utc)
            self._mem_sessions[session.id] = session
            return session

    def _row_to_stored_session(self, r: Dict[str, Any]) -> StoredVerificationSession:
        eval_raw = r.get("evaluation_report") or {}
        eval_report = (
            VerificationEvaluationReport(**eval_raw) if eval_raw else None
        )
        return StoredVerificationSession(
            id=r["id"],
            match_id=r["match_id"],
            lost_item_id=r["lost_item_id"],
            found_item_id=r["found_item_id"],
            claimant_user_id=r.get("claimant_user_id"),
            finder_user_id=r.get("finder_user_id"),
            workflow_stage=WorkflowStage(r["workflow_stage"]),
            recommendation=VerificationRecommendation(r["recommendation"]),
            confidence_score=float(r.get("confidence_score", 0.0)),
            agent_evidence=[AgentEvidenceItem(**e) for e in (r.get("agent_evidence") or [])],
            questions=[VerificationQuestion(**q) for q in (r.get("questions") or [])],
            submitted_answers=[
                VerificationAnswerInput(**a) for a in (r.get("answers") or [])
            ],
            evaluation_report=eval_report,
            admin_decision=r.get("admin_decision"),
            admin_notes=r.get("admin_notes"),
            recovery_details=dict(r.get("recovery_details") or {}),
            created_at=datetime.fromisoformat(str(r["created_at"]).replace("Z", "+00:00")),
            updated_at=datetime.fromisoformat(str(r["updated_at"]).replace("Z", "+00:00")),
        )

    def get_verification_session(
        self, session_id: str
    ) -> Optional[StoredVerificationSession]:
        if self._supabase is not None:
            res = (
                self._supabase.table("verification_sessions")
                .select("*")
                .eq("id", session_id)
                .limit(1)
                .execute()
            )
            if not res.data:
                return None
            return self._row_to_stored_session(res.data[0])

        with self._lock:
            return self._mem_sessions.get(session_id)

    def get_verification_session_by_match(
        self, match_id: str
    ) -> Optional[StoredVerificationSession]:
        if self._supabase is not None:
            res = (
                self._supabase.table("verification_sessions")
                .select("*")
                .eq("match_id", match_id)
                .limit(1)
                .execute()
            )
            if not res.data:
                return None
            return self._row_to_stored_session(res.data[0])

        with self._lock:
            for s in self._mem_sessions.values():
                if s.match_id == match_id:
                    return s
            return None

    def list_verification_sessions(self) -> List[StoredVerificationSession]:
        if self._supabase is not None:
            rows = (
                self._supabase.table("verification_sessions")
                .select("*")
                .order("updated_at", desc=True)
                .execute()
                .data
                or []
            )
            return [self._row_to_stored_session(r) for r in rows]

        with self._lock:
            sessions = list(self._mem_sessions.values())
            sessions.sort(key=lambda s: s.updated_at, reverse=True)
            return sessions

    def hydrate_session_response(
        self,
        session: StoredVerificationSession,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> Optional[VerificationSessionResponse]:
        lost_rec = self.get_item_record(session.lost_item_id)
        found_rec = self.get_item_record(session.found_item_id)
        if lost_rec is None or found_rec is None:
            return None

        match_summary = self.get_match_by_id(
            session.match_id,
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )

        return VerificationSessionResponse(
            id=session.id,
            match_id=session.match_id,
            lost_item_id=session.lost_item_id,
            found_item_id=session.found_item_id,
            lost_item=redact_item_for_viewer(lost_rec.item, viewer_user_id, viewer_email),
            found_item=redact_item_for_viewer(found_rec.item, viewer_user_id, viewer_email),
            match_summary=match_summary,
            workflow_stage=session.workflow_stage,
            recommendation=session.recommendation,
            confidence_score=session.confidence_score,
            agent_evidence=session.agent_evidence,
            questions=session.questions,
            submitted_answers=session.submitted_answers,
            evaluation_report=session.evaluation_report,
            admin_decision=session.admin_decision,
            admin_notes=session.admin_notes,
            recovery_details=session.recovery_details,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    # ------------------------------------------------------------------
    # Notifications CRUD
    # ------------------------------------------------------------------
    def create_notification(
        self,
        title: str,
        message: str,
        item_id: Optional[str] = None,
        match_id: Optional[str] = None,
        user_id: Optional[str] = None,
        notification_type: str = "potential_match",
        dedupe_by_match_and_type: bool = True,
    ) -> NotificationResponse:
        """Create an in-app notification without exposing private item details."""
        notif_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        resolved_uid = self._coerce_uuid(user_id)

        if self._supabase is not None:
            if dedupe_by_match_and_type and match_id:
                existing = (
                    self._supabase.table("notifications")
                    .select("*")
                    .eq("match_id", match_id)
                    .eq("notification_type", notification_type)
                    .limit(1)
                    .execute()
                )
                if existing.data:
                    row = existing.data[0]
                    return NotificationResponse(
                        id=row["id"],
                        user_id=row.get("user_id"),
                        item_id=row.get("item_id"),
                        match_id=row.get("match_id"),
                        title=row["title"],
                        message=row["message"],
                        notification_type=row.get("notification_type", notification_type),
                        is_read=row.get("is_read", False),
                        created_at=datetime.fromisoformat(
                            str(row["created_at"]).replace("Z", "+00:00")
                        ),
                    )
            res = (
                self._supabase.table("notifications")
                .insert(
                    {
                        "user_id": resolved_uid,
                        "item_id": item_id,
                        "match_id": match_id,
                        "title": title,
                        "message": message,
                        "notification_type": notification_type,
                    }
                )
                .execute()
            )
            if res.data:
                row = res.data[0]
                return NotificationResponse(
                    id=row["id"],
                    user_id=row.get("user_id"),
                    item_id=row.get("item_id"),
                    match_id=row.get("match_id"),
                    title=row["title"],
                    message=row["message"],
                    notification_type=row.get("notification_type", notification_type),
                    is_read=row.get("is_read", False),
                    created_at=datetime.fromisoformat(
                        str(row["created_at"]).replace("Z", "+00:00")
                    ),
                )

        with self._lock:
            if dedupe_by_match_and_type and match_id:
                for existing in self._mem_notifications.values():
                    if (
                        existing.match_id == match_id
                        and existing.notification_type == notification_type
                    ):
                        existing.title = title
                        existing.message = message
                        return existing

            notification = NotificationResponse(
                id=notif_id,
                user_id=user_id,
                item_id=item_id,
                match_id=match_id,
                title=title,
                message=message,
                notification_type=notification_type,
                is_read=False,
                created_at=now,
            )
            self._mem_notifications[notif_id] = notification
            return notification

    def list_notifications(
        self,
        user_id: Optional[str] = None,
        unread_only: bool = False,
    ) -> List[NotificationResponse]:
        if self._supabase is not None:
            query = self._supabase.table("notifications").select("*").order("created_at", desc=True)
            resolved_uid = self._coerce_uuid(user_id)
            if resolved_uid:
                query = query.eq("user_id", resolved_uid)
            if unread_only:
                query = query.eq("is_read", False)
            rows = query.execute().data or []
            return [
                NotificationResponse(
                    id=r["id"],
                    user_id=r.get("user_id"),
                    item_id=r.get("item_id"),
                    match_id=r.get("match_id"),
                    title=r["title"],
                    message=r["message"],
                    notification_type=r.get("notification_type", "potential_match"),
                    is_read=r.get("is_read", False),
                    created_at=datetime.fromisoformat(str(r["created_at"]).replace("Z", "+00:00")),
                )
                for r in rows
            ]

        with self._lock:
            items = list(self._mem_notifications.values())
            if user_id:
                items = [n for n in items if n.user_id is None or n.user_id == user_id]
            if unread_only:
                items = [n for n in items if not n.is_read]
            items.sort(key=lambda n: n.created_at, reverse=True)
            return items

    def mark_notification_read(self, notification_id: str) -> Optional[NotificationResponse]:
        if self._supabase is not None:
            res = (
                self._supabase.table("notifications")
                .update({"is_read": True})
                .eq("id", notification_id)
                .execute()
            )
            if not res.data:
                return None
            r = res.data[0]
            return NotificationResponse(
                id=r["id"],
                user_id=r.get("user_id"),
                item_id=r.get("item_id"),
                match_id=r.get("match_id"),
                title=r["title"],
                message=r["message"],
                notification_type=r.get("notification_type", "potential_match"),
                is_read=r.get("is_read", True),
                created_at=datetime.fromisoformat(str(r["created_at"]).replace("Z", "+00:00")),
            )

        with self._lock:
            notif = self._mem_notifications.get(notification_id)
            if notif is None:
                return None
            updated = notif.model_copy(update={"is_read": True})
            self._mem_notifications[notification_id] = updated
            return updated

    def clear_in_memory(self) -> None:
        """Reset all in-memory stores (intended for automated tests)."""
        with self._lock:
            self._mem_users.clear()
            self._mem_items.clear()
            self._mem_matches.clear()
            self._mem_notifications.clear()
            self._mem_sessions.clear()


_database_service = DatabaseService()


def get_database_service() -> DatabaseService:
    """Dependency provider for the database & storage service."""
    return _database_service
