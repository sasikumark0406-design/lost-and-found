"""Combined AI matching engine & grounded explanation generator."""

from typing import List, Optional
import uuid

from app.config import Settings, get_settings
from app.models import (
    ItemType,
    MatchCategory,
    MatchResponse,
    MatchStatus,
)
from app.services.database_service import (
    DatabaseService,
    StoredItemRecord,
    StoredMatchRecord,
    get_database_service,
)
from app.services.image_embedding_service import (
    ImageEmbeddingService,
    get_image_embedding_service,
)
from app.services.location_matching_service import LocationMatchingService
from app.services.text_embedding_service import (
    TextEmbeddingService,
    get_text_embedding_service,
)
from app.services.time_matching_service import TimeMatchingService


class MatchingEngineService:
    """Combines Image (40%), Text (30%), Location (20%), and Time (10%) signals."""

    def __init__(
        self,
        db_service: Optional[DatabaseService] = None,
        image_embedding_service: Optional[ImageEmbeddingService] = None,
        text_embedding_service: Optional[TextEmbeddingService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._db = db_service or get_database_service()
        self._image_ai = image_embedding_service or get_image_embedding_service()
        self._text_ai = text_embedding_service or get_text_embedding_service()
        self._location_matcher = LocationMatchingService(
            max_distance_km=self._settings.location_max_distance_km
        )
        self._time_matcher = TimeMatchingService(
            max_hours=self._settings.time_max_hours
        )

    @staticmethod
    def categorize_score(overall_pct: float) -> MatchCategory:
        """Assign candidate-ranking category (never automatic ownership proof)."""
        if overall_pct >= 80.0:
            return MatchCategory.HIGH
        if overall_pct >= 60.0:
            return MatchCategory.POSSIBLE
        return MatchCategory.LOW

    @staticmethod
    def build_explanation(
        lost_record: StoredItemRecord,
        found_record: StoredItemRecord,
        image_pct: float,
        text_pct: float,
        location_pct: float,
        time_pct: float,
        overall_pct: float,
        distance_km: Optional[float],
        hours_apart: Optional[float],
    ) -> str:
        """Generate an explanation strictly consistent with the actual signal scores."""
        lost = lost_record.item
        found = found_record.item
        reasons: List[str] = []
        caveats: List[str] = []

        if lost.category == found.category:
            reasons.append(f"both reports belong to the {lost.category.value} category")

        if text_pct >= 65.0:
            reasons.append(
                f"their descriptions show strong semantic similarity ({text_pct:.0f}%)"
            )
        elif text_pct >= 40.0:
            reasons.append(
                f"their descriptions share partial semantic overlap ({text_pct:.0f}%)"
            )
        else:
            caveats.append(f"text similarity is modest ({text_pct:.0f}%)")

        if lost_record.image_embedding and found_record.image_embedding:
            if image_pct >= 75.0:
                reasons.append(
                    f"CLIP visual analysis found strong image similarity ({image_pct:.0f}%)"
                )
            elif image_pct >= 50.0:
                reasons.append(
                    f"CLIP visual analysis detected moderate visual similarity ({image_pct:.0f}%)"
                )
            else:
                caveats.append(f"visual similarity is low ({image_pct:.0f}%)")
        else:
            caveats.append("one or both reports lack an uploaded image (0% visual score)")

        if location_pct >= 65.0:
            if distance_km is not None:
                reasons.append(
                    f"they were reported within {distance_km:.2f} km of each other ({location_pct:.0f}%)"
                )
            else:
                reasons.append(f"their reported locations align closely ({location_pct:.0f}%)")
        elif distance_km is not None:
            caveats.append(f"the reported locations are {distance_km:.2f} km apart ({location_pct:.0f}%)")

        if time_pct >= 65.0:
            if hours_apart is not None:
                reasons.append(
                    f"they were logged within {hours_apart:.1f} hours of each other ({time_pct:.0f}%)"
                )
            else:
                reasons.append(f"their timestamps fall within a close interval ({time_pct:.0f}%)")
        elif hours_apart is not None:
            caveats.append(f"the reports are {hours_apart:.1f} hours apart ({time_pct:.0f}%)")

        prefix = (
            f"These items scored {overall_pct:.1f}% overall"
            if overall_pct >= 60.0
            else f"These items have a low combined similarity of {overall_pct:.1f}%"
        )

        if reasons and caveats:
            return f"{prefix} because {', '.join(reasons)}; however, {', '.join(caveats)}."
        if reasons:
            return f"{prefix} because {', '.join(reasons)}."
        if caveats:
            return f"{prefix} because {', '.join(caveats)}."
        return f"{prefix} based on combined multimodal feature scoring."

    def score_pair(
        self,
        lost_record: StoredItemRecord,
        found_record: StoredItemRecord,
    ) -> StoredMatchRecord:
        """Compute normalized weighted score for a (lost, found) pair."""
        image_norm = self._image_ai.cosine_similarity(
            lost_record.image_embedding,
            found_record.image_embedding,
        )
        text_norm = self._text_ai.cosine_similarity(
            lost_record.text_embedding,
            found_record.text_embedding,
        )
        location_norm, distance_km = self._location_matcher.compute_similarity(
            lost_record.item.location,
            lost_record.item.latitude,
            lost_record.item.longitude,
            found_record.item.location,
            found_record.item.latitude,
            found_record.item.longitude,
        )
        time_norm, hours_apart = self._time_matcher.compute_similarity(
            lost_record.item.event_date,
            lost_record.item.event_time,
            found_record.item.event_date,
            found_record.item.event_time,
        )

        # Normalize configured weights to guarantee a 0-1 scale even if customized
        w_img = self._settings.match_weight_image
        w_txt = self._settings.match_weight_text
        w_loc = self._settings.match_weight_location
        w_time = self._settings.match_weight_time
        total_w = max(w_img + w_txt + w_loc + w_time, 1e-6)

        overall_norm = (
            (image_norm * w_img)
            + (text_norm * w_txt)
            + (location_norm * w_loc)
            + (time_norm * w_time)
        ) / total_w

        image_pct = round(image_norm * 100.0, 2)
        text_pct = round(text_norm * 100.0, 2)
        location_pct = round(location_norm * 100.0, 2)
        time_pct = round(time_norm * 100.0, 2)
        overall_pct = round(max(0.0, min(100.0, overall_norm * 100.0)), 2)

        category = self.categorize_score(overall_pct)
        explanation = self.build_explanation(
            lost_record=lost_record,
            found_record=found_record,
            image_pct=image_pct,
            text_pct=text_pct,
            location_pct=location_pct,
            time_pct=time_pct,
            overall_pct=overall_pct,
            distance_km=distance_km,
            hours_apart=hours_apart,
        )

        return StoredMatchRecord(
            id=str(uuid.uuid4()),
            lost_item_id=lost_record.item.id,
            found_item_id=found_record.item.id,
            image_similarity=image_pct,
            text_similarity=text_pct,
            location_similarity=location_pct,
            time_similarity=time_pct,
            overall_score=overall_pct,
            match_category=category,
            explanation=explanation,
            match_status=MatchStatus.PENDING_REVIEW,
            distance_km=distance_km,
            hours_apart=hours_apart,
        )

    def find_matches_for_lost_item(
        self,
        lost_item_id: str,
        viewer_user_id: Optional[str] = None,
        viewer_email: Optional[str] = None,
    ) -> List[MatchResponse]:
        """Compare a lost item against all found items, persist matches, and emit notifications."""
        lost_record = self._db.get_item_record(lost_item_id)
        if lost_record is None or lost_record.item.item_type != ItemType.LOST:
            raise LookupError(f"Lost item '{lost_item_id}' not found.")

        found_records, _ = self._db.list_item_records(item_type=ItemType.FOUND)
        potential_count = 0

        for found_record in found_records:
            scored = self.score_pair(lost_record, found_record)
            persisted = self._db.upsert_match(scored)

            if persisted.match_category in (MatchCategory.HIGH, MatchCategory.POSSIBLE):
                potential_count += 1
                self._db.create_notification(
                    title=f"{persisted.match_category.value}: {lost_record.item.item_name}",
                    message=(
                        f"Matched '{lost_record.item.item_name}' with found report "
                        f"'{found_record.item.item_name}' ({persisted.overall_score:.1f}% overall)."
                    ),
                    item_id=lost_record.item.id,
                    match_id=persisted.id,
                    user_id=lost_record.item.user_id,
                    notification_type="potential_match",
                )

        self._db.update_item_match_metadata(lost_item_id, potential_count)

        return self._db.list_matches(
            lost_item_id=lost_item_id,
            viewer_user_id=viewer_user_id,
            viewer_email=viewer_email,
        )

    def scan_matches_for_new_item(self, item_id: str) -> None:
        """Background-safe hook to score a newly reported lost or found item."""
        record = self._db.get_item_record(item_id)
        if record is None:
            return
        if record.item.item_type == ItemType.LOST:
            self.find_matches_for_lost_item(item_id)
            return

        # Found item reported: re-score against all open/existing lost items
        lost_records, _ = self._db.list_item_records(item_type=ItemType.LOST)
        for lost_rec in lost_records:
            self.find_matches_for_lost_item(lost_rec.item.id)


_matching_engine_service = MatchingEngineService()


def get_matching_engine_service() -> MatchingEngineService:
    """Dependency provider for the combined AI matching engine."""
    return _matching_engine_service

