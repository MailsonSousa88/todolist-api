# Recebe a chamada da rota, aciona o caso de uso e traduz os erros de negócio
# para respostas HTTP.
from datetime import date
from http import HTTPStatus
from uuid import UUID

from fastapi import HTTPException

from app.schemas.tarefa import TarefaSchema, TarefaSchemaAtualizado
from app.services import tarefa_service
from app.services.exceptions import PeriodoInvalido, TarefaNaoEncontrada


def _nao_encontrada(detail: str = 'A tarefa não foi encontrada.'):
    return HTTPException(status_code=HTTPStatus.NOT_FOUND, detail=detail)


def criar(dados: TarefaSchema):
    return tarefa_service.criar(dados)


def buscar(id: UUID):
    try:
        return tarefa_service.buscar(id)
    except TarefaNaoEncontrada:
        raise _nao_encontrada('A tarefa não foi encontrada...')


def listar(  # noqa: PLR0913, PLR0917 (vira FiltroTarefa na #24)
    concluida: bool | None,
    tag: str | None,
    titulo: str | None,
    data_inicio: date | None,
    data_fim: date | None,
    ordenar_por: str,
    ordem: str,
    pagina: int | None,
    limite: int | None,
):
    try:
        return tarefa_service.listar(
            concluida,
            tag,
            titulo,
            data_inicio,
            data_fim,
            ordenar_por,
            ordem,
            pagina,
            limite,
        )
    except PeriodoInvalido:
        raise HTTPException(
            status_code=HTTPStatus.BAD_REQUEST,
            detail='A data inicial não pode ser posterior à data final.',
        )


def atualizar(id: UUID, dados: TarefaSchemaAtualizado):
    try:
        return tarefa_service.atualizar(id, dados)
    except TarefaNaoEncontrada:
        raise _nao_encontrada()


def excluir(id: UUID) -> None:
    try:
        tarefa_service.excluir(id)
    except TarefaNaoEncontrada:
        raise _nao_encontrada()
