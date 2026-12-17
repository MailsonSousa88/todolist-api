from contextlib import contextmanager
from http import HTTPStatus
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Usuario
from app.schemas.usuario import (
    PaginacaoUsuarios,
    UsuarioPublico,
    UsuarioSchema,
)
from app.services import usuario_service
from app.services.exceptions import (
    EmailJaCadastrado,
    SemPermissao,
    UsuarioNaoEncontrado,
)


# Traduz os erros de negócio de usuários para HTTP.
@contextmanager
def _erros_http():
    try:
        yield
    except UsuarioNaoEncontrado:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail='O usuário não foi encontrado.',
        )
    except SemPermissao:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail='Você só pode alterar a própria conta.',
        )
    except EmailJaCadastrado:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail='Este e-mail já está cadastrado.',
        )


def criar(session: Session, dados: UsuarioSchema):
    with _erros_http():
        usuario = usuario_service.criar(session, dados)
    return UsuarioPublico.model_validate(usuario)


def listar(session: Session, paginacao: PaginacaoUsuarios):
    usuarios = usuario_service.listar(session, paginacao)
    return [UsuarioPublico.model_validate(u) for u in usuarios]


def atualizar(
    session: Session,
    usuario_atual: Usuario,
    id: UUID,
    dados: UsuarioSchema,
):
    with _erros_http():
        usuario = usuario_service.atualizar(session, usuario_atual, id, dados)
    return UsuarioPublico.model_validate(usuario)


def remover(session: Session, usuario_atual: Usuario, id: UUID) -> None:
    with _erros_http():
        usuario_service.remover(session, usuario_atual, id)
