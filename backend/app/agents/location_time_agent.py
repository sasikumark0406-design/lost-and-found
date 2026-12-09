"""Agent 4: Location and Time Agent reusing Part 2 spatial & temporal services."""

from datetime import datetime, timezone
from typing import List, Optional

from app.config import Settings, get_settings
from app.models import AgentEvidenceItem
from app.services.database_service import StoredItemRecord
from app.services.location_matching_service import LocationMatchingService
from app.services.time_matching_service import TimeMatchingService


class LocationTimeAgent:
    """Evaluates whether lost and found reports are plausibly related in space and time."""

    AGENT_NAME = "Location & Time Agent"
    ROLE = "Spatiotemporal Plausibility Analysis"

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._location = LocationMatchingService(
            max_distance_km=self._settings.location_max_distance_km
        )
        self._time = TimeMatchingService(max_hours=self._settings.time_max_hours)

    def analyze(
        self,
        lost_record: StoredItemRecord,
        found_record: StoredItemRecord,
    ) -> AgentEvidenceItem:
        """Analyze distance in km and timestamp proximity using Part 2 matchers."""
        now = datetime.now(timezone.utc)
        lost = lost_record.item
        found = found_record.item
        findings: List[str] = []

        loc_norm, distance_km = self._location.compute_similarity(
            lost.location,
            lost.latitude,
            lost.longitude,
            found.location,
            found.latitude,
            found.longitude,
        )
        time_norm, hours_apart = self._time.compute_similarity(
            lost.event_date,
            lost.event_time,
            found.event_date,
            found.event_time,
        )

        loc_pct = round(loc_norm * 100.0, 2)
        time_pct = round(time_norm * 100.0, 2)
        combined_spatiotemporal = round((loc_pct * 0.67) + (time_pct * 0.33), 2)

        if distance_km is not None:
            findings.append(
                f"Geographic distance between coordinates: {distance_km:.2f} km (score: {loc_pct:.1f}%)."
            )
        else:
            findings.append(
                f"GPS coordinates unavailable on at least one report; text location score: {loc_pct:.1f}%."
            )

        if hours_apart is not None:
            findings.append(
                f"Time interval between reports: {hours_apart:.1f} hours (score: {time_pct:.1f}%)."
            )
        else:
            findings.append(f"Timestamp comparison defaulted safely (score: {time_pct:.1f}%).")

        plausible = loc_pct >= 50.0 and time_pct >= 40.0
        relation_label = "reasonably related in space and time" if plausible else "weakly correlated in space or time"

        return AgentEvidenceItem(
            agent_name=self.AGENT_NAME,
            role=self.ROLE,
            status="completed",
            score_pct=combined_spatiotemporal,
            summary=(
                f"Reports appear {relation_label} "
                f"(location {loc_pct:.1f}%, time {time_pct:.1f}%)."
            ),
            findings=findings,
            timestamp=now,
        )

