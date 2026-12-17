# View da aplicação: define caminhos, parâmetros, status e documentação.
from datetime import date
from http import HTTPStatus
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query

from app.controllers import tarefa_controller
from app.schemas.tarefa import (
    TarefaSchema,
    TarefaSchemaAtualizado,
    TarefaSchemaPaginada,
    TarefaSchemaPublico,
)

router = APIRouter(prefix='/tarefas', tags=['tarefas'])


# Lista as tarefas. Recebe filtros opcionais (concluida, tag, titulo,
# data_inicio, data_fim), ordenação (ordenar_por, ordem) e paginação (pagina,
# limite). Erros: 400 se o período for invertido; 422 se um valor for inválido.
@router.get(
    '/',
    response_model=list[TarefaSchemaPublico] | TarefaSchemaPaginada,
    status_code=HTTPStatus.OK,
    summary='Listar Tarefas',
    description=(
        'Lista tarefas com filtros por situação, tag, título e período de '
        'criação, além de ordenação e paginação opcional.'
    ),
)
def listar_tarefas(  # noqa: PLR0913, PLR0917 (vira FiltroTarefa na #24)
    concluida: Annotated[
        bool | None,
        Query(
            title='Filtro de Situação',
            description='Filtra todas tarefas por situação',
        ),
    ] = None,
    tag: Annotated[
        str | None,
        Query(
            title='Filtro de Tags',
            description='Filtra todas as tarefas pela tag',
        ),
    ] = None,
    titulo: Annotated[
        str | None,
        Query(
            title='Filtro de Titulos',
            description='Filtra todas tarefas através do titulo.',
        ),
    ] = None,
    data_inicio: Annotated[
        date | None,
        Query(
            description=(
                'Data inicial de criação, inclusive, no formato YYYY-MM-DD'
            )
        ),
    ] = None,
    data_fim: Annotated[
        date | None,
        Query(
            description=(
                'Data final de criação, inclusive, no formato YYYY-MM-DD'
            )
        ),
    ] = None,
    ordenar_por: Annotated[
        Literal['id', 'titulo', 'data_criacao', 'data_atualizacao'],
        Query(description='Campo usado para ordenar as tarefas'),
    ] = 'id',
    ordem: Annotated[
        Literal['asc', 'desc'],
        Query(description='Direção da ordenação: crescente ou decrescente'),
    ] = 'asc',
    pagina: Annotated[
        int | None, Query(ge=1, description='Define o número da página')
    ] = None,
    limite: Annotated[
        int | None,
        Query(
            ge=1, description='Define o limite de tarefas que serão exibidas'
        ),
    ] = None,
):
    return tarefa_controller.listar(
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


# Consulta uma tarefa. Recebe o UUID no caminho.
# Erros: 404 se não existir; 422 se o UUID for malformado.
@router.get(
    '/{id}',
    response_model=TarefaSchemaPublico,
    status_code=HTTPStatus.OK,
    summary='Consultar tarefa por ID',
    description=(
        'Consulta uma tarefa pelo seu UUID. Retorna 404 se a tarefa não '
        'existir.'
    ),
)
def listar_tarefa_por_id(id: UUID):
    return tarefa_controller.buscar(id)


# Cria uma tarefa. Recebe titulo, descricao e tags no corpo.
# Erros: 422 se o corpo não atender ao schema.
@router.post(
    '/',
    response_model=TarefaSchemaPublico,
    status_code=HTTPStatus.CREATED,
    summary='Criar tarefa',
    description=(
        'Cria uma tarefa com título, descrição e tags. Gera automaticamente o'
        ' ID e as datas e define a tarefa como pendente.'
    ),
)
def criar_tarefa(tarefa: TarefaSchema):
    return tarefa_controller.criar(tarefa)


# Substitui uma tarefa. Recebe o UUID no caminho e titulo, descricao, tags e
# concluida no corpo. Erros: 404 se não existir; 422 se algo for inválido.
@router.put(
    '/{id}',
    response_model=TarefaSchemaPublico,
    status_code=HTTPStatus.OK,
    summary='Atualizar tarefa',
    description=(
        'Atualiza título, descrição, tags e situação de uma tarefa pelo UUID.'
        ' Preserva a data de criação e renova a data de atualização. Retorna '
        '404 se a tarefa não existir.'
    ),
)
def atualizar_tarefa(id: UUID, tarefa: TarefaSchemaAtualizado):
    return tarefa_controller.atualizar(id, tarefa)


# Exclui uma tarefa. Recebe o UUID no caminho e não devolve corpo.
# Erros: 404 se não existir; 422 se o UUID for malformado.
@router.delete(
    '/{id}',
    status_code=HTTPStatus.NO_CONTENT,
    summary='Excluir tarefa',
    description=(
        'Exclui uma tarefa pelo seu UUID. Retorna 204 sem conteúdo em caso de'
        ' sucesso ou 404 se a tarefa não existir.'
    ),
)
def excluir_tarefa(id: UUID):
    tarefa_controller.excluir(id)
