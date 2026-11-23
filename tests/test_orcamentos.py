# test_orcamentos.py
# CRUD, validacao e desempenho dos orcamentos mensais

from decimal import Decimal

from fastapi.testclient import TestClient

from tests.helpers import payload_despesa, payload_orcamento, valor_decimal


def test_criar_listar_atualizar_e_excluir_orcamento(client: TestClient) -> None:
    criado = client.post("/orcamentos", json=payload_orcamento()).json()
    id_orcamento = criado["id"]
    assert criado["categoria"] == "Casa"
    assert valor_decimal(criado["valor_limite"]) == Decimal("1000.00")

    listados = client.get("/orcamentos?ano=2026&mes=5").json()
    assert [item["id"] for item in listados] == [id_orcamento]

    duplicado = client.post("/orcamentos", json=payload_orcamento())
    assert duplicado.status_code == 409

    outra_categoria = client.post(
        "/orcamentos", json=payload_orcamento(categoria="Lazer")
    )
    assert outra_categoria.status_code == 201

    resposta = client.patch(
        f"/orcamentos/{id_orcamento}", json={"valor_limite": "1200.50"}
    )
    assert resposta.status_code == 200
    assert valor_decimal(resposta.json()["valor_limite"]) == Decimal("1200.50")

    conflito = client.patch(
        f"/orcamentos/{id_orcamento}", json={"categoria": "Lazer"}
    )
    assert conflito.status_code == 409

    assert client.delete(f"/orcamentos/{id_orcamento}").status_code == 204
    assert client.get(f"/orcamentos/{id_orcamento}").status_code == 404


def test_patch_orcamento_mantendo_a_mesma_categoria(client: TestClient) -> None:
    criado = client.post("/orcamentos", json=payload_orcamento()).json()

    resposta = client.patch(
        f"/orcamentos/{criado['id']}",
        json={"categoria": "Casa", "valor_limite": "1500.00"},
    )

    assert resposta.status_code == 200
    assert resposta.json()["categoria"] == "Casa"
    assert valor_decimal(resposta.json()["valor_limite"]) == Decimal("1500.00")


def test_validacao_orcamento(client: TestClient) -> None:
    casos = [
        payload_orcamento(mes=0),
        payload_orcamento(mes=13),
        payload_orcamento(ano=1999),
        payload_orcamento(valor_limite="0"),
        payload_orcamento(valor_limite="-10.00"),
        payload_orcamento(categoria="   "),
    ]
    for caso in casos:
        resposta = client.post("/orcamentos", json=caso)
        assert resposta.status_code == 422, caso

    assert client.get("/orcamentos/desempenho").status_code == 422
    assert client.get("/orcamentos/desempenho?ano=2026&mes=13").status_code == 422


def test_desempenho_orcamento_mes_passado(client: TestClient) -> None:
    client.post(
        "/despesas",
        json=payload_despesa(
            "Mercado", valor="850.00", data="2026-05-10", categoria="Casa"
        ),
    )
    client.post(
        "/despesas",
        json=payload_despesa(
            "Luz", valor="100.00", data="2026-05-20", categoria="Casa"
        ),
    )
    client.post(
        "/despesas",
        json=payload_despesa(
            "Fora do mes", valor="200.00", data="2026-06-01", categoria="Casa"
        ),
    )
    criado = client.post(
        "/orcamentos", json=payload_orcamento(valor_limite="1000.00", mes=5)
    ).json()

    dados = client.get("/orcamentos/desempenho?ano=2026&mes=5").json()
    assert dados == [
        {
            "id": criado["id"],
            "categoria": "Casa",
            "valor_limite": "1000.00",
            "total_despesas": "950.00",
            "disponivel": "50.00",
            "percentual_usado": "95.00",
            "projecao_fim_mes": "950.00",
            "status": "atencao",
        }
    ]


def test_desempenho_status_estourado_e_ok(client: TestClient) -> None:
    client.post(
        "/despesas",
        json=payload_despesa(
            "Festa", valor="150.00", data="2026-05-10", categoria="Lazer"
        ),
    )
    client.post(
        "/despesas",
        json=payload_despesa(
            "Cinema", valor="50.00", data="2026-05-10", categoria="Cultura"
        ),
    )
    client.post(
        "/orcamentos",
        json=payload_orcamento(categoria="Lazer", valor_limite="100.00"),
    )
    client.post(
        "/orcamentos",
        json=payload_orcamento(categoria="Cultura", valor_limite="1000.00"),
    )

    dados = {
        item["categoria"]: item
        for item in client.get("/orcamentos/desempenho?ano=2026&mes=5").json()
    }

    assert dados["Lazer"]["status"] == "estourado"
    assert dados["Lazer"]["disponivel"] == "-50.00"
    assert dados["Lazer"]["percentual_usado"] == "150.00"

    assert dados["Cultura"]["status"] == "ok"
    assert dados["Cultura"]["disponivel"] == "950.00"

    # ordena do maior percentual para o menor
    assert list(dados) == ["Lazer", "Cultura"]


def test_desempenho_categoria_sem_despesa(client: TestClient) -> None:
    criado = client.post(
        "/orcamentos",
        json=payload_orcamento(categoria="Viagem", valor_limite="500.00"),
    ).json()

    dados = client.get("/orcamentos/desempenho?ano=2026&mes=5").json()
    assert dados == [
        {
            "id": criado["id"],
            "categoria": "Viagem",
            "valor_limite": "500.00",
            "total_despesas": "0.00",
            "disponivel": "500.00",
            "percentual_usado": "0.00",
            "projecao_fim_mes": "0.00",
            "status": "ok",
        }
    ]
