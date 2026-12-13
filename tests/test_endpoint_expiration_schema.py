import pytest
from datetime import datetime, timedelta, timezone
from pydantic import ValidationError
from app.schemas.endpoint import EndpointCreate

def test_endpoint_create_accepts_future_expiration():
    expiration = datetime.now(timezone.utc) + timedelta(days=7)
    endpoint = EndpointCreate(
        name="Temporary Hook",
        expires_at=expiration,
    )
    assert endpoint.expires_at == expiration


def test_endpoint_create_rejects_past_expiration():
    expiration = datetime.now(timezone.utc) - timedelta(days=1)
    with pytest.raises(ValidationError):
        EndpointCreate(
            name="Temporary Hook",
            expires_at=expiration,
        )


def test_endpoint_create_rejects_timezone_naive_expiration():
    expiration = datetime.now() + timedelta(days=7)
    with pytest.raises(ValidationError):
        EndpointCreate(
            name="Temporary Hook",
            expires_at=expiration,
        )


def test_endpoint_create_accepts_no_expiration():
    endpoint = EndpointCreate(
        name="Permanent Hook",
    )

    assert endpoint.expires_at is None


def test_endpoint_create_accepts_expiration_none():
    endpoint = EndpointCreate(
        name="Permanent Hook",
        expires_at=None,
    )

    assert endpoint.expires_at is None