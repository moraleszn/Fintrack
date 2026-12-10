# auth.py
# Registro, login e dados do usuario autenticado

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.deps import get_db, get_usuario_atual
from backend.models import Usuario
from backend.schemas import TokenRead, UsuarioCreate, UsuarioRead
from backend.security import criar_token_acesso, gerar_hash_senha, verificar_senha

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/registro", response_model=UsuarioRead, status_code=status.HTTP_201_CREATED
)
def registrar(usuario: UsuarioCreate, db: Session = Depends(get_db)) -> Usuario:
    db_usuario = Usuario(
        nome=usuario.nome,
        email=usuario.email,
        senha_hash=gerar_hash_senha(usuario.senha),
        ativo=True,
    )
    db.add(db_usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email ja cadastrado.",
        )
    db.refresh(db_usuario)
    return db_usuario


@router.post("/login", response_model=TokenRead)
def login(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
) -> TokenRead:
    email = form.username.strip().lower()
    db_usuario = db.scalar(select(Usuario).where(Usuario.email == email))
    if db_usuario is None or not verificar_senha(
        form.password, db_usuario.senha_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha invalidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not db_usuario.ativo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inativo.",
        )
    return TokenRead(access_token=criar_token_acesso(db_usuario.id))


@router.get("/eu", response_model=UsuarioRead)
def usuario_atual(
    usuario: Usuario = Depends(get_usuario_atual),
) -> Usuario:
    return usuario
