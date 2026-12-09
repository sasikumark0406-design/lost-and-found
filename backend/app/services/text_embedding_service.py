"""Pretrained Sentence-Transformers text embedding service."""

import threading
from typing import List, Optional

import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import Settings, get_settings


class TextEmbeddingService:
    """Singleton-cached SentenceTransformer model for semantic text similarity."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._model_name = self._settings.text_model_name
        self._lock = threading.Lock()
        self._model: Optional[SentenceTransformer] = None
        self._load_error: Optional[str] = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def status_summary(self) -> dict:
        return {
            "model_name": self._model_name,
            "loaded": self.is_loaded,
            "error": self._load_error,
        }

    def load_model(self) -> None:
        """Load SentenceTransformer model once into memory."""
        if self.is_loaded:
            return
        with self._lock:
            if self.is_loaded:
                return
            try:
                self._model = SentenceTransformer(self._model_name)
                self._load_error = None
            except Exception as exc:
                self._load_error = str(exc)
                raise RuntimeError(
                    f"Failed to load SentenceTransformer '{self._model_name}': {exc}"
                ) from exc

    @staticmethod
    def build_semantic_text(item_name: str, category: str, description: str) -> str:
        """Construct rich semantic representation combining name, category, and description."""
        return (
            f"Item: {item_name.strip()}. "
            f"Category: {category.strip()}. "
            f"Description: {description.strip()}"
        )

    def generate_embedding(self, item_name: str, category: str, description: str) -> List[float]:
        """Generate an L2-normalized semantic embedding vector."""
        self.load_model()
        assert self._model is not None

        text = self.build_semantic_text(item_name, category, description)
        embedding = self._model.encode(text, normalize_embeddings=True)
        vector = np.asarray(embedding, dtype=np.float32)
        norm = float(np.linalg.norm(vector))
        if norm > 0.0:
            vector = vector / norm
        return vector.tolist()

    @staticmethod
    def cosine_similarity(
        emb_a: Optional[List[float]],
        emb_b: Optional[List[float]],
    ) -> float:
        """Compute normalized cosine similarity [0.0, 1.0] between two text embeddings."""
        if not emb_a or not emb_b or len(emb_a) != len(emb_b):
            return 0.0
        vec_a = np.asarray(emb_a, dtype=np.float32)
        vec_b = np.asarray(emb_b, dtype=np.float32)
        norm_a = float(np.linalg.norm(vec_a))
        norm_b = float(np.linalg.norm(vec_b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        raw_cos = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
        return round(max(0.0, min(1.0, raw_cos)), 4)


_text_embedding_service = TextEmbeddingService()


def get_text_embedding_service() -> TextEmbeddingService:
    """Dependency provider for SentenceTransformer text embedding service."""
    return _text_embedding_service

