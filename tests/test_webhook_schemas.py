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