# models.py
# Tabelas SQLAlchemy do Fintrack

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Recorrencia(Base):
    __tablename__ = "recorrencias"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('receita', 'despesa')", name="ck_recorrencias_tipo"
        ),
        CheckConstraint(
            "dia_vencimento >= 1 AND dia_vencimento <= 31",
            name="ck_recorrencias_dia_vencimento",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), nullable=False, index=True
    )
    descricao: Mapped[str] = mapped_column(String, nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    categoria: Mapped[str] = mapped_column(String, nullable=False)
    tipo: Mapped[str] = mapped_column(String, nullable=False)
    dia_vencimento: Mapped[int] = mapped_column(Integer, nullable=False)
    data_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    data_fim: Mapped[date | None] = mapped_column(Date, nullable=True)
    ativa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Lancamento(Base):
    __abstract__ = True

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), nullable=False, index=True
    )
    descricao: Mapped[str] = mapped_column(String, nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    data: Mapped[date] = mapped_column(Date, nullable=False)
    categoria: Mapped[str] = mapped_column(String, nullable=False)
    recorrencia_id: Mapped[int | None] = mapped_column(
        ForeignKey("recorrencias.id"), nullable=True
    )


class Receita(Lancamento):
    __tablename__ = "receitas"
    __table_args__ = (
        Index(
            "uq_receitas_recorrencia_data",
            "recorrencia_id",
            "data",
            unique=True,
        ),
    )


class Despesa(Lancamento):
    __tablename__ = "despesas"
    __table_args__ = (
        Index(
            "uq_despesas_recorrencia_data",
            "recorrencia_id",
            "data",
            unique=True,
        ),
    )


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    senha_hash: Mapped[str] = mapped_column(String, nullable=False)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Orcamento(Base):
    __tablename__ = "orcamentos"
    __table_args__ = (
        UniqueConstraint(
            "usuario_id",
            "categoria",
            "ano",
            "mes",
            name="uq_orcamentos_usuario_categoria_periodo",
        ),
        CheckConstraint("mes >= 1 AND mes <= 12", name="ck_orcamentos_mes"),
        CheckConstraint("ano >= 2000", name="ck_orcamentos_ano"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), nullable=False, index=True
    )
    categoria: Mapped[str] = mapped_column(String, nullable=False)
    valor_limite: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    mes: Mapped[int] = mapped_column(Integer, nullable=False)
