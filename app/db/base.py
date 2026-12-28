from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


"""
# Import models so SQLALCHEMY registers their tables in Base.metadata
# Importing after Base is intentional because the models need Base to exist before they can inherit from it.
from app.models.user import User
from app.models.endpoint import WebhookEndpoint
from app.models.webhook_request import WebhookRequest
"""
