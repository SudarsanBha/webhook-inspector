from datetime import datetime
from pydantic import BaseModel, ConfigDict

class WebhookRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id : int
    endpoint_id: int
    method: str
    headers: dict
    query_params: dict
    body: str | None
    source_ip: str | None
    received_at: datetime


class WebhookRequestListResponse(BaseModel):
    items: list[WebhookRequestResponse]
    total: int
    limit: int
    offset: int