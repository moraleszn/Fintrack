# services.py
# Regras e utilitarios compartilhados pelas rotas

import calendar
from datetime import date
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import Select

from backend.models import Lancamento, Recorrencia


def validar_periodo(data_inicio: date | None, data_fim: date | None) -> None:
    if data_inicio is not None and data_fim is not None and data_inicio > data_fim:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Periodo invalido: data_inicio deve ser menor ou igual a data_fim.",
        )


def para_moeda(valor: Decimal | None) -> Decimal:
    return Decimal(str(valor if valor is not None else Decimal("0"))).quantize(
        Decimal("0.01")
    )


def periodo_do_mes(ano: int, mes: int) -> tuple[date, date]:
    ultimo_dia = calendar.monthrange(ano, mes)[1]
    return date(ano, mes, 1), date(ano, mes, ultimo_dia)


def gerar_ocorrencias(recorrencia: Recorrencia, ate: date) -> list[date]:
    """Datas de vencimento da recorrencia ate a data limite (inclusive)."""
    limite = ate
    if recorrencia.data_fim is not None and recorrencia.data_fim < limite:
        limite = recorrencia.data_fim
    if limite < recorrencia.data_inicio:
        return []

    datas: list[date] = []
    ano, mes = recorrencia.data_inicio.year, recorrencia.data_inicio.month
    while (ano, mes) <= (limite.year, limite.month):
        ultimo_dia = calendar.monthrange(ano, mes)[1]
        dia = min(recorrencia.dia_vencimento, ultimo_dia)
        data_ocorrencia = date(ano, mes, dia)
        if recorrencia.data_inicio <= data_ocorrencia <= limite:
            datas.append(data_ocorrencia)
        mes += 1
        if mes > 12:
            mes = 1
            ano += 1
    return datas


def aplicar_filtros_resumo(
    stmt: Select[Any],
    modelo: type[Lancamento],
    usuario_id: int,
    data_inicio: date | None,
    data_fim: date | None,
    categoria: str | None,
) -> Select[Any]:
    stmt = stmt.where(modelo.usuario_id == usuario_id)
    if data_inicio is not None:
        stmt = stmt.where(modelo.data >= data_inicio)
    if data_fim is not None:
        stmt = stmt.where(modelo.data <= data_fim)
    if categoria is not None:
        stmt = stmt.where(modelo.categoria == categoria)
    return stmt
