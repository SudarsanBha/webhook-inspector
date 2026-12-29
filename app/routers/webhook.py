import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_user,
    get_redis,
)
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.webhook import (
    WebhookRequestListResponse,
    WebhookRequestResponse,
)
from app.services.endpoint_service import (
    get_active_endpoint_by_token,
    get_user_endpoint_by_id,
)
from app.services.rate_limit_service import check_rate_limit
from app.services.redaction_service import (
    redact_headers,
    redact_query_params,
    redact_request_body,
)
from app.services.webhook_service import (
    create_webhook_request,
    get_endpoint_requests,
    get_webhook_request_by_id,
    replay_webhook_request,
)

logger = logging.getLogger(__name__)

ALLOWED_METHODS = ["GET", "POST", "PATCH", "PUT", "DELETE"]
MAX_WEBHOOK_BODY_SIZE = 1024 * 1024  # 1MB

router = APIRouter(
    prefix="/api/webhooks",
    tags=["Webhooks"],
)


# @router.api_route("/{webhook_token}", methods=ALLOWED_METHODS,)
async def receive_webhook(
    webhook_token: str,
    request: Request,
    redis: Redis = Depends(get_redis),
    db: Session = Depends(get_db),
):
    endpoint = get_active_endpoint_by_token(
        db=db,
        webhook_token=webhook_token,
    )

    if endpoint is None:
        raise HTTPException(
            status_code=404, detail="Webhook endpoint not found or inactive."
        )
    # Check rate limit
    try:
        allowed, retry_after = await check_rate_limit(
            redis=redis,
            endpoint_id=endpoint.id,
        )
    except RedisError:
        logger.exception(
            "Redis rate-limit check failed for endpoint_id=%s",
            endpoint.id,
        )
        raise HTTPException(
            status_code=503, detail="Webhook service temporarily unavailable."
        )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    # Read request body with size limit
    body_chunks = []
    body_size = 0

    async for chunk in request.stream():
        body_size += len(chunk)

        if body_size > MAX_WEBHOOK_BODY_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Webhook payload is too large",
            )
        body_chunks.append(chunk)

    body_bytes = b"".join(body_chunks)

    body = body_bytes.decode(
        "utf-8",
        errors="replace",
    )

    if not body:
        body = None

    # Redact sensitive JSON fields.
    body = redact_request_body(body)

    # Redact Sensitive Headers.
    headers = redact_headers(dict(request.headers))

    # Redact Sensitive Query paramenters
    query_params = redact_query_params(dict(request.query_params))

    # Get Source IP
    source_ip = request.client.host if request.client else None

    # Save webhook request
    webhook_request = create_webhook_request(
        db=db,
        endpoint_id=endpoint.id,
        method=request.method,
        headers=headers,
        query_params=query_params,
        body=body,
        source_ip=source_ip,
    )

    return {
        "message": "Webhook received successfully",
        "request_id": webhook_request.id,
    }


# Register each HTTP methods seperately
for method in ALLOWED_METHODS:
    router.add_api_route(
        "/{webhook_token}",
        receive_webhook,
        methods=[method],
        name=f"receive_webhook_{method.lower()}",
        operation_id=f"receive_webhook_{method.lower()}",
    )


@router.get(
    "/endpoints/{endpoint_id}/requests",
    response_model=WebhookRequestListResponse,
)
def list_webhook_requests(
    endpoint_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    method: str | None = Query(
        default=None,
        pattern="^(GET|POST|PUT|PATCH|DELETE)$",
    ),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be earlier than or equal to end_date.",
        )

    endpoint = get_user_endpoint_by_id(
        db=db,
        endpoint_id=endpoint_id,
        user_id=current_user.id,
    )

    if endpoint is None:
        raise HTTPException(
            status_code=404,
            detail="Webhook endpoint not found.",
        )

    requests, total = get_endpoint_requests(
        db=db,
        endpoint_id=endpoint.id,
        limit=limit,
        offset=offset,
        method=method,
        start_date=start_date,
        end_date=end_date,
        search=search,
    )

    return WebhookRequestListResponse(
        items=requests,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/endpoints/{endpoint_id}/requests/{request_id}",
    response_model=WebhookRequestResponse,
)
def get_webhook_request(
    endpoint_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    endpoint = get_user_endpoint_by_id(
        db=db,
        endpoint_id=endpoint_id,
        user_id=current_user.id,
    )

    if endpoint is None:
        raise HTTPException(
            status_code=404,
            detail="Webhook endpoint not found.",
        )

    webhook_request = get_webhook_request_by_id(
        db=db,
        endpoint_id=endpoint.id,
        request_id=request_id,
    )

    if webhook_request is None:
        raise HTTPException(status_code=404, detail="Webhook request not found.")

    return webhook_request


@router.post(
    "/endpoints/{endpoint_id}/requests/{request_id}/replay",
    response_model=WebhookRequestResponse,
)
def replay_webhook(
    endpoint_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    endpoint = get_user_endpoint_by_id(
        db=db,
        endpoint_id=endpoint_id,
        user_id=current_user.id,
    )

    if endpoint is None:
        raise HTTPException(
            status_code=404,
            detail="Webhook endpoint not found.",
        )

    original_request = get_webhook_request_by_id(
        db=db,
        request_id=request_id,
        endpoint_id=endpoint_id,
    )

    if original_request is None:
        raise HTTPException(
            status_code=404,
            detail="Webhook request not found.",
        )

    return replay_webhook_request(
        db=db,
        original_request=original_request,
    )
