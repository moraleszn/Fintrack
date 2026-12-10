# helpers.py
# Payloads e utilitarios reaproveitados pelos testes

from decimal import Decimal


def payload_receita(
    descricao: str = "Salario",
    valor: str = "5500.00",
    data: str = "2026-06-26",
    categoria: str = "Trabalho",
) -> dict:
    return {
        "descricao": descricao,
        "valor": valor,
        "data": data,
        "categoria": categoria,
    }


def payload_despesa(
    descricao: str = "Internet",
    valor: str = "120.00",
    data: str = "2026-05-26",
    categoria: str = "Casa",
) -> dict:
    return {
        "descricao": descricao,
        "valor": valor,
        "data": data,
        "categoria": categoria,
    }


def payload_orcamento(
    categoria: str = "Casa",
    valor_limite: str = "1000.00",
    ano: int = 2026,
    mes: int = 5,
) -> dict:
    return {
        "categoria": categoria,
        "valor_limite": valor_limite,
        "ano": ano,
        "mes": mes,
    }


def payload_recorrencia(
    descricao: str = "Aluguel",
    valor: str = "1500.00",
    categoria: str = "Casa",
    tipo: str = "despesa",
    dia_vencimento: int = 31,
    data_inicio: str = "2026-01-15",
    data_fim: str | None = None,
    ativa: bool = True,
) -> dict:
    payload = {
        "descricao": descricao,
        "valor": valor,
        "categoria": categoria,
        "tipo": tipo,
        "dia_vencimento": dia_vencimento,
        "data_inicio": data_inicio,
        "ativa": ativa,
    }
    if data_fim is not None:
        payload["data_fim"] = data_fim
    return payload


def valor_decimal(valor) -> Decimal:
    return Decimal(str(valor))


def payload_usuario(
    nome: str = "Diego",
    email: str = "diego@example.com",
    senha: str = "senha-segura-123",
) -> dict:
    return {"nome": nome, "email": email, "senha": senha}


def registrar_usuario(
    client,
    nome: str = "Diego",
    email: str = "diego@example.com",
    senha: str = "senha-segura-123",
) -> dict:
    resposta = client.post(
        "/auth/registro",
        json=payload_usuario(nome=nome, email=email, senha=senha),
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def login_usuario(
    client,
    email: str = "diego@example.com",
    senha: str = "senha-segura-123",
) -> str:
    resposta = client.post(
        "/auth/login", data={"username": email, "password": senha}
    )
    assert resposta.status_code == 200, resposta.text
    return resposta.json()["access_token"]


def headers_autenticado(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
