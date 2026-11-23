# test_recorrencias.py
# CRUD, geracao idempotente e casos de borda das recorrencias

from decimal import Decimal

from fastapi.testclient import TestClient

from tests.helpers import payload_recorrencia, valor_decimal


def test_criar_listar_atualizar_e_excluir_recorrencia(
    client: TestClient,
) -> None:
    criada = client.post("/recorrencias", json=payload_recorrencia()).json()
    id_recorrencia = criada["id"]
    assert criada["tipo"] == "despesa"
    assert criada["ativa"] is True

    listadas = client.get("/recorrencias?tipo=despesa&ativa=true").json()
    assert [item["id"] for item in listadas] == [id_recorrencia]

    resposta = client.patch(
        f"/recorrencias/{id_recorrencia}",
        json={"valor": "1600.00", "dia_vencimento": 10, "ativa": False},
    )
    assert resposta.status_code == 200
    assert valor_decimal(resposta.json()["valor"]) == Decimal("1600.00")
    assert resposta.json()["dia_vencimento"] == 10
    assert resposta.json()["ativa"] is False

    assert client.delete(f"/recorrencias/{id_recorrencia}").status_code == 204
    assert client.get(f"/recorrencias/{id_recorrencia}").status_code == 404


def test_validacao_recorrencia(client: TestClient) -> None:
    casos = [
        payload_recorrencia(tipo="investimento"),
        payload_recorrencia(dia_vencimento=0),
        payload_recorrencia(dia_vencimento=32),
        payload_recorrencia(valor="0"),
        payload_recorrencia(data_inicio="2026-03-01", data_fim="2026-02-01"),
    ]
    for caso in casos:
        resposta = client.post("/recorrencias", json=caso)
        assert resposta.status_code == 422, caso

    criada = client.post("/recorrencias", json=payload_recorrencia()).json()
    resposta = client.patch(
        f"/recorrencias/{criada['id']}", json={"data_fim": "2025-12-31"}
    )
    assert resposta.status_code == 400

    assert client.get("/recorrencias?tipo=pix").status_code == 422


def test_processar_recorrencias_gera_e_e_idempotente(
    client: TestClient,
) -> None:
    criada = client.post("/recorrencias", json=payload_recorrencia()).json()

    primeira = client.post("/recorrencias/processar?ate=2026-03-15")
    assert primeira.status_code == 200
    assert primeira.json() == {
        "ate": "2026-03-15",
        "geradas": 2,
        "ignoradas": 0,
    }

    despesas = client.get("/despesas").json()
    assert [item["data"] for item in despesas] == ["2026-02-28", "2026-01-31"]
    assert all(item["recorrencia_id"] == criada["id"] for item in despesas)

    segunda = client.post("/recorrencias/processar?ate=2026-03-15").json()
    assert segunda == {"ate": "2026-03-15", "geradas": 0, "ignoradas": 2}

    resumo = client.get(
        "/resumo?data_inicio=2026-01-01&data_fim=2026-03-31"
    ).json()
    assert valor_decimal(resumo["total_despesas"]) == Decimal("3000.00")


def test_processar_em_duas_chamadas_nao_duplica(client: TestClient) -> None:
    client.post("/recorrencias", json=payload_recorrencia())

    primeira = client.post("/recorrencias/processar?ate=2026-01-31").json()
    assert primeira == {"ate": "2026-01-31", "geradas": 1, "ignoradas": 0}

    segunda = client.post("/recorrencias/processar?ate=2026-03-15").json()
    assert segunda == {"ate": "2026-03-15", "geradas": 1, "ignoradas": 1}

    despesas = client.get("/despesas").json()
    assert [item["data"] for item in despesas] == ["2026-02-28", "2026-01-31"]


def test_processar_dia_31_em_ano_bissexto(client: TestClient) -> None:
    client.post(
        "/recorrencias",
        json=payload_recorrencia(
            descricao="Assinatura anual",
            dia_vencimento=31,
            data_inicio="2028-01-01",
        ),
    )

    resultado = client.post("/recorrencias/processar?ate=2028-03-31").json()
    assert resultado["geradas"] == 3

    despesas = client.get("/despesas").json()
    assert [item["data"] for item in despesas] == [
        "2028-03-31",
        "2028-02-29",
        "2028-01-31",
    ]


def test_processar_respeita_data_fim_e_recorrencia_inativa(
    client: TestClient,
) -> None:
    client.post(
        "/recorrencias",
        json=payload_recorrencia(
            descricao="Assinatura",
            valor="50.00",
            categoria="Lazer",
            dia_vencimento=10,
            data_inicio="2026-01-01",
            data_fim="2026-02-28",
        ),
    )
    client.post(
        "/recorrencias",
        json=payload_recorrencia(
            descricao="Pausada",
            valor="999.00",
            categoria="Outros",
            dia_vencimento=5,
            data_inicio="2026-01-01",
            ativa=False,
        ),
    )

    resultado = client.post("/recorrencias/processar?ate=2026-06-30").json()
    assert resultado["geradas"] == 2

    despesas = client.get("/despesas").json()
    assert [item["descricao"] for item in despesas] == [
        "Assinatura",
        "Assinatura",
    ]
    assert [item["data"] for item in despesas] == [
        "2026-02-10",
        "2026-01-10",
    ]


def test_processar_receita_entra_no_resumo(client: TestClient) -> None:
    client.post(
        "/recorrencias",
        json=payload_recorrencia(
            descricao="Salario",
            valor="5000.00",
            categoria="Trabalho",
            tipo="receita",
            dia_vencimento=5,
            data_inicio="2026-01-01",
        ),
    )

    resultado = client.post("/recorrencias/processar?ate=2026-02-28").json()
    assert resultado["geradas"] == 2

    resumo = client.get("/resumo").json()
    assert valor_decimal(resumo["total_receitas"]) == Decimal("10000.00")
    assert valor_decimal(resumo["total_despesas"]) == Decimal("0.00")


def test_processar_antes_do_inicio_nao_gera(client: TestClient) -> None:
    client.post("/recorrencias", json=payload_recorrencia(data_inicio="2026-05-01"))

    resultado = client.post("/recorrencias/processar?ate=2026-04-30").json()
    assert resultado == {"ate": "2026-04-30", "geradas": 0, "ignoradas": 0}
    assert client.get("/despesas").json() == []


def test_excluir_recorrencia_preserva_lancamentos(client: TestClient) -> None:
    criada = client.post("/recorrencias", json=payload_recorrencia()).json()
    client.post("/recorrencias/processar?ate=2026-01-31")

    assert client.delete(f"/recorrencias/{criada['id']}").status_code == 204

    despesas = client.get("/despesas").json()
    assert len(despesas) == 1
    assert despesas[0]["recorrencia_id"] is None
