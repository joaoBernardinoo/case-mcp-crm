"""Database abstraction layer supporting SQLite and PostgreSQL."""

import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path
from typing import List, Optional

import numpy as np

from src.config import DatabaseConfig
from src.logger import get_logger
from src.models import User

logger = get_logger(__name__)


class DatabaseError(Exception):
    """Database error exception."""
    pass


class DatabaseInterface(ABC):
    """Abstract interface for database operations."""

    @abstractmethod
    def initialize(self) -> None:
        """Initialize database schema."""
        pass

    @abstractmethod
    def create_user(self, name: str, email: str, description: str) -> int:
        """Create a new user and return the ID."""
        pass

    @abstractmethod
    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        pass

    @abstractmethod
    def list_users(self, limit: int = 100, offset: int = 0) -> List[User]:
        """List all users with pagination."""
        pass

    @abstractmethod
    def email_exists(self, email: str) -> bool:
        """Check if email already exists."""
        pass

    @abstractmethod
    def get_users_by_ids(self, user_ids: List[int]) -> List[User]:
        """Get multiple users by their IDs."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close database connection."""
        pass

    @abstractmethod
    def count_users(self) -> int:
        """Count total number of users."""
        pass


class SQLiteDatabase(DatabaseInterface):
    """SQLite database implementation with vector extension."""

    def __init__(self, config: DatabaseConfig):
        self.config = config
        self.db_path = config.sqlite_path
        self._connection: Optional[sqlite3.Connection] = None
        logger.info("SQLite database initialized", db_path=self.db_path)

    def _get_connection(self) -> sqlite3.Connection:
        """Get or create database connection."""
        if self._connection is None:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(
                self.db_path, check_same_thread=False)
            self._connection.row_factory = sqlite3.Row
            # Enable foreign keys
            self._connection.execute("PRAGMA foreign_keys = ON")
            # Load sqlite-vec extension if available
            try:
                self._connection.enable_load_extension(True)
                self._connection.load_extension("vec0")
                logger.info("sqlite-vec extension loaded")
            except sqlite3.OperationalError:
                logger.warning(
                    "sqlite-vec extension not available, using standard SQLite")
        return self._connection

    def initialize(self) -> None:
        """Initialize SQLite database schema."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create index on email for faster lookups
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)
        """)

        conn.commit()
        logger.info("SQLite database schema initialized")

    def create_user(self, name: str, email: str, description: str) -> int:
        """Create a new user."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, email, description) VALUES (?, ?, ?)",
                (name, email, description)
            )
            conn.commit()
            user_id = cursor.lastrowid
            logger.info("User created in SQLite", user_id=user_id, email=email)
            return user_id
        except sqlite3.IntegrityError as e:
            logger.error("Failed to create user", error=str(e), email=email)
            raise DatabaseError(f"User with email {email} already exists")
        except Exception as e:
            logger.error("Failed to create user", error=str(e))
            raise DatabaseError(f"Failed to create user: {str(e)}")

    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, name, email, description FROM users WHERE id = ?",
            (user_id,)
        )
        row = cursor.fetchone()

        if row is None:
            return None

        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            description=row["description"]
        )

    def list_users(self, limit: int = 100, offset: int = 0) -> List[User]:
        """List all users with pagination."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, name, email, description FROM users ORDER BY id LIMIT ? OFFSET ?",
            (limit, offset)
        )
        rows = cursor.fetchall()

        return [
            User(
                id=row["id"],
                name=row["name"],
                email=row["email"],
                description=row["description"]
            )
            for row in rows
        ]

    def email_exists(self, email: str) -> bool:
        """Check if email already exists."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT 1 FROM users WHERE email = ?",
            (email,)
        )
        return cursor.fetchone() is not None

    def get_users_by_ids(self, user_ids: List[int]) -> List[User]:
        """Get multiple users by their IDs."""
        if not user_ids:
            return []

        conn = self._get_connection()
        cursor = conn.cursor()

        # Create placeholders for IN clause
        placeholders = ",".join(["?"] * len(user_ids))
        cursor.execute(
            f"SELECT id, name, email, description FROM users WHERE id IN ({placeholders})",
            user_ids
        )
        rows = cursor.fetchall()

        # Create a dictionary to maintain order
        users_dict = {}
        for row in rows:
            users_dict[row["id"]] = User(
                id=row["id"],
                name=row["name"],
                email=row["email"],
                description=row["description"]
            )

        # Return users in the order of user_ids
        return [users_dict.get(uid) for uid in user_ids if uid in users_dict]

    def close(self) -> None:
        """Close database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("SQLite database connection closed")

    def count_users(self) -> int:
        """Count total number of users."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM users")
        result = cursor.fetchone()
        return result[0] if result else 0


class PostgreSQLDatabase(DatabaseInterface):
    """PostgreSQL database implementation with pgvector."""

    def __init__(self, config: DatabaseConfig):
        self.config = config
        self._connection = None
        logger.info(
            "PostgreSQL database initialized",
            host=config.postgres_host,
            database=config.postgres_db
        )

    def _get_connection(self):
        """Get or create database connection."""
        if self._connection is None:
            try:
                import psycopg2
                self._connection = psycopg2.connect(
                    host=self.config.postgres_host,
                    port=self.config.postgres_port,
                    database=self.config.postgres_db,
                    user=self.config.postgres_user,
                    password=self.config.postgres_password
                )
                logger.info("PostgreSQL connection established")
            except ImportError:
                raise DatabaseError(
                    "psycopg2 not installed. Run: pip install psycopg2-binary")
            except Exception as e:
                raise DatabaseError(
                    f"Failed to connect to PostgreSQL: {str(e)}")
        return self._connection

    def initialize(self) -> None:
        """Initialize PostgreSQL database schema."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Enable pgvector extension
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")

        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(255) NOT NULL UNIQUE,
                description TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create index on email
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)
        """)

        conn.commit()
        cursor.close()
        logger.info("PostgreSQL database schema initialized")

    def create_user(self, name: str, email: str, description: str) -> int:
        """Create a new user."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, email, description) VALUES (%s, %s, %s) RETURNING id",
                (name, email, description)
            )
            user_id = cursor.fetchone()[0]
            conn.commit()
            cursor.close()
            logger.info("User created in PostgreSQL",
                        user_id=user_id, email=email)
            return user_id
        except Exception as e:
            conn.rollback()
            cursor.close()
            logger.error("Failed to create user", error=str(e), email=email)
            raise DatabaseError(f"Failed to create user: {str(e)}")

    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, name, email, description FROM users WHERE id = %s",
            (user_id,)
        )
        row = cursor.fetchone()
        cursor.close()

        if row is None:
            return None

        return User(id=row[0], name=row[1], email=row[2], description=row[3])

    def list_users(self, limit: int = 100, offset: int = 0) -> List[User]:
        """List all users with pagination."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, name, email, description FROM users ORDER BY id LIMIT %s OFFSET %s",
            (limit, offset)
        )
        rows = cursor.fetchall()
        cursor.close()

        return [User(id=row[0], name=row[1], email=row[2], description=row[3]) for row in rows]

    def email_exists(self, email: str) -> bool:
        """Check if email already exists."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT 1 FROM users WHERE email = %s",
            (email,)
        )
        exists = cursor.fetchone() is not None
        cursor.close()
        return exists

    def get_users_by_ids(self, user_ids: List[int]) -> List[User]:
        """Get multiple users by their IDs."""
        if not user_ids:
            return []

        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, name, email, description FROM users WHERE id = ANY(%s)",
            (user_ids,)
        )
        rows = cursor.fetchall()
        cursor.close()

        users_dict = {row[0]: User(
            id=row[0], name=row[1], email=row[2], description=row[3]) for row in rows}
        return [users_dict.get(uid) for uid in user_ids if uid in users_dict]

    def close(self) -> None:
        """Close database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("PostgreSQL database connection closed")

    def count_users(self) -> int:
        """Count total number of users."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM users")
        result = cursor.fetchone()
        cursor.close()
        return result[0] if result else 0


def create_database(config: DatabaseConfig) -> DatabaseInterface:
    """Factory function to create appropriate database instance."""
    if config.db_type == "sqlite":
        return SQLiteDatabase(config)
    elif config.db_type == "postgresql":
        return PostgreSQLDatabase(config)
    else:
        raise ValueError(f"Unsupported database type: {config.db_type}")
