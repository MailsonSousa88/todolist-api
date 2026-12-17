from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.auth import CurrentUser, get_current_user
from app.controllers import usuario_controller
from app.database.session import SessionDep
from app.schemas.usuario import (
    PaginacaoUsuarios,
    UsuarioPublico,
    UsuarioSchema,
)

router = APIRouter(prefix='/usuarios', tags=['usuarios'])


# Cadastra um usuário. Recebe email e senha (8 a 128 caracteres) no corpo.
# Erros: 409 se o e-mail já existir; 422 se algum campo for inválido.
@router.post(
    '/',
    response_model=UsuarioPublico,
    status_code=HTTPStatus.CREATED,
    summary='Cadastrar usuário',
    description='Cria uma conta. A senha é guardada apenas como hash.',
)
async def criar_usuario(session: SessionDep, usuario: UsuarioSchema):
    return await usuario_controller.criar(session, usuario)


# Lista os usuários. Exige token. Aceita pagina e limite (até 100) na query.
# Erros: 401 sem token válido; 422 se um parâmetro for inválido.
@router.get(
    '/',
    response_model=list[UsuarioPublico],
    summary='Listar usuários',
    # Só exige estar logado; a rota não usa os dados de quem pediu.
    dependencies=[Depends(get_current_user)],
    description='Lista os usuários cadastrados, sem dados de senha.',
)
async def listar_usuarios(
    session: SessionDep, paginacao: Annotated[PaginacaoUsuarios, Query()]
):
    return await usuario_controller.listar(session, paginacao)


# Substitui e-mail e senha da própria conta. Exige token e recebe o UUID no
# caminho. Os tokens antigos deixam de valer. Erros: 401 sem token válido; 403
# se a conta for de outro; 409 se o e-mail já existir; 422.
@router.put(
    '/{id}',
    response_model=UsuarioPublico,
    summary='Atualizar usuário',
    description='Atualiza o e-mail e a senha de um usuário.',
)
async def atualizar_usuario(
    session: SessionDep,
    usuario_atual: CurrentUser,
    id: UUID,
    usuario: UsuarioSchema,
):
    return await usuario_controller.atualizar(
        session, usuario_atual, id, usuario
    )


# Remove a própria conta. Exige token, recebe o UUID no caminho e não devolve
# corpo. Erros: 401 sem token válido; 403 se a conta for de outro; 422.
@router.delete(
    '/{id}',
    status_code=HTTPStatus.NO_CONTENT,
    summary='Remover usuário',
    description='Remove a conta do usuário.',
)
async def remover_usuario(
    session: SessionDep, usuario_atual: CurrentUser, id: UUID
):
    await usuario_controller.remover(session, usuario_atual, id)
