from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.core.token import decode_access_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)

"""
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login"
)
"""
def get_redis(request: Request):
    return request.app.state.redis


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    credential_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise credential_exception

    token = credentials.credentials

    payload = decode_access_token(token)

    if payload is None:
        raise credential_exception

    user_id = payload.get("sub")

    if user_id is None:
        raise credential_exception

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        raise credential_exception

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise credential_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )

    return user