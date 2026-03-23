"""Vector store implementation using FAISS."""

import threading
import pickle
from pathlib import Path
from typing import List, Tuple, Optional

import faiss
import numpy as np

from src.config import VectorStoreConfig
from src.logger import get_logger

logger = get_logger(__name__)


class VectorStoreError(Exception):
    """Vector store error exception."""
    pass


class VectorStore:
    """FAISS-based vector store for semantic search."""

    def __init__(self, config: VectorStoreConfig, dimension: int):
        self.config = config
        self.dimension = dimension
        self.index_path = Path(config.index_path)
        self._index: Optional[faiss.Index] = None
        self._id_map: dict[int, int] = {}  # Maps FAISS index to user ID
        # Maps user ID to FAISS index
        self._reverse_id_map: dict[int, int] = {}
        self._lock = threading.RLock()  # Thread-safe lock for concurrent operations
        logger.info(
            "Vector store initialized",
            dimension=dimension,
            index_path=str(self.index_path)
        )

    def _create_index(self) -> faiss.Index:
        """Create a new FAISS index."""
        # Use IndexFlatIP for cosine similarity (with normalized vectors)
        index = faiss.IndexFlatIP(self.dimension)
        # Wrap with ID map to store custom IDs
        index = faiss.IndexIDMap(index)
        logger.debug("Created new FAISS index", dimension=self.dimension)
        return index

    def initialize(self) -> None:
        """Initialize or load the FAISS index."""
        if self.index_path.exists():
            self.load()
        else:
            self._index = self._create_index()
            self._id_map = {}
            self._reverse_id_map = {}
            logger.info("Created new empty FAISS index")

    def add(self, user_id: int, embedding: np.ndarray) -> None:
        """
        Add a vector to the index.

        Args:
            user_id: User ID to associate with the vector
            embedding: Embedding vector (normalized)
        """
        with self._lock:
            # Validate embedding dimension
            if embedding.shape[-1] != self.dimension:
                raise VectorStoreError(
                    f"Embedding dimension {embedding.shape[-1]} does not match expected {self.dimension}"
                )

            if self._index is None:
                raise VectorStoreError("Index not initialized")

            # Ensure embedding is 2D array
            if embedding.ndim == 1:
                embedding = embedding.reshape(1, -1)

            # Check if user already exists (update case)
            if user_id in self._reverse_id_map:
                logger.warning(
                    "User already exists in index, removing old vector", user_id=user_id)
                self.remove(user_id)

            # Get next internal ID
            internal_id = len(self._id_map)
            self._id_map[internal_id] = user_id
            self._reverse_id_map[user_id] = internal_id

            # Add to FAISS index with internal ID
            ids = np.array([internal_id], dtype=np.int64)
            self._index.add_with_ids(embedding, ids)  # type: ignore

            logger.debug(
                "Added vector to index",
                user_id=user_id,
                internal_id=internal_id,
                total_vectors=self._index.ntotal
            )

    def remove(self, user_id: int) -> bool:
        """
        Remove a vector from the index.

        Args:
            user_id: User ID to remove

        Returns:
            True if removed, False if not found
        """
        if user_id not in self._reverse_id_map:
            return False

        internal_id = self._reverse_id_map[user_id]

        # FAISS doesn't support direct removal, we need to reconstruct
        # For simplicity, we'll mark as removed and rebuild on save
        # In production, consider using IndexIVF or other approaches
        del self._id_map[internal_id]
        del self._reverse_id_map[user_id]

        logger.debug("Marked vector for removal",
                     user_id=user_id, internal_id=internal_id)
        return True

    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Tuple[int, float]]:
        """
        Search for similar vectors.

        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return

        Returns:
            List of (user_id, score) tuples
        """
        with self._lock:
            if self._index is None:
                raise VectorStoreError("Index not initialized")

            if self._index.ntotal == 0:
                logger.warning("Search on empty index")
                return []

            # Ensure query is 2D array
            if query_embedding.ndim == 1:
                query_embedding = query_embedding.reshape(1, -1)

            # Search
            scores, internal_ids = self._index.search(
                query_embedding, min(top_k, self._index.ntotal)) #type: ignore

            results = []
            for score, internal_id in zip(scores[0], internal_ids[0]):
                if internal_id != -1 and internal_id in self._id_map:
                    user_id = self._id_map[internal_id]
                    # Convert cosine-like score from [-1, 1] to [0, 1]
                    normalized_score = (float(score) + 1.0) / 2.0
                    results.append((user_id, normalized_score))

            logger.debug(
                "Search completed",
                top_k=top_k,
                results_found=len(results),
                total_vectors=self._index.ntotal
            )

            return results

    def save(self) -> None:
        """Save the index to disk."""
        with self._lock:
            if self._index is None:
                raise VectorStoreError("Index not initialized")

            self.index_path.parent.mkdir(parents=True, exist_ok=True)

            # Save FAISS index
            faiss.write_index(self._index, str(self.index_path))

            # Save ID mappings
            mapping_path = self.index_path.with_suffix(".map")
            with open(mapping_path, "wb") as f:
                pickle.dump({
                    "id_map": self._id_map,
                    "reverse_id_map": self._reverse_id_map
                }, f)

            logger.info(
                "Index saved to disk",
                index_path=str(self.index_path),
                total_vectors=self._index.ntotal
            )

    def load(self) -> None:
        """Load the index from disk."""
        with self._lock:
            if not self.index_path.exists():
                raise VectorStoreError(
                    f"Index file not found: {self.index_path}")

            # Load FAISS index
            self._index = faiss.read_index(str(self.index_path))

            # Load ID mappings
            mapping_path = self.index_path.with_suffix(".map")
            if mapping_path.exists():
                with open(mapping_path, "rb") as f:
                    mappings = pickle.load(f)
                    self._id_map = mappings["id_map"]
                    self._reverse_id_map = mappings["reverse_id_map"]
            else:
                logger.warning(
                    "ID mapping file not found, creating empty mappings")
                self._id_map = {}
                self._reverse_id_map = {}

            logger.info(
                "Index loaded from disk",
                index_path=str(self.index_path),
                total_vectors=self._index.ntotal  # type: ignore
            )

    def get_stats(self) -> dict:
        """Get index statistics."""
        if self._index is None:
            return {"total_vectors": 0, "dimension": self.dimension}

        return {
            "total_vectors": self._index.ntotal,
            "dimension": self.dimension,
            "index_path": str(self.index_path)
        }
