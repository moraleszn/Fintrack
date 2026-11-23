# conftest.py
# Fixtures compartilhadas pelos testes do backend

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import app, get_db
from backend.database import Base


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine_teste = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine_teste)
    SessionTeste = sessionmaker(
        autocommit=False, autoflush=False, bind=engine_teste
    )

    def get_db_teste() -> Iterator[Session]:
        db = SessionTeste()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_teste
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine_teste)
        engine_teste.dispose()
