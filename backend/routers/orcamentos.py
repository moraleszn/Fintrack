# orcamentos.py
# Rotas de orcamentos mensais e desempenho

import calendar
from datetime import date
from decimal import Decimal
from typing import List, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.deps import buscar_do_usuario, get_db, get_usuario_atual
from backend.models import Despesa, Orcamento, Usuario
from backend.schemas import (
    OrcamentoCreate,
    OrcamentoDesempenhoRead,
    OrcamentoRead,
    OrcamentoUpdate,
)
from backend.services import para_moeda, periodo_do_mes

router = APIRouter()


@router.post(
    "/orcamentos", response_model=OrcamentoRead, status_code=status.HTTP_201_CREATED
)
def criar_orcamento(
    orcamento: OrcamentoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Orcamento:
    db_orcamento = Orcamento(**orcamento.model_dump(), usuario_id=usuario.id)
    db.add(db_orcamento)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Ja existe orcamento para esta categoria no periodo "
                f"{orcamento.mes:02d}/{orcamento.ano}."
            ),
        )
    db.refresh(db_orcamento)
    return db_orcamento


@router.get("/orcamentos", response_model=List[OrcamentoRead])
def listar_orcamentos(
    ano: int | None = Query(default=None, ge=2000, le=2100),
    mes: int | None = Query(default=None, ge=1, le=12),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> List[Orcamento]:
    stmt = select(Orcamento).where(Orcamento.usuario_id == usuario.id)
    if ano is not None:
        stmt = stmt.where(Orcamento.ano == ano)
    if mes is not None:
        stmt = stmt.where(Orcamento.mes == mes)
    stmt = stmt.order_by(Orcamento.ano, Orcamento.mes, Orcamento.categoria)
    return list(db.execute(stmt).scalars().all())


@router.get("/orcamentos/desempenho", response_model=List[OrcamentoDesempenhoRead])
def desempenho_orcamentos(
    ano: int = Query(ge=2000, le=2100),
    mes: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> List[OrcamentoDesempenhoRead]:
    inicio, fim = periodo_do_mes(ano, mes)

    stmt_gastos = (
        select(Despesa.categoria, func.sum(Despesa.valor))
        .where(
            Despesa.usuario_id == usuario.id,
            Despesa.data >= inicio,
            Despesa.data <= fim,
        )
        .group_by(Despesa.categoria)
    )
    gastos = {
        categoria: para_moeda(total)
        for categoria, total in db.execute(stmt_gastos).all()
    }

    orcamentos = list(
        db.execute(
            select(Orcamento).where(
                Orcamento.usuario_id == usuario.id,
                Orcamento.ano == ano,
                Orcamento.mes == mes,
            )
        )
        .scalars()
        .all()
    )

    hoje = date.today()
    dias_no_mes = calendar.monthrange(ano, mes)[1]
    if (ano, mes) < (hoje.year, hoje.month):
        dias_decorridos = dias_no_mes
    elif (ano, mes) == (hoje.year, hoje.month):
        dias_decorridos = hoje.day
    else:
        dias_decorridos = 0

    resultado: list[OrcamentoDesempenhoRead] = []
    for orcamento in orcamentos:
        realizado = gastos.get(orcamento.categoria, Decimal("0.00"))
        limite = para_moeda(orcamento.valor_limite)
        percentual = para_moeda(realizado / limite * Decimal("100"))
        if dias_decorridos > 0:
            projecao = para_moeda(
                realizado * Decimal(dias_no_mes) / Decimal(dias_decorridos)
            )
        else:
            projecao = realizado

        situacao: Literal["ok", "atencao", "estourado"]
        if realizado > limite:
            situacao = "estourado"
        elif percentual >= Decimal("80") or projecao > limite:
            situacao = "atencao"
        else:
            situacao = "ok"

        resultado.append(
            OrcamentoDesempenhoRead(
                id=orcamento.id,
                categoria=orcamento.categoria,
                valor_limite=limite,
                total_despesas=realizado,
                disponivel=para_moeda(limite - realizado),
                percentual_usado=percentual,
                projecao_fim_mes=projecao,
                status=situacao,
            )
        )

    resultado.sort(key=lambda item: item.percentual_usado, reverse=True)
    return resultado


@router.get("/orcamentos/{id_orcamento}", response_model=OrcamentoRead)
def buscar_orcamento(
    id_orcamento: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Orcamento:
    return buscar_do_usuario(db, Orcamento, id_orcamento, usuario.id)


@router.patch("/orcamentos/{id_orcamento}", response_model=OrcamentoRead)
def atualizar_orcamento(
    id_orcamento: int,
    orcamento: OrcamentoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Orcamento:
    db_orcamento = buscar_do_usuario(
        db, Orcamento, id_orcamento, usuario.id
    )
    for campo, valor in orcamento.model_dump(
        exclude_unset=True, exclude_none=True
    ).items():
        setattr(db_orcamento, campo, valor)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ja existe orcamento para esta categoria no periodo.",
        )
    db.refresh(db_orcamento)
    return db_orcamento


@router.delete("/orcamentos/{id_orcamento}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_orcamento(
    id_orcamento: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> Response:
    db_orcamento = buscar_do_usuario(
        db, Orcamento, id_orcamento, usuario.id
    )
    db.delete(db_orcamento)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
