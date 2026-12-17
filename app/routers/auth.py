from typing import Annotated

from fastapi import APIRouter, Depends, Response
from fastapi.security import OAuth2PasswordRequestForm

from app.controllers import auth_controller
from app.database.session import SessionDep
from app.schemas.auth import Token

router = APIRouter(prefix='/auth', tags=['auth'])


# Faz o login. Recebe um formulário com username (o e-mail) e password e
# devolve o token. Erros: 401 se o e-mail ou a senha estiverem errados; 422 se
# faltar um campo.
@router.post(
    '/token',
    response_model=Token,
    summary='Obter token',
    description='Login com e-mail (no campo username) e senha.',
)
def criar_token(
    session: SessionDep,
    formulario: Annotated[OAuth2PasswordRequestForm, Depends()],
    response: Response,
):
    # Impede que navegadores e proxies guardem o token em cache.
    response.headers['Cache-Control'] = 'no-store'
    return auth_controller.login(
        session, formulario.username, formulario.password
    )
