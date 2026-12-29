import json
from datetime import UTC, datetime, timedelta

import pytest
from redis.exceptions import RedisError

from app.models.user import User
from app.models.webhook_request import WebhookRequest
from app.routers import webhook as webhook_router
from app.schemas.endpoint import EndpointCreate
from app.services.endpoint_service import create_endpoint


def test_receive_webhook_success(client, db_session):
    user = User(
        full_name="Webhook Route",
        email="webhook-route@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Route Test Hook",
        ),
        user_id=user.id,
    )

    response = client.post(
        f"/api/webhooks/{webhook_token}",
        json={
            "message": "Hello webhook",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Webhook received successfully"
    assert "request_id" in response.json()

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is not None
    assert saved_request.method == "POST"
    assert json.loads(saved_request.body) == {"message": "Hello webhook"}


def test_receive_webhook_invalid_token(client):
    response = client.post(
        "/api/webhooks/whsec_invalid_token",
        json={"message": "Hello"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == ("Webhook endpoint not found or inactive.")


def test_receive_webhook_inactive_endpoint(client, db_session):
    user = User(
        full_name="Inactive Webhook ",
        email="webhook-inactive@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Inactive Test",
        ),
        user_id=user.id,
    )

    endpoint.is_active = False
    db_session.commit()

    response = client.post(
        f"/api/webhooks/{webhook_token}",
        json={
            "message": "Hello webhook",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == ("Webhook endpoint not found or inactive.")


@pytest.mark.parametrize("method", ["GET", "POST", "PUT", "PATCH", "DELETE"])
def test_receive_webhook_different_method(client, db_session, method):
    user = User(
        full_name="Webhook Method Test",
        email="webhook-method@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Method test hook",
        ),
        user_id=user.id,
    )

    response = client.request(
        method,
        f"/api/webhooks/{webhook_token}",
    )

    assert response.status_code == 200

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is not None
    assert saved_request.method == method


def test_receive_webhook_redacts_sensitive_headers(client, db_session):
    user = User(
        full_name="Header Security",
        email="header-security@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Header Security Hook",
        ),
        user_id=user.id,
    )

    response = client.post(
        f"/api/webhooks/{webhook_token}",
        headers={
            "Authorization": "Bearer secret-token",
            "X-API-KEY": "my-secret-api-key",
            "Content-Type": "application/json",
        },
        json={"message": "Hello"},
    )

    assert response.status_code == 200

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request.headers["authorization"] == "[REDACTED]"
    assert saved_request.headers["x-api-key"] == "[REDACTED]"
    assert saved_request.headers["content-type"] == "application/json"


def test_receive_webhook_redacts_sensitive_query_params(client, db_session):
    user = User(
        full_name="Query Security",
        email="query-security@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Query Security Hook",
        ),
        user_id=user.id,
    )

    response = client.post(
        f"/api/webhooks/{webhook_token}",
        params={
            "token": "secret_token",
            "api_key": "secret-api-key",
            "name": "test-event",
        },
        json={"message": "Hello"},
    )

    assert response.status_code == 200

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request.query_params["token"] == "[REDACTED]"
    assert saved_request.query_params["api_key"] == "[REDACTED]"
    assert saved_request.query_params["name"] == "test-event"


def test_receive_webhook_payload_too_large(client, db_session):
    user = User(
        full_name="Large Payload User",
        email="large-payload@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Large Payload Hook",
        ),
        user_id=user.id,
    )

    large_payload = "x" * (1024 * 1024 + 1)

    response = client.post(
        f"/api/webhooks/{webhook_token}",
        content=large_payload,
    )

    assert response.status_code == 413

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is None


def test_receive_webhook_without_body(client, db_session):
    user = User(
        full_name="Empty Body User",
        email="empty-body@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Empty Body Hook",
        ),
        user_id=user.id,
    )

    response = client.get(
        f"/api/webhooks/{webhook_token}",
    )

    assert response.status_code == 200

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is not None
    assert saved_request.method == "GET"
    assert saved_request.body is None


def test_receive_webhook_captures_source_ip(client, db_session):
    user = User(
        full_name="Source IP User",
        email="source-ip@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Source IP Hook",
        ),
        user_id=user.id,
    )

    response = client.post(
        f"/api/webhooks/{webhook_token}",
        json={"message": "Hello"},
    )

    assert response.status_code == 200

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is not None
    assert saved_request.source_ip is not None
    assert saved_request.source_ip == "testclient"


