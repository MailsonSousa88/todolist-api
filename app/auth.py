# Criação e verificação dos tokens JWT.
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from app.config.settings import get_settings
from app.database.session import SessionDep
from app.models import Usuario
from app.services import usuario_service
from app.services.exceptions import UsuarioNaoEncontrado

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='auth/token')


def create_access_token(usuario: Usuario, auth_time: int | None = None) -> str:
    settings = get_settings()
    agora = datetime.now(UTC)
    validade = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    # O token é assinado, mas não é cifrado: só leva o identificador, nunca
    # e-mail ou outro dado pessoal.
    dados = {
        'sub': str(usuario.id),
        'iat': agora,
        'exp': agora + validade,
        # Momento do login com senha.
        'auth_time': auth_time or int(agora.timestamp()),
        # Versão das credenciais: trocá-las invalida os tokens antigos.
        'ver': usuario.token_version,
    }
    return jwt.encode(
        dados,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.ALGORITHM,
    )


def _decodificar(token: str) -> dict:
    settings = get_settings()
    return jwt.decode(
        token,
        settings.SECRET_KEY.get_secret_value(),
        # Lista fixa: o cabeçalho do token não escolhe o algoritmo.
        algorithms=[settings.ALGORITHM],
        options={'require': ['exp', 'iat', 'sub', 'auth_time', 'ver']},
    )


# Dependência das rotas protegidas. Qualquer problema responde o mesmo 401,
# sem dizer o que estava errado.
def get_current_user(
    session: SessionDep, token: Annotated[str, Depends(oauth2_scheme)]
) -> Usuario:
    nao_autorizado = HTTPException(
        status_code=HTTPStatus.UNAUTHORIZED,
        detail='Não foi possível validar as credenciais.',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    try:
        dados = _decodificar(token)
        usuario = usuario_service.buscar(session, UUID(dados['sub']))
    # InvalidTokenError inclui assinatura errada e token vencido.
    except (jwt.InvalidTokenError, ValueError, UsuarioNaoEncontrado):
        raise nao_autorizado
    if dados['ver'] != usuario.token_version:
        raise nao_autorizado
    return usuario


CurrentUser = Annotated[Usuario, Depends(get_current_user)]
