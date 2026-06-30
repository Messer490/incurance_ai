from __future__ import annotations

import hashlib
import math
import re
from typing import Protocol

from app.config import get_settings


EMBEDDING_DIMENSION = 384
TOKEN_RE = re.compile(r"[\w-]+", re.UNICODE)


class EmbeddingProvider(Protocol):
    provider_name: str
    dimension: int
    model_name: str | None

    def embed(self, text: str) -> list[float]:
        ...


class DeterministicHashEmbeddingProvider:
    """Development placeholder embedding provider.

    This is stable and dependency-light, but it is not production-quality semantic
    embedding. The provider boundary lets us replace it with a real model later.
    """

    provider_name = "deterministic"
    dimension = EMBEDDING_DIMENSION
    model_name = None

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        tokens = TOKEN_RE.findall(text.lower())

        if not tokens:
            tokens = [text.lower()]

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector

        return [value / norm for value in vector]


class SentenceTransformersEmbeddingProvider:
    def __init__(self, *, model_name: str, dimension: int = EMBEDDING_DIMENSION) -> None:
        self.provider_name = "sentence_transformers"
        self.model_name = model_name
        self.dimension = dimension
        self._model = None

    def embed(self, text: str) -> list[float]:
        model = self._load_model()
        embedding = model.encode(text, normalize_embeddings=True)
        vector = [float(value) for value in embedding.tolist()]
        if len(vector) != self.dimension:
            raise ValueError(
                f"Embedding model {self.model_name!r} returned dimension {len(vector)}, "
                f"expected {self.dimension}."
            )

        return vector

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    "sentence-transformers is required for EMBEDDING_PROVIDER=sentence_transformers."
                ) from exc

            self._model = SentenceTransformer(self.model_name)

        return self._model


def create_embedding_provider(
    *,
    provider_name: str,
    model_name: str,
    dimension: int,
) -> EmbeddingProvider:
    normalized_provider = provider_name.strip().lower()
    if normalized_provider in {"deterministic", "hash", "fake"}:
        if dimension != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Deterministic embeddings require dimension {EMBEDDING_DIMENSION}, got {dimension}."
            )
        return DeterministicHashEmbeddingProvider()

    if normalized_provider in {"sentence_transformers", "sentence-transformers", "sbert"}:
        return SentenceTransformersEmbeddingProvider(model_name=model_name, dimension=dimension)

    raise ValueError(f"Unsupported embedding provider: {provider_name}")


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider | None = None) -> None:
        if provider is not None:
            self._provider = provider
            self._provider_name = provider.provider_name
            self._model_name = provider.model_name
            return

        settings = get_settings()
        self._provider: EmbeddingProvider | None = None
        self._configured_provider_name = settings.embedding_provider
        self._configured_model_name = settings.embedding_model_name
        self._configured_dimension = settings.embedding_dimension
        self._provider_name = self._canonical_provider_name(settings.embedding_provider)
        self._model_name = (
            settings.embedding_model_name
            if self._provider_name == "sentence_transformers"
            else None
        )

    @property
    def provider(self) -> EmbeddingProvider:
        if self._provider is None:
            self._provider = create_embedding_provider(
                provider_name=self._configured_provider_name,
                model_name=self._configured_model_name,
                dimension=self._configured_dimension,
            )

        return self._provider

    @property
    def dimension(self) -> int:
        return self.provider.dimension

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def model_name(self) -> str | None:
        return self._model_name

    def embed_text(self, text: str) -> list[float]:
        return self.provider.embed(text)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(text) for text in texts]

    def _canonical_provider_name(self, provider_name: str) -> str:
        normalized_provider = provider_name.strip().lower()
        if normalized_provider in {"deterministic", "hash", "fake"}:
            return "deterministic"

        if normalized_provider in {"sentence_transformers", "sentence-transformers", "sbert"}:
            return "sentence_transformers"

        return normalized_provider
