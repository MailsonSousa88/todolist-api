from datetime import date
from uuid import UUID

from app.database.repositorio import listaDeTarefas
from app.schemas.tarefa import (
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
) -> list[TarefaSchemaBD] | dict:
    if data_inicio and data_fim and data_inicio > data_fim:
        raise PeriodoInvalido

    def atende_aos_filtros(tarefa: TarefaSchemaBD) -> bool:
        # Só a data é comparada, para incluir todos os horários do dia final.
        criada_em = tarefa.data_criacao.date()
        return (
            (concluida is None or tarefa.concluida == concluida)
            and (tag is None or tag in tarefa.tags)
            and (titulo is None or titulo.lower() in tarefa.titulo.lower())
            and (data_inicio is None or criada_em >= data_inicio)
            and (data_fim is None or criada_em <= data_fim)
        )

    tarefas = sorted(
        filter(atende_aos_filtros, listaDeTarefas),
        key=lambda tarefa: getattr(tarefa, ordenar_por),
        reverse=ordem == 'desc',
    )

    # A paginação é opcional: só existe se um dos dois for informado.
    if pagina is None and limite is None:
        return tarefas

    pagina = pagina or 1
    limite = limite or 5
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
