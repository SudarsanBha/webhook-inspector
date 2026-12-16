from datetime import datetime, timezone
from app.schemas.webhook import (
    WebhookRequestResponse,
    WebhookRequestListResponse,
)

def test_webhook_request_response_schema():
    request_data = {
        "id": 1,
        "endpoint_id": 10,
        "method": "POST",
        "headers": {"content-type": "application/json"},
        "query_params": {"source": "test"},
        "body": '{"message": "Hello"}',
        "source_ip": "127.0.0.1",
        "received_at": datetime.now(timezone.utc),
    }

    result = WebhookRequestResponse(**request_data)

    assert result.id == 1
    assert result.endpoint_id == 10
    assert result.method == "POST"
    assert result.body == '{"message": "Hello"}'


def test_webhook_request_list_response_schema():
    request_data = {
        "id": 1,
        "endpoint_id": 10,
        "method": "POST",
        "headers": {"content-type": "application/json"},
        "query_params": {},
        "body": '{"message": "Hello"}',
        "source_ip": "127.0.0.1",
        "received_at": datetime.now(timezone.utc),
    }

    request_item = WebhookRequestResponse(**request_data)
    result = WebhookRequestListResponse(
        items=[request_item],
        total=1,
        limit=20,
        offset=0,
    )

    assert len(result.items) == 1
    assert result.total == 1
    assert result.limit == 20
    assert result.offset == 0


def test_webhook_request_response_parsed_json_body():
    request_data = {
        "id": 2,
        "endpoint_id": 10,
        "method": "POST",
        "headers": {"content-type": "application/json"},
        "query_params": {},
        "body": '{"event": "payment.success", "amount": 100}',
        "source_ip": "127.0.0.1",
        "received_at": datetime.now(timezone.utc),
    }

    result = WebhookRequestResponse(**request_data)

    assert result.json_body == {
        "event": "payment.success",
        "amount": 100,
    }


def test_webhook_request_response_parses_json_array():
    request_data = {
        "id": 3,
        "endpoint_id": 10,
        "method": "POST",
        "headers": {"content-type": "application/json"},
        "query_params": {},
        "body": '[{"id": 1}, {"id": 2}]',
        "source_ip": "127.0.0.1",
        "received_at": datetime.now(timezone.utc),
    }

    result = WebhookRequestResponse(**request_data)

    assert result.json_body == [
        {"id": 1},
        {"id": 2},
    ]


def test_webhook_request_response_handles_invalid_json():
    request_data = {
        "id": 4,
        "endpoint_id": 10,
        "method": "POST",
        "headers": {"content-type": "text/plain"},
        "query_params": {},
        "body": "This is not valid JSON",
        "source_ip": "127.0.0.1",
        "received_at": datetime.now(timezone.utc),
    }

    result = WebhookRequestResponse(**request_data)

    assert result.body == "This is not valid JSON"
    assert result.json_body is None


def test_webhook_request_response_handles_empty_body():
    request_data = {
        "id": 5,
        "endpoint_id": 10,
        "method": "POST",
        "headers": {},
        "query_params": {},
        "body": None,
        "source_ip": "127.0.0.1",
        "received_at": datetime.now(timezone.utc),
    }

    result = WebhookRequestResponse(**request_data)

    assert result.body is None
    assert result.json_body is None