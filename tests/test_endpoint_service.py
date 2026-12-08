import pytest
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.schemas.endpoint import EndpointCreate
from app.services.endpoint_service import create_endpoint
from app.core.webhook_security import hash_webhook_token

def test_create_endpoint_success(db_session):
    # CREATE A TEST USER
    user = User(
        full_name="Endpoint Test User",
        email="endpoint-test@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    # Prepare endpoint creation data.
    endpoint_data = EndpointCreate(
        name="Stripe Webhook",
    )

    # Create the endpoint
    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=endpoint_data,
        user_id=user.id,
    )

    # Verify endpoint creation
    assert endpoint.id is not None
    assert endpoint.name == "Stripe Webhook"
    assert endpoint.is_active is True
    assert endpoint.user_id == user.id

    # Vrify token handeling
    assert webhook_token.startswith("whsec_")
    assert endpoint.token_hash == hash_webhook_token(webhook_token)
    assert endpoint.token_hash != webhook_token


def test_create_endpoint_rolls_back_on_integrity_error(db_session, monkeypatch):
    rollback_called = False

    original_rollback = db_session.rollback

    def raise_integrity_error():
        raise IntegrityError(
            "INSERT",
            {},
            Exception("Simulated database error"),
        )


    def track_rollback():
        nonlocal rollback_called
        rollback_called = True
        original_rollback()


    monkeypatch.setattr(
        db_session,
        "commit",
        raise_integrity_error,
    )

    monkeypatch.setattr(
        db_session,
        "rollback",
        track_rollback,
    )

    endpoint_data = EndpointCreate(
        name="Rollback test hook"
    )

    with pytest.raises(IntegrityError):
        create_endpoint(
            db=db_session,
            endpoint_data=endpoint_data,
            user_id=1,
        )

    assert rollback_called is True