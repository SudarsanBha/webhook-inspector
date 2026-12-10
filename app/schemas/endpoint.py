from pydantic import BaseModel, Field, field_validator
from datetime import datetime

class EndpointCreate(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=100,
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            raise ValueError(
                "Endpoint name must contain at least 2 characters."
            )

        return value


class EndpointResponse(BaseModel):
    id: int
    name: str
    is_active: bool
    webhook_token: str
    created_at: datetime


class EndpointListItem(BaseModel):
    model_config = {
        "from_attributes": True
    }
    id: int
    name: str
    is_active: bool
    created_at: datetime


class EndpointDetailResponse(BaseModel):
    model_config = {
        "from_attributes": True
    }
    id: int
    name: str
    is_active: bool
    created_at: datetime


class EndpointListResponse(BaseModel):
    items: list[EndpointListItem]
    total: int
    limit: int
    offset: int