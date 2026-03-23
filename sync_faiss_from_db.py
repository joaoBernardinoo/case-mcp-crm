"""Rebuild the FAISS index from all users stored in the database.

Use this script after bulk inserts done directly in DB (outside MCP tools).
"""

from __future__ import annotations

import argparse
import os
from dataclasses import replace
from pathlib import Path

from src.config import load_config
from src.database import create_database, DatabaseInterface
from src.embeddings import EmbeddingGenerator
from src.logger import configure_logging, get_logger
from src.vector_store import VectorStore

logger = get_logger(__name__)


def _replace_file_if_exists(source: Path, destination: Path) -> None:
    """Atomically replace destination with source when source exists."""
    if source.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        os.replace(source, destination)


def rebuild_faiss_index(batch_size: int = 256) -> dict:
    """Rebuild FAISS index from all users in DB and return sync stats."""
    config = load_config()
    configure_logging(config.log_level)

    db: DatabaseInterface = create_database(config.database)
    db.initialize()

    try:
        total_users = db.count_users()
        logger.info("Starting FAISS rebuild",
                    total_users=total_users, batch_size=batch_size)

        embedding_gen = EmbeddingGenerator(config.embedding)

        target_index_path = Path(config.vector_store.index_path)
        temp_index_path = target_index_path.with_suffix(
            target_index_path.suffix + ".rebuild")

        temp_vector_config = replace(
            config.vector_store, index_path=str(temp_index_path))
        temp_vector_store = VectorStore(
            temp_vector_config, config.embedding.vector_dimension)
        temp_vector_store.initialize()

        processed = 0
        offset = 0

        while True:
            users = db.list_users(limit=batch_size, offset=offset)
            if not users:
                break

            descriptions = [user.description for user in users]
            user_ids = [user.id for user in users]

            embeddings = embedding_gen.generate_batch(descriptions)

            for user_id, embedding in zip(user_ids, embeddings):
                if user_id is None:
                    continue
                temp_vector_store.add(user_id, embedding)

            processed += len(users)
            offset += len(users)

            if processed % 1000 == 0 or processed == total_users:
                logger.info("Rebuild progress",
                            processed=processed, total=total_users)

        temp_vector_store.save()

        # Promote rebuilt index to active index atomically.
        _replace_file_if_exists(temp_index_path, target_index_path)
        _replace_file_if_exists(temp_index_path.with_suffix(
            ".map"), target_index_path.with_suffix(".map"))

        final_stats = temp_vector_store.get_stats()
        logger.info(
            "FAISS rebuild complete",
            database_users=total_users,
            indexed_vectors=final_stats.get("total_vectors", 0),
            index_path=str(target_index_path),
        )

        return {
            "database_users": total_users,
            "indexed_vectors": final_stats.get("total_vectors", 0),
            "index_path": str(target_index_path),
        }
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rebuild FAISS index from DB users")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=256,
        help="Number of users per embedding batch (default: 256)",
    )
    args = parser.parse_args()

    if args.batch_size < 1:
        raise ValueError("batch-size must be >= 1")

    result = rebuild_faiss_index(batch_size=args.batch_size)
    print(result)


if __name__ == "__main__":
    main()
