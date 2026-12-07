from __future__ import annotations

import threading
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base, SessionLocal, configure_session_factory, get_db
from app.main import create_app
from app import models  # noqa: F401  — registriert Phase-1/2/3/4-Tabellen
from app.seed import seed_defaults
from tests.fixtures.mock_openai_server import MockOpenAIServer


@pytest.fixture()
def db_engine(tmp_path: Path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture()
def db_session(db_engine) -> Generator[Session, None, None]:
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = TestingSessionLocal()
    seed_defaults(session)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_engine) -> Generator[TestClient, None, None]:
    from app.agents.runtime import runtime

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    runtime.configure(TestingSessionLocal)
    configure_session_factory(TestingSessionLocal)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    # Seed über Override-Session
    with TestingSessionLocal() as session:
        seed_defaults(session)

    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    configure_session_factory(None)
    runtime.configure(SessionLocal)


@pytest.fixture()
def mock_openai_server() -> Generator[MockOpenAIServer, None, None]:
    """TEST-FIXTURE ONLY: lokaler OpenAI-kompatibler Mock-Server. Nie im Produktivcode."""
    server = MockOpenAIServer()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
