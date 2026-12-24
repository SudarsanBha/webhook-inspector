from datetime import timezone, datetime, timedelta

import app.services.retention_service as retention_service
from app.models.user import User
from app.schemas.endpoint import EndpointCreate
from app.services.endpoint_service import create_endpoint
from app.services.webhook_service import create_webhook_request
from app.services.retention_service import (
    delete_old_webhook_requests,
    delete_expired_endpoints,
)

def test_delete_old_webhook_requests(db_session):
    user = User(
        full_name="Retention Test User",
        email="retention@example.com",
        hashed_password="hashed-test",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Retention Test Hook"
        ),
        user_id=user.id,
    )

    old_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        query_params={},
        headers={},
        body="Old request",
        source_ip="127.0.0.1",
    )

    new_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        query_params={},
        headers={},
        body="Recent request",
        source_ip="127.0.0.1",
    )

    retention_days = 30

    old_request.received_at = (
        datetime.now(timezone.utc) - timedelta(days=retention_days + 1)
    )

    new_request.received_at = (
        datetime.now(timezone.utc) - timedelta(days=retention_days - 1)
    )

    db_session.commit()

    deleted_count = delete_old_webhook_requests(db=db_session)
    assert deleted_count == 1

    remaining_requests = db_session.query(type(old_request)).all()
    assert len(remaining_requests) == 1
    assert remaining_requests[0].id == new_request.id


def test_delete_old_webhook_requests_when_none_exists(db_session):
    deleted_count = delete_old_webhook_requests(db=db_session)

    assert deleted_count == 0


def test_delete_expired_endpoints(db_session):
    user = User(
        full_name="Expired endpoint Test User",
        email="expired@example.com",
        hashed_password="hashed-test",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    expired_endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Expired endpoint Test Hook",
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        ),
        user_id=user.id,
    )

    expired_endpoint.expires_at = (
        datetime.now(timezone.utc) - timedelta(days=1)
    )
    db_session.commit()

    active_endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Expired endpoint Test Hook",
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        ),
        user_id=user.id,
    )

    deleted_count = delete_expired_endpoints(db=db_session)
    assert deleted_count == 1
    assert db_session.get(type(expired_endpoint), expired_endpoint.id) is None
    assert db_session.get(type(active_endpoint), active_endpoint.id) is not None


def test_delete_expired_endpoints_also_deletes_requests(db_session):
    user = User(
        full_name="CASCASE retention Test User",
        email="cascade@example.com",
        hashed_password="hashed-test",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    expired_endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Expired CASCADE Test Hook",
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        ),
        user_id=user.id,
    )

    expired_endpoint.expires_at = (
        datetime.now(timezone.utc) - timedelta(days=1)
    )
    db_session.commit()

    webhook_request = create_webhook_request(
        db=db_session,
        endpoint_id=expired_endpoint.id,
        method="POST",
        headers={},
        query_params={},
        body="Test payload",
        source_ip="127.0.0.1",
    )

    request_id=webhook_request.id
    endpoint_id=expired_endpoint.id

    deleted_count = delete_expired_endpoints(db=db_session)

    assert deleted_count == 1
    assert db_session.get(type(expired_endpoint), endpoint_id) is None
    assert db_session.get(type(webhook_request), request_id) is None


def test_delete_expired_endpoints_preserves_endpoints_without_expiration(db_session):
    user = User(
        full_name="permanent endpoint Test User",
        email="permanent@example.com",
        hashed_password="hashed-test",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    permanent_endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Permanent endpoint Test Hook",
        ),
        user_id=user.id,
    )

    deleted_count = delete_expired_endpoints(db=db_session)
    assert deleted_count == 0
    assert db_session.get(type(permanent_endpoint), permanent_endpoint.id) is not None


def test_delete_old_webhook_requests_preserves_request_at_cutoff(db_session, monkeypatch):
    user = User(
        full_name="Boundry Test User",
        email="boundry@example.com",
        hashed_password="hashed-test",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Boundry Test Hook"
        ),
        user_id=user.id,
    )

    fixed_now = datetime(2026, 12, 24, 12, 0, 0, tzinfo=timezone.utc)
    retention_days = 30

    cutoff_time = fixed_now - timedelta(days=retention_days)

    request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        query_params={},
        headers={},
        body="Boundry request",
        source_ip="127.0.0.1",
    )

    request.received_at = cutoff_time
    db_session.commit()

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return fixed_now.replace(tzinfo=None)
            return fixed_now.astimezone(tz)

    monkeypatch.setattr(retention_service, "datetime", FixedDateTime)

    deleted_count = delete_old_webhook_requests(db=db_session)
    assert deleted_count == 0
    assert db_session.get(type(request), request.id) is not None