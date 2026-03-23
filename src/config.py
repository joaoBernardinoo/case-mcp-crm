"""Configuration management for MCP CRM Server."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


@dataclass
class DatabaseConfig:
    """Database configuration."""
    db_type: str = "sqlite"
    sqlite_path: str = "./data/crm.db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "mcp_crm"
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"


@dataclass
class EmbeddingConfig:
    """Embedding model configuration."""
    model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    # paraphrase-multilingual-MiniLM-L12-v2 produces 384-dim vectors
    vector_dimension: int = 384


@dataclass
class VectorStoreConfig:
    """Vector store configuration."""
    index_path: str = "./faiss_index/users.index"


@dataclass
class Config:
    """Main application configuration."""
    database: DatabaseConfig
    embedding: EmbeddingConfig
    vector_store: VectorStoreConfig
    log_level: str = "INFO"


def load_config() -> Config:
    """Load configuration from environment variables."""
    # Ensure directories exist
    sqlite_path = os.getenv("SQLITE_DB_PATH", "./data/crm.db")
    faiss_path = os.getenv("FAISS_INDEX_PATH", "./faiss_index/users.index")

    Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)
    Path(faiss_path).parent.mkdir(parents=True, exist_ok=True)

    return Config(
        database=DatabaseConfig(
            db_type=os.getenv("DB_TYPE", "sqlite"),
            sqlite_path=sqlite_path,
            postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
            postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
            postgres_db=os.getenv("POSTGRES_DB", "mcp_crm"),
            postgres_user=os.getenv("POSTGRES_USER", "postgres"),
            postgres_password=os.getenv("POSTGRES_PASSWORD", "postgres"),
        ),
        embedding=EmbeddingConfig(
            model_name=os.getenv(
                "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"),
            vector_dimension=384,
        ),
        vector_store=VectorStoreConfig(
            index_path=faiss_path,
        ),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )
