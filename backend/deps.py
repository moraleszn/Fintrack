# deps.py
# Dependencias e helpers comuns das rotas

from collections.abc import Generator
from typing import TypeVar

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.database import Base, SessionLocal

ModeloT = TypeVar("ModeloT", bound=Base)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def buscar_ou_404(
    db: Session, modelo: type[ModeloT], id_registro: int
) -> ModeloT:
    registro = db.get(modelo, id_registro)
    if registro is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lancamento {id_registro} nao encontrado.",
        )
    return registro
