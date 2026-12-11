import pytest
from pydantic import ValidationError

from app.models.user import User, hash_password, verify_password
from app.schemas.base import UserCreate
from app.schemas.user import UserRead


def test_password_hashing_helpers():
    password_hash = hash_password("SecurePass123")

    assert password_hash != "SecurePass123"
    assert verify_password(password_hash, "SecurePass123") is True
    assert verify_password(password_hash, "WrongPass123") is False


def test_user_model_password_hash_and_alias():
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=User.hash_password("SecurePass123"),
    )

    assert user.verify_password("SecurePass123") is True
    assert user.verify_password("WrongPass123") is False
    assert user.password == user.password_hash


def test_user_create_validates_email_and_password():
    user = UserCreate(
        username="testuser",
        email="test@example.com",
        password="SecurePass123",
    )
    assert str(user.email) == "test@example.com"

    with pytest.raises(ValidationError):
        UserCreate(username="testuser", email="invalid", password="SecurePass123")


def test_user_read_excludes_password():
    fields = UserRead.model_fields

    assert "password" not in fields
    assert "password_hash" not in fields
