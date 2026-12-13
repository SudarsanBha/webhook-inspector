from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.endpoint import (
    EndpointCreate,
    EndpointResponse,
    EndpointDetailResponse,
    EndpointListResponse,
    EndpointUpdate,
)
from app.services.endpoint_service import (
    create_endpoint,
    get_user_endpoints,
    get_user_endpoint_by_id,
    update_user_endpoint,
    delete_user_endpoint,
)

router = APIRouter(
    prefix="/api/endpoints",
    tags=["Webhook Endpoints"],
)

@router.post(
    "/",
    response_model=EndpointResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_webhook_endpoint(
    endpoint_data: EndpointCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        endpoint, webhook_token = create_endpoint(
            db=db,
            endpoint_data=endpoint_data,
            user_id=current_user.id,
        )
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create webhook endpoint.",
        )
    return EndpointResponse(
        id=endpoint.id,
        name=endpoint.name,
        is_active=endpoint.is_active,
        expires_at=endpoint.expires_at,
        webhook_token=webhook_token,
        created_at=endpoint.created_at,
    )


@router.get(
    "/",
    response_model=EndpointListResponse,
)
def list_webhook_endpoints(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Limit must be between 1 and 100.",
        )
    if offset < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Offset can not be negative.",
        )
    endpoints, total = get_user_endpoints(
        db=db,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
    )
    return EndpointListResponse(
        items=endpoints,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{endpoint_id}",
    response_model=EndpointDetailResponse,
)
def retrieve_webhook_endpoint(
    endpoint_id: int,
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
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Webhook endpoint not found.",
        )
    return endpoint


@router.patch(
    "/{endpoint_id}",
    response_model=EndpointDetailResponse,
)
def update_webhook_endpoint(
    endpoint_id: int,
    endpoint_data: EndpointUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    endpoint = update_user_endpoint(
        db=db,
        endpoint_id=endpoint_id,
        user_id=current_user.id,
        endpoint_data=endpoint_data,
    )
    if endpoint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Webhook endpoint not found."
        )
    return endpoint


@router.delete(
    "/{endpoint_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_webhook_endpoint(
    endpoint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deleted = delete_user_endpoint(
        db=db,
        endpoint_id=endpoint_id,
        user_id=current_user.id,
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Webhook endpoint not found."
        )
    return None