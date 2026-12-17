# View da aplicação: define caminhos, parâmetros, status e documentação.
from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.auth import CurrentUser
from app.controllers import tarefa_controller
from app.database.session import SessionDep
from app.schemas.tarefa import (
    FiltroTarefa,
    TarefaSchema,
    TarefaSchemaAtualizado,
    TarefaSchemaPaginada,
    TarefaSchemaPublico,
)

# Todas as rotas exigem token e só alcançam as tarefas do usuário logado.
router = APIRouter(prefix='/tarefas', tags=['tarefas'])


# Lista as tarefas. Aceita na query os filtros concluida, tag, titulo,
# data_inicio e data_fim, a ordenação (ordenar_por, ordem) e a paginação
# opcional (pagina, limite até 100). Erros: 400 se o período for invertido;
# 422 para valor inválido ou parâmetro desconhecido; 401 sem token válido.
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
async def listar_tarefas(
    session: SessionDep,
    usuario: CurrentUser,
    filtro: Annotated[FiltroTarefa, Query()],
):
    return await tarefa_controller.listar(session, usuario, filtro)


# Consulta uma tarefa. Recebe o UUID no caminho.
# Erros: 401 sem token válido; 404 se não existir ou for de outro usuário; 422
# se o UUID for malformado.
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
async def listar_tarefa_por_id(
    session: SessionDep, usuario: CurrentUser, id: UUID
):
    return await tarefa_controller.buscar(session, usuario, id)


# Cria uma tarefa. Recebe titulo, descricao e tags no corpo.
# Erros: 401 sem token válido; 422 se o corpo não atender ao schema.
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
async def criar_tarefa(
    session: SessionDep, usuario: CurrentUser, tarefa: TarefaSchema
):
    return await tarefa_controller.criar(session, usuario, tarefa)


# Substitui uma tarefa. Recebe o UUID no caminho e titulo, descricao, tags e
# concluida no corpo. Erros: 401 sem token válido; 404 se não existir ou for
# de outro usuário; 422 se algo for inválido.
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
async def atualizar_tarefa(
    session: SessionDep,
    usuario: CurrentUser,
    id: UUID,
    tarefa: TarefaSchemaAtualizado,
):
    return await tarefa_controller.atualizar(session, usuario, id, tarefa)


# Exclui uma tarefa. Recebe o UUID no caminho e não devolve corpo.
# Erros: 401 sem token válido; 404 se não existir ou for de outro usuário; 422
# se o UUID for malformado.
@router.delete(
    '/{id}',
    status_code=HTTPStatus.NO_CONTENT,
    summary='Excluir tarefa',
    description=(
        'Exclui uma tarefa pelo seu UUID. Retorna 204 sem conteúdo em caso de'
        ' sucesso ou 404 se a tarefa não existir.'
    ),
)
async def excluir_tarefa(session: SessionDep, usuario: CurrentUser, id: UUID):
    await tarefa_controller.excluir(session, usuario, id)
