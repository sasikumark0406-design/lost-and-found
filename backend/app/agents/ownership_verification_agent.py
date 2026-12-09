"""Agent 5: Ownership Verification Agent with strict privacy & non-auto-handover safeguards."""

import re
from typing import Dict, List, Optional, Tuple

from app.config import Settings, get_settings
from app.models import (
    ItemCategory,
    QuestionEvaluation,
    VerificationAnswerInput,
    VerificationEvaluationReport,
    VerificationQuestion,
    VerificationRecommendation,
)
from app.services.database_service import StoredItemRecord
from app.services.text_embedding_service import (
    TextEmbeddingService,
    get_text_embedding_service,
)

# Category-driven question templates (never ask for passwords, OTPs, bank details, or PII)
CATEGORY_QUESTION_BANK: Dict[ItemCategory, List[Tuple[str, str]]] = {
    ItemCategory.ACCESSORIES: [
        ("color", "What is the item's primary or approximate colour?"),
        ("distinctive_mark", "What distinctive mark, scratch, or wear pattern is present on it?"),
        ("contents", "What type of non-sensitive cards, items, or accessories were inside or attached?"),
    ],
    ItemCategory.ELECTRONICS: [
        ("brand", "What is the brand or manufacturer of the device?"),
        ("distinctive_mark", "Is there a sticker, engraving, case, or distinctive mark on it?"),
        ("color", "What is the approximate model, finish, or colour?"),
    ],
    ItemCategory.BAGS: [
        ("color", "What is the primary colour and material of the bag?"),
        ("distinctive_mark", "Describe any keychain, patch, tear, or distinctive pocket detail."),
        ("contents", "What general non-sensitive items were inside the bag?"),
    ],
    ItemCategory.KEYS: [
        ("contents", "How many keys are on the ring and what type of keychain or fob is attached?"),
        ("color", "What is the colour or material of the keychain/carabiner?"),
        ("distinctive_mark", "Is there a tag, charm, or distinctive mark on any key?"),
    ],
    ItemCategory.DOCUMENTS: [
        ("brand", "What type of folder, sleeve, or holder contains the item?"),
        ("color", "What is the colour of the cover or sleeve?"),
        ("distinctive_mark", "Describe a visible sticker, badge clip, or non-sensitive cover detail."),
    ],
    ItemCategory.CLOTHING: [
        ("color", "What is the primary colour or pattern of the garment?"),
        ("brand", "What brand or approximate size is shown on the label?"),
        ("distinctive_mark", "Are there any patches, pins, or distinctive wear marks?"),
    ],
    ItemCategory.JEWELRY: [
        ("color", "What is the primary metal tone, strap colour, or finish?"),
        ("brand", "What brand or style describes the piece?"),
        ("distinctive_mark", "Is there an engraving, clasp detail, or distinctive stone/scratch?"),
    ],
    ItemCategory.OTHER: [
        ("color", "What is its approximate colour or finish?"),
        ("distinctive_mark", "Does it have a sticker, label, or distinctive physical feature?"),
        ("brand", "What brand, material, or approximate size best describes it?"),
    ],
}

COLOR_GROUPS = [
    {"black", "dark", "charcoal", "ebony", "obsidian"},
    {"blue", "navy", "cobalt", "azure", "cyan", "teal"},
    {"red", "crimson", "maroon", "burgundy", "scarlet"},
    {"silver", "grey", "gray", "metallic", "steel", "chrome"},
    {"white", "ivory", "cream", "pearl"},
    {"brown", "tan", "leather", "beige", "khaki"},
    {"green", "olive", "emerald", "sage"},
    {"gold", "yellow", "amber", "brass"},
    {"purple", "violet", "lavender", "pink"},
]


