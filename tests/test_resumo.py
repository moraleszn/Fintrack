# test_resumo.py
# Totais, saldo e consolidacao por categoria

from decimal import Decimal

from fastapi.testclient import TestClient

from tests.helpers import payload_despesa, payload_receita, valor_decimal


def test_resumo_retorna_totais_e_saldo(client: TestClient) -> None:
    assert client.get("/resumo").json() == {
        "total_receitas": "0.00",
        "total_despesas": "0.00",
        "saldo": "0.00",
    }

    client.post("/receitas", json=payload_receita(valor="250.10"))
    client.post("/despesas", json=payload_despesa(valor="100.05"))

    dados = client.get("/resumo").json()
    assert valor_decimal(dados["total_receitas"]) == Decimal("250.10")
    assert valor_decimal(dados["total_despesas"]) == Decimal("100.05")
    assert valor_decimal(dados["saldo"]) == Decimal("150.05")


def test_resumo_filtra_por_periodo_e_categoria(client: TestClient) -> None:
    client.post(
        "/receitas",
        json=payload_receita("Maio", valor="100.00", data="2026-05-20", categoria="Casa"),
    )
    client.post(
        "/receitas",
        json=payload_receita("Junho", valor="500.00", data="2026-06-10", categoria="Casa"),
    )
    client.post(
        "/despesas",
        json=payload_despesa("Maio", valor="30.00", data="2026-05-12", categoria="Casa"),
    )
    client.post(
        "/despesas",
        json=payload_despesa("Junho", valor="80.00", data="2026-06-11", categoria="Casa"),
    )

    resposta = client.get(
        "/resumo?data_inicio=2026-06-01&data_fim=2026-06-30&categoria=Casa"
    )
    assert resposta.status_code == 200
    assert resposta.json() == {
        "total_receitas": "500.00",
        "total_despesas": "80.00",
        "saldo": "420.00",
    }

    resposta = client.get("/resumo?data_inicio=2026-06-30&data_fim=2026-06-01")
    assert resposta.status_code == 400


def test_resumo_por_categoria_consolida_e_filtra_periodo(
    client: TestClient,
) -> None:
    client.post(
        "/receitas",
        json=payload_receita(
            "Freela", valor="1000.00", data="2026-06-10", categoria="Trabalho"
        ),
    )
    client.post(
        "/receitas",
        json=payload_receita(
            "Venda", valor="200.00", data="2026-05-10", categoria="Outros"
        ),
    )
    client.post(
        "/despesas",
        json=payload_despesa(
            "Mercado", valor="300.00", data="2026-06-11", categoria="Casa"
        ),
    )
    client.post(
        "/despesas",
        json=payload_despesa(
            "Imposto", valor="100.00", data="2026-06-11", categoria="Trabalho"
        ),
    )

    dados = client.get("/resumo/categorias?data_inicio=2026-06-01").json()
    por_categoria = {item["categoria"]: item for item in dados}

    assert por_categoria["Trabalho"] == {
        "categoria": "Trabalho",
        "total_receitas": "1000.00",
        "total_despesas": "100.00",
        "saldo": "900.00",
    }
    assert por_categoria["Casa"]["saldo"] == "-300.00"
    assert "Outros" not in por_categoria
