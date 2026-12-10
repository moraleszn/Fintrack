# security.py
# Hash de senha e geracao/validacao de token JWT

import os
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

hash_de_senha = PasswordHash.recommended()

ALGORITHM = "HS256"

SECRET_KEY = os.getenv("FINTRACK_SECRET_KEY")
if SECRET_KEY is None:
    if os.getenv("FINTRACK_ENV", "dev") == "prod":
        raise RuntimeError("FINTRACK_SECRET_KEY nao configurada em producao.")
    SECRET_KEY = "dev-inseguro-troque-esta-chave-com-pelo-menos-32-bytes"

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("FINTRACK_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)


def gerar_hash_senha(senha: str) -> str:
    return hash_de_senha.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    return hash_de_senha.verify(senha, senha_hash)


def criar_token_acesso(usuario_id: int) -> str:
    expira_em = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload: dict[str, Any] = {"sub": str(usuario_id), "exp": expira_em}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decodificar_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
