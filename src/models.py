"""Data models for the MCP CRM Server."""

from dataclasses import dataclass
from typing import Optional
from typing import Union
import json


@dataclass
class User:
    """User model."""
    id: Optional[int]
    name: str
    email: str
    description: str

    def to_dict(self) -> dict:
        """Convert user to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "description": self.description,
        }


@dataclass
class APIResponse:
    """Standard API response format for all MCP tools."""
    success: bool
    data: Optional[Union[dict, list]] = None
    error: Optional[str] = None

    def to_json(self) -> str:
        """Convert response to JSON string."""
        return json.dumps({
            "success": self.success,
            "data": self.data,
            "error": self.error
        })


@dataclass
class UserSearchResult:
    """User search result with similarity score."""
    id: int
    name: str
    email: str
    description: str
    score: float

    def to_dict(self) -> dict:
        """Convert search result to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "description": self.description,
            "score": round(self.score, 4),
        }


@dataclass
class CreateUserRequest:
    """Request model for creating a user."""
    name: str
    email: str
    description: str


@dataclass
class SearchUsersRequest:
    """Request model for searching users."""
    query: str
    top_k: int = 5


@dataclass
class GetUserRequest:
    """Request model for getting a user by ID."""
    user_id: int


@dataclass
class ListUsersRequest:
    """Request model for listing users."""
    limit: int = 100
    offset: int = 0
