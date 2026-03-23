"""MCP Server for CRM with vector search capabilities."""

import json
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastmcp import FastMCP, Context

from src.config import load_config, Config
from src.database import create_database, DatabaseInterface
from src.embeddings import EmbeddingGenerator
from src.vector_store import VectorStore
from src.validators import (
    validate_email_address,
    validate_name,
    validate_description,
    validate_top_k,
    validate_user_id,
    ValidationError
)
from src.validators import validate_query
from src.models import APIResponse
from src.logger import get_logger, configure_logging

# Configure logging
config = load_config()
configure_logging(config.log_level)
logger = get_logger(__name__)


# Lifespan management for resources
@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[dict]:
    """Manage application lifecycle."""
    logger.info("Starting MCP CRM Server...")

    # Initialize resources
    db = create_database(config.database)
    db.initialize()

    embedding_gen = EmbeddingGenerator(config.embedding)

    vector_store = VectorStore(
        config.vector_store, config.embedding.vector_dimension)
    vector_store.initialize()

    logger.info(
        "Server initialized",
        db_type=config.database.db_type,
        embedding_model=config.embedding.model_name,
        vector_stats=vector_store.get_stats()
    )

    yield {
        "db": db,
        "embedding_gen": embedding_gen,
        "vector_store": vector_store,
        "config": config
    }

    # Cleanup
    logger.info("Shutting down MCP CRM Server...")
    vector_store.save()
    db.close()
    logger.info("Server shutdown complete")


# Create MCP server
mcp = FastMCP(
    "CRM Server",
    lifespan=app_lifespan
)


@mcp.tool()
async def create_user(
    name: str,
    email: str,
    description: str,
    ctx: Context
) -> str:
    """
    Create a new user with embedding generation.

    Args:
        name: User's full name
        email: User's email address
        description: User's description for semantic search

    Returns:
        JSON string with created user ID
    """
    logger.info("create_user called", name=name, email=email)

    try:
        # Validate inputs
        validated_name = validate_name(name)
        validated_email = validate_email_address(email)
        validated_description = validate_description(description)

        # Get resources from context
        db: DatabaseInterface = ctx.request_context.lifespan_context["db"]
        embedding_gen: EmbeddingGenerator = ctx.request_context.lifespan_context[
            "embedding_gen"]
        vector_store: VectorStore = ctx.request_context.lifespan_context["vector_store"]

        # Check if email already exists
        if db.email_exists(validated_email):
            error_msg = f"User with email {validated_email} already exists"
            logger.warning(error_msg)
            return json.dumps({"error": error_msg})

        # Create user in database
        user_id = db.create_user(
            name=validated_name,
            email=validated_email,
            description=validated_description
        )

        # Generate embedding
        embedding = embedding_gen.generate(validated_description)

        # Add to vector store
        vector_store.add(user_id, embedding)

        # Save index
        vector_store.save()

        result = {"id": user_id, "success": True}
        logger.info("User created successfully", user_id=user_id)
        return json.dumps(result)

    except ValidationError as e:
        logger.warning("Validation error", error=str(e))
        return json.dumps({"error": str(e)})
    except Exception as e:
        logger.error("Error creating user", error=str(e))
        return json.dumps({"error": f"Internal error: {str(e)}"})


