import pytest
from pydantic import ValidationError
from app.schemas.endpoint import EndpointUpdate

def test_ebndpoint_update_accepts_valid_name():
    data = EndpointUpdate(
        name = "Updated Stripe Webhook"
    )

    assert data.name == "Updated Stripe Webhook"
    assert data.is_active is None


def test_endpoint_update_stripes_name_whitespaces():
    data = EndpointUpdate(
        name = "   Stripe Updated"
    )

    assert data.name == "Stripe Updated"


def test_endpoints_update_accepts_active_status():
    data = EndpointUpdate(
        is_active = False
    )
    assert data.is_active is False
    assert data.name is None


def test_endpoint_update_rejects_empty_data():
    with pytest.raises(ValidationError):
        EndpointUpdate()


def test_endpoint_update_rejects_short_name():
    with pytest.raises(ValidationError):
        EndpointUpdate(name="A")


def test_endpoint_update_rejects_long_name():
    with pytest.raises(ValidationError):
        EndpointUpdate(name="A" * 101)


def test_endpoint_update_accepts_maximum_name_length():
    endpoint = EndpointUpdate(name="A" * 100)

    assert len(endpoint.name) == 100


def test_endpoint_update_rejects_whitespace_only_name():
    with pytest.raises(ValidationError):
        EndpointUpdate(name="       ")


def test_endpoint_update_rejects_null_name():
    with pytest.raises(ValidationError):
        EndpointUpdate(name=None)


def test_endpoint_update_rejects_null_active_status():
    with pytest.raises(ValidationError):
        EndpointUpdate(is_active=None)


def test_endpoint_update_accepts_name_and_active_status():
    data = EndpointUpdate(
        name = "Updated Webhook",
        is_active=False,
    )

    assert data.name == "Updated Webhook"
    assert data.is_active is False