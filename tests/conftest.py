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
from backend.deps import get_usuario_atual
from backend.models import Usuario
from backend.security import gerar_hash_senha

USUARIO_PADRAO = {
    "nome": "Usuario Teste",
    "email": "teste@fintrack.local",
    "senha": "senha-teste-123",
}


@pytest.fixture
def fabrica_sessao() -> Iterator[sessionmaker[Session]]:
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
        yield SessionTeste
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine_teste)
        engine_teste.dispose()


@pytest.fixture
def client(fabrica_sessao: sessionmaker[Session]) -> Iterator[TestClient]:
    db = fabrica_sessao()
    usuario = Usuario(
        nome=USUARIO_PADRAO["nome"],
        email=USUARIO_PADRAO["email"],
        senha_hash=gerar_hash_senha(USUARIO_PADRAO["senha"]),
        ativo=True,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    usuario_id = usuario.id
    db.close()

    def usuario_autenticado() -> Usuario:
        return Usuario(
            id=usuario_id,
            nome=USUARIO_PADRAO["nome"],
            email=USUARIO_PADRAO["email"],
            senha_hash="",
            ativo=True,
        )

    app.dependency_overrides[get_usuario_atual] = usuario_autenticado
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_usuario_atual, None)


@pytest.fixture
def client_publico(
    fabrica_sessao: sessionmaker[Session],
) -> Iterator[TestClient]:
    yield TestClient(app)