def test_receive_webhook_records_timestamp(client, db_session):
    user = User(
        full_name="Timestamp User",
        email="timestamp@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Time Stamp Hook",
        ),
        user_id=user.id,
    )

    response = client.post(f"/api/webhooks/{webhook_token}", json={"message": "Hello"})

    assert response.status_code == 200

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is not None
    assert saved_request.received_at is not None


def test_receive_webhook_stores_request_under_correct_endpoint(client, db_session):
    user = User(
        full_name="Endpoint Isolation User",
        email="isolation@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint_one, webhook_token_one = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Endpoint Isolation Hook",
        ),
        user_id=user.id,
    )

    endpoint_two, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Endpoint Isolation Hook Two",
        ),
        user_id=user.id,
    )

    response = client.post(
        f"/api/webhooks/{webhook_token_one}",
        json={"message": "Endpoint One event."},
    )

    assert response.status_code == 200

    saved_request = db_session.query(WebhookRequest).all()

    assert len(saved_request) == 1
    assert saved_request[0].endpoint_id == endpoint_one.id
    assert saved_request[0].endpoint_id != endpoint_two.id


def test_receive_webhook_does_not_store_raw_token(client, db_session):
    user = User(
        full_name="Raw Token User",
        email="raw-token@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Raw Token Hook",
        ),
        user_id=user.id,
    )

    response = client.post(f"/api/webhooks/{webhook_token}", json={"message": "Hello"})

    assert response.status_code == 200

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is not None
    assert webhook_token not in str(saved_request.headers)
    assert webhook_token not in str(saved_request.query_params)
    assert webhook_token not in str(saved_request.body or "")
    assert endpoint.token_hash != webhook_token


def test_receive_webhook_expired_endpoint(client, db_session):
    user = User(
        full_name="Expired Webhook User",
        email="expired-webhook@example.com",
        hashed_password="test-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Expired Hook",
        ),
        user_id=user.id,
    )

    endpoint.expires_at = datetime.now(UTC) - timedelta(minutes=5)
    db_session.commit()

    response = client.post(
        f"/api/webhooks/{webhook_token}",
        json={"message": "This should be rejected."},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook endpoint not found or inactive."

    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )

    assert saved_request is None


@pytest.mark.anyio
async def test_webhook_rate_limit_returns_429(client, clean_rate_limit):
    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Rate-Limit User",
            "email": "rate-limit@example.com",
            "password": "test-hash",
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "rate-limit@example.com",
            "password": "test-hash",
        },
    )
    assert login_response.status_code == 200

    access_token = login_response.json()["access_token"]

    endpoint_response = client.post(
        "/api/endpoints/",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"name": "Rate Limit Test"},
    )
    assert endpoint_response.status_code == 201

    webhook_token = endpoint_response.json()["webhook_token"]

    # await clean_rate_limit(endpoint_response.json()["id"])

    # redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    # redis_client.delete(f"webhook:rate_limit:{endpoint_response.json()['id']}")

    for _ in range(60):
        response = client.post(
            f"/api/webhooks/{webhook_token}",
            json={
                "message": "Test",
            },
        )
        assert response.status_code == 200

    response_1 = client.post(
        f"/api/webhooks/{webhook_token}",
        json={"message": "One request too many"},
    )
    assert response_1.status_code == 429
    assert response_1.json()["detail"] == "Rate limit exceeded. Try again later."
    assert "Retry-After" in response_1.headers


@pytest.mark.anyio
async def test_webhook_returns_503_when_redis_unavailable(
    client, db_session, monkeypatch, caplog
):
    user = User(
        full_name="Redis Failure Test",
        email="redis-failure@example.com",
        hashed_password="test-hash",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="Redis Failure Hook"),
        user_id=user.id,
    )

    async def simulate_redis_failure(**kwargs):
        raise RedisError("Redis Unavailable")

    monkeypatch.setattr(webhook_router, "check_rate_limit", simulate_redis_failure)

    response = client.post(
        f"/api/webhooks/{webhook_token}", json={"message": "Test redis failure."}
    )
    assert response.status_code == 503
    assert response.json()["detail"] == ("Webhook service temporarily unavailable.")
    saved_request = (
        db_session.query(WebhookRequest)
        .filter(WebhookRequest.endpoint_id == endpoint.id)
        .first()
    )
    assert saved_request is None
    assert "Redis rate-limit check failed" in caplog.text
    assert f"endpoint_id={endpoint.id}" in caplog.text
