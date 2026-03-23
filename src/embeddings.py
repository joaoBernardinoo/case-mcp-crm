"""Embedding generation module."""

import numpy as np
from sentence_transformers import SentenceTransformer

from src.config import EmbeddingConfig
from src.logger import get_logger

logger = get_logger(__name__)


class EmbeddingGenerator:
    """Generator for text embeddings using sentence-transformers."""

    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self._model: SentenceTransformer | None = None
        logger.info(
            "Embedding generator initialized",
            model_name=config.model_name,
            vector_dimension=config.vector_dimension
        )

    def _get_model(self) -> SentenceTransformer:
        """Lazy load the embedding model."""
        if self._model is None:
            logger.info("Loading embedding model...", model_name=self.config.model_name)
            self._model = SentenceTransformer(self.config.model_name)
            logger.info("Embedding model loaded successfully")
        return self._model

    def generate(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Numpy array with embedding vector
        """
        model = self._get_model()
        embedding = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
        logger.debug("Generated embedding", text_length=len(text), vector_shape=embedding.shape)
        return embedding

    def generate_batch(self, texts: list[str]) -> np.ndarray:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            Numpy array with embedding vectors
        """
        if not texts:
            return np.array([])

        model = self._get_model()
        embeddings = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False)
        logger.debug("Generated batch embeddings", count=len(texts), vector_shape=embeddings.shape)
        return embeddings