# schemas.py
# Schemas Pydantic de entrada/saida da API

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

ValorPositivo = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
TextoObrigatorio = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1)
]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]
Senha = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class UsuarioCreate(BaseModel):
    nome: TextoObrigatorio
    email: Email
    senha: Senha


class UsuarioRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str
    ativo: bool


class TokenRead(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class LancamentoCreate(BaseModel):
    descricao: TextoObrigatorio
    valor: ValorPositivo
    data: date
    categoria: TextoObrigatorio


class LancamentoUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    descricao: TextoObrigatorio | None = None
    valor: ValorPositivo | None = None
    data: date | None = None
    categoria: TextoObrigatorio | None = None


class LancamentoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    descricao: str
    valor: Decimal
    data: date
    categoria: str
    recorrencia_id: int | None = None


class ReceitaCreate(LancamentoCreate):
    pass


class ReceitaUpdate(LancamentoUpdate):
    pass


class ReceitaRead(LancamentoRead):
    pass


class DespesaCreate(LancamentoCreate):
    pass


class DespesaUpdate(LancamentoUpdate):
    pass


class DespesaRead(LancamentoRead):
    pass


class ResumoRead(BaseModel):
    total_receitas: Decimal
    total_despesas: Decimal
    saldo: Decimal


class CategoriaSaldoRead(BaseModel):
    categoria: str
    total_receitas: Decimal
    total_despesas: Decimal
    saldo: Decimal


class OrcamentoCreate(BaseModel):
    categoria: TextoObrigatorio
    valor_limite: ValorPositivo
    ano: Annotated[int, Field(ge=2000, le=2100)]
    mes: Annotated[int, Field(ge=1, le=12)]


class OrcamentoUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categoria: TextoObrigatorio | None = None
    valor_limite: ValorPositivo | None = None


class OrcamentoRead(OrcamentoCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class OrcamentoDesempenhoRead(BaseModel):
    id: int
    categoria: str
    valor_limite: Decimal
    total_despesas: Decimal
    disponivel: Decimal
    percentual_usado: Decimal
    projecao_fim_mes: Decimal
    status: Literal["ok", "atencao", "estourado"]


TipoRecorrencia = Literal["receita", "despesa"]


class RecorrenciaCreate(BaseModel):
    descricao: TextoObrigatorio
    valor: ValorPositivo
    categoria: TextoObrigatorio
    tipo: TipoRecorrencia
    dia_vencimento: Annotated[int, Field(ge=1, le=31)]
    data_inicio: date
    data_fim: date | None = None
    ativa: bool = True

    @model_validator(mode="after")
    def validar_datas(self) -> "RecorrenciaCreate":
        if self.data_fim is not None and self.data_fim < self.data_inicio:
            raise ValueError("data_fim deve ser maior ou igual a data_inicio.")
        return self


class RecorrenciaUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    descricao: TextoObrigatorio | None = None
    valor: ValorPositivo | None = None
    categoria: TextoObrigatorio | None = None
    dia_vencimento: Annotated[int, Field(ge=1, le=31)] | None = None
    data_fim: date | None = None
    ativa: bool | None = None


class RecorrenciaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    descricao: str
    valor: Decimal
    categoria: str
    tipo: TipoRecorrencia
    dia_vencimento: int
    data_inicio: date
    data_fim: date | None = None
    ativa: bool


class ProcessamentoRead(BaseModel):
    ate: date
    geradas: int
    ignoradas: int
