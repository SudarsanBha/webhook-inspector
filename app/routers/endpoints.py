from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.endpoint import EndpointCreate, EndpointResponse
from app.services.endpoint_service import create_endpoint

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
        webhook_token=webhook_token,
        created_at=endpoint.created_at,
    )