class OwnershipVerificationAgent:
    """Generates category-aware verification questions and evaluates answers safely."""

    AGENT_NAME = "Ownership Verification Agent"
    ROLE = "Confidential Clue Verification"

    def __init__(
        self,
        text_ai: Optional[TextEmbeddingService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._text_ai = text_ai or get_text_embedding_service()
        self._settings = settings or get_settings()

    def generate_questions(
        self,
        found_record: StoredItemRecord,
    ) -> List[VerificationQuestion]:
        """Generate 3 non-leading verification questions without revealing confidential answers."""
        category = found_record.item.category
        base_templates = list(
            CATEGORY_QUESTION_BANK.get(category, CATEGORY_QUESTION_BANK[ItemCategory.OTHER])
        )
        confidential = found_record.confidential_details or {}

        questions: List[VerificationQuestion] = []
        used_keys = set()

        # Prioritize attributes where the finder provided confidential ground truth
        for idx, (attr_key, prompt) in enumerate(base_templates, start=1):
            used_keys.add(attr_key)
            questions.append(
                VerificationQuestion(
                    question_id=f"q_{idx}_{attr_key}",
                    attribute_key=attr_key,
                    prompt=prompt,
                    hint="Provide specific details from memory. Do not include passwords or sensitive IDs.",
                )
            )

        # If the finder added an extra confidential note/key not yet covered, add a 4th question
        extra_keys = [
            k
            for k, v in confidential.items()
            if k not in used_keys and str(v).strip() and k not in {"notes"}
        ]
        if extra_keys:
            extra_key = extra_keys[0]
            questions.append(
                VerificationQuestion(
                    question_id=f"q_{len(questions) + 1}_{extra_key}",
                    attribute_key=extra_key,
                    prompt=f"Can you describe the item's {extra_key.replace('_', ' ')}?",
                    hint="Optional confidential verification check.",
                )
            )

        return questions

    @staticmethod
    def _extract_color_group(text: str) -> Optional[int]:
        tokens = set(re.findall(r"[a-z]+", text.lower()))
        for idx, group in enumerate(COLOR_GROUPS):
            if tokens & group:
                return idx
        return None

    def _resolve_reference_text(
        self,
        attr_key: str,
        found_record: StoredItemRecord,
    ) -> Optional[str]:
        """Retrieve server-side confidential clue (or internal description fallback) without exposing it."""
        confidential = found_record.confidential_details or {}
        if attr_key in confidential and str(confidential[attr_key]).strip():
            return str(confidential[attr_key]).strip()

        # Check combined confidential notes if specific key wasn't split out
        if confidential.get("notes") and str(confidential["notes"]).strip():
            return str(confidential["notes"]).strip()

        # Fallback to found item's internal description + additional notes
        extra_note = found_record.item.additional_details.get("notes", "")
        combined = f"{found_record.item.item_name}. {found_record.item.description} {extra_note}".strip()
        return combined if combined else None

    def _score_answer(
        self,
        attr_key: str,
        claimant_answer: str,
        reference_text: Optional[str],
    ) -> Tuple[float, bool, str]:
        """Compare claimant answer to server-side reference using SentenceTransformer + color/token rules."""
        answer_clean = claimant_answer.strip()
        if not answer_clean:
            return 0.0, False, "No answer was provided for this question."

        if not reference_text:
            return 50.0, False, (
                "No confidential clue was recorded by the finder for this attribute; "
                "requires manual review."
            )

        # Explicit color contradiction guard when evaluating color attributes
        if attr_key == "color":
            ans_group = self._extract_color_group(answer_clean)
            ref_group = self._extract_color_group(reference_text)
            if ans_group is not None and ref_group is not None and ans_group != ref_group:
                return 18.0, False, (
                    "Reported colour appears inconsistent with the found item record."
                )
            if ans_group is not None and ans_group == ref_group:
                return 92.0, True, "Colour description aligns with the found item record."

        # Semantic similarity via pretrained all-MiniLM-L6-v2
        emb_ans = self._text_ai.generate_embedding("Claimant answer", attr_key, answer_clean)
        emb_ref = self._text_ai.generate_embedding("Found clue", attr_key, reference_text)
        sem_sim = self._text_ai.cosine_similarity(emb_ans, emb_ref)

        # Exact token overlap boost for brand/serial/distinctive keywords
        ans_tokens = set(re.findall(r"[a-z0-9]{2,}", answer_clean.lower()))
        ref_tokens = set(re.findall(r"[a-z0-9]{2,}", reference_text.lower()))
        token_overlap = (
            len(ans_tokens & ref_tokens) / max(len(ref_tokens), 1)
            if ref_tokens
            else 0.0
        )

        blended = min(1.0, (sem_sim * 0.72) + (min(1.0, token_overlap * 1.5) * 0.28))
        score_pct = round(blended * 100.0, 2)

        if score_pct >= 58.0:
            return score_pct, True, "Response aligns with recorded item details."
        if score_pct >= 40.0:
            return score_pct, False, "Response is partially aligned or ambiguous; manual review advised."
        return score_pct, False, "Response appears inconsistent with recorded item details."

    def evaluate_responses(
        self,
        found_record: StoredItemRecord,
        questions: List[VerificationQuestion],
        answers: List[VerificationAnswerInput],
    ) -> VerificationEvaluationReport:
        """Evaluate multiple claimant responses and recommend (never auto-authorize) outcome."""
        answer_map = {a.question_id: a.answer for a in answers}
        breakdown: List[QuestionEvaluation] = []
        inconsistencies: List[str] = []

        for q in questions:
            claimant_ans = answer_map.get(q.question_id, "")
            reference_text = self._resolve_reference_text(q.attribute_key, found_record)
            sim_pct, consistent, assessment = self._score_answer(
                q.attribute_key, claimant_ans, reference_text
            )
            breakdown.append(
                QuestionEvaluation(
                    question_id=q.question_id,
                    attribute_key=q.attribute_key,
                    similarity_pct=sim_pct,
                    consistent=consistent,
                    assessment=assessment,
                )
            )
            if not consistent:
                inconsistencies.append(f"{q.attribute_key.replace('_', ' ').title()}: {assessment}")

        total_q = max(len(breakdown), 1)
        consistent_count = sum(1 for item in breakdown if item.consistent)
        avg_confidence = round(
            sum(item.similarity_pct for item in breakdown) / total_q,
            2,
        )

        # Security rule: never rely on one answer alone
        has_confidential_clues = bool(found_record.confidential_details)
        pass_threshold = self._settings.verification_pass_threshold
        manual_threshold = self._settings.verification_manual_review_threshold

        if consistent_count >= 2 and avg_confidence >= pass_threshold and has_confidential_clues:
            recommendation = VerificationRecommendation.RECOMMENDED_VERIFIED
            requires_manual = False
            explanation = (
                f"Ownership Verification Agent recommends verification ({avg_confidence:.1f}% confidence, "
                f"{consistent_count}/{total_q} answers consistent). Final handover remains subject to confirmation."
            )
        elif avg_confidence >= manual_threshold or (consistent_count >= 1 and not has_confidential_clues):
            recommendation = VerificationRecommendation.MANUAL_REVIEW
            requires_manual = True
            explanation = (
                f"Uncertain verification result ({avg_confidence:.1f}% confidence, "
                f"{consistent_count}/{total_q} consistent). Escalated for manual administrator review."
            )
        else:
            recommendation = VerificationRecommendation.INSUFFICIENT_MATCH
            requires_manual = True
            explanation = (
                f"Answers did not sufficiently match confidential item details "
                f"({avg_confidence:.1f}% confidence, {consistent_count}/{total_q} consistent)."
            )

        return VerificationEvaluationReport(
            overall_confidence_pct=avg_confidence,
            recommendation=recommendation,
            questions_evaluated=total_q,
            consistent_answers_count=consistent_count,
            inconsistencies=inconsistencies,
            question_breakdown=breakdown,
            explanation=explanation,
            requires_manual_review=requires_manual,
        )

