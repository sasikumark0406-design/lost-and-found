"""Agent 3: Description Intelligence Agent reusing Part 2 Sentence Transformers."""

from datetime import datetime, timezone
import re
from typing import List, Optional

from app.models import AgentEvidenceItem
from app.services.database_service import StoredItemRecord
from app.services.text_embedding_service import (
    TextEmbeddingService,
    get_text_embedding_service,
)


class DescriptionIntelligenceAgent:
    """Analyzes item names, categories, and descriptions using all-MiniLM-L6-v2."""

    AGENT_NAME = "Description Intelligence Agent"
    ROLE = "Semantic Text & Category Evidence"

    def __init__(self, text_ai: Optional[TextEmbeddingService] = None) -> None:
        self._text_ai = text_ai or get_text_embedding_service()

    @staticmethod
    def _extract_keywords(text: str) -> set[str]:
        tokens = re.findall(r"[a-z0-9]{3,}", text.lower())
        stop = {
            "the",
            "and",
            "with",
            "near",
            "from",
            "that",
            "this",
            "item",
            "lost",
            "found",
            "into",
            "have",
            "has",
            "for",
        }
        return {tok for tok in tokens if tok not in stop}

    def analyze(
        self,
        lost_record: StoredItemRecord,
        found_record: StoredItemRecord,
        precomputed_similarity_pct: Optional[float] = None,
    ) -> AgentEvidenceItem:
        """Compare names, categories, and descriptions using Part 2 SentenceTransformers."""
        now = datetime.now(timezone.utc)
        lost = lost_record.item
        found = found_record.item
        findings: List[str] = []

        if precomputed_similarity_pct is not None:
            score_pct = round(precomputed_similarity_pct, 2)
        else:
            lost_emb = lost_record.text_embedding or self._text_ai.generate_embedding(
                lost.item_name, lost.category.value, lost.description
            )
            found_emb = found_record.text_embedding or self._text_ai.generate_embedding(
                found.item_name, found.category.value, found.description
            )
            score_pct = round(self._text_ai.cosine_similarity(lost_emb, found_emb) * 100.0, 2)

        if lost.category == found.category:
            findings.append(f"Category match confirmed: '{lost.category.value}'.")
        else:
            findings.append(
                f"Category mismatch noted: lost '{lost.category.value}' vs found '{found.category.value}'."
            )

        kw_lost = self._extract_keywords(f"{lost.item_name} {lost.description}")
        kw_found = self._extract_keywords(f"{found.item_name} {found.description}")
        shared = sorted(kw_lost & kw_found)
        if shared:
            findings.append(f"Shared descriptive keywords: {', '.join(shared[:6])}.")
        else:
            findings.append(
                "Few exact keywords overlap; similarity relies on semantic meaning across phrasing."
            )

        tier = (
            "high semantic alignment"
            if score_pct >= 65.0
            else ("moderate semantic overlap" if score_pct >= 40.0 else "low semantic overlap")
        )
        return AgentEvidenceItem(
            agent_name=self.AGENT_NAME,
            role=self.ROLE,
            status="completed",
            score_pct=score_pct,
            summary=(
                f"SentenceTransformer analysis recorded {score_pct:.1f}% semantic similarity "
                f"({tier}) across item name, category, and description."
            ),
            findings=findings,
            timestamp=now,
        )

