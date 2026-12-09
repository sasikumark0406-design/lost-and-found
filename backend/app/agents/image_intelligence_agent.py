"""Agent 2: Image Intelligence Agent reusing Part 2 CLIP embeddings."""

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from PIL import Image

from app.config import Settings, get_settings
from app.models import AgentEvidenceItem
from app.services.database_service import StoredItemRecord
from app.services.image_embedding_service import (
    ImageEmbeddingService,
    get_image_embedding_service,
)


class ImageIntelligenceAgent:
    """Analyzes visual similarity and image characteristics using Part 2 CLIP."""

    AGENT_NAME = "Image Intelligence Agent"
    ROLE = "Visual Evidence & CLIP Analysis"

    def __init__(
        self,
        image_ai: Optional[ImageEmbeddingService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._image_ai = image_ai or get_image_embedding_service()
        self._settings = settings or get_settings()

    def _describe_local_image(self, image_url: Optional[str], label: str) -> Optional[str]:
        """Inspect basic visual characteristics if stored locally without failing on remote URLs."""
        if not image_url or not image_url.startswith("/uploads/"):
            return None
        filename = image_url.split("/uploads/", 1)[-1]
        local_path = Path(self._settings.upload_path) / filename
        if not local_path.exists():
            return None
        try:
            with Image.open(local_path) as img:
                rgb = img.convert("RGB")
                width, height = rgb.size
                small = rgb.resize((16, 16))
                pixels = list(small.getdata())
                avg_r = sum(p[0] for p in pixels) // len(pixels)
                avg_g = sum(p[1] for p in pixels) // len(pixels)
                avg_b = sum(p[2] for p in pixels) // len(pixels)
                brightness = (avg_r + avg_g + avg_b) / 3.0
                tone = "dark-toned" if brightness < 85 else ("bright-toned" if brightness > 175 else "mid-toned")
                return f"{label} image ({width}x{height}px, {tone} frame)"
        except Exception:
            return None

    def analyze(
        self,
        lost_record: StoredItemRecord,
        found_record: StoredItemRecord,
        precomputed_similarity_pct: Optional[float] = None,
    ) -> AgentEvidenceItem:
        """Analyze lost and found images using existing CLIP embeddings."""
        now = datetime.now(timezone.utc)
        findings: List[str] = []

        has_lost_img = bool(lost_record.item.image_url and lost_record.image_embedding)
        has_found_img = bool(found_record.item.image_url and found_record.image_embedding)

        lost_desc = self._describe_local_image(lost_record.item.image_url, "Lost")
        found_desc = self._describe_local_image(found_record.item.image_url, "Found")
        if lost_desc:
            findings.append(lost_desc)
        if found_desc:
            findings.append(found_desc)

        if not has_lost_img or not has_found_img:
            missing_side = (
                "both reports"
                if (not has_lost_img and not has_found_img)
                else ("lost report" if not has_lost_img else "found report")
            )
            findings.append(f"Visual image embedding unavailable for {missing_side}.")
            return AgentEvidenceItem(
                agent_name=self.AGENT_NAME,
                role=self.ROLE,
                status="completed_partial",
                score_pct=0.0,
                summary=(
                    f"Visual comparison could not be performed because {missing_side} "
                    f"did not include an image."
                ),
                findings=findings,
                timestamp=now,
            )

        if precomputed_similarity_pct is not None:
            score_pct = round(precomputed_similarity_pct, 2)
        else:
            sim_norm = self._image_ai.cosine_similarity(
                lost_record.image_embedding,
                found_record.image_embedding,
            )
            score_pct = round(sim_norm * 100.0, 2)

        if score_pct >= 75.0:
            tier = "strong visual alignment"
        elif score_pct >= 50.0:
            tier = "moderate visual similarity"
        else:
            tier = "weak visual similarity"

        findings.append(f"CLIP cosine similarity measured at {score_pct:.1f}% ({tier}).")
        return AgentEvidenceItem(
            agent_name=self.AGENT_NAME,
            role=self.ROLE,
            status="completed",
            score_pct=score_pct,
            summary=(
                f"CLIP visual analysis indicates {tier} ({score_pct:.1f}%) "
                f"between the lost and found item photographs."
            ),
            findings=findings,
            timestamp=now,
        )

