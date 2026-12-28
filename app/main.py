from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.redis import create_redis_client
from app.models.user import User
from app.routers.auth import router as auth_router
from app.routers.endpoints import router as endpoints_router
from app.routers.webhook import router as webhooks_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client = create_redis_client()
    app.state.redis = redis_client
    try:
        await redis_client.ping()
        yield
    finally:
        await redis_client.aclose()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(endpoints_router)
app.include_router(webhooks_router)


@app.get(
    "/api/health",
    tags=["Health"],
)
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
    }


@app.get(
    "/api/protected",
    tags=["Authentication"],
)
def protected_route(
    current_user: User = Depends(get_current_user),
):
    return {
        "message": "You are authenticated",
        "user_id": current_user.id,
        "email": current_user.email,
    }
