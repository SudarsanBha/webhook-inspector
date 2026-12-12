def test_update_endpoint_name_success(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Update test user",
            "email": "update@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "update@example.com",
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
            "name": "Original Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "name": "Updated Hook"
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Hook"
    assert response.json()["is_active"] == True
    assert "token_hash" not in response.json()
    assert "webhook_token" not in response.json()


def test_deactivate_endpoint_success(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Deactivate test user",
            "email": "deactivate@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "deactivate@example.com",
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
            "name": "Active Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "is_active": False
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Active Hook"
    assert response.json()["is_active"] is False


def test_reactivate_endpoint_success(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Reactivate test user",
            "email": "reactivate@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "reactivate@example.com",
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
            "name": "InActive Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "is_active": False
        },
        headers=headers,
    )

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "is_active": True
        },
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "InActive Hook"
    assert response.json()["is_active"] is True


def test_update_endpoint_name_and_status_together(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Combined test user",
            "email": "combined@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "combined@example.com",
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
            "name": "Original Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "name": "Updated Hook",
            "is_active": False
        },
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Hook"
    assert response.json()["is_active"] is False


def test_update_endpoint_rejects_empty_payload(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Combined test user",
            "email": "combined@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "combined@example.com",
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
            "name": "Original Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={},
        headers=headers
    )

    assert response.status_code == 422


def test_update_endpoint_rejects_short_name(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Short name user",
            "email": "short@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "short@example.com",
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
            "name": "Valid Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "name": "A",
        },
        headers=headers
    )

    assert response.status_code == 422


def test_update_endpoint_rejects_long_name(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Long name user",
            "email": "long@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "long@example.com",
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
            "name": "Valid Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "name": "A" * 101,
        },
        headers=headers
    )

    assert response.status_code == 422


def test_update_endpoint_rejects_whitespace_name(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Whitespace name user",
            "email": "whitespace@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "whitespace@example.com",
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
            "name": "Valid Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "name": "       ",
        },
        headers=headers
    )

    assert response.status_code == 422


def test_update_endpoint_rejects_null_name(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Null name user",
            "email": "null@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "null@example.com",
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
            "name": "Valid Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "name": None,
        },
        headers=headers
    )

    assert response.status_code == 422


def test_update_endpoint_rejects_null_is_active(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Null status user",
            "email": "null@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "null@example.com",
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
            "name": "Valid Hook"
        },
        headers=headers,
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "is_active": None,
        },
        headers=headers
    )

    assert response.status_code == 422


def test_update_endpoint_requires_authentication(client):
    response = client.patch(
        "/api/endpoints/1",
        json={
            "name": "Updated Hook"
        }
    )

    assert response.status_code == 401


def test_update_endpoint_rejects_invalid_token(client):
    headers = {
        "Authorization": "Bearer invalid.token.value"
    }
    response = client.patch(
        "/api/endpoints/1",
        json={
            "name": "Updated Hook"
        },
        headers=headers,
    )

    assert response.status_code == 401


def test_update_endpoint_returns_404_for_nonexistent_endpoint(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Null status user",
            "email": "null@example.com",
            "password": "TestUser123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "null@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]
    headers={
                "Authorization": f"Bearer {access_token}"
            }
    response = client.patch(
        f"/api/endpoints/99999",
        json={
            "name": "Updated Hook",
        },
        headers=headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook endpoint not found."


def test_update_endpoint_rejects_another_users_endpoint(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "First user",
            "email": "First@example.com",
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
    first_headers={
        "Authorization": f"Bearer {access_token}"
    }
    create_response = client.post(
        "/api/endpoints/",
        json={
            "name": "First User Hook"
        },
        headers=first_headers,
    )
    endpoint_id = create_response.json()["id"]

    client.post(
        "/api/auth/register",
        json={
            "full_name": "Second user",
            "email": "Second@example.com",
            "password": "TestUser123",
            },
        )
    second_login_response = client.post(
        "/api/auth/login",
        json={
            "email": "second@example.com",
            "password": "TestUser123",
            },
    )
    access_token_2 = second_login_response.json()["access_token"]
    second_headers={
        "Authorization": f"Bearer {access_token_2}"
    }

    response = client.patch(
        f"/api/endpoints/{endpoint_id}",
        json={
            "name": "Hacked Hook",
        },
        headers=second_headers
    )

    assert response.status_code == 404

    owner_response = client.get(
        f"/api/endpoints/{endpoint_id}",
        headers=first_headers,
    )

    assert owner_response.status_code == 200
    assert owner_response.json()["name"] == "First User Hook"