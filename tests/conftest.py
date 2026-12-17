import pytest
import asyncio

from redis.asyncio import Redis
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.config import settings
from app.db.base import Base
from app.db.dependencies import get_db

# Register all models.
from app.models.user import User
from app.models.endpoint import WebhookEndpoint
from app.models.webhook_request import WebhookRequest


@pytest.fixture
def db_session():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
async def redis_client():
    client = Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
    )
    yield client
    await client.aclose()


@pytest.fixture(autouse=True)
async def clean_rate_limit(redis_client, anyio_backend):
    async for key in redis_client.scan_iter(
        match = "webhook:rate_limit:*"
    ):
        await redis_client.delete(key)