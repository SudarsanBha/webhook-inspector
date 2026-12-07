from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.core import dependencies
from app.core.dependencies import get_current_user

def test_get_current_user_rejects_none_subject(monkeypatch):
    monkeypatch.setattr(
        dependencies,
        "decode_access_token",
        lambda token: {"sub": None}
    )

    credentials = MagicMock()

    credentials.credentials = "test-token"

    with pytest.raises(HTTPException) as exc_info:
        get_current_user(
            credentials=credentials,
            db=MagicMock(),
        )

        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "Could not validate credentials"