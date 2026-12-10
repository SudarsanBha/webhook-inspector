def test_list_user_endpoint(client):
    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "listing@example.com",
            "password": "TestPass123",
        },
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "listing@example.com",
            "password": "TestPass123",
        },
    )

    assert login_response.status_code == 200

    access_token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    create_response = client.post(
        "/api/endpoints/",
        json={
            "name": "Stripe Webhook"
        },
        headers=headers,
    )
    assert create_response.status_code == 201

    list_response = client.get(
        "/api/endpoints/",
        headers=headers
    )
    assert list_response.status_code == 200
    data=list_response.json()
    assert data["total"] == 1
    assert data["limit"] == 20
    assert data["offset"] == 0
    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "Stripe Webhook"


def test_list_endpoints_when_user_has_none(client):
    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "empty@example.com",
            "password": "TestPass123",
        },
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "empty@example.com",
            "password": "TestPass123",
        },
    )

    assert login_response.status_code == 200

    access_token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    list_response = client.get(
        "/api/endpoints/",
        headers=headers
    )

    data=list_response.json()
    assert list_response.status_code == 200
    assert data["total"] == 0
    assert data["limit"] == 20
    assert data["offset"] == 0
    assert data["items"] == []


def test_list_endpoints_without_authentication(client):
    response = client.get(
        "/api/endpoints/"
    )

    assert response.status_code == 401


def test_list_endpoints_with_invalid_token(client):
    response = client.get(
        "/api/endpoints/",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 401


def test_endpoints_with_custom_pagination(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Pagination User",
            "email": "pagination@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "pagination@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.get(
        "/api/endpoints/?limit=5&offset=2",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["limit"] == 5
    assert response.json()["offset"] == 2
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_list_endpoints_with_maximum_limit(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Limit User",
            "email": "limit@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "limit@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.get(
        "/api/endpoints/?limit=100",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["limit"] == 100


def test_list_endpoints_rejects_zero_limit(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Zero Limit User",
            "email": "zero-limit@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "zero-limit@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.get(
        "/api/endpoints/?limit=0",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 422


def test_list_endpoints_rejects_limit_above_100(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "High Limit",
            "email": "high-limit@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "high-limit@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.get(
        "/api/endpoints/?limit=101",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 422


def test_list_endpoints_rejects_negative_offset(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "negative offser User",
            "email": "negative-offset@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "negative-offset@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.get(
        "/api/endpoints/?offset=-1",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 422


def test_list_endpoints_only_returns_current_users_endpoints(client):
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

    client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
        json={
            "name": "First user webhook."
        }
    )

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

    client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {second_access_token}",
        },
        json={
            "name": "Second user webhook."
        }
    )

    response = client.get(
        "/api/endpoints",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["name"] == "First user webhook."


def test_list_endpoints_does_not_expose_sensitive_tokens(client):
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

    client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
        json={
            "name": "First user webhook."
        }
    )

    response = client.get(
        "/api/endpoints",
        headers={
            "Authorization": f"Bearer {first_access_token}",
        },
    )
    assert response.status_code == 200
    item =  response.json()["items"][0]
    assert "token_hash" not in item
    assert "webhook_token" not in item

def test_list_endpoints_respects_limit(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Limit Test User",
            "email": "limit@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "limit@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    for name in ["Webhook one", "Webhook two", "Webhook three"]:
        client.post(
            "/api/endpoints/",
            headers={
                "Authorization": f"Bearer {access_token}"
            },
            json={
                "name": name,
            }
        )

    response = client.get(
        "/api/endpoints/?limit=2",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3


def test_list_endpoints_respects_offset(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "offset Test User",
            "email": "offset@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "offset@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    for name in ["Webhook one", "Webhook two", "Webhook three"]:
        client.post(
            "/api/endpoints/",
            headers={
                "Authorization": f"Bearer {access_token}"
            },
            json={
                "name": name,
            }
        )

    response = client.get(
        "/api/endpoints/?limit=2&offset=2",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 1
    assert response.json()["offset"] == 2
    assert response.json()["items"][0]["name"] == "Webhook one"


def test_list_endpoints_newest_first(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Ordering User",
            "email": "ordering@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "ordering@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]

    for name in ["Webhook one", "Webhook two", "Webhook three"]:
        client.post(
            "/api/endpoints/",
            headers={
                "Authorization": f"Bearer {access_token}"
            },
            json={
                "name": name,
            }
        )

    response = client.get(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200

    returned_items = [
        item["name"] for item in response.json()["items"]
    ]
    assert returned_items == [
        "Webhook three",
        "Webhook two",
        "Webhook one",
    ]


def test_list_endpoints_with_offset_beyond_total(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Beyond offset User",
            "email": "beyond@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "beyond@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]
    client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
        json={
            "name": "Only Webhook",
        }
    )

    response = client.get(
        "/api/endpoints/?limit=20&offset=10",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"] == []
    assert response.json()["limit"] == 20
    assert response.json()["offset"] == 10


def test_total_count_only_includes_current_users_endpoints(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "first User",
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]
    for name in ["First Webhook One", "First Webhook Two"]: client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
        json={
            "name": name,
        }
    )
    client.post(
        "/api/auth/register",
        json={
            "full_name": "second User",
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )

    login_response_second = client.post(
        "/api/auth/login",
        json={
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )

    second_access_token = login_response_second.json()["access_token"]
    for name1 in ["Second Webhook One", "Second Webhook Two", "Second Webhook Three"]: client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {second_access_token}"
        },
        json={
            "name": name1,
        }
    )

    response = client.get(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 2


def test_pagination_does_not_expose_other_users_endpoints(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "first User",
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "first@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]
    client.post(
        "/api/endpoints/",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
        json={
            "name": "Private Endpoint",
        }
    )
    client.post(
        "/api/auth/register",
        json={
            "full_name": "second User",
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )

    login_response_second = client.post(
        "/api/auth/login",
        json={
            "email": "second@example.com",
            "password": "TestUser123",
        },
    )

    second_access_token = login_response_second.json()["access_token"]

    response = client.get(
        "/api/endpoints/?limit=100&offset=0",
        headers={
            "Authorization": f"Bearer {second_access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["items"] == []


def test_list_endpoints_uses_default_pagination(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Default page User",
            "email": "page@example.com",
            "password": "TestUser123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "page@example.com",
            "password": "TestUser123",
        },
    )

    access_token = login_response.json()["access_token"]
    response = client.get(
        "/api/endpoints/",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 200
    assert response.json()["limit"] == 20
    assert response.json()["offset"] == 0