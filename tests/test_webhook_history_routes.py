from app.services.endpoint_service import create_endpoint
from app.schemas.endpoint import EndpointCreate
from app.services.webhook_service import create_webhook_request
from app.models.user import User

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

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="History Hook"),
        user_id=user.id,
    )

    create_webhook_request(
        db=db_session,
        endpoint_id=endpoint.id,
        method="POST",
        headers={"content-type": "application/json"},
        query_params={},
        body='{"message": "Hello"}',
        source_ip="127.0.0.1",
    )

    response = client.get(
        f"/api/webhooks/endpoints/{endpoint.id}/requests",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["method"] == "POST"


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

    endpoint, _ = create_endpoint(
        db=db_session,
        endpoint_data=EndpointCreate(name="History Hook"),
        user_id=first_user.id,
    )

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