from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.endpoint import WebhookEndpoint
from app.models.webhook_request import WebhookRequest


def delete_old_webhook_requests(db: Session) -> int:
    cutoff_time = datetime.now(UTC) - timedelta(
        days=settings.WEBHOOK_REQUEST_RETENTION_DAYS
    )

    deleted_count = (
        db.query(WebhookRequest)
        .filter(WebhookRequest.received_at < cutoff_time)
        .delete(synchronize_session=False)
    )

    db.commit()

    return deleted_count


def delete_expired_endpoints(db: Session) -> int:
    now = datetime.now(UTC)

    expired_endpoints = (
        db.query(WebhookEndpoint)
        .filter(
            WebhookEndpoint.expires_at.is_not(None),
            WebhookEndpoint.expires_at <= now,
        )
        .all()
    )

    deleted_count = len(expired_endpoints)

    for endpoint in expired_endpoints:
        db.delete(endpoint)

    db.commit()

    return deleted_count
