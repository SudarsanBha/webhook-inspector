from unittest.mock import patch

import pytest

from app.models.user import User
from app.models.webhook_request import WebhookRequest
from app.schemas.endpoint import EndpointCreate
from app.services.endpoint_service import create_endpoint
from app.services.webhook_service import (
    create_webhook_request,
    get_endpoint_requests,
    get_webhook_request_by_id,
    replay_webhook_request,
)


def test_create_webhook_request_success(db_session):
    user = User(
        full_name="Webhook Service User",
        email="webhook-service@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Service Test Hook",
        ),
        user_id=user.id,
    )

    webhook_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        headers={
            "content-type": "application/json",
        },
        query_params={
            "source": "test",
        },
        body='{"message": "Hello Webhook"}',
        source_ip="127.0.0.1",
    )

    assert webhook_request is not None
    assert webhook_request.endpoint_id == endpoint.id
    assert webhook_request.method == "POST"
    assert webhook_request.headers == {
        "content-type": "application/json",
    }
    assert webhook_request.body == '{"message": "Hello Webhook"}'
    assert webhook_request.source_ip == "127.0.0.1"
    assert webhook_request.received_at is not None


def test_create_webhook_request_supports_different_methods(db_session):
    user = User(
        full_name="HTTP Methods User",
        email="http-methods@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="HTTP methods hook",
        ),
        user_id=user.id,
    )

    for method in ["GET", "POST", "PATCH", "DELETE"]:
        webhook_request = create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method=method,
            headers={},
            query_params={},
            body=None,
            source_ip="127.0.0.1",
        )

    assert webhook_request.method == method


def test_create_webhook_request_rolls_back_on_commit_failures(db_session):
    user = User(
        full_name="Rollback Test User",
        email="rollback@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Rollback Test Hook",
        ),
        user_id=user.id,
    )

    with (
        patch.object(
            db_session,
            "commit",
            side_effect=Exception("Database commit failed"),
        ),
        pytest.raises(Exception, match="Database commit failed"),
    ):
        create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method="POST",
            headers={},
            query_params={},
            body=None,
            source_ip=None,
        )

    assert db_session.is_active is True
    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )
    assert saved_request is None


def test_get_endpoint_requests_success(db_session):
    user = User(
        full_name="History Test User",
        email="history-test@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="History Test Hook",
        ),
        user_id=user.id,
    )

    first_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="GET",
        headers={},
        query_params={},
        body="First request",
        source_ip="127.0.0.1",
    )

    second_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="GET",
        headers={},
        query_params={},
        body=None,
        source_ip="127.0.0.1",
    )

    requests, total = get_endpoint_requests(
        db=db_session,
        endpoint_id=endpoint.id,
    )

    assert total == 2
    assert len(requests) == 2
    assert requests[0].id == second_request.id
    assert requests[1].id == first_request.id


def test_get_endpoint_requests_pagination(db_session):
    user = User(
        full_name="Pagination Test User",
        email="pagination-test@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Pagination Test Hook",
        ),
        user_id=user.id,
    )

    for number in range(5):
        create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method="POST",
            headers={},
            query_params={},
            body=f"Request{number}",
            source_ip="127.0.0.1",
        )

    requests, total = get_endpoint_requests(
        db=db_session,
        endpoint_id=endpoint.id,
        limit=2,
        offset=1,
    )

    assert total == 5
    assert len(requests) == 2


def test_get_endpoint_requests_empty(db_session):
    requests, total = get_endpoint_requests(
        db=db_session,
        endpoint_id=999,
    )

    assert total == 0
    assert requests == []


def test_get_webhook_request_by_id_success(db_session):
    user = User(
        full_name="Request Test User",
        email="request-test@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Request Test Hook",
        ),
        user_id=user.id,
    )

    created_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        headers={"content-type": "application/json"},
        query_params={},
        body='{"message" : "Hello"}',
        source_ip="127.0.0.1",
    )

    result = get_webhook_request_by_id(
        db=db_session,
        endpoint_id=endpoint.id,
        request_id=created_request.id,
    )

    assert result is not None
    assert result.id == created_request.id
    assert result.endpoint_id == endpoint.id
    assert result.method == "POST"


def test_get_webhook_request_wrong_endpoint(db_session):
    result = get_webhook_request_by_id(
        db=db_session,
        endpoint_id=999,
        request_id=1,
    )

    assert result is None


def test_reply_webhook_request_success(db_session):
    user = User(
        full_name="Reply Test User",
        email="reply-test@example.com",
        hashed_password="test-hash",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Test Reply Test Hook",
        ),
        user_id=user.id,
    )

    original_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        headers={
            "content-type": "application/json",
        },
        query_params={
            "source": "test",
        },
        body='{"message": "Hello Webhook"}',
        source_ip="127.0.0.1",
    )

    replied_request = replay_webhook_request(
        db=db_session,
        original_request=original_request,
    )

    assert replied_request.id != original_request.id
    assert replied_request.endpoint_id == original_request.endpoint_id
    assert replied_request.method == original_request.method
    assert replied_request.headers == original_request.headers
    assert replied_request.query_params == original_request.query_params
    assert replied_request.body == original_request.body
    assert replied_request.source_ip == original_request.source_ip
    assert original_request.id is not None
    assert original_request.body == '{"message": "Hello Webhook"}'
