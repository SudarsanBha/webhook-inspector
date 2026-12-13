def test_retrieve_own_endpoint(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Retrieval User",
            "email": "retrieval@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "retrieval@example.com",
            "password": "TestUser123",
        },
    )

    first_access_token = login_response.json()["access_token"]

    create_endpoint = client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
        json={
            "name": "Retrieval webhook."
        }
    )

    endpoint_id = create_endpoint.json()["id"]

    response = client.get(
        f"/api/endpoints/{endpoint_id}",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
    )
    assert response.status_code == 200
    assert response.json()["id"] == endpoint_id
    assert response.json()["name"] == "Retrieval webhook."
    assert response.json()["is_active"] is True
    assert "token_hash" not in response.json()
    assert "webhook_token" not in response.json()


def test_retrieve_endpoint_without_authentication(client):
    response = client.get(
        "/api/endpoints/1"
    )
    assert response.status_code == 401


def test_retrieve_endpoint_with_invalid_token(client):
    response = client.get(
        "/api/endpoints/1",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )
    assert response.status_code == 401


def test_retrieve_non_existance_endpoint(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Missing User",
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

    first_access_token = login_response.json()["access_token"]

    create_endpoint = client.get(
        "/api/endpoints/99999",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
    )
    assert create_endpoint.status_code == 404
    assert create_endpoint.json()["detail"] == "Webhook endpoint not found."


def test_user_cannot_retrieve_another_users_endpoint(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "First User",
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )

    first_login = client.post(
        "/api/auth/login",
        json={
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )

    first_access_token = first_login.json()["access_token"]

    first_user_response = client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
        json={
            "name": "First user private webhook."
        }
    )

    endpoint_id = first_user_response.json()["id"]

    client.post(
        "/api/auth/register",
        json={
            "full_name": "second User",
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )

    second_login = client.post(
        "/api/auth/login",
        json={
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )

    second_access_token = second_login.json()["access_token"]

    second_user_response = client.get(
        f"/api/endpoints/{endpoint_id}",
        headers={
            "Authorization": f"Bearer {second_access_token}",
        },
    )

    assert second_user_response.status_code == 404
    assert second_user_response.json()["detail"] == "Webhook endpoint not found."


def test_retrieve_endpoint_response_fields(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Fields User",
            "email": "fields@example.com",
            "password": "TestUser123",
        },
    )

    first_login = client.post(
        "/api/auth/login",
        json={
            "email": "fields@example.com",
            "password": "TestUser123",
        },
    )

    first_access_token = first_login.json()["access_token"]

    first_user_response = client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
        json={
            "name": "Fields webhook."
        }
    )

    endpoint_id = first_user_response.json()["id"]

    response = client.get(
        f"/api/endpoints/{endpoint_id}",
        headers = {
            "Authorization": f"Bearer {first_access_token}"
        }
    )
    data = response.json()
    assert response.status_code == 200
    assert set(data.keys()) == {
        "id",
        "name",
        "is_active",
        "created_at",
        "expires_at",
    }


def test_retrieve_endpoint_with_invalid_id(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Invalid id User",
            "email": "invalid@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "invalid@example.com",
            "password": "TestUser123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        f"/api/endpoints/invcalid",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 422


def test_list_multiple_user_endpoints(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Invalid id User",
            "email": "invalid@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "invalid@example.com",
            "password": "TestUser123",
        },
    )

    token = login_response.json()["access_token"]
    names = [
        "Stripe Webhook",
        "Github Webhook",
        "Shopify Webhook"
    ]

    for name in names: create_response = client.post(
        f"/api/endpoints/",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "name": name
        }
    )

    assert create_response.status_code == 201

    response = client.get(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 3
    returned_names = {
        item["name"] for item in response.json()["items"]
    }
    assert returned_names == set(names)