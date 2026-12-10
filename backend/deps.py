# deps.py
# Dependencias e helpers comuns das rotas

from collections.abc import Generator
from typing import Annotated, TypeVar

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import Base, SessionLocal
from backend.models import Usuario
from backend.security import decodificar_token

ModeloT = TypeVar("ModeloT", bound=Base)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_usuario_atual(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> Usuario:
    credenciais_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais invalidas.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decodificar_token(token)
        usuario_id = int(payload["sub"])
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise credenciais_invalidas

    usuario = db.get(Usuario, usuario_id)
    if usuario is None or not usuario.ativo:
        raise credenciais_invalidas
    return usuario


def buscar_do_usuario(
    db: Session,
    modelo: type[ModeloT],
    id_registro: int,
    usuario_id: int,
) -> ModeloT:
    stmt = select(modelo).where(
        modelo.id == id_registro,
        getattr(modelo, "usuario_id") == usuario_id,
    )
    registro = db.scalar(stmt)
    if registro is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Registro {id_registro} nao encontrado.",
        )
    return registro
