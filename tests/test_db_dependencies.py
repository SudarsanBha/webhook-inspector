from unittest.mock import MagicMock

from app.db import dependencies


def test_get_db_closes_session(monkeypatch):
    fake_db = MagicMock()

    monkeypatch.setattr(
        dependencies,
        "SessionLocal",
        lambda: fake_db,
    )

    db_generator = dependencies.get_db()

    yielded_db = next(db_generator)

    assert yielded_db is fake_db

    db_generator.close()

    fake_db.close.assert_called_once()


def test_get_db_closes_session_after_normal_completion(monkeypatch):
    fake_db = MagicMock()

    monkeypatch.setattr(
        dependencies,
        "SessionLocal",
        lambda: fake_db,
    )

    db_generator = dependencies.get_db()

    yielded_db = next(db_generator)

    assert yielded_db is fake_db

    try:
        next(db_generator)
    except StopIteration:
        pass

    fake_db.close.assert_called_once()
