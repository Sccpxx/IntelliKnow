"""向量化模块：使用 bge-small-zh-v1.5 生成 512 维文本向量"""

import os

from sentence_transformers import SentenceTransformer

from app.config import settings


class Embedder:
    """文本向量化（本地运行，CPU 毫秒级）"""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.embedding_model
        self._model: SentenceTransformer | None = None
        if settings.hf_endpoint:
            os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        embedding = self.model.encode(
            [query], normalize_embeddings=True
        )
        return embedding[0].tolist()
