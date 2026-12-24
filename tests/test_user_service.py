from unittest.mock import MagicMock
import pytest
from sqlalchemy.exc import IntegrityError

from app.schemas.user import UserCreate
from app.services.user_service import create_user
from app.models.user import User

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


def test_create_user_rolls_back_on_database_integrity_error(db_session):
    user_data = UserCreate(
        full_name="Test User",
        email="duplicate@example.com",
        password="Password123"
    )

    existing_user = User(
        full_name="Existing User",
        email="duplicate@example.com",
        hashed_password="Password123"

    )
    db_session.add(existing_user)
    db_session.commit()

    with pytest.raises(IntegrityError):
        create_user(db_session, user_data)

    assert db_session.is_active is True

    users = db_session.query(User).filter(
        User.email == "duplicate@example.com"
        ).all()
    assert len(users) == 1
    assert users[0].full_name == "Existing User"