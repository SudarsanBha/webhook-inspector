from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.endpoint import WebhookEndpoint
from app.schemas.endpoint import (
    EndpointCreate,
    EndpointUpdate,
)
from app.core.webhook_security import (
    generate_webhook_token,
    hash_webhook_token,
)

def create_endpoint(
        db: Session,
        endpoint_data: EndpointCreate,
        user_id: int,
) -> tuple[WebhookEndpoint, str]:
    webhook_token = generate_webhook_token()
    token_hash = hash_webhook_token(webhook_token)

    # Create database model
    new_endpoint = WebhookEndpoint(
        user_id=user_id,
        name=endpoint_data.name,
        token_hash=token_hash,
        expires_at=endpoint_data.expires_at,
    )

    try:
        db.add(new_endpoint)
        db.commit()
        db.refresh(new_endpoint)
    except IntegrityError:
        db.rollback()
        raise

    return new_endpoint, webhook_token


def get_user_endpoints(
        db: Session,
        user_id: int,
        limit: int = 20,
        offset: int = 0,
) -> tuple[list[WebhookEndpoint], int]:
    query =(
        select(WebhookEndpoint
        ).where(WebhookEndpoint.user_id == user_id
        ).order_by(WebhookEndpoint.created_at.desc(), WebhookEndpoint.id.desc(),
        ).limit(limit).offset(offset)
    )

    endpoints = db.scalars(query).all()
    total = db.scalar(select(func.count()).select_from(WebhookEndpoint).where(WebhookEndpoint.user_id == user_id))

    return endpoints, total or 0


def get_user_endpoint_by_id(
        db: Session,
        endpoint_id: int,
        user_id: int,
) -> WebhookEndpoint | None:
    query = select(WebhookEndpoint).where(
        WebhookEndpoint.id == endpoint_id,
        WebhookEndpoint.user_id == user_id,
        )

    return db.scalar(query)


def update_user_endpoint(
        db: Session,
        endpoint_id: int,
        user_id: int,
        endpoint_data: EndpointUpdate,
) -> WebhookEndpoint | None:
    endpoint = get_user_endpoint_by_id(
        db=db,
        endpoint_id=endpoint_id,
        user_id=user_id,
    )

    if endpoint is None:
        return None

    update_data = endpoint_data.model_dump(
        exclude_unset=True,
    )

    for field, value in update_data.items():
        setattr(endpoint, field, value)

    db.commit()
    db.refresh(endpoint)

    return endpoint


def delete_user_endpoint(
        db: Session,
        endpoint_id: int,
        user_id: int,
) -> bool:
    endpoint = get_user_endpoint_by_id(
        db=db,
        endpoint_id=endpoint_id,
        user_id=user_id,
    )

    if endpoint is None:
        return False

    db.delete(endpoint)
    db.commit()

    return True


def get_active_endpoint_by_token(db, webhook_token: str):
    token_hash = hash_webhook_token(webhook_token)

    query = select(WebhookEndpoint).where(
        WebhookEndpoint.token_hash == token_hash,
        WebhookEndpoint.is_active.is_(True)
    )

    endpoint = db.scalar(query)

    if endpoint is None:
        return None

    if endpoint.expires_at is not None:
        expires_at = endpoint.expires_at

        # SQLite may return a naive datetime
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at <= datetime.now(timezone.utc):
            return None

    return endpoint