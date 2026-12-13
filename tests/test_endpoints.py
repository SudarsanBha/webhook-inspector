from datetime import datetime, timedelta, timezone
from app.models.endpoint import WebhookEndpoint
from app.core.webhook_security import hash_webhook_token
from app.models.user import User

from sqlalchemy.exc import IntegrityError

def test_create_endpoint_success(client, db_session):
    # Register a user
    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Endpoint Test User",
            "email": "endpointapi@example.com",
            "password": "TestPass123",
        },
    )
    assert register_response.status_code == 201

    # Log in
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "endpointapi@example.com",
            "password": "TestPass123",
        },
    )
    assert login_response.status_code == 200

    access_token = login_response.json()["access_token"]

    # Create an endpoint using the access_token
    response = client.post(
        "/api/endpoints/",
        json={
            "name": "Stripe Webhook",
            "expires_at": (
                datetime.now(timezone.utc) + timedelta(days=7)
            ).isoformat(),
        },
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )
    # print("API response:", response.json())

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Stripe Webhook"
    assert data["is_active"] is True
    assert data["expires_at"] is not None
    assert data["webhook_token"].startswith("whsec_")
    assert "token_hash" not in data

    # Verify that the database stores only the token data
    endpoint = db_session.query(WebhookEndpoint).filter(WebhookEndpoint.name == "Stripe Webhook").first()

    assert endpoint is not None
    assert endpoint.token_hash == hash_webhook_token(
        data["webhook_token"]
    )
    assert endpoint.token_hash != data["webhook_token"]


def test_create_endpoint_without_authentication(client):
    response = client.post(
        "/api/endpoints/",
        json={
            "name": "Unauthorized Webhook",
        },
    )
    assert response.status_code == 401


def test_create_endpoint_with_invalid_name(client):
    response = client.post(
        "/api/endpoints/",
        json={
            "name": "A",
        },
    )
    assert response.status_code == 401


def test_create_endpoint_with_invalid_token(client):
    response = client.post(
        "/api/endpoints/",
        json={
            "name": "Invalid Token Webhook.",
        },
        headers={
            "Authorization": "Bearer invalid.token.value",
        },
    )
    assert response.status_code == 401


def test_create_endpoint_with_whitespace_name(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Whitespace test user",
            "email": "whitespace@example.com",
            "password": "TestPass123",
        },
    )

    login_response= client.post(
        "/api/auth/login",
        json={
            "email": "whitespace@example.com",
            "password": "TestPass123",
        }
    )

    access_token = login_response.json()["access_token"]

    response = client.post(
        "/api/endpoints/",
        json={
            "name": "    ",
        },
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )
    assert response.status_code == 422


def test_webhook_tokens_are_unique(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Token Test User",
            "email": "tokentest@example.com",
            "password": "TestPass123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "tokentest@example.com",
            "password": "TestPass123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    first_response = client.post(
        "/api/endpoints/",
        json={
            "name": "First Webhook"
        },
        headers=headers,
    )

    second_response = client.post(
        "/api/endpoints/",
        json={
            "name": "Second Webhook"
        },
        headers=headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    first_token = first_response.json()["webhook_token"]
    second_token = second_response.json()["webhook_token"]

    assert first_token != second_token


def test_endpoint_stores_token_hash_not_plaintext(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Hash test User",
            "email": "hash-test@example.com",
            "password": "TestPass123",
        },
    )

    login_response = client.post(
            "/api/auth/login",
            json={
            "email": "hash-test@example.com",
            "password": "TestPass123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.post(
        "/api/endpoints/",
        json={
            "name": "Hash test webhook",
        },
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )
    assert response.status_code == 201

    webhook_token = response.json()["webhook_token"]

    # Retrive the endpoint from the database
    endpoint = db_session.query(WebhookEndpoint).filter(WebhookEndpoint.name == "Hash test webhook").first()

    assert endpoint is not None
    assert endpoint.token_hash == hash_webhook_token(webhook_token)
    assert endpoint.token_hash != webhook_token
    assert len(endpoint.token_hash) == 64


def test_endpoint_belongs_to_authenticated_user(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Owner User",
            "email": "owner@example.com",
            "password": "TestUser123",
        },
    )

    client.post(
        "/api/auth/register",
        json={
            "full_name": "Other User",
            "email": "user@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "owner@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.post(
        "/api/endpoints/",
        json={
            "name": "Owner Webhook"
        },
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )
    assert response.status_code == 201

    owner = db_session.query(User).filter(User.email == "owner@example.com").first()
    other_user = db_session.query(User).filter(User.email == "user@example.com").first()

    endpoint = db_session.query(WebhookEndpoint).filter(WebhookEndpoint.name == "Owner Webhook").first()

    assert owner is not None
    assert other_user is not None
    assert endpoint is not None

    assert endpoint.user_id == owner.id
    assert endpoint.user_id != other_user.id


def test_endpoint_response_does_not_expose_token_hash(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "response test user",
            "email": "response@example.com",
            "password": "TestUser123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "response@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.post(
        "/api/endpoints/",
        json={
            "name": "Response test webhook"
        },
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert "webhook_token" in data
    assert data["webhook_token"].startswith("whsec_")
    assert "token_hash" not in data


def test_create_endpoint_handles_integrity_error(client, monkeypatch):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "integrity test user",
            "email": "integrity@example.com",
            "password": "TestUser123",
        }
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "integrity@example.com",
            "password": "TestUser123",
        },
    )
    access_token = login_response.json()["access_token"]

    # Simulate a database integrity error.
    def raise_integrity_error(*args, **kwargs):
        raise IntegrityError(
            "INSERT",
            {},
            Exception("Simulated database Error"),
        )
    monkeypatch.setattr(
        "app.routers.endpoints.create_endpoint",
        raise_integrity_error,
    )
    response = client.post(
        "/api/endpoints/",
        json={
            "name": "Integrity test webhook"
        },
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )

    assert response.status_code ==500
    assert response.json()["detail"] == (
        "Could not create webhook endpoint."
    )