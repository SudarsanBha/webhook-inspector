from pydantic import BaseModel, Field, field_validator, model_validator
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


class EndpointUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if value is None:
            raise ValueError(
                "Endpoint name cannot be null."
            )

        value = value.strip()
        if len(value) < 2:
            raise ValueError(
                "Endpoint name must contain atleast 2 characters."
            )
        return value

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError(
                "At leaset one field must be provided."
            )

        if "is_active" in self.model_fields_set and self.is_active is None:
            raise ValueError(
                "is_active cannot be null."
            )
        return self