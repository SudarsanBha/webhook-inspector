import pytest
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.models.user import User
from app.models.endpoint import WebhookEndpoint
from app.schemas.endpoint import EndpointCreate, EndpointUpdate
from app.services.endpoint_service import (
    create_endpoint,
    get_user_endpoints,
    get_user_endpoint_by_id,
    update_user_endpoint,
    delete_user_endpoint,
    get_active_endpoint_by_token,
)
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
    saved_endpoint = db_session.query(WebhookEndpoint).filter(
        WebhookEndpoint.name == "Rollback test hook"
    ).first()
    assert saved_endpoint is None

def test_get_user_endpoints_returns_empty_list(db_session):
    endpoints, total = get_user_endpoints(
        db=db_session,
        user_id=1,
    )

    assert endpoints == []
    assert total == 0


def test_get_user_endpoints_returns_only_users_endpoints(db_session):
    user_one = User(
        full_name = "Service User",
        email="service@example.com",
        hashed_password="test-hash",
    )
    user_two = User(
        full_name = "Service User Two",
        email="service2@example.com",
        hashed_password="test-hash",
    )

    db_session.add_all([user_one, user_two])
    db_session.commit()
    db_session.refresh(user_one)
    db_session.refresh(user_two)

    endpoint_data_one = EndpointCreate(name="User One Hook")
    endpoint_data_two = EndpointCreate(name="User Two Hook")

    create_endpoint(db_session, endpoint_data_one, user_one.id)
    create_endpoint(db_session, endpoint_data_two, user_two.id)

    endpoints, total = get_user_endpoints(
        db=db_session,
        user_id = user_one.id,
    )

    assert total == 1
    assert len(endpoints) == 1
    assert endpoints[0].name == "User One Hook"
    assert endpoints[0].user_id == user_one.id


def test_get_user_endpoint_by_id_returns_correct_endpoint(db_session):
    user = User(
        full_name="Retrieval Service User",
        email="retrieval-service@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint_data = EndpointCreate(
        name="Service Retrieval Hook"
    )

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=endpoint_data,
        user_id=user.id,
    )

    retrieved_endpoint = get_user_endpoint_by_id(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=user.id,
    )

    assert retrieved_endpoint is not None
    assert retrieved_endpoint.id == endpoint.id
    assert retrieved_endpoint.name == "Service Retrieval Hook"
    assert retrieved_endpoint.user_id == user.id


def test_get_user_endpoint_by_id_rejects_another_users_endpoint(db_session):
    owner = User(
        full_name="Endpoint Owner",
        email="owner@example.com",
        hashed_password="test-hash",
    )

    another_user = User(
        full_name="Another User",
        email="another@example.com",
        hashed_password="test-hash",
    )

    db_session.add_all([owner, another_user])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(another_user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="Private Hook"),
        user_id=owner.id,
    )

    retrieved_endpoint = get_user_endpoint_by_id(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=another_user.id,
    )

    assert retrieved_endpoint is None


def test_update_user_endpoint_changes_name(db_session):
    user = User(
        full_name="Update Service User",
        email="update-service@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Original Hook",
        ),
        user_id=user.id
    )

    updated_endpoint = update_user_endpoint(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=user.id,
        endpoint_data = EndpointUpdate(
            name="Updated Hook"
        )
    )

    assert updated_endpoint is not None
    assert updated_endpoint.name == "Updated Hook"
    assert updated_endpoint.user_id == user.id


def test_update_user_endpoint_deactivates_endpoint(db_session):
    user = User(
        full_name= "Deactivate Service User",
        email="deactivate-service@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        user_id=user.id,
        endpoint_data=EndpointCreate(
            name="Active Hook"
        ),
    )

    updated_endpoint=update_user_endpoint(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=user.id,
        endpoint_data=EndpointUpdate(
            is_active=False
        ),
    )

    assert updated_endpoint is not None
    assert updated_endpoint.is_active is False
    assert updated_endpoint.name == "Active Hook"


def test_update_user_endpoint_reactivates_endpoint(db_session):
    user = User(
        full_name="Reactivate Service User",
        email="reactivate-service@example.com",
        hashed_password="test-user"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Inactive Hook"
        ),
        user_id=user.id,
    )

    endpoint.is_active = False
    db_session.commit()

    updated_endpoint = update_user_endpoint(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=user.id,
        endpoint_data=EndpointUpdate(
            is_active=True
        ),
    )

    assert updated_endpoint is not None
    assert updated_endpoint.is_active is True


