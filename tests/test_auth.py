import base64

from app.models.user import User
from app.db.dependencies import get_db
from app.core.security import verify_password

# test expired jwt token
from datetime import datetime, timedelta, timezone

from jose import jwt
from app.core.config import settings
from app.core.token import ALGORITHM, create_access_token
from sqlalchemy.exc import IntegrityError
from app.routers import auth as auth_router

def test_register_user_success(client):
    response=client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email":"newuser@example.com",
            "password":"Testpass123",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "newuser@example.com"
    assert response.json()["full_name"] == "Test User"
    assert "hashed_password" not in response.json()


def test_register_duplicate_email(client):
    user_data = {
        "full_name": "Test User",
        "email": "newuser@example.com",
        "password": "TestUser123",
    }

    first_response = client.post(
        "api/auth/register",
        json=user_data,
    )

    second_response = client.post(
        "api/auth/register",
        json=user_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_invalid_email(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "not-an-email",
            "password": "TestUser123",
        }
    )

    assert response.status_code == 422


def test_register_short_password(client):
    response=client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "newuser@example.com",
            "password": "123",
        },
    )

    assert response.status_code == 422


def test_login_success(client):
    # Register a user first.
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Login Test",
            "email": "login@example.com",
            "password": "LoginTest123",
        },
    )

    # Attempt Login
    response = client.post(
        "/api/auth/login",
        json={
            "email": "login@example.com",
            "password": "LoginTest123",
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Login Test",
            "email": "wrongpassword@example.com",
            "password": "LoginPass123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "wrongpassword@example.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401

def test_login_unknown_email(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "unknownemail@example.com",
            "password": "TestLogin123",
        },
    )

    assert response.status_code ==401


def test_protected_route_without_token(client):
    response = client.get(
        "/api/protected"
    )

    assert response.status_code == 401


def test_protected_route_with_valid_token(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Protected User",
            "email": "protected@example.com",
            "password": "Protected123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "protected@example.com",
            "password": "Protected123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == "protected@example.com"


def test_me_with_valid_token(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Profile User",
            "email": "profile@example.com",
            "password": "Profile123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "profile@example.com",
            "password": "Profile123",
        },
    )

    access_token = login_response.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == "profile@example.com"
    assert "hashed_password" not in response.json()


def test_me_without_token(client):
    response = client.get(
        "/api/auth/me",
    )

    assert response.status_code == 401


def test_register_email_is_normalized(client):
    response = client.post(
        "api/auth/register",
        json={
            "full_name": "Email Test",
            "email": "  TESTUSER@example.com  ",
            "password": "Emailtest123",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "testuser@example.com"


def test_login_email_is_case_insensitive(client):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Case Test",
            "email": "login@example.com",
            "password": "LoginTest123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "LOGIN@EXAMPLE.COM",
            "password": "LoginTest123",
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_inactive_user(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Inactive User",
            "email": "inactive@example.com",
            "password": "Inactive123",
        },
    )

    user=db_session.query(User).filter(User.email == "inactive@example.com").first()
    user.is_active = False
    db_session.commit()

    response = client.post(
        "/api/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "Inactive123",
        },
    )

    assert response.status_code == 401


def test_inactive_user_cannot_access_protected_route(client, db_session):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Inactive User",
            "email": "inactive@example.com",
            "password": "inactive123",
        },
    )

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "inactive123",
        },
    )

    access_token = login_response.json()["access_token"]

    user = db_session.query(User).filter(User.email == "inactive@example.com").first()

    user.is_active = False
    db_session.commit()

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "User account is inactive"


