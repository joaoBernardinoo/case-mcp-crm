"""Tests for database module."""

import os
import tempfile
import pytest

from src.config import DatabaseConfig
from src.database import SQLiteDatabase, PostgreSQLDatabase, create_database, DatabaseError


class TestSQLiteDatabase:
    """Test SQLite database implementation."""

    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        
        config = DatabaseConfig(db_type="sqlite", sqlite_path=db_path)
        db = SQLiteDatabase(config)
        db.initialize()
        
        yield db
        
        db.close()
        os.unlink(db_path)

    def test_create_user(self, temp_db):
        """Test creating a user."""
        user_id = temp_db.create_user("John Doe", "john@example.com", "A software developer")
        assert user_id == 1
        
        user_id2 = temp_db.create_user("Jane Doe", "jane@example.com", "A product manager")
        assert user_id2 == 2

    def test_create_user_duplicate_email(self, temp_db):
        """Test creating user with duplicate email."""
        temp_db.create_user("John Doe", "john@example.com", "A software developer")
        
        with pytest.raises(DatabaseError):
            temp_db.create_user("John Smith", "john@example.com", "Another developer")

    def test_get_user(self, temp_db):
        """Test getting a user by ID."""
        user_id = temp_db.create_user("John Doe", "john@example.com", "A software developer")
        
        user = temp_db.get_user(user_id)
        assert user is not None
        assert user.id == user_id
        assert user.name == "John Doe"
        assert user.email == "john@example.com"
        assert user.description == "A software developer"

    def test_get_user_not_found(self, temp_db):
        """Test getting non-existent user."""
        user = temp_db.get_user(999)
        assert user is None

    def test_list_users(self, temp_db):
        """Test listing users."""
        temp_db.create_user("User 1", "user1@example.com", "Description 1")
        temp_db.create_user("User 2", "user2@example.com", "Description 2")
        temp_db.create_user("User 3", "user3@example.com", "Description 3")
        
        users = temp_db.list_users(limit=10)
        assert len(users) == 3

    def test_list_users_pagination(self, temp_db):
        """Test user pagination."""
        for i in range(5):
            temp_db.create_user(f"User {i}", f"user{i}@example.com", f"Description {i}")
        
        users = temp_db.list_users(limit=2, offset=0)
        assert len(users) == 2
        
        users = temp_db.list_users(limit=2, offset=2)
        assert len(users) == 2

    def test_email_exists(self, temp_db):
        """Test checking if email exists."""
        temp_db.create_user("John Doe", "john@example.com", "A developer")
        
        assert temp_db.email_exists("john@example.com") is True
        assert temp_db.email_exists("jane@example.com") is False

    def test_get_users_by_ids(self, temp_db):
        """Test getting multiple users by IDs."""
        id1 = temp_db.create_user("User 1", "user1@example.com", "Description 1")
        id2 = temp_db.create_user("User 2", "user2@example.com", "Description 2")
        id3 = temp_db.create_user("User 3", "user3@example.com", "Description 3")
        
        users = temp_db.get_users_by_ids([id1, id3])
        assert len(users) == 2
        assert users[0].id == id1
        assert users[1].id == id3

    def test_get_users_by_ids_empty(self, temp_db):
        """Test getting users with empty ID list."""
        users = temp_db.get_users_by_ids([])
        assert users == []


class TestDatabaseFactory:
    """Test database factory function."""

    def test_create_sqlite_database(self):
        """Test creating SQLite database."""
        config = DatabaseConfig(db_type="sqlite")
        db = create_database(config)
        assert isinstance(db, SQLiteDatabase)
        db.close()

    def test_create_postgresql_database(self):
        """Test creating PostgreSQL database."""
        config = DatabaseConfig(db_type="postgresql")
        db = create_database(config)
        assert isinstance(db, PostgreSQLDatabase)
        db.close()

    def test_create_invalid_database(self):
        """Test creating database with invalid type."""
        config = DatabaseConfig(db_type="invalid")
        with pytest.raises(ValueError):
            create_database(config)
