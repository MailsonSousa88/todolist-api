from http import HTTPStatus

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import create_access_token
from app.schemas.auth import Token
from app.services import auth_service
from app.services.exceptions import CredenciaisInvalidas


def login(session: Session, email: str, senha: str) -> Token:
    try:
        usuario = auth_service.autenticar(session, email, senha)
    except CredenciaisInvalidas:
        # A mesma mensagem para e-mail inexistente e senha errada.
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail='E-mail ou senha incorretos.',
            headers={'WWW-Authenticate': 'Bearer'},
        )
    return Token(access_token=create_access_token(usuario))
