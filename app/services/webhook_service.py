from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.models.webhook_request import WebhookRequest
from app.models.endpoint import WebhookEndpoint

def create_webhook_request(
        db: Session,
        endpoint_id: int,
        method: str,
        headers: dict,
        query_params: dict,
        body: str | None,
        source_ip: str |None,
) -> WebhookRequest:
    webhook_request = WebhookRequest(
        endpoint_id=endpoint_id,
        method=method,
        headers=headers,
        query_params=query_params,
        body=body,
        source_ip=source_ip,
    )

    try:
        db.add(webhook_request)
        db.commit()
        db.refresh(webhook_request)
    except Exception:
        db.rollback()
        raise

    return webhook_request


def get_endpoint_requests(
    db: Session,
    endpoint_id: int,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[WebhookRequest], int]:
    query = select(WebhookRequest).where(WebhookRequest.endpoint_id == endpoint_id
            ).order_by(WebhookRequest.received_at.desc(),
                       WebhookRequest.id.desc(),
            ).limit(limit).offset(offset)

    requests = db.scalars(query).all()

    total = db.scalar(select(func.count()
            ).select_from(WebhookRequest
            ).where(WebhookRequest.endpoint_id == endpoint_id))

    return requests, total or 0


def get_webhook_request_by_id(
    db: Session,
    request_id: int,
    endpoint_id: int,
) -> WebhookRequest | None:
    query = select(WebhookRequest).where(
        WebhookRequest.id == request_id,
        WebhookRequest.endpoint_id == endpoint_id,
    )

    return db.scalar(query)