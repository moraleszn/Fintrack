# lancamentos.py
# Rotas de receitas e despesas

from datetime import date
from typing import List, TypeVar

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.deps import buscar_ou_404, get_db
from backend.models import Despesa, Receita
from backend.schemas import (
    DespesaCreate,
    DespesaRead,
    DespesaUpdate,
    ReceitaCreate,
    ReceitaRead,
    ReceitaUpdate,
)
from backend.services import validar_periodo

router = APIRouter()

ModeloLancamento = TypeVar("ModeloLancamento", Receita, Despesa)


def _criar(
    db: Session,
    modelo: type[ModeloLancamento],
    dados: ReceitaCreate | DespesaCreate,
) -> ModeloLancamento:
    registro = modelo(**dados.model_dump())
    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro


def _listar(
    db: Session,
    modelo: type[ModeloLancamento],
    data_inicio: date | None,
    data_fim: date | None,
    categoria: str | None,
    limit: int,
    offset: int,
) -> list[ModeloLancamento]:
    validar_periodo(data_inicio, data_fim)
    stmt = select(modelo)
    if data_inicio is not None:
        stmt = stmt.where(modelo.data >= data_inicio)
    if data_fim is not None:
        stmt = stmt.where(modelo.data <= data_fim)
    if categoria is not None:
        stmt = stmt.where(modelo.categoria == categoria)
    stmt = (
        stmt.order_by(modelo.data.desc(), modelo.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.execute(stmt).scalars().all())


def _atualizar(
    db: Session,
    modelo: type[ModeloLancamento],
    id_registro: int,
    dados: ReceitaUpdate | DespesaUpdate,
) -> ModeloLancamento:
    registro = buscar_ou_404(db, modelo, id_registro)
    for campo, valor in dados.model_dump(
        exclude_unset=True, exclude_none=True
    ).items():
        setattr(registro, campo, valor)
    db.commit()
    db.refresh(registro)
    return registro


def _excluir(
    db: Session, modelo: type[ModeloLancamento], id_registro: int
) -> Response:
    registro = buscar_ou_404(db, modelo, id_registro)
    db.delete(registro)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/receitas", response_model=ReceitaRead, status_code=status.HTTP_201_CREATED
)
def criar_receita(
    receita: ReceitaCreate, db: Session = Depends(get_db)
) -> Receita:
    return _criar(db, Receita, receita)


@router.get("/receitas", response_model=List[ReceitaRead])
def listar_receitas(
    data_inicio: date | None = None,
    data_fim: date | None = None,
    categoria: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> List[Receita]:
    return _listar(
        db, Receita, data_inicio, data_fim, categoria, limit, offset
    )


@router.get("/receitas/{id_receita}", response_model=ReceitaRead)
def buscar_receita(id_receita: int, db: Session = Depends(get_db)) -> Receita:
    return buscar_ou_404(db, Receita, id_receita)


@router.patch("/receitas/{id_receita}", response_model=ReceitaRead)
def atualizar_receita(
    id_receita: int, receita: ReceitaUpdate, db: Session = Depends(get_db)
) -> Receita:
    return _atualizar(db, Receita, id_receita, receita)


@router.delete("/receitas/{id_receita}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_receita(
    id_receita: int, db: Session = Depends(get_db)
) -> Response:
    return _excluir(db, Receita, id_receita)


@router.post(
    "/despesas", response_model=DespesaRead, status_code=status.HTTP_201_CREATED
)
def criar_despesa(
    despesa: DespesaCreate, db: Session = Depends(get_db)
) -> Despesa:
    return _criar(db, Despesa, despesa)


@router.get("/despesas", response_model=List[DespesaRead])
def listar_despesas(
    data_inicio: date | None = None,
    data_fim: date | None = None,
    categoria: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> List[Despesa]:
    return _listar(
        db, Despesa, data_inicio, data_fim, categoria, limit, offset
    )


@router.get("/despesas/{id_despesa}", response_model=DespesaRead)
def buscar_despesa(id_despesa: int, db: Session = Depends(get_db)) -> Despesa:
    return buscar_ou_404(db, Despesa, id_despesa)


@router.patch("/despesas/{id_despesa}", response_model=DespesaRead)
def atualizar_despesa(
    id_despesa: int, despesa: DespesaUpdate, db: Session = Depends(get_db)
) -> Despesa:
    return _atualizar(db, Despesa, id_despesa, despesa)


@router.delete("/despesas/{id_despesa}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_despesa(
    id_despesa: int, db: Session = Depends(get_db)
) -> Response:
    return _excluir(db, Despesa, id_despesa)
