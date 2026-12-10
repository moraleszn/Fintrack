# resumo.py
# Rotas de resumo financeiro

from datetime import date
from decimal import Decimal
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.deps import get_db, get_usuario_atual
from backend.models import Despesa, Receita, Usuario
from backend.schemas import CategoriaSaldoRead, ResumoRead
from backend.services import aplicar_filtros_resumo, para_moeda, validar_periodo

router = APIRouter()


@router.get("/resumo", response_model=ResumoRead)
def resumo_financeiro(
    data_inicio: date | None = None,
    data_fim: date | None = None,
    categoria: str | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> ResumoRead:
    validar_periodo(data_inicio, data_fim)

    stmt_receitas = aplicar_filtros_resumo(
        select(func.coalesce(func.sum(Receita.valor), Decimal("0"))),
        Receita,
        usuario.id,
        data_inicio,
        data_fim,
        categoria,
    )
    stmt_despesas = aplicar_filtros_resumo(
        select(func.coalesce(func.sum(Despesa.valor), Decimal("0"))),
        Despesa,
        usuario.id,
        data_inicio,
        data_fim,
        categoria,
    )

    receitas = para_moeda(db.scalar(stmt_receitas))
    despesas = para_moeda(db.scalar(stmt_despesas))
    return ResumoRead(
        total_receitas=receitas,
        total_despesas=despesas,
        saldo=receitas - despesas,
    )


@router.get("/resumo/categorias", response_model=List[CategoriaSaldoRead])
def resumo_por_categoria(
    data_inicio: date | None = None,
    data_fim: date | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_usuario_atual),
) -> List[CategoriaSaldoRead]:
    validar_periodo(data_inicio, data_fim)

    stmt_receitas = (
        select(Receita.categoria, func.sum(Receita.valor))
        .where(Receita.usuario_id == usuario.id)
        .group_by(Receita.categoria)
    )
    stmt_despesas = (
        select(Despesa.categoria, func.sum(Despesa.valor))
        .where(Despesa.usuario_id == usuario.id)
        .group_by(Despesa.categoria)
    )

    if data_inicio is not None:
        stmt_receitas = stmt_receitas.where(Receita.data >= data_inicio)
        stmt_despesas = stmt_despesas.where(Despesa.data >= data_inicio)
    if data_fim is not None:
        stmt_receitas = stmt_receitas.where(Receita.data <= data_fim)
        stmt_despesas = stmt_despesas.where(Despesa.data <= data_fim)

    receitas_por_categoria = {
        categoria: para_moeda(total)
        for categoria, total in db.execute(stmt_receitas).all()
    }
    despesas_por_categoria = {
        categoria: para_moeda(total)
        for categoria, total in db.execute(stmt_despesas).all()
    }

    categorias = sorted(set(receitas_por_categoria) | set(despesas_por_categoria))
    return [
        CategoriaSaldoRead(
            categoria=categoria,
            total_receitas=receitas_por_categoria.get(categoria, Decimal("0")),
            total_despesas=despesas_por_categoria.get(categoria, Decimal("0")),
            saldo=receitas_por_categoria.get(categoria, Decimal("0"))
            - despesas_por_categoria.get(categoria, Decimal("0")),
        )
        for categoria in categorias
    ]
