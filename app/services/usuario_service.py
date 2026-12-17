from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models import Usuario
from app.schemas.usuario import PaginacaoUsuarios, UsuarioSchema
from app.security import get_password_hash
from app.services.exceptions import (
    EmailJaCadastrado,
    SemPermissao,
    UsuarioNaoEncontrado,
)


# O Argon2 é lento de propósito: fora do event loop, não trava a API.
async def _hash(dados: UsuarioSchema) -> str:
    return await run_in_threadpool(
        get_password_hash, dados.senha.get_secret_value()
    )


async def buscar(session: AsyncSession, id: UUID) -> Usuario:
    usuario = await session.get(Usuario, id)
    if usuario is None:
        raise UsuarioNaoEncontrado
    return usuario


async def buscar_por_email(
    session: AsyncSession, email: str
) -> Usuario | None:
    return await session.scalar(select(Usuario).where(Usuario.email == email))


async def _salvar(session: AsyncSession) -> None:
    # A restrição UNIQUE do banco é a garantia final: duas requisições
    # simultâneas passariam juntas por qualquer verificação feita antes.
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise EmailJaCadastrado


async def criar(session: AsyncSession, dados: UsuarioSchema) -> Usuario:
    if await buscar_por_email(session, dados.email):
        raise EmailJaCadastrado
    usuario = Usuario(
        email=dados.email,
        senha_hash=await _hash(dados),
    )
    session.add(usuario)
    await _salvar(session)
    return usuario


async def listar(
    session: AsyncSession, paginacao: PaginacaoUsuarios
) -> list[Usuario]:
    consulta = (
        select(Usuario)
        .order_by(Usuario.data_criacao, Usuario.id)
        .offset((paginacao.pagina - 1) * paginacao.limite)
        .limit(paginacao.limite)
    )
    return list(await session.scalars(consulta))


# Regra de negócio: cada um só altera a própria conta.
def _exigir_dono(usuario_atual: Usuario, id: UUID) -> None:
    if usuario_atual.id != id:
        raise SemPermissao


async def atualizar(
    session: AsyncSession,
    usuario_atual: Usuario,
    id: UUID,
    dados: UsuarioSchema,
) -> Usuario:
    _exigir_dono(usuario_atual, id)
    usuario = await buscar(session, id)
    outro = await buscar_por_email(session, dados.email)
    if outro and outro.id != usuario.id:
        raise EmailJaCadastrado
    usuario.email = dados.email
    usuario.senha_hash = await _hash(dados)
    # Os tokens emitidos com as credenciais antigas deixam de valer.
    usuario.token_version += 1
    await _salvar(session)
    return usuario


async def remover(
    session: AsyncSession, usuario_atual: Usuario, id: UUID
) -> None:
    _exigir_dono(usuario_atual, id)
    await session.delete(await buscar(session, id))
    await session.commit()