@mcp.tool()
async def search_users(
    query: str,
    top_k: int,
    ctx: Context
) -> str:
    """
    Search users semantically using vector similarity.

    Args:
        query: Search query text
        top_k: Number of results to return (1-100)

    Returns:
        JSON string with list of matching users and similarity scores
    """
    logger.info("search_users called", query=query, top_k=top_k)

    try:
        # Validate inputs
        if not query or not query.strip():
            return json.dumps({"error": "Query is required"})

        validated_top_k = validate_top_k(top_k)

        # Get resources from context
        db: DatabaseInterface = ctx.request_context.lifespan_context["db"]
        embedding_gen: EmbeddingGenerator = ctx.request_context.lifespan_context[
            "embedding_gen"]
        vector_store: VectorStore = ctx.request_context.lifespan_context["vector_store"]

        # Generate query embedding
        query_embedding = embedding_gen.generate(query.strip())

        # Search in vector store
        search_results = vector_store.search(query_embedding, validated_top_k)

        if not search_results:
            logger.info("No search results found")
            return json.dumps([])

        # Get user IDs from results
        user_ids = [user_id for user_id, _ in search_results]

        # Fetch user details from database
        users = db.get_users_by_ids(user_ids)

        # Create result with scores
        user_map = {user.id: user for user in users if user}
        results = []

        for user_id, score in search_results:
            if user_id in user_map:
                user = user_map[user_id]
                results.append({
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "description": user.description,
                    "score": round(score, 4)
                })

        logger.info("Search completed", results_found=len(results))
        return json.dumps(results)

    except ValidationError as e:
        logger.warning("Validation error", error=str(e))
        return json.dumps({"error": str(e)})
    except Exception as e:
        logger.error("Error searching users", error=str(e))
        return json.dumps({"error": f"Internal error: {str(e)}"})
    validated_query = validate_query(query)
    validated_top_k = validate_top_k(top_k)
    query_embedding = embedding_gen.generate(validated_query)


@mcp.tool()
async def get_user(
    user_id: int,
    ctx: Context
) -> str:
    """
    Get a user by ID.

    Args:
        user_id: User ID to retrieve

    Returns:
        JSON string with user data or error
    """
    logger.info("get_user called", user_id=user_id)

    try:
        # Validate input
        validated_user_id = validate_user_id(user_id)

        # Get database from context
        db: DatabaseInterface = ctx.request_context.lifespan_context["db"]

        # Fetch user
        user = db.get_user(validated_user_id)

        if user is None:
            error_msg = f"User with ID {validated_user_id} not found"
            logger.warning(error_msg)
            return json.dumps({"error": error_msg})

        result = {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "description": user.description
        }

        logger.info("User retrieved successfully", user_id=user.id)
        return json.dumps(result)

    except ValidationError as e:
        logger.warning("Validation error", error=str(e))
        return json.dumps({"error": str(e)})
    except Exception as e:
        logger.error("Error getting user", error=str(e))
        return json.dumps({"error": f"Internal error: {str(e)}"})


@mcp.tool()
async def list_users(
    limit: int,
    ctx: Context
) -> str:
    """
    List all users with pagination.

    Args:
        limit: Maximum number of users to return (default: 100)

    Returns:
        JSON string with list of users
    """
    logger.info("list_users called", limit=limit)

    try:
        # Validate limit
        if limit < 1:
            limit = 100
        if limit > 1000:
            limit = 1000

        # Get database from context
        db: DatabaseInterface = ctx.request_context.lifespan_context["db"]

        # Fetch users
        users = db.list_users(limit=limit, offset=0)

        results = [
            {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "description": user.description
            }
            for user in users
        ]

        logger.info("Users listed successfully", count=len(results))
        return json.dumps(results)

    except Exception as e:
        logger.error("Error listing users", error=str(e))
        return json.dumps({"error": f"Internal error: {str(e)}"})


@mcp.tool()
async def health_check(ctx: Context) -> str:
    """
    Check server health and get statistics.

    Returns:
        JSON string with health status and statistics
    """
    try:
        db: DatabaseInterface = ctx.request_context.lifespan_context["db"]
        vector_store: VectorStore = ctx.request_context.lifespan_context["vector_store"]
        config: Config = ctx.request_context.lifespan_context["config"]

        # Get all users count
        all_users = db.list_users(limit=10000)

        result = {
            "status": "healthy",
            "database_type": config.database.db_type,
            "total_users": len(all_users),
            "vector_stats": vector_store.get_stats()
        }

        return json.dumps(result)

    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return json.dumps({"status": "unhealthy", "error": str(e)})
        # Count users efficiently (O(1) instead of O(n))
        total_users_count = db.count_users()

        result = {
            "status": "healthy",
            "database_type": config.database.db_type,
            "total_users": total_users_count,
            "vector_stats": vector_store.get_stats()
        }

        return json.dumps(result)


def main():
    """Run the MCP server."""
    logger.info("Starting MCP CRM Server")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
