import json
from typing import Any

REDACTED = "[REDACTED]"

SENSITIVE_FIELDS = {
    "token",
    "id_token",
    "access_token",
    "refresh_token",
    "api-key",
    "apikey",
    "api_key",
    "private_key",
    "secret_key",
    "secret",
    "client_secret",
    "password",
    "passwd",
    "authorization",
    "cookie",
    "set_cookie",
}

SENSITIVE_HEADERS = {
    "authorization",
    "proxy-authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "api_key",
    "x-auth-token",
}

SENSITIVE_PARAMS = SENSITIVE_FIELDS | {
    "signature",
    "api-key",
    "secret-token",
}

def is_sensitive_field(field_name: str) -> bool:
    normalized_name = field_name.lower().replace("-", "_")
    return normalized_name in SENSITIVE_FIELDS


def redact_headers(headers: dict[str, str]) -> dict[str, str]:
    return {
        key: (
            REDACTED
            if key.lower() in SENSITIVE_HEADERS
            else value
        )
        for key, value in headers.items()
    }


def redact_query_params(params: dict[str, str]) -> dict[str, str]:
    return {
        key: (
            REDACTED
            if key.lower() in SENSITIVE_PARAMS
            else value
        )
        for key, value in params.items()
    }


def redact_json_data(data: Any) -> Any:
    if isinstance(data, dict):
        return {
            key: (
                REDACTED
                if is_sensitive_field(key)
                else redact_json_data(value)
            )
            for key, value in data.items()
        }

    if isinstance(data, list):
        return [
            redact_json_data(item)
            for item in data
        ]

    return data


def redact_request_body(body: str | None) -> str | None:
    if body is None:
        return None

    try:
        parsed_body = json.loads(body)
    except (json.JSONDecodeError, TypeError):
        return body

    redacted_body = redact_json_data(parsed_body)

    return json.dumps(
        redacted_body, ensure_ascii=False
    )