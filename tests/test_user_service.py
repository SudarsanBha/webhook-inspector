from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError
from app.schemas.user import UserCreate
from app.services.user_service import create_user

def test_create_user_rolls_back_on_integrity_error():
    db=MagicMock()

    db.commit.side_effect = IntegrityError(
        "INSERT INTO users",
        {},
        Exception("Database error"),
    )

    user_data = UserCreate(
        full_name="Test User",
        email="test@example.com",
        password="Password123"
    )

    with pytest.raises(IntegrityError):
        create_user(db, user_data)

    db.rollback.assert_called_once()