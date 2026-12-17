from uuid import UUID

from app.database.repositorio import listaDeTarefas
from app.schemas.tarefa import (
    FiltroTarefa,
    TarefaSchema,
    TarefaSchemaAtualizado,
    TarefaSchemaBD,
)
from app.services.exceptions import PeriodoInvalido, TarefaNaoEncontrada


def criar(dados: TarefaSchema) -> TarefaSchemaBD:
    tarefa = TarefaSchemaBD(**dados.model_dump())
    listaDeTarefas.append(tarefa)
    return tarefa


def buscar(id: UUID) -> TarefaSchemaBD:
    for tarefa in listaDeTarefas:
        if tarefa.id == id:
            return tarefa
    raise TarefaNaoEncontrada


def listar(filtro: FiltroTarefa) -> list[TarefaSchemaBD] | dict:
    inicio_periodo, fim_periodo = filtro.data_inicio, filtro.data_fim
    if inicio_periodo and fim_periodo and inicio_periodo > fim_periodo:
        raise PeriodoInvalido

    def atende_aos_filtros(tarefa: TarefaSchemaBD) -> bool:
        # Só a data é comparada, para incluir todos os horários do dia final.
        criada_em = tarefa.data_criacao.date()
        return (
            (filtro.concluida is None or tarefa.concluida == filtro.concluida)
            and (filtro.tag is None or filtro.tag in tarefa.tags)
            and (
                filtro.titulo is None
                or filtro.titulo.lower() in tarefa.titulo.lower()
            )
            and (inicio_periodo is None or criada_em >= inicio_periodo)
            and (fim_periodo is None or criada_em <= fim_periodo)
        )

    tarefas = sorted(
        filter(atende_aos_filtros, listaDeTarefas),
        key=lambda tarefa: getattr(tarefa, filtro.ordenar_por),
        reverse=filtro.ordem == 'desc',
    )

    # A paginação é opcional: só existe se um dos dois for informado.
    if filtro.pagina is None and filtro.limite is None:
        return tarefas

    pagina = filtro.pagina or 1
    limite = filtro.limite or 5
    inicio = (pagina - 1) * limite
    return {
        'pagina': pagina,
        'limite': limite,
        'total': len(tarefas),
        'tarefas': tarefas[inicio : inicio + limite],
    }


def atualizar(id: UUID, dados: TarefaSchemaAtualizado) -> TarefaSchemaBD:
    atual = buscar(id)
    # A data de criação é preservada; a de atualização é renovada.
    tarefa = TarefaSchemaBD(
        id=id, data_criacao=atual.data_criacao, **dados.model_dump()
    )
    listaDeTarefas[listaDeTarefas.index(atual)] = tarefa
    return tarefa


def excluir(id: UUID) -> None:
    listaDeTarefas.remove(buscar(id))
