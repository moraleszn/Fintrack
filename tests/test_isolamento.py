# test_isolamento.py
# Cada usuario so enxerga e altera os proprios dados

from fastapi.testclient import TestClient

from tests.helpers import (
    headers_autenticado,
    login_usuario,
    payload_despesa,
    payload_orcamento,
    payload_recorrencia,
    payload_receita,
    registrar_usuario,
)


def _autenticar(client: TestClient, nome: str, email: str) -> dict:
    registrar_usuario(client, nome=nome, email=email)
    token = login_usuario(client, email=email)
    return headers_autenticado(token)


def test_lancamentos_sao_isolados_por_usuario(client_publico: TestClient) -> None:
    alice = _autenticar(client_publico, "Alice", "alice@example.com")
    bob = _autenticar(client_publico, "Bob", "bob@example.com")

    receita = client_publico.post(
        "/receitas", json=payload_receita(), headers=alice
    ).json()
    despesa = client_publico.post(
        "/despesas", json=payload_despesa(), headers=alice
    ).json()

    assert client_publico.get("/receitas", headers=bob).json() == []
    assert client_publico.get("/despesas", headers=bob).json() == []

    urls = (
        f"/receitas/{receita['id']}",
        f"/despesas/{despesa['id']}",
    )
    for url in urls:
        assert client_publico.get(url, headers=bob).status_code == 404
        assert (
            client_publico.patch(
                url, json={"descricao": "Invasao"}, headers=bob
            ).status_code
            == 404
        )
        assert client_publico.delete(url, headers=bob).status_code == 404

    assert client_publico.get(f"/receitas/{receita['id']}", headers=alice).json()[
        "descricao"
    ] == "Salario"


def test_resumo_considera_apenas_o_dono(client_publico: TestClient) -> None:
    alice = _autenticar(client_publico, "Alice", "alice@example.com")
    bob = _autenticar(client_publico, "Bob", "bob@example.com")

    client_publico.post(
        "/receitas",
        json=payload_receita(valor="100.00", categoria="Trabalho"),
        headers=alice,
    )
    client_publico.post(
        "/despesas",
        json=payload_despesa(valor="40.00", categoria="Casa"),
        headers=alice,
    )
    client_publico.post(
        "/receitas",
        json=payload_receita(valor="10.00", categoria="Outros"),
        headers=bob,
    )

    resumo_alice = client_publico.get("/resumo", headers=alice).json()
    resumo_bob = client_publico.get("/resumo", headers=bob).json()

    assert resumo_alice == {
        "total_receitas": "100.00",
        "total_despesas": "40.00",
        "saldo": "60.00",
    }
    assert resumo_bob == {
        "total_receitas": "10.00",
        "total_despesas": "0.00",
        "saldo": "10.00",
    }

    categorias_alice = client_publico.get(
        "/resumo/categorias", headers=alice
    ).json()
    assert {item["categoria"] for item in categorias_alice} == {
        "Trabalho",
        "Casa",
    }


def test_orcamento_mesma_categoria_para_usuarios_diferentes(
    client_publico: TestClient,
) -> None:
    alice = _autenticar(client_publico, "Alice", "alice@example.com")
    bob = _autenticar(client_publico, "Bob", "bob@example.com")

    orcamento_alice = client_publico.post(
        "/orcamentos", json=payload_orcamento(), headers=alice
    )
    orcamento_bob = client_publico.post(
        "/orcamentos", json=payload_orcamento(), headers=bob
    )

    assert orcamento_alice.status_code == 201
    assert orcamento_bob.status_code == 201
    assert orcamento_alice.json()["id"] != orcamento_bob.json()["id"]

    client_publico.post(
        "/despesas",
        json=payload_despesa(
            valor="300.00", data="2026-05-10", categoria="Casa"
        ),
        headers=alice,
    )

    desempenho_alice = client_publico.get(
        "/orcamentos/desempenho?ano=2026&mes=5", headers=alice
    ).json()
    desempenho_bob = client_publico.get(
        "/orcamentos/desempenho?ano=2026&mes=5", headers=bob
    ).json()

    assert desempenho_alice[0]["total_despesas"] == "300.00"
    assert desempenho_bob[0]["total_despesas"] == "0.00"

    assert (
        client_publico.get(
            f"/orcamentos/{orcamento_alice.json()['id']}", headers=bob
        ).status_code
        == 404
    )
    assert (
        client_publico.delete(
            f"/orcamentos/{orcamento_alice.json()['id']}", headers=bob
        ).status_code
        == 404
    )


def test_recorrencias_e_processamento_sao_por_dono(
    client_publico: TestClient,
) -> None:
    alice = _autenticar(client_publico, "Alice", "alice@example.com")
    bob = _autenticar(client_publico, "Bob", "bob@example.com")

    recorrencia = client_publico.post(
        "/recorrencias", json=payload_recorrencia(), headers=alice
    ).json()

    processamento_bob = client_publico.post(
        "/recorrencias/processar?ate=2026-03-15", headers=bob
    )
    assert processamento_bob.json() == {
        "ate": "2026-03-15",
        "geradas": 0,
        "ignoradas": 0,
    }
    assert client_publico.get("/despesas", headers=bob).json() == []

    processamento_alice = client_publico.post(
        "/recorrencias/processar?ate=2026-03-15", headers=alice
    )
    assert processamento_alice.json()["geradas"] == 2
    assert len(client_publico.get("/despesas", headers=alice).json()) == 2
    assert client_publico.get("/despesas", headers=bob).json() == []

    url = f"/recorrencias/{recorrencia['id']}"
    assert client_publico.get(url, headers=bob).status_code == 404
    assert (
        client_publico.patch(url, json={"ativa": False}, headers=bob).status_code
        == 404
    )
    assert client_publico.delete(url, headers=bob).status_code == 404
