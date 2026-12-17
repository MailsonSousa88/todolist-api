from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Usuario
from app.schemas.usuario import PaginacaoUsuarios, UsuarioSchema
from app.security import get_password_hash
from app.services.exceptions import (
    EmailJaCadastrado,
    SemPermissao,
    UsuarioNaoEncontrado,
)


def buscar(session: Session, id: UUID) -> Usuario:
    usuario = session.get(Usuario, id)
    if usuario is None:
        raise UsuarioNaoEncontrado
    return usuario


def buscar_por_email(session: Session, email: str) -> Usuario | None:
    return session.scalar(select(Usuario).where(Usuario.email == email))


def _salvar(session: Session) -> None:
    # A restrição UNIQUE do banco é a garantia final: duas requisições
    # simultâneas passariam juntas por qualquer verificação feita antes.
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise EmailJaCadastrado


def criar(session: Session, dados: UsuarioSchema) -> Usuario:
    if buscar_por_email(session, dados.email):
        raise EmailJaCadastrado
    usuario = Usuario(
        email=dados.email,
        senha_hash=get_password_hash(dados.senha.get_secret_value()),
    )
    session.add(usuario)
    _salvar(session)
    return usuario


def listar(session: Session, paginacao: PaginacaoUsuarios) -> list[Usuario]:
    consulta = (
        select(Usuario)
        .order_by(Usuario.data_criacao, Usuario.id)
        .offset((paginacao.pagina - 1) * paginacao.limite)
        .limit(paginacao.limite)
    )
    return list(session.scalars(consulta))


# Regra de negócio: cada um só altera a própria conta.
def _exigir_dono(usuario_atual: Usuario, id: UUID) -> None:
    if usuario_atual.id != id:
        raise SemPermissao


def atualizar(
    session: Session,
    usuario_atual: Usuario,
    id: UUID,
    dados: UsuarioSchema,
) -> Usuario:
    _exigir_dono(usuario_atual, id)
    usuario = buscar(session, id)
    outro = buscar_por_email(session, dados.email)
    if outro and outro.id != usuario.id:
        raise EmailJaCadastrado
    usuario.email = dados.email
    usuario.senha_hash = get_password_hash(dados.senha.get_secret_value())
    # Os tokens emitidos com as credenciais antigas deixam de valer.
    usuario.token_version += 1
    _salvar(session)
    return usuario


def remover(session: Session, usuario_atual: Usuario, id: UUID) -> None:
    _exigir_dono(usuario_atual, id)
    session.delete(buscar(session, id))
    session.commit()
