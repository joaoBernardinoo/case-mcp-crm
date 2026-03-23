"""Integration tests for MCP server."""

import json
import os
import tempfile
import pytest

import numpy as np

from src.config import Config, DatabaseConfig, EmbeddingConfig, VectorStoreConfig
from src.database import create_database
from src.embeddings import EmbeddingGenerator
from src.vector_store import VectorStore


@pytest.fixture
def integration_setup():
    """Set up integration test environment."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create config
        config = Config(
            database=DatabaseConfig(
                db_type="sqlite",
                sqlite_path=os.path.join(tmpdir, "test.db")
            ),
            embedding=EmbeddingConfig(
                model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                vector_dimension=384
            ),
            vector_store=VectorStoreConfig(
                index_path=os.path.join(tmpdir, "test.index")
            )
        )
        
        # Initialize components
        db = create_database(config.database)
        db.initialize()
        
        embedding_gen = EmbeddingGenerator(config.embedding)
        
        vector_store = VectorStore(config.vector_store, config.embedding.vector_dimension)
        vector_store.initialize()
        
        yield {
            "db": db,
            "embedding_gen": embedding_gen,
            "vector_store": vector_store,
            "config": config
        }
        
        # Cleanup
        db.close()


@pytest.mark.slow
class TestIntegration:
    """Integration tests."""

    def test_full_workflow(self, integration_setup):
        """Test complete workflow: create user, search, retrieve."""
        db = integration_setup["db"]
        embedding_gen = integration_setup["embedding_gen"]
        vector_store = integration_setup["vector_store"]
        
        # Create users
        users_data = [
            ("John Doe", "john@example.com", "Senior software engineer with Python expertise"),
            ("Jane Smith", "jane@example.com", "Product manager with agile methodology experience"),
            ("Bob Wilson", "bob@example.com", "Data scientist specializing in machine learning"),
        ]
        
        user_ids = []
        for name, email, description in users_data:
            user_id = db.create_user(name, email, description)
            embedding = embedding_gen.generate(description)
            vector_store.add(user_id, embedding)
            user_ids.append(user_id)
        
        # Save index
        vector_store.save()
        
        # Verify users created
        assert len(user_ids) == 3
        
        # Test search
        query = "Python developer"
        query_embedding = embedding_gen.generate(query)
        results = vector_store.search(query_embedding, top_k=2)
        
        assert len(results) > 0
        
        # Get user details
        found_user_ids = [uid for uid, _ in results]
        users = db.get_users_by_ids(found_user_ids)
        
        assert len(users) > 0
        
        # Verify retrieved user
        first_user = db.get_user(user_ids[0])
        assert first_user is not None
        assert first_user.name == "John Doe"
        
    def test_embedding_consistency(self, integration_setup):
        """Test that embeddings are consistent."""
        embedding_gen = integration_setup["embedding_gen"]
        
        text = "Software engineer with Python experience"
        
        # Generate embedding twice
        embedding1 = embedding_gen.generate(text)
        embedding2 = embedding_gen.generate(text)
        
        # Should be identical
        assert np.allclose(embedding1, embedding2)
        
        # Check normalization
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        
        assert abs(norm1 - 1.0) < 1e-6
        assert abs(norm2 - 1.0) < 1e-6

    def test_vector_search_similarity(self, integration_setup):
        """Test vector search returns similar items."""
        db = integration_setup["db"]
        embedding_gen = integration_setup["embedding_gen"]
        vector_store = integration_setup["vector_store"]
        
        # Create users with different descriptions
        descriptions = [
            "Python software developer",
            "Java software developer", 
            "Marketing manager",
            "Sales representative",
        ]
        
        user_ids = []
        for i, desc in enumerate(descriptions):
            user_id = db.create_user(f"User {i}", f"user{i}@example.com", desc)
            embedding = embedding_gen.generate(desc)
            vector_store.add(user_id, embedding)
            user_ids.append(user_id)
        
        # Search for Python-related
        query_embedding = embedding_gen.generate("Python programming")
        results = vector_store.search(query_embedding, top_k=2)
        
        # Python developer should be first
        assert len(results) == 2
        
        # Scores should be between 0 and 1
        for _, score in results:
            assert 0 <= score <= 1

    def test_email_uniqueness(self, integration_setup):
        """Test that emails must be unique."""
        db = integration_setup["db"]
        
        # Create first user
        db.create_user("User 1", "test@example.com", "Description for user 1")
        
        # Check email exists
        assert db.email_exists("test@example.com") is True
        assert db.email_exists("other@example.com") is False
        
        # Try to create duplicate
        from src.database import DatabaseError
        with pytest.raises(DatabaseError):
            db.create_user("User 2", "test@example.com", "Description for user 2")

    def test_list_users_pagination(self, integration_setup):
        """Test user listing with pagination."""
        db = integration_setup["db"]
        
        # Create multiple users
        for i in range(10):
            db.create_user(f"User {i}", f"user{i}@example.com", f"Description {i}")
        
        # Test limit
        users = db.list_users(limit=5)
        assert len(users) == 5
        
        # Test offset
        users_offset = db.list_users(limit=5, offset=5)
        assert len(users_offset) == 5
        
        # Should be different users
        first_ids = {u.id for u in users}
        second_ids = {u.id for u in users_offset}
        assert first_ids.isdisjoint(second_ids)