def test_update_user_endpoint_changes_name_and_status(db_session):
    user = User(
        full_name="Combined Service User",
        email="combined-service@example.com",
        hashed_password="test-user"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Original Hook"
        ),
        user_id=user.id,
    )

    updated_endpoint = update_user_endpoint(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=user.id,
        endpoint_data=EndpointUpdate(
            name="Updated Hook",
            is_active=False,
        ),
    )

    assert updated_endpoint is not None
    assert updated_endpoint.is_active is False
    assert updated_endpoint.name == "Updated Hook"


def test_update_user_endpoint_returns_none_for_nonexistent_endpoint(db_session):
    user = User(
        full_name="Non-Existent Service User",
        email="non-existent-service@example.com",
        hashed_password="test-user"
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    updated_endpoint = update_user_endpoint(
        db=db_session,
        endpoint_id=999,
        user_id=user.id,
        endpoint_data=EndpointUpdate(
            name="Updated Hook",
            is_active=False,
        ),
    )

    assert updated_endpoint is None


def test_update_user_endpoint_rejects_another_users_endpoint(db_session):
    owner = User(
        full_name="Endpoint Owner",
        email="owner@example.com",
        hashed_password="test-hash"
    )

    another_user = User(
        full_name="another user",
        email="another@example.com",
        hashed_password="test-hash"
    )

    db_session.add_all([owner, another_user])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(another_user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Owner Hook"
        ),
        user_id=owner.id
    )

    updated_endpoint = update_user_endpoint(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=another_user.id,
        endpoint_data=EndpointUpdate(
            name="Try changing another user's hook."
        )
    )
    assert updated_endpoint is None
    assert endpoint.name == "Owner Hook"


def test_delete_user_endpointsuccess(db_session):
    owner = User(
        full_name="Endpoint Owner",
        email="owner@example.com",
        hashed_password="test-hash"
    )

    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Owner Hook"
        ),
        user_id=owner.id
    )

    deleted_endpoint = delete_user_endpoint(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=owner.id
    )
    assert deleted_endpoint is True

    remaining_endpoint = get_user_endpoint_by_id(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=owner.id
    )

    assert remaining_endpoint is None


def test_delete_user_endpoint_returns_false_nonexistent_endpoint(db_session):
    owner = User(
        full_name="Endpoint Owner",
        email="owner@example.com",
        hashed_password="test-hash"
    )

    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    deleted_endpoint = delete_user_endpoint(
        db=db_session,
        endpoint_id=999,
        user_id=owner.id
    )
    assert deleted_endpoint is False


def test_delete_user_endpoint_rejects_another_users_endpoint(db_session):
    owner = User(
        full_name="Endpoint Owner",
        email="owner@example.com",
        hashed_password="test-hash"
    )

    another_user = User(
        full_name="another user",
        email="another@example.com",
        hashed_password="test-hash"
    )

    db_session.add_all([owner, another_user])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(another_user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Owner Hook"
        ),
        user_id=owner.id
    )

    deleted_endpoint = delete_user_endpoint(
        db=db_session,
        endpoint_id=endpoint.id,
        user_id=another_user.id
    )
    assert deleted_endpoint is False
    assert endpoint.name == "Owner Hook"


def test_create_endpoint_saves_expiration(db_session):
    user = User(
        full_name="Endpoint Test User",
        email="endpoint-test@example.com",
        hashed_password="test-hash",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    expiration = datetime.now(timezone.utc) + timedelta(days=7)

    endpoint_data = EndpointCreate(
        name="Temporary Hook",
        expires_at=expiration,
    )

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=endpoint_data,
        user_id=user.id,
    )

    db_session.refresh(endpoint)

    assert endpoint.expires_at is not None
    assert endpoint.expires_at.replace(tzinfo=timezone.utc) == expiration


def test_create_endpoint_without_expiration(db_session):
    user = User(
        full_name="Endpoint Test User",
        email="endpoint-test@example.com",
        hashed_password="test-hash",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint_data = EndpointCreate(
        name="Temporary Hook",
    )

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=endpoint_data,
        user_id=user.id,
    )

    db_session.refresh(endpoint)

    assert endpoint.expires_at is None


