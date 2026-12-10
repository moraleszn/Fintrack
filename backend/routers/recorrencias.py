# recorrencias.py
# Rotas de recorrencias e geracao de ocorrencias

from datetime import date
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.deps import buscar_do_usuario, get_db, get_usuario_atual
from backend.models import Despesa, Receita, Recorrencia, Usuario
from backend.schemas import (
    ProcessamentoRead,
    RecorrenciaCreate,
    RecorrenciaRead,
    RecorrenciaUpdate,
)
from backend.services import gerar_ocorrencias

router = APIRouter()


@router.post(
    "/recorrencias",
    response_model=RecorrenciaRead,
    status_code=status.HTTP_201_CREATED,
)
def criar_recorrencia(
    recorrencia: RecorrenciaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Recorrencia:
    db_recorrencia = Recorrencia(
        **recorrencia.model_dump(), usuario_id=usuario.id
    )
    db.add(db_recorrencia)
    db.commit()
    db.refresh(db_recorrencia)
    return db_recorrencia


@router.get("/recorrencias", response_model=List[RecorrenciaRead])
def listar_recorrencias(
    tipo: str | None = Query(default=None, pattern="^(receita|despesa)$"),
    ativa: bool | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> List[Recorrencia]:
    stmt = select(Recorrencia).where(Recorrencia.usuario_id == usuario.id)
    if tipo is not None:
        stmt = stmt.where(Recorrencia.tipo == tipo)
    if ativa is not None:
        stmt = stmt.where(Recorrencia.ativa.is_(ativa))
    stmt = stmt.order_by(Recorrencia.descricao)
    return list(db.execute(stmt).scalars().all())


@router.post("/recorrencias/processar", response_model=ProcessamentoRead)
def processar_recorrencias(
    ate: date | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> ProcessamentoRead:
    limite = ate if ate is not None else date.today()
    geradas = 0
    ignoradas = 0

    recorrencias = list(
        db.execute(
            select(Recorrencia).where(
                Recorrencia.usuario_id == usuario.id,
                Recorrencia.ativa.is_(True),
            )
        )
        .scalars()
        .all()
    )

    for recorrencia in recorrencias:
        modelo = Receita if recorrencia.tipo == "receita" else Despesa
        datas = gerar_ocorrencias(recorrencia, limite)
        if not datas:
            continue

        existentes = set(
            db.execute(
                select(modelo.data).where(
                    modelo.recorrencia_id == recorrencia.id,
                    modelo.data.in_(datas),
                )
            )
            .scalars()
            .all()
        )

        for data_ocorrencia in datas:
            if data_ocorrencia in existentes:
                ignoradas += 1
                continue
            db.add(
                modelo(
                    descricao=recorrencia.descricao,
                    valor=recorrencia.valor,
                    data=data_ocorrencia,
                    categoria=recorrencia.categoria,
                    recorrencia_id=recorrencia.id,
                    usuario_id=usuario.id,
                )
            )
            geradas += 1

    db.commit()
    return ProcessamentoRead(ate=limite, geradas=geradas, ignoradas=ignoradas)


@router.get("/recorrencias/{id_recorrencia}", response_model=RecorrenciaRead)
def buscar_recorrencia(
    id_recorrencia: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Recorrencia:
    return buscar_do_usuario(db, Recorrencia, id_recorrencia, usuario.id)


@router.patch("/recorrencias/{id_recorrencia}", response_model=RecorrenciaRead)
def atualizar_recorrencia(
    id_recorrencia: int,
    recorrencia: RecorrenciaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Recorrencia:
    db_recorrencia = buscar_do_usuario(
        db, Recorrencia, id_recorrencia, usuario.id
    )
    for campo, valor in recorrencia.model_dump(
        exclude_unset=True, exclude_none=True
    ).items():
        setattr(db_recorrencia, campo, valor)

    if (
        db_recorrencia.data_fim is not None
        and db_recorrencia.data_fim < db_recorrencia.data_inicio
    ):
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="data_fim deve ser maior ou igual a data_inicio.",
        )

    db.commit()
    db.refresh(db_recorrencia)
    return db_recorrencia


@router.delete(
    "/recorrencias/{id_recorrencia}", status_code=status.HTTP_204_NO_CONTENT
)
def excluir_recorrencia(
    id_recorrencia: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Response:
    db_recorrencia = buscar_do_usuario(
        db, Recorrencia, id_recorrencia, usuario.id
    )

    for modelo in (Receita, Despesa):
        db.execute(
            update(modelo)
            .where(modelo.recorrencia_id == id_recorrencia)
            .values(recorrencia_id=None)
        )

    db.delete(db_recorrencia)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
