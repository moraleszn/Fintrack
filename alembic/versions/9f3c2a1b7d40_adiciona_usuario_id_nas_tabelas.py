"""adiciona usuario_id nas tabelas

Revision ID: 9f3c2a1b7d40
Revises: 848cbcf03271
Create Date: 2026-11-29 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9f3c2a1b7d40"
down_revision: Union[str, Sequence[str], None] = "848cbcf03271"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABELAS = ("receitas", "despesas", "orcamentos", "recorrencias")

SENHA_LEGADO_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$6fjjNXif3VIDoFieVcpkdg$"
    "e7qYiAshHcs+daCnyl/8QnzXXxGQ4rF4gs+CUtl8vFQ"
)


def _metadata(*tabelas_referenciadas: str) -> sa.MetaData:
    metadata = sa.MetaData()
    for tabela in tabelas_referenciadas:
        sa.Table(
            tabela, metadata, sa.Column("id", sa.Integer, primary_key=True)
        )
    return metadata


def _tabela_lancamento(
    nome: str, usuario_nullable: bool | None
) -> sa.Table:
    metadata = _metadata("recorrencias", "usuarios")
    colunas: list[sa.Column] = [
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("descricao", sa.String, nullable=False),
        sa.Column("valor", sa.Numeric(12, 2), nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("categoria", sa.String, nullable=False),
        sa.Column(
            "recorrencia_id", sa.Integer, sa.ForeignKey("recorrencias.id")
        ),
    ]
    itens: list[sa.SchemaItem] = [
        *colunas,
        sa.Index(f"ix_{nome}_id", "id"),
        sa.Index(
            f"uq_{nome}_recorrencia_data",
            "recorrencia_id",
            "data",
            unique=True,
        ),
    ]
    if usuario_nullable is not None:
        itens.insert(
            1,
            sa.Column(
                "usuario_id",
                sa.Integer,
                sa.ForeignKey(
                    "usuarios.id", name=f"fk_{nome}_usuario"
                ),
                nullable=usuario_nullable,
            ),
        )
        itens.append(sa.Index(f"ix_{nome}_usuario_id", "usuario_id"))
    return sa.Table(nome, metadata, *itens)


def _tabela_recorrencias(usuario_nullable: bool | None) -> sa.Table:
    metadata = _metadata("usuarios")
    itens: list[sa.SchemaItem] = [
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("descricao", sa.String, nullable=False),
        sa.Column("valor", sa.Numeric(12, 2), nullable=False),
        sa.Column("categoria", sa.String, nullable=False),
        sa.Column("tipo", sa.String, nullable=False),
        sa.Column("dia_vencimento", sa.Integer, nullable=False),
        sa.Column("data_inicio", sa.Date, nullable=False),
        sa.Column("data_fim", sa.Date, nullable=True),
        sa.Column("ativa", sa.Boolean, nullable=False),
        sa.CheckConstraint(
            "tipo IN ('receita', 'despesa')", name="ck_recorrencias_tipo"
        ),
        sa.CheckConstraint(
            "dia_vencimento >= 1 AND dia_vencimento <= 31",
            name="ck_recorrencias_dia_vencimento",
        ),
        sa.Index("ix_recorrencias_id", "id"),
    ]
    if usuario_nullable is not None:
        itens.insert(
            1,
            sa.Column(
                "usuario_id",
                sa.Integer,
                sa.ForeignKey(
                    "usuarios.id", name="fk_recorrencias_usuario"
                ),
                nullable=usuario_nullable,
            ),
        )
        itens.append(sa.Index("ix_recorrencias_usuario_id", "usuario_id"))
    return sa.Table("recorrencias", metadata, *itens)


def _tabela_orcamentos(
    usuario_nullable: bool | None, unico_antigo: bool = False
) -> sa.Table:
    metadata = _metadata("usuarios")
    nome_unico = (
        "uq_orcamentos_categoria_periodo"
        if unico_antigo
        else "uq_orcamentos_usuario_categoria_periodo"
    )
    colunas_unico = (
        ["categoria", "ano", "mes"]
        if unico_antigo
        else ["usuario_id", "categoria", "ano", "mes"]
    )
    itens: list[sa.SchemaItem] = [
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("categoria", sa.String, nullable=False),
        sa.Column("valor_limite", sa.Numeric(12, 2), nullable=False),
        sa.Column("ano", sa.Integer, nullable=False),
        sa.Column("mes", sa.Integer, nullable=False),
        sa.UniqueConstraint(*colunas_unico, name=nome_unico),
        sa.CheckConstraint("mes >= 1 AND mes <= 12", name="ck_orcamentos_mes"),
        sa.CheckConstraint("ano >= 2000", name="ck_orcamentos_ano"),
        sa.Index("ix_orcamentos_id", "id"),
    ]
    if usuario_nullable is not None:
        itens.insert(
            1,
            sa.Column(
                "usuario_id",
                sa.Integer,
                sa.ForeignKey(
                    "usuarios.id", name="fk_orcamentos_usuario"
                ),
                nullable=usuario_nullable,
            ),
        )
        itens.append(sa.Index("ix_orcamentos_usuario_id", "usuario_id"))
    return sa.Table("orcamentos", metadata, *itens)


def _usuario_para_backfill(conn: sa.Connection) -> int | None:
    tem_dados = any(
        conn.execute(sa.text(f"SELECT 1 FROM {tabela} LIMIT 1")).first()
        for tabela in TABELAS
    )
    if not tem_dados:
        return None

    usuario_id = conn.execute(
        sa.text("SELECT id FROM usuarios ORDER BY id LIMIT 1")
    ).scalar()
    if usuario_id is None:
        conn.execute(
            sa.text(
                "INSERT INTO usuarios (nome, email, senha_hash, ativo) "
                "VALUES (:nome, :email, :senha_hash, 1)"
            ),
            {
                "nome": "Dados legados",
                "email": "legado@fintrack.local",
                "senha_hash": SENHA_LEGADO_HASH,
            },
        )
        usuario_id = conn.execute(
            sa.text("SELECT id FROM usuarios ORDER BY id LIMIT 1")
        ).scalar()
    return int(usuario_id)


def upgrade() -> None:
    """Upgrade schema."""
    conn = op.get_bind()
    usuario_id = _usuario_para_backfill(conn)

    with op.batch_alter_table(
        "receitas", copy_from=_tabela_lancamento("receitas", None)
    ) as batch_op:
        batch_op.add_column(sa.Column("usuario_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_receitas_usuario", "usuarios", ["usuario_id"], ["id"]
        )
        batch_op.create_index("ix_receitas_usuario_id", ["usuario_id"])

    with op.batch_alter_table(
        "despesas", copy_from=_tabela_lancamento("despesas", None)
    ) as batch_op:
        batch_op.add_column(sa.Column("usuario_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_despesas_usuario", "usuarios", ["usuario_id"], ["id"]
        )
        batch_op.create_index("ix_despesas_usuario_id", ["usuario_id"])

    with op.batch_alter_table(
        "recorrencias", copy_from=_tabela_recorrencias(None)
    ) as batch_op:
        batch_op.add_column(sa.Column("usuario_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_recorrencias_usuario", "usuarios", ["usuario_id"], ["id"]
        )
        batch_op.create_index("ix_recorrencias_usuario_id", ["usuario_id"])

    with op.batch_alter_table(
        "orcamentos", copy_from=_tabela_orcamentos(None, unico_antigo=True)
    ) as batch_op:
        batch_op.add_column(sa.Column("usuario_id", sa.Integer(), nullable=True))
        batch_op.drop_constraint(
            "uq_orcamentos_categoria_periodo", type_="unique"
        )
        batch_op.create_unique_constraint(
            "uq_orcamentos_usuario_categoria_periodo",
            ["usuario_id", "categoria", "ano", "mes"],
        )
        batch_op.create_foreign_key(
            "fk_orcamentos_usuario", "usuarios", ["usuario_id"], ["id"]
        )
        batch_op.create_index("ix_orcamentos_usuario_id", ["usuario_id"])

    if usuario_id is not None:
        for tabela in TABELAS:
            conn.execute(
                sa.text(
                    f"UPDATE {tabela} SET usuario_id = :usuario_id "
                    "WHERE usuario_id IS NULL"
                ),
                {"usuario_id": usuario_id},
            )

    with op.batch_alter_table(
        "receitas", copy_from=_tabela_lancamento("receitas", True)
    ) as batch_op:
        batch_op.alter_column(
            "usuario_id", existing_type=sa.Integer(), nullable=False
        )

    with op.batch_alter_table(
        "despesas", copy_from=_tabela_lancamento("despesas", True)
    ) as batch_op:
        batch_op.alter_column(
            "usuario_id", existing_type=sa.Integer(), nullable=False
        )

    with op.batch_alter_table(
        "recorrencias", copy_from=_tabela_recorrencias(True)
    ) as batch_op:
        batch_op.alter_column(
            "usuario_id", existing_type=sa.Integer(), nullable=False
        )

    with op.batch_alter_table(
        "orcamentos", copy_from=_tabela_orcamentos(True)
    ) as batch_op:
        batch_op.alter_column(
            "usuario_id", existing_type=sa.Integer(), nullable=False
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table(
        "orcamentos", copy_from=_tabela_orcamentos(False)
    ) as batch_op:
        batch_op.drop_constraint("fk_orcamentos_usuario", type_="foreignkey")
        batch_op.drop_constraint(
            "uq_orcamentos_usuario_categoria_periodo", type_="unique"
        )
        batch_op.drop_index("ix_orcamentos_usuario_id")
        batch_op.create_unique_constraint(
            "uq_orcamentos_categoria_periodo", ["categoria", "ano", "mes"]
        )
        batch_op.drop_column("usuario_id")

    with op.batch_alter_table(
        "recorrencias", copy_from=_tabela_recorrencias(False)
    ) as batch_op:
        batch_op.drop_constraint(
            "fk_recorrencias_usuario", type_="foreignkey"
        )
        batch_op.drop_index("ix_recorrencias_usuario_id")
        batch_op.drop_column("usuario_id")

    for tabela in ("receitas", "despesas"):
        with op.batch_alter_table(
            tabela, copy_from=_tabela_lancamento(tabela, False)
        ) as batch_op:
            batch_op.drop_constraint(f"fk_{tabela}_usuario", type_="foreignkey")
            batch_op.drop_index(f"ix_{tabela}_usuario_id")
            batch_op.drop_column("usuario_id")
