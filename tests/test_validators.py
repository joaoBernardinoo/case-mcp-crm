"""Tests for validation module."""

import pytest

from src.validators import (
    validate_email_address,
    validate_name,
    validate_description,
    validate_top_k,
    validate_user_id,
    ValidationError
)


class TestEmailValidation:
    """Test email validation."""

    def test_valid_email(self):
        """Test valid email addresses."""
        assert validate_email_address("user@example.com") == "user@example.com"
        assert validate_email_address("USER@EXAMPLE.COM") == "user@example.com"
        assert validate_email_address("user.name@example.co.uk") == "user.name@example.co.uk"
        assert validate_email_address("user+tag@example.com") == "user+tag@example.com"

    def test_invalid_email_empty(self):
        """Test empty email."""
        with pytest.raises(ValidationError):
            validate_email_address("")
        with pytest.raises(ValidationError):
            validate_email_address("   ")
        with pytest.raises(ValidationError):
            validate_email_address(None)

    def test_invalid_email_format(self):
        """Test invalid email formats."""
        with pytest.raises(ValidationError):
            validate_email_address("invalid")
        with pytest.raises(ValidationError):
            validate_email_address("@example.com")
        with pytest.raises(ValidationError):
            validate_email_address("user@")
        with pytest.raises(ValidationError):
            validate_email_address("user@.com")


class TestNameValidation:
    """Test name validation."""

    def test_valid_name(self):
        """Test valid names."""
        assert validate_name("John Doe") == "John Doe"
        assert validate_name("  John Doe  ") == "John Doe"
        assert validate_name("A" * 100) == "A" * 100

    def test_invalid_name_empty(self):
        """Test empty name."""
        with pytest.raises(ValidationError):
            validate_name("")
        with pytest.raises(ValidationError):
            validate_name("   ")

    def test_invalid_name_too_short(self):
        """Test name too short."""
        with pytest.raises(ValidationError):
            validate_name("A")

    def test_invalid_name_too_long(self):
        """Test name too long."""
        with pytest.raises(ValidationError):
            validate_name("A" * 101)


class TestDescriptionValidation:
    """Test description validation."""

    def test_valid_description(self):
        """Test valid descriptions."""
        desc = "This is a valid description with enough characters"
        assert validate_description(desc) == desc
        assert validate_description("  " + desc + "  ") == desc

    def test_invalid_description_empty(self):
        """Test empty description."""
        with pytest.raises(ValidationError):
            validate_description("")
        with pytest.raises(ValidationError):
            validate_description("   ")

    def test_invalid_description_too_short(self):
        """Test description too short."""
        with pytest.raises(ValidationError):
            validate_description("Too short")

    def test_invalid_description_too_long(self):
        """Test description too long."""
        with pytest.raises(ValidationError):
            validate_description("A" * 2001)


class TestTopKValidation:
    """Test top_k validation."""

    def test_valid_top_k(self):
        """Test valid top_k values."""
        assert validate_top_k(1) == 1
        assert validate_top_k(5) == 5
        assert validate_top_k(100) == 100
        assert validate_top_k("10") == 10

    def test_invalid_top_k_zero(self):
        """Test top_k = 0."""
        with pytest.raises(ValidationError):
            validate_top_k(0)

    def test_invalid_top_k_negative(self):
        """Test negative top_k."""
        with pytest.raises(ValidationError):
            validate_top_k(-1)

    def test_invalid_top_k_too_large(self):
        """Test top_k too large."""
        with pytest.raises(ValidationError):
            validate_top_k(101)

    def test_invalid_top_k_not_number(self):
        """Test non-numeric top_k."""
        with pytest.raises(ValidationError):
            validate_top_k("abc")


class TestUserIdValidation:
    """Test user_id validation."""

    def test_valid_user_id(self):
        """Test valid user IDs."""
        assert validate_user_id(1) == 1
        assert validate_user_id(100) == 100
        assert validate_user_id("50") == 50

    def test_invalid_user_id_zero(self):
        """Test user_id = 0."""
        with pytest.raises(ValidationError):
            validate_user_id(0)

    def test_invalid_user_id_negative(self):
        """Test negative user_id."""
        with pytest.raises(ValidationError):
            validate_user_id(-1)

    def test_invalid_user_id_not_number(self):
        """Test non-numeric user_id."""
        with pytest.raises(ValidationError):
            validate_user_id("abc")
