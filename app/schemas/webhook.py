import json
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, computed_field


class WebhookRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    endpoint_id: int
    method: str
    headers: dict
    query_params: dict
    body: str | None
    source_ip: str | None
    received_at: datetime

    @computed_field
    @property
    def json_body(self) -> Any:
        if self.body is None:
            return None

        try:
            return json.loads(self.body)
        except json.JSONDecodeError:
            return None


class WebhookRequestListResponse(BaseModel):
    items: list[WebhookRequestResponse]
    total: int
    limit: int
    offset: int
