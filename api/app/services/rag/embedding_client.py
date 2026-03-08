import hashlib
import random
from typing import List

import httpx

from app.core.config import get_settings


class EmbeddingClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if self.settings.openai_api_key:
            try:
                return self._embed_remote(texts)
            except Exception:
                return [self._embed_local(text) for text in texts]
        return [self._embed_local(text) for text in texts]

    def _embed_remote(self, texts: List[str]) -> List[List[float]]:
        payload = {"model": self.settings.embedding_model, "input": texts}
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60) as client:
            resp = client.post(f"{self.settings.openai_base_url}/embeddings", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()["data"]
            return [item["embedding"] for item in data]

    def _embed_local(self, text: str) -> List[float]:
        seed = int(hashlib.md5(text.encode("utf-8", errors="ignore")).hexdigest()[:8], 16)
        rng = random.Random(seed)
        dim = min(384, self.settings.embedding_dim)
        return [rng.uniform(-1, 1) for _ in range(dim)]