def test_protected_route_with_invalid_token(client):
    response= client.get(
        "/api/protected",
        headers={
            "Authorization": "Bearer invalid.token.value",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_tampered_token(client):
    token = create_access_token("1")

    parts = token.split(".")

    modified_payload = b'{"sub": "999", "type": "access"}'

    parts[1] = (
        base64.urlsafe_b64encode(modified_payload).rstrip(b"=").decode()
    )

    tampered_token = ".".join(parts)

    response = client.get(
        "/api/protected",
        headers = {
            "Authorization": f"Bearer {tampered_token}"
        }
    )

    assert response.status_code == 401


def test_protected_route_with_expired_token(client):
    now = datetime.now(timezone.utc)

    expired_payload = {
        "sub": "1",
        "iat": now - timedelta(minutes=60),
        "exp": now - timedelta(minutes=30),
        "type": "access",
    }

    expired_token = jwt.encode(
        expired_payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers = {
            "Authorization": f"Bearer {expired_token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_wrong_token_type(client):
    now=datetime.now(timezone.utc)

    payload = {
        "sub": "1",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "refresh",
    }

    wrong_type_token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {wrong_type_token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_missing_subject(client):
    now = datetime.now(timezone.utc)

    payload = {
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 401


def test_protected_route_with_missing_expiration(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "1",
        "iat": now,
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_missing_iat(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "1",
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_worng_algorithm(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "1",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm="HS384",
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_non_numeric_subject(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "not-a-user-id",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_nonexistent_user(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "99999",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 401


def test_protected_route_with_empty_bearer_token(client):
    response = client.get(
        "/api/protected",
        headers={
            "Authorization": "Bearer"
        }
    )

    assert response.status_code == 401


def test_protected_route_with_basic_auth_scheme(client):
    response = client.get(
        "/api/protected",
        headers={
            "Authorization": "Basic dxN1asdsadTYUfsdf23ER==",
        },
    )

    assert response.status_code == 401


def test_register_whitespace_only_name(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "     ",
            "email": "        ",
            "password": "Password123",
        },
    )

    assert response.status_code == 422


def test_register_name_is_trimmed(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "  Test User   ",
            "email": "trimname@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 201


def test_register_name_exceeding_max_length(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "A" * 101,
            "email": "longname@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 422


def test_register_name_below_min_length(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "A",
            "email": "shortname@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 422


def test_register_password_below_min_length(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "shortpassword@example.com",
            "password": "Pass123",
        },
    )

    assert response.status_code == 422


def test_register_password_exceeding_max_length(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "longpassword@example.com",
            "password": "P" * 129,
        },
    )

    assert response.status_code == 422


def test_register_missing_password(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "missingpassword@example.com",
        },
    )

    assert response.status_code == 422


def test_register_missing_email(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "password": "Password123",
        },
    )

    assert response.status_code == 422


def test_register_missing_full_name(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "missingname@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 422


def test_login_missing_password(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "shortpassword@example.com",
        },
    )

    assert response.status_code == 422


def test_login_missing_email(client):
    response = client.post(
        "/api/auth/login",
        json={
            "password": "Password123",
        },
    )

    assert response.status_code == 422


def test_register_password_is_hashed(client, db_session):
    password = "SecurePass123"

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Hash Test User",
            "email": "hashtest@example.com",
            "password": password,
        },
    )

    assert response.status_code == 201

    user = (
        db_session.query(User).filter(User.email == "hashtest@example.com").first()
    )

    assert user is not None
    assert user.hashed_password != password
    assert verify_password(password, user.hashed_password)


def test_same_password_produces_different_hashed(client, db_session):
    password = "SharedPass123"

    first_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "First User",
            "email": "first@example.com",
            "password": "Password123",
        },
    )

    second_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second User",
            "email": "second@example.com",
            "password": "Password123",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    first_user = db_session.query(User).filter(User.email == "first@example.com").first()

    second_user = db_session.query(User).filter(User.email == "second@example.com").first()

    assert first_user.hashed_password != second_user.hashed_password


def test_register_duplicate_email_with_different_case(client):
    password = "SharedPass123"

    first_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "First User",
            "email": "duplicate@example.com",
            "password": "Password123",
        },
    )

    second_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Second User",
            "email": "DUPLICATE@EXAMPLE.COM",
            "password": "Password123",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_me_never_exposes_hashed_password(client):
    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Privacy Test User",
            "email": "privacy@example.com",
            "password": "Password123",
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "privacy@example.com",
            "password": "Password123"
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200
    assert "hashed_password" not in response.json()
    assert "password" not in response.json()


def test_me_with_invalid_token(client):
    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value"
        }
    )

    assert response.status_code == 401


def test_me_with_inactive_user(client, db_session):
    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Inactive User",
            "email": "inactive@example.com",
            "password": "Password123",
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": "inactive@example.com",
            "password": "Password123",
        },
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    user = db_session.query(User).filter(User.email == "inactive@example.com").first()

    user.is_active = False
    db_session.commit()

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "User account is inactive"


def test_protected_route_with_empty_subject(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_register_handles_database_integrity_error(client, monkeypatch):
    def raise_integrity_error(db, user_data):
        raise IntegrityError(
            "INSERT INTO users",
            {},
            Exception("Duplicate email")
        )

    monkeypatch.setattr(
        auth_router,
        "create_user",
        raise_integrity_error,
    )

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Integrity user",
            "email": "integrity@example.com",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email is already registered."


def test_protected_route_with_none_subject(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "None",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_null_subject(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": None,
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_protected_route_with_future_iat(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "1",
        "iat": now + timedelta(minutes=10),
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )
    assert response.status_code == 401


def test_protected_route_with_wrong_secret_key(client):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "1",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "type": "access",
    }

    token = jwt.encode(
        payload,
        "Incorrect-secret_key-for-testing",
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/api/protected",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )
    assert response.status_code == 401


def test_protected_route_with_malformed_bearer_header(client):
    response = client.get(
        "/api/protected",
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )
    assert response.status_code == 401