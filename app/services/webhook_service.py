from datetime import datetime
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
    method: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    search: str | None = None,
) -> tuple[list[WebhookRequest], int]:
    query = select(WebhookRequest).where(WebhookRequest.endpoint_id == endpoint_id)

    if method:
        query = query.where(WebhookRequest.method == method.upper())

    if start_date:
        query = query.where(WebhookRequest.received_at >= start_date)

    if end_date:
        query = query.where(WebhookRequest.received_at <= end_date)

    if search:
        query = query.where(WebhookRequest.body.ilike(f"%{search}%"))

    total = db.scalar(select(func.count()).select_from(query.subquery()))
        #(WebhookRequest).where(WebhookRequest.endpoint_id == endpoint_id))

    query = query.order_by(
        WebhookRequest.received_at.desc(),
        WebhookRequest.id.desc(),
        ).limit(limit).offset(offset)

    requests = db.scalars(query).all()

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


def replay_webhook_request(
    db: Session,
    original_request: WebhookRequest,
) -> WebhookRequest:
    return create_webhook_request(
        db=db,
        endpoint_id=original_request.endpoint_id,
        method=original_request.method,
        headers=original_request.headers,
        query_params=original_request.query_params,
        body=original_request.body,
        source_ip=original_request.source_ip,
)