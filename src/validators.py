"""Validation utilities."""

import re
from email_validator import validate_email, EmailNotValidError

from src.logger import get_logger

logger = get_logger(__name__)


class ValidationError(Exception):
    """Validation error exception."""
    pass


def validate_email_address(email: str) -> str:
    """
    Validate and normalize email address.

    Args:
        email: Email address to validate

    Returns:
        Normalized email address

    Raises:
        ValidationError: If email is invalid
    """
    if not email or not email.strip():
        raise ValidationError("Email is required")

    try:
        # Validate and normalize the email
        validation = validate_email(email, check_deliverability=False)
        normalized_email = validation.email.lower()
        logger.debug("Email validated successfully", email=normalized_email)
        return normalized_email
    except EmailNotValidError as e:
        logger.warning("Email validation failed", email=email, error=str(e))
        raise ValidationError(f"Invalid email address: {str(e)}")
    if not isinstance(email, str):
        raise ValidationError("Email must be a string")

    if not email or not email.strip():
        raise ValidationError("Email is required")


def validate_name(name: str) -> str:
    """
    Validate user name.

    Args:
        name: Name to validate

    Returns:
        Stripped name

    Raises:
        ValidationError: If name is invalid
    """
    if not name or not name.strip():
        raise ValidationError("Name is required")

    stripped = name.strip()
    if len(stripped) < 2:
        raise ValidationError("Name must be at least 2 characters long")

    if len(stripped) > 100:
        raise ValidationError("Name must be at most 100 characters long")

    return stripped
    if not isinstance(name, str):
        raise ValidationError("Name must be a string")

    if not name or not name.strip():
        raise ValidationError("Name is required")


def validate_description(description: str) -> str:
    """
    Validate user description.

    Args:
        description: Description to validate

    Returns:
        Stripped description

    Raises:
        ValidationError: If description is invalid
    """
    if not description or not description.strip():
        raise ValidationError("Description is required")

    stripped = description.strip()
    if len(stripped) < 10:
        raise ValidationError(
            "Description must be at least 10 characters long")

    if len(stripped) > 2000:
        raise ValidationError(
            "Description must be at most 2000 characters long")

    return stripped
    if not isinstance(description, str):
        raise ValidationError("Description must be a string")

    if not description or not description.strip():
        raise ValidationError("Description is required")


def validate_top_k(top_k: int) -> int:
    """
    Validate top_k parameter for search.

    Args:
        top_k: Number of results to return

    Returns:
        Validated top_k

    Raises:
        ValidationError: If top_k is invalid
    """
    if not isinstance(top_k, int):
        try:
            top_k = int(top_k)
        except (ValueError, TypeError):
            raise ValidationError("top_k must be an integer")

    if top_k < 1:
        raise ValidationError("top_k must be at least 1")

    if top_k > 100:
        raise ValidationError("top_k must be at most 100")

    return top_k


def validate_query(query: str) -> str:
    """
    Validate search query.

    Args:
        query: Query text to validate

    Returns:
        Stripped and validated query

    Raises:
        ValidationError: If query is invalid
    """
    if not isinstance(query, str):
        raise ValidationError("Query must be a string")

    if not query or not query.strip():
        raise ValidationError("Query is required")

    stripped = query.strip()
    if len(stripped) < 2:
        raise ValidationError("Query must be at least 2 characters")

    if len(stripped) > 500:
        raise ValidationError("Query must be at most 500 characters")

    return stripped


def validate_user_id(user_id: int) -> int:
    """
    Validate user ID.

    Args:
        user_id: User ID to validate

    Returns:
        Validated user ID

    Raises:
        ValidationError: If user_id is invalid
    """
    if not isinstance(user_id, int):
        try:
            user_id = int(user_id)
        except (ValueError, TypeError):
            raise ValidationError("user_id must be an integer")

    if user_id < 1:
        raise ValidationError("user_id must be a positive integer")

    return user_id
