# test_auth.py
# Registro, login, token e protecao das rotas

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from backend.models import Usuario
from tests.helpers import (
    headers_autenticado,
    login_usuario,
    payload_usuario,
    registrar_usuario,
)


def test_registro_cria_usuario_sem_expor_senha(
    client_publico: TestClient,
) -> None:
    resposta = client_publico.post(
        "/auth/registro",
        json=payload_usuario(nome="  Diego  ", email="DIEGO@Example.COM"),
    )

    assert resposta.status_code == 201
    dados = resposta.json()
    assert dados["nome"] == "Diego"
    assert dados["email"] == "diego@example.com"
    assert dados["ativo"] is True
    assert "senha" not in dados
    assert "senha_hash" not in dados


def test_registro_rejeita_email_duplicado(client_publico: TestClient) -> None:
    registrar_usuario(client_publico, email="diego@example.com")

    resposta = client_publico.post(
        "/auth/registro", json=payload_usuario(email="Diego@Example.com")
    )

    assert resposta.status_code == 409


def test_registro_valida_email_e_senha(client_publico: TestClient) -> None:
    casos = [
        payload_usuario(email="sem-arroba"),
        payload_usuario(email="a@b"),
        payload_usuario(senha="curta"),
        payload_usuario(nome="   "),
    ]
    for caso in casos:
        resposta = client_publico.post("/auth/registro", json=caso)
        assert resposta.status_code == 422, caso


def test_login_retorna_token_e_libera_rota_protegida(
    client_publico: TestClient,
) -> None:
    registrar_usuario(client_publico)

    resposta = client_publico.post(
        "/auth/login",
        data={"username": "diego@example.com", "password": "senha-segura-123"},
    )
    assert resposta.status_code == 200
    assert resposta.json()["token_type"] == "bearer"

    token = resposta.json()["access_token"]
    eu = client_publico.get(
        "/auth/eu", headers=headers_autenticado(token)
    )
    assert eu.status_code == 200
    assert eu.json()["email"] == "diego@example.com"


def test_login_rejeita_senha_errada_e_email_inexistente(
    client_publico: TestClient,
) -> None:
    registrar_usuario(client_publico)

    senha_errada = client_publico.post(
        "/auth/login",
        data={"username": "diego@example.com", "password": "outra-senha"},
    )
    inexistente = client_publico.post(
        "/auth/login",
        data={"username": "ninguem@example.com", "password": "x"},
    )

    assert senha_errada.status_code == 401
    assert inexistente.status_code == 401


def test_rota_protegida_sem_token_retorna_401(
    client_publico: TestClient,
) -> None:
    for metodo, url in (
        ("get", "/receitas"),
        ("get", "/despesas"),
        ("get", "/resumo"),
        ("get", "/orcamentos"),
        ("get", "/recorrencias"),
        ("get", "/auth/eu"),
    ):
        resposta = getattr(client_publico, metodo)(url)
        assert resposta.status_code == 401, url
        assert resposta.headers["www-authenticate"] == "Bearer"


def test_token_invalido_retorna_401(client_publico: TestClient) -> None:
    resposta = client_publico.get(
        "/receitas", headers=headers_autenticado("token-invalido")
    )

    assert resposta.status_code == 401


def test_usuario_inativo_nao_faz_login(
    client_publico: TestClient, fabrica_sessao: sessionmaker[Session]
) -> None:
    criado = registrar_usuario(client_publico)

    db = fabrica_sessao()
    usuario = db.get(Usuario, criado["id"])
    assert usuario is not None
    usuario.ativo = False
    db.commit()
    db.close()

    resposta = client_publico.post(
        "/auth/login",
        data={"username": "diego@example.com", "password": "senha-segura-123"},
    )

    assert resposta.status_code == 403
