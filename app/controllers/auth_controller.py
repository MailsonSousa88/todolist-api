from http import HTTPStatus

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import create_access_token
from app.models import Usuario
from app.schemas.auth import Token
from app.services import auth_service
from app.services.exceptions import CredenciaisInvalidas, SessaoExpirada


async def login(session: AsyncSession, email: str, senha: str) -> Token:
    try:
        usuario = await auth_service.autenticar(session, email, senha)
    except CredenciaisInvalidas:
        # A mesma mensagem para e-mail inexistente e senha errada.
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail='E-mail ou senha incorretos.',
            headers={'WWW-Authenticate': 'Bearer'},
        )
    return Token(access_token=create_access_token(usuario))


async def renovar(usuario: Usuario, auth_time: int) -> Token:
    try:
        auth_service.validar_renovacao(auth_time)
    except SessaoExpirada:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail='A sessão expirou. Faça login novamente.',
            headers={'WWW-Authenticate': 'Bearer'},
        )
    return Token(access_token=create_access_token(usuario, auth_time))
