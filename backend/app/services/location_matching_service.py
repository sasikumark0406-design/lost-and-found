"""Geographic location similarity service using Haversine distance."""

import math
import re
from typing import Optional, Tuple


class LocationMatchingService:
    """Computes normalized location similarity [0.0, 1.0] and distance in km."""

    EARTH_RADIUS_KM = 6371.0

    def __init__(self, max_distance_km: float = 15.0) -> None:
        self.max_distance_km = max(max_distance_km, 0.5)

    @classmethod
    def haversine_km(
        cls,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> float:
        """Calculate great-circle distance in kilometers between two coordinates."""
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lambda = math.radians(lon2 - lon1)

        a = (
            math.sin(d_phi / 2.0) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
        )
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
        return round(cls.EARTH_RADIUS_KM * c, 3)

    @staticmethod
    def _tokenize_location(text: Optional[str]) -> set[str]:
        if not text:
            return set()
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        stop_words = {"the", "at", "in", "on", "near", "by", "of", "and", "floor"}
        return {tok for tok in tokens if tok not in stop_words and len(tok) > 1}

    def compute_similarity(
        self,
        loc_a: Optional[str],
        lat_a: Optional[float],
        lon_a: Optional[float],
        loc_b: Optional[str],
        lat_b: Optional[float],
        lon_b: Optional[float],
    ) -> Tuple[float, Optional[float]]:
        """Return (normalized_score [0..1], distance_km or None)."""
        has_coords_a = lat_a is not None and lon_a is not None
        has_coords_b = lat_b is not None and lon_b is not None

        if has_coords_a and has_coords_b:
            distance_km = self.haversine_km(lat_a, lon_a, lat_b, lon_b)
            if distance_km <= 0.05:
                return 1.0, distance_km
            decay_scale = max(self.max_distance_km / 3.0, 0.5)
            score = math.exp(-distance_km / decay_scale)
            return round(max(0.0, min(1.0, score)), 4), distance_km

        # Safe fallback when coordinates are missing on one or both items
        clean_a = (loc_a or "").strip().lower()
        clean_b = (loc_b or "").strip().lower()
        if not clean_a or not clean_b:
            return 0.35, None
        if clean_a == clean_b:
            return 0.90, None

        tokens_a = self._tokenize_location(clean_a)
        tokens_b = self._tokenize_location(clean_b)
        if not tokens_a or not tokens_b:
            return 0.30, None

        overlap = len(tokens_a & tokens_b)
        union = len(tokens_a | tokens_b)
        jaccard = overlap / union if union else 0.0
        # Conservative range [0.20, 0.85] when GPS coordinates are unavailable
        fallback_score = 0.20 + (0.65 * jaccard)
        return round(min(0.85, fallback_score), 4), None

