# app.py
# Ponto de entrada da API do Fintrack

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.deps import get_db
from backend.routers import auth, lancamentos, orcamentos, recorrencias, resumo

__all__ = ["app", "get_db"]

app = FastAPI(title="Fintrack API", version="0.1.0")

origens_permitidas = [
    origem.strip()
    for origem in os.getenv(
        "FINTRACK_CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173,http://localhost:8501,http://127.0.0.1:8501",
    ).split(",")
    if origem.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origens_permitidas,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(lancamentos.router)
app.include_router(resumo.router)
app.include_router(orcamentos.router)
app.include_router(recorrencias.router)


@app.get("/")
def root() -> dict:
    return {"message": "Bem-vindo ao Fintrack API!"}
