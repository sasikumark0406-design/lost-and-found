"""Timestamp proximity matching service."""

from datetime import datetime
import math
from typing import Optional, Tuple


class TimeMatchingService:
    """Computes normalized time proximity [0.0, 1.0] and hours apart."""

    def __init__(self, max_hours: float = 168.0) -> None:
        self.max_hours = max(max_hours, 1.0)

    @staticmethod
    def _parse_datetime(date_str: Optional[str], time_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        clean_date = date_str.strip()
        clean_time = (time_str or "12:00").strip()[:5]
        try:
            return datetime.strptime(f"{clean_date} {clean_time}", "%Y-%m-%d %H:%M")
        except ValueError:
            try:
                return datetime.strptime(clean_date, "%Y-%m-%d")
            except ValueError:
                return None

    def compute_similarity(
        self,
        date_a: Optional[str],
        time_a: Optional[str],
        date_b: Optional[str],
        time_b: Optional[str],
    ) -> Tuple[float, Optional[float]]:
        """Return (normalized_score [0..1], hours_apart or None)."""
        dt_a = self._parse_datetime(date_a, time_a)
        dt_b = self._parse_datetime(date_b, time_b)

        if dt_a is None or dt_b is None:
            return 0.5, None

        hours_apart = round(abs((dt_a - dt_b).total_seconds()) / 3600.0, 2)
        if hours_apart <= 0.5:
            return 1.0, hours_apart

        decay_scale = max(self.max_hours / 3.0, 1.0)
        score = math.exp(-hours_apart / decay_scale)
        return round(max(0.0, min(1.0, score)), 4), hours_apart

