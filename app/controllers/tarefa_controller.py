# Recebe a chamada da rota, aciona o caso de uso e traduz os erros de negócio
# para respostas HTTP.
from http import HTTPStatus
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Usuario
from app.schemas.tarefa import (
    FiltroTarefa,
    TarefaSchema,
    TarefaSchemaAtualizado,
    TarefaSchemaPublico,
)
from app.services import tarefa_service
from app.services.exceptions import PeriodoInvalido, TarefaNaoEncontrada


def _nao_encontrada(detail: str = 'A tarefa não foi encontrada.'):
    return HTTPException(status_code=HTTPStatus.NOT_FOUND, detail=detail)


def _publica(tarefa) -> TarefaSchemaPublico:
    return TarefaSchemaPublico.model_validate(tarefa)


async def criar(session: AsyncSession, usuario: Usuario, dados: TarefaSchema):
    return _publica(await tarefa_service.criar(session, usuario, dados))


async def buscar(session: AsyncSession, usuario: Usuario, id: UUID):
    try:
        return _publica(await tarefa_service.buscar(session, usuario, id))
    except TarefaNaoEncontrada:
        raise _nao_encontrada('A tarefa não foi encontrada...')


async def listar(
    session: AsyncSession, usuario: Usuario, filtro: FiltroTarefa
):
    try:
        resultado = await tarefa_service.listar(session, usuario, filtro)
    except PeriodoInvalido:
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail='A data inicial não pode ser posterior à data final.',
        )

    if isinstance(resultado, list):
        return [_publica(tarefa) for tarefa in resultado]
    tarefas = [_publica(tarefa) for tarefa in resultado['tarefas']]
    return {**resultado, 'tarefas': tarefas}


async def atualizar(
    session: AsyncSession,
    usuario: Usuario,
    id: UUID,
    dados: TarefaSchemaAtualizado,
):
    try:
        return _publica(
            await tarefa_service.atualizar(session, usuario, id, dados)
        )
    except TarefaNaoEncontrada:
        raise _nao_encontrada()


async def excluir(session: AsyncSession, usuario: Usuario, id: UUID) -> None:
    try:
        await tarefa_service.excluir(session, usuario, id)
    except TarefaNaoEncontrada:
        raise _nao_encontrada()