def test_get_active_endpoint_by_token_returns_endpoint(db_session):
    user = User(
        full_name="Webhook Token User",
        email="webhook-tok@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name='Token Lookup Hook',
        ),
        user_id=user.id,
    )

    retrieved_endpoint = get_active_endpoint_by_token(
        db=db_session,
        webhook_token=webhook_token,
    )

    assert retrieved_endpoint is not None
    assert retrieved_endpoint.id == endpoint.id
    assert retrieved_endpoint.name == "Token Lookup Hook"
    assert retrieved_endpoint.is_active is True


def test_get_active_endpoint_by_token_returns_none_for_invalid_token(db_session):
    retrieved_endpoint = get_active_endpoint_by_token(
        db=db_session,
        webhook_token="whsec_invalid_token",
        )

    assert retrieved_endpoint is None


def test_get_active_endpoint_by_token_returns_none_for_inactive_endpoint(db_session):
    user = User(
        full_name="Inactive Webhook User",
        email="inactive-webhook@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name='Inactive Hook',
        ),
        user_id=user.id,
    )

    endpoint.is_active = False
    db_session.commit()

    retrieved_endpoint = get_active_endpoint_by_token(
        db=db_session,
        webhook_token=webhook_token,
    )

    assert retrieved_endpoint is None


def test_get_active_endpoint_by_token_returns_none_for_expired_endpoint(db_session):
    user = User(
        full_name="Expired Webhook User",
        email="expired-webhook@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    expiration = datetime.now(timezone.utc) + timedelta(days=1)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Expired Hook",
            expires_at=expiration,
        ),
        user_id=user.id,
    )

    endpoint.expires_at = (
        datetime.now(timezone.utc) - timedelta(days=1)
    )
    db_session.commit()

    retrieved_endpoint = get_active_endpoint_by_token(
        db=db_session,
        webhook_token=webhook_token,
    )

    assert retrieved_endpoint is None


def test_get_active_endpoint_by_token_accepts_no_expiration(db_session):
    user = User(
        full_name="no Expired Webhook User",
        email="no-expiration-webhook@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Permanent Hook",
        ),
        user_id=user.id,
    )

    retrieved_endpoint = get_active_endpoint_by_token(
        db=db_session,
        webhook_token=webhook_token,
    )

    assert retrieved_endpoint is not None
    assert retrieved_endpoint.id == endpoint.id
    assert retrieved_endpoint.expires_at is None


def test_get_acttive_endpoint_by_token_accepts_future_expiration(db_session):
    user = User(
        full_name="Future Expired Webhook User",
        email="future-expiration-webhook@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    expiration = datetime.now(timezone.utc) + timedelta(days=7)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Future Expiration Hook",
            expires_at=expiration
        ),
        user_id=user.id,
    )

    retrieved_endpoint = get_active_endpoint_by_token(
        db=db_session,
        webhook_token=webhook_token,
    )
    assert retrieved_endpoint is not None
    assert retrieved_endpoint.id == endpoint.id


def test_get_active_endpoint_by_token_handles_naive_future_expiration(db_session):
    user = User(
        full_name="Naive Expiration Webhook User",
        email="naive-expiration-webhook@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Naive Expiration Hook",
        ),
        user_id=user.id,
    )

    endpoint.expires_at = (
        datetime.now(timezone.utc) + timedelta(days=7)
    ).replace(tzinfo=None)

    db_session.commit()
    db_session.refresh(endpoint)

    retrieved_endpoint = get_active_endpoint_by_token(
        db=db_session,
        webhook_token=webhook_token,
    )
    assert retrieved_endpoint is not None
    assert retrieved_endpoint.id == endpoint.id
    assert endpoint.expires_at.tzinfo is None


def test_get_active_endpoint_by_token_with_aware_future_expiration(db_session):
    endpoint = SimpleNamespace(
        id=1,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )

    class FakeDB:
        def scalar(self, query):
            return endpoint

    retrieved_endpoint = get_active_endpoint_by_token(
        db=FakeDB(),
        webhook_token="whsec_test_token",
    )
    assert retrieved_endpoint is endpoint