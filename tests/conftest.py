import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend import database, main


def _reset_state():
    main._state.update(
        {
            "is_running": False,
            "logs": [],
            "progress": 0,
            "total": 0,
            "completed": 0,
            "started_at": None,
        }
    )


@pytest.fixture()
def test_db(monkeypatch):
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    monkeypatch.setattr(database, "engine", engine, raising=False)
    monkeypatch.setattr(database, "SessionLocal", TestingSessionLocal, raising=False)
    monkeypatch.setattr(main, "SessionLocal", TestingSessionLocal, raising=False)

    database.Base.metadata.create_all(bind=engine)
    yield TestingSessionLocal
    database.Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(test_db):
    _reset_state()
    with TestClient(main.app) as test_client:
        yield test_client
