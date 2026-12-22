from datetime import datetime, timedelta, timezone

from app.services.endpoint_service import create_endpoint
from app.schemas.endpoint import EndpointCreate
from app.services.webhook_service import create_webhook_request
from app.models.user import User
from app.models.webhook_request import WebhookRequest

def test_list_webhook_requests_success(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "History User",
            "email": "history@example.com",
            "password": "test-user123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "history@example.com",
            "password": "test-user123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers= {
        "Authorization": f"Bearer {access_token}"
    }

    user = db_session.query(User).filter(
        User.email == "history@example.com").first()

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="History Hook"),
        user_id=user.id,
    )

    """create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        headers={"content-type": "application/json"},
        query_params={},
        body='{"message": "Hello"}',
        source_ip="127.0.0.1",
    )
    """
    webhook_response = client.post(
        f"/api/webhooks/{webhook_token}",
        json={
            "message": "Hello"
        }
    )
    assert webhook_response.status_code == 200

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests",
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["method"] == "POST"
    assert response.json()["items"][0]["json_body"] == {
        "message": "Hello"
    }


def test_list_webhook_requests_without_token(client):
    response = client.get(
        "/api/webhooks/endpoints/1/requests",
    )
    assert response.status_code == 401


def test_list_webhook_requests_wrong_user(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "first User",
            "email": "first@example.com",
            "password": "test-user123",
        }
    )

    client.post(
        "/api/auth/register",
        json={
            "full_name": "second User",
            "email": "second@example.com",
            "password": "test-user123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "second@example.com",
            "password": "test-user123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers= {
        "Authorization": f"Bearer {access_token}"
    }

    first_user = db_session.query(User).filter(
        User.email == "first@example.com").first()

    endpoint, webhook_token = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="History Hook"),
        user_id=first_user.id,
    )

    webhook_response = client.post(
        f"/api/webhooks/{webhook_token}",
        json={
            "message": "Private event",
        },
    )
    assert webhook_response.status_code ==200

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests",
        headers=headers,
    )

    assert response.status_code == 404


def test_list_webhook_requests_pagination(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Pagination User",
            "email": "pagination@example.com",
            "password": "test-user123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "pagination@example.com",
            "password": "test-user123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers= {
        "Authorization": f"Bearer {access_token}"
    }

    user = db_session.query(User).filter(
        User.email == "pagination@example.com").first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="pagination Hook"),
        user_id=user.id,
    )

    for i in range(5):
        create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method="POST",
            headers={},
            query_params={},
            body=f"Request {i}",
            source_ip="127.0.0.1",
        )

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests?limit=2&offset=2",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 5
    assert response.json()["limit"] == 2
    assert response.json()["offset"] == 2
    assert len(response.json()["items"]) == 2


def test_get_webhook_request_success(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "first User",
            "email": "first@example.com",
            "password": "test-user123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "first@example.com",
            "password": "test-user123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers= {
        "Authorization": f"Bearer {access_token}"
    }

    user = db_session.query(User).filter(
        User.email == "first@example.com").first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="Detail Hook"),
        user_id=user.id,
    )

    webhook_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        headers={"content-type": "application/json"},
        query_params={"source": "test"},
        body='{"message": "Hello"}',
        source_ip="127.0.0.1",
    )

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests/{webhook_request.id}",
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()
    assert data["id"] == webhook_request.id
    assert data["method"] == "POST"
    assert data["headers"]["content-type"] == "application/json"
    assert data["query_params"]["source"] == "test"
    assert data["body"] == '{"message": "Hello"}'
    assert data["source_ip"] == "127.0.0.1"
    assert data["received_at"] is not None
    assert data["json_body"] == {"message": "Hello"}


def test_get_webhook_request_wrong_endpoint(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "first User",
            "email": "first@example.com",
            "password": "test-user123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "first@example.com",
            "password": "test-user123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers= {
        "Authorization": f"Bearer {access_token}"
    }

    user = db_session.query(User).filter(
        User.email == "first@example.com").first()

    endpoint_one, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="First Hook"),
        user_id=user.id,
    )
    endpoint_two, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="Second Hook"),
        user_id=user.id,
    )

    webhook_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint_one.id,
        method="POST",
        headers={},
        query_params={},
        body="Private request",
        source_ip="127.0.0.1",
    )

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint_two.id}/requests/{webhook_request.id}",
        headers=headers,
    )

    assert response.status_code == 404


