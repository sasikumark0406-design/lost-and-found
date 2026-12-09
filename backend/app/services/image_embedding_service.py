"""Pretrained CLIP image embedding service for visual similarity matching."""

import threading
from typing import List, Optional

import numpy as np
from PIL import Image
import torch
from transformers import CLIPModel, CLIPProcessor

from app.config import Settings, get_settings


class ImageEmbeddingService:
    """Singleton-cached CLIP feature extractor and cosine similarity scorer."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._model_name = self._settings.clip_model_name
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        self._lock = threading.Lock()
        self._model: Optional[CLIPModel] = None
        self._processor: Optional[CLIPProcessor] = None
        self._load_error: Optional[str] = None

    @property
    def is_loaded(self) -> bool:
        return self._model is not None and self._processor is not None

    @property
    def status_summary(self) -> dict:
        return {
            "model_name": self._model_name,
            "loaded": self.is_loaded,
            "device": self._device,
            "error": self._load_error,
        }

    def load_model(self) -> None:
        """Load CLIP model and processor once into memory."""
        if self.is_loaded:
            return
        with self._lock:
            if self.is_loaded:
                return
            try:
                self._processor = CLIPProcessor.from_pretrained(self._model_name)
                self._model = CLIPModel.from_pretrained(self._model_name)
                self._model.to(self._device)
                self._model.eval()
                self._load_error = None
            except Exception as exc:
                self._load_error = str(exc)
                raise RuntimeError(
                    f"Failed to load CLIP model '{self._model_name}': {exc}"
                ) from exc

    def generate_embedding(self, image: Image.Image) -> List[float]:
        """Generate an L2-normalized CLIP embedding vector for an RGB PIL image."""
        self.load_model()
        assert self._processor is not None and self._model is not None

        rgb_image = image.convert("RGB")
        inputs = self._processor(images=rgb_image, return_tensors="pt")
        inputs = {key: value.to(self._device) for key, value in inputs.items()}

        with torch.no_grad():
            outputs = self._model.get_image_features(**inputs)

        if isinstance(outputs, torch.Tensor):
            tensor = outputs
        elif hasattr(outputs, "image_embeds") and outputs.image_embeds is not None:
            tensor = outputs.image_embeds
        elif hasattr(outputs, "pooler_output") and outputs.pooler_output is not None:
            tensor = outputs.pooler_output
        else:
            tensor = outputs[0]

        vector = tensor[0].detach().cpu().numpy().astype(np.float32)
        norm = float(np.linalg.norm(vector))
        if norm > 0.0:
            vector = vector / norm
        return vector.tolist()

    @staticmethod
    def cosine_similarity(
        emb_a: Optional[List[float]],
        emb_b: Optional[List[float]],
    ) -> float:
        """Compute normalized cosine similarity [0.0, 1.0] between two image embeddings."""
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


_image_embedding_service = ImageEmbeddingService()


def get_image_embedding_service() -> ImageEmbeddingService:
    """Dependency provider for CLIP image embedding service."""
    return _image_embedding_service

