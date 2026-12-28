import json

from app.services.redaction_service import (
    REDACTED,
    redact_headers,
    redact_query_params,
    redact_request_body,
)


def test_redact_sensitive_headers():
    headers = {
        "Authorization": "Bearer secret-token",
        "X-API-KEY": "my-api-key",
        "content-type": "application/json",
    }

    result = redact_headers(headers)
    assert result["Authorization"] == REDACTED
    assert result["X-API-KEY"] == REDACTED
    assert result["content-type"] == "application/json"


def test_redact_sensitive_query_params():
    params = {
        "token": "secret-token",
        "api-key": "my-api-key",
        "name": "Sudarsan",
    }

    result = redact_query_params(params)
    assert result["token"] == REDACTED
    assert result["api-key"] == REDACTED
    assert result["name"] == "Sudarsan"


def test_redact_nested_json_fields():
    body = json.dumps(
        {
            "username": "sudarsan",
            "password": "my-password",
            "user": {
                "email": "sudarsan@example.com",
                "access_token": "secret-token",
            },
        }
    )

    result = json.loads(redact_request_body(body))
    assert result["username"] == "sudarsan"
    assert result["password"] == REDACTED
    assert result["user"]["email"] == "sudarsan@example.com"
    assert result["user"]["access_token"] == REDACTED


def test_redact_json_array():
    body = json.dumps(
        [
            {
                "username": "user1",
                "password": "password1",
            },
            {
                "username": "user2",
                "api-key": "key123",
            },
        ]
    )

    result = json.loads(redact_request_body(body))
    assert result[0]["username"] == "user1"
    assert result[0]["password"] == REDACTED
    assert result[1]["username"] == "user2"
    assert result[1]["api-key"] == REDACTED


def test_redact_sensitive_fields_inside_nested_arrays():
    body = json.dumps(
        {
            "users": [
                {
                    "username": "user1",
                    "credentials": {"client_secret": "secret123"},
                }
            ]
        }
    )

    result = json.loads(redact_request_body(body))
    assert result["users"][0]["username"] == "user1"
    assert result["users"][0]["credentials"]["client_secret"] == REDACTED


def test_invalid_json_body_remains_unchanged():
    body = "this is not valid JSON"
    result = redact_request_body(body)
    assert result == body


def test_none_body_remains_none():
    assert redact_request_body(None) is None