def test_get_nonexistent_webhook_request(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Missing User",
            "email": "missing@example.com",
            "password": "test-user123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "missing@example.com",
            "password": "test-user123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers= {
        "Authorization": f"Bearer {access_token}"
    }

    user = db_session.query(User).filter(
        User.email == "missing@example.com").first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="Missing Hook"),
        user_id=user.id,
    )

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests/{999999}",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook request not found."


def test_get_webhook_request_without_token(client):
    response =client.get(
        "/api/webhooks/endpoints/1/requests/1"
    )

    assert response.status_code == 401


def test_get_webhook_request_nonexistent_endpoitn(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Missing Endpoint User",
            "email": "missing-endpoint@example.com",
            "password": "test-user123",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "missing-endpoint@example.com",
            "password": "test-user123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers= {
        "Authorization": f"Bearer {access_token}"
    }

    response = client.get(
        f"/api/webhooks/endpoints/99999/requests/1",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook endpoint not found."


def test_list_webhook_requests_filter_by_method(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Filter By Method User",
            "email": "method-filter@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "method-filter@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    user = db_session.query(User).filter(
        User.email == "method-filter@example.com",
        ).first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Method Filter Hook"
        ),
        user_id=user.id,
    )

    for method in ["POST", "PUT", "POST", "GET", "DELETE"]:
        create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method=method,
            headers={},
            query_params={},
            body="Test request",
            source_ip="127.0.0.1",
        )

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests/?method=POST",
        headers=headers,
    )

    assert response.status_code == 200
    data=response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert all(item["method"] == "POST" for item in data["items"])


def test_list_webhook_requests_filter_by_date_range(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Filter Date-range User",
            "email": "date-range-filter@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "date-range-filter@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    user = db_session.query(User).filter(
        User.email == "date-range-filter@example.com",
        ).first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Date Filter Hook"
        ),
        user_id=user.id,
    )

    now = datetime.now(timezone.utc)

    for i in range(3):
        create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method="POST",
            headers={},
            query_params={},
            body=f"Request {i}",
            source_ip="127.0.0.1",
        )

    requests = db_session.query(WebhookRequest).filter(
            WebhookRequest.endpoint_id == endpoint.id,
        ).order_by(WebhookRequest.id).all()

    requests[0].received_at = now - timedelta(days=5)
    requests[1].received_at = now - timedelta(days=3)
    requests[2].received_at = now

    db_session.commit()

    start_date = now - timedelta(days=4)
    end_date = now

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests",
        params={
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
        headers=headers,
    )

    assert response.status_code == 200
    data=response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


def test_list_webhook_requests_search_by_body(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Body Search User",
            "email": "body-search@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "body-search@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    user = db_session.query(User).filter(
        User.email == "body-search@example.com",
        ).first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Body Search Hook"
        ),
        user_id=user.id,
    )

    for body in [
        "Payment successful",
        "User registered",
        "Payment failed",
    ]:
        create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method="POST",
            headers={},
            query_params={},
            body=body,
            source_ip="127.0.0.1",
        )

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests",
        params={
            "search": "payment",
        },
        headers=headers,
    )

    assert response.status_code == 200
    data=response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert all(
        "payment" in item["body"].lower()
        for item in data["items"]
    )


def test_list_webhook_requests_combined_filters(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Combined filter User",
            "email": "combined@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "combined@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    user = db_session.query(User).filter(
        User.email == "combined@example.com",
        ).first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name= "Combined Filter Hook"
        ),
        user_id=user.id,
    )

    now = datetime.now(timezone.utc)

    test_data = [
        ("POST", "Payment successful", now - timedelta(days=1)),
        ("GET", "Payment successful", now - timedelta(days=1)),
        ("POST", "User registered", now - timedelta(days=1)),
        ("POST", "Payment failed", now - timedelta(days=5)),
    ]

    for method, body, received_at in test_data:
        webhook_request = create_webhook_request(
            db=db_session,
            endpoint_id=endpoint.id,
            method=method,
            headers={},
            query_params={},
            body=body,
            source_ip="127.0.0.1",
        )
        webhook_request.received_at = received_at

        db_session.commit()

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests",
        params={
            "method": "POST",
            "start_date": (now - timedelta(days=3)).isoformat(),
            "end_date": now.isoformat(),
            "search": "payment",
        },
        headers=headers,
    )

    assert response.status_code == 200
    data=response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["method"] == "POST"
    assert data["items"][0]["body"] == "Payment successful"


def test_list_webhook_requests_rejects_invalid_limit(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Combined filter User",
            "email": "combined@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "combined@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = client.get(
        "/api/webhooks/endpoints/1/requests?limit=101",
        headers=headers,
    )

    assert response.status_code == 422


def test_list_webhook_requests_rejects_negative_offset(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Combined filter User",
            "email": "combined@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "combined@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = client.get(
        "/api/webhooks/endpoints/1/requests?offset=-1",
        headers=headers,
    )

    assert response.status_code == 422


def test_list_webhook_requests_rejects_invalid_method(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Invalid Method User",
            "email": "invalid-method@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "invalid-method@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = client.get(
        "/api/webhooks/endpoints/1/requests",
        params={"method": "OPTIONS"},
        headers=headers,
    )

    assert response.status_code == 422


def test_list_webhook_requests_rejects_invalid_date_range(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Invalid date User",
            "email": "invalid-date@example.com",
            "password": "test-hash",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "invalid-date@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    start_date = datetime.now(timezone.utc)
    end_date = start_date - timedelta(days=2)

    response = client.get(
        "/api/webhooks/endpoints/1/requests",
        params={
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
        headers=headers,
    )

    assert response.status_code == 422


def test_replay_webhook_request_success(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Replay User",
            "email": "replay-user@example.com",
            "password": "test-hash",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "replay-user@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    user = db_session.query(User).filter(User.email == "replay-user@example.com").first()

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

    response = client.post(
        f"/api/webhooks/endpoints/{endpoint.id}/requests/{original_request.id}/replay",
        headers=headers,
    )

    assert response.status_code == 200

    replayed_data = response.json()
    assert replayed_data["id"] != original_request.id
    assert replayed_data["endpoint_id"] == original_request.endpoint.id
    assert replayed_data["method"] == "POST"
    assert replayed_data["headers"]["content-type"] == "application/json"
    assert replayed_data["query_params"]["source"] == "test"
    assert replayed_data["body"] == '{"message": "Hello Webhook"}'
    assert replayed_data["source_ip"] == "127.0.0.1"

    # Verify the original request remains unchanged
    db_session.refresh(original_request)

    assert original_request.body == '{"message": "Hello Webhook"}'
    assert original_request.id != replayed_data["id"]


def test_replay_webhook_request_without_token(client):
    response = client.post(
        "/api/webhooks/endpoints/1/requests/1/replay"
    )

    assert response.status_code == 401


def test_replay_webhook_request_wrong_user(db_session, client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Owner User",
            "email": "owner-user@example.com",
            "password": "test-hash",
        }
    )

    client.post(
        "/api/auth/register",
        json={
            "full_name": "Second User",
            "email": "second-user@example.com",
            "password": "test-hash",
        }
    )

    user = db_session.query(User).filter(User.email == "owner-user@example.com").first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Test Reply Wrong User Hook",
        ),
        user_id=user.id,
    )

    original_request = create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        headers={},
        query_params={},
        body='{"message": "Private Webhook"}',
        source_ip="127.0.0.1",
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "second-user@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }


    response = client.post(
        f"/api/webhooks/endpoints/{endpoint.id}/requests/{original_request.id}/replay",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook endpoint not found."

    # No duplicate request should have been created.

    assert db_session.query(WebhookRequest).filter(WebhookRequest.endpoint_id == endpoint.id).count() == 1


def test_replay_webhook_nonexistent_request(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Nonexistent request User",
            "email": "nonexistent-request-user@example.com",
            "password": "test-hash",
        }
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "nonexistent-request-user@example.com",
            "password": "test-hash",
        },
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    user = db_session.query(User).filter(User.email == "nonexistent-request-user@example.com").first()

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(
            name="Test Reply Test Hook",
        ),
        user_id=user.id,
    )

    response = client.post(
        f"/api/webhooks/endpoints/{endpoint.id}/requests/99999/replay",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook request not found."