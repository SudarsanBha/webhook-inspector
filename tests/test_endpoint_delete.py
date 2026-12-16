from app.models.webhook_request import WebhookRequest

def test_delete_endpoint_success(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Delete user",
            "email": "delete@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "delete@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers={
        "Authorization": f"Bearer {access_token}"
    }
    create_response = client.post(
        "/api/endpoints/",
        json={
            "name": "Endpoint to delete"
        },
        headers=headers,
    )
    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]
    webhook_token = create_response.json()["webhook_token"]

    webhook_response = client.post(
        f"/api/webhooks/{webhook_token}",
        json={
            "message": "This request should be deleted.",
        },
    )
    assert webhook_response.status_code == 200

    saved_request = db_session.query(WebhookRequest).filter(
        WebhookRequest.endpoint_id == endpoint_id
    ).first()
    assert saved_request is not None

    response = client.delete(
        f"/api/endpoints/{endpoint_id}",
        headers=headers
    )
    assert response.status_code == 204
    assert response.content == b""

    retrieve_response = client.get(
        f"/api/endpoints/{endpoint_id}",
        headers=headers,
    )
    assert retrieve_response.status_code == 404

    deleted_request = db_session.query(WebhookRequest).filter(
        WebhookRequest.endpoint_id == endpoint_id
    ).first()
    assert deleted_request is None


def test_delete_endpoint_requires_authentication(client):
    response = client.delete(
        "/api/endpoints/1"
    )

    assert response.status_code == 401


def test_delete_endpoint_rejects_invalid_authentication(client):
    headers = {
        "Authorization": "Bearer invalid.token.value"
    }
    response = client.delete(
        "/api/endpoints/1",
        headers=headers
    )
    assert response.status_code == 401


def test_delete_endpoint_returns_404_for_nonexistent_endpoint(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Missing Delete user",
            "email": "missing@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "missing@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers={
        "Authorization": f"Bearer {access_token}"
    }
    response = client.delete(
        "/api/endpoints/9999999",
        headers=headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook endpoint not found."


def test_delete_endpoint_rejects_another_users_endpoint(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "First user",
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )
    first_login_response = client.post(
        "/api/auth/login",
        json={
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )
    access_token = first_login_response.json()["access_token"]
    headers_1={
        "Authorization": f"Bearer {access_token}"
    }
    create_response = client.post(
        "/api/endpoints/",
        json={
            "name": "Protected Hook"
        },
        headers=headers_1,
    )

    assert create_response.status_code == 201
    endpoint_id = create_response.json()["id"]

    client.post(
        "/api/auth/register",
        json={
            "full_name": "Second user",
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )
    first_login_response = client.post(
        "/api/auth/login",
        json={
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )

    access_token_2 = first_login_response.json()["access_token"]
    headers_2={
        "Authorization": f"Bearer {access_token_2}"
    }

    response = client.delete(
        f"/api/endpoints/{endpoint_id}",
        headers=headers_2
    )

    assert response.status_code == 404

    owner_response = client.get(
        f"/api/endpoints/{endpoint_id}",
        headers=headers_1,
    )

    assert owner_response.status_code == 200
    assert owner_response.json()["name"] == "Protected Hook"


def test_delete_endpoint_is_removed_from_list(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "First user",
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )
    first_login_response = client.post(
        "/api/auth/login",
        json={
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )

    access_token = first_login_response.json()["access_token"]
    headers_1={
        "Authorization": f"Bearer {access_token}"
    }
    create_response = client.post(
        "/api/endpoints/",
        json={
            "name": "Protected Hook"
        },
        headers=headers_1,
    )

    assert create_response.status_code == 201
    endpoint_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/api/endpoints/{endpoint_id}",
        headers=headers_1
    )

    assert delete_response.status_code == 204

    list_response = client.get(
        "/api/endpoints/",
        headers=headers_1,
    )

    assert list_response.status_code == 200
    assert list_response.json()["total"] == 0
    assert list_response.json()["items"] == []