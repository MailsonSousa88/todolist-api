from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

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
def criar_usuario(session: SessionDep, usuario: UsuarioSchema):
    return usuario_controller.criar(session, usuario)


# Lista os usuários. Aceita pagina e limite (até 100) na query.
# Erros: 422 se um parâmetro for inválido.
@router.get(
    '/',
    response_model=list[UsuarioPublico],
    summary='Listar usuários',
    description='Lista os usuários cadastrados, sem dados de senha.',
)
def listar_usuarios(
    session: SessionDep, paginacao: Annotated[PaginacaoUsuarios, Query()]
):
    return usuario_controller.listar(session, paginacao)


# Substitui e-mail e senha de um usuário. Recebe o UUID no caminho.
# Erros: 404 se não existir; 409 se o e-mail for de outra conta; 422.
@router.put(
    '/{id}',
    response_model=UsuarioPublico,
    summary='Atualizar usuário',
    description='Atualiza o e-mail e a senha de um usuário.',
)
def atualizar_usuario(session: SessionDep, id: UUID, usuario: UsuarioSchema):
    return usuario_controller.atualizar(session, id, usuario)


# Remove um usuário. Recebe o UUID no caminho e não devolve corpo.
# Erros: 404 se não existir; 422 se o UUID for malformado.
@router.delete(
    '/{id}',
    status_code=HTTPStatus.NO_CONTENT,
    summary='Remover usuário',
    description='Remove a conta do usuário.',
)
def remover_usuario(session: SessionDep, id: UUID):
    usuario_controller.remover(session, id)
