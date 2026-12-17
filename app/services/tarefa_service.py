from datetime import UTC, datetime, time
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Tarefa, TarefaTag, Usuario
from app.schemas.tarefa import (
    FiltroTarefa,
    TarefaSchema,
    TarefaSchemaAtualizado,
)
from app.services.exceptions import PeriodoInvalido, TarefaNaoEncontrada


def criar(session: Session, usuario: Usuario, dados: TarefaSchema) -> Tarefa:
    tarefa = Tarefa(**dados.model_dump(), usuario_id=usuario.id)
    session.add(tarefa)
    session.commit()
    return tarefa


# Toda consulta de tarefas parte daqui: cada um só enxerga as próprias.
def _do_usuario(usuario: Usuario):
    return select(Tarefa).where(Tarefa.usuario_id == usuario.id)


def buscar(session: Session, usuario: Usuario, id: UUID) -> Tarefa:
    # A tarefa de outro usuário é tratada como inexistente.
    tarefa = session.scalar(_do_usuario(usuario).where(Tarefa.id == id))
    if tarefa is None:
        raise TarefaNaoEncontrada
    return tarefa


def _aplicar_filtros(consulta, filtro: FiltroTarefa):
    if filtro.concluida is not None:
        consulta = consulta.where(Tarefa.concluida == filtro.concluida)
    if filtro.tag is not None:
        consulta = consulta.where(
            Tarefa.itens_tag.any(TarefaTag.tag == filtro.tag)
        )
    if filtro.titulo is not None:
        # autoescape faz % e _ serem procurados como texto comum.
        consulta = consulta.where(
            Tarefa.titulo.icontains(filtro.titulo, autoescape=True)
        )
    # O período é interpretado em UTC, e os dois dias são inclusivos.
    if filtro.data_inicio is not None:
        inicio = datetime.combine(filtro.data_inicio, time.min, UTC)
        consulta = consulta.where(Tarefa.data_criacao >= inicio)
    if filtro.data_fim is not None:
        fim = datetime.combine(filtro.data_fim, time.max, UTC)
        consulta = consulta.where(Tarefa.data_criacao <= fim)
    return consulta


def listar(
    session: Session, usuario: Usuario, filtro: FiltroTarefa
) -> list[Tarefa] | dict:
    inicio, fim = filtro.data_inicio, filtro.data_fim
    if inicio and fim and inicio > fim:
        raise PeriodoInvalido

    consulta = _aplicar_filtros(_do_usuario(usuario), filtro)

    coluna = getattr(Tarefa, filtro.ordenar_por)
    direcao = coluna.desc() if filtro.ordem == 'desc' else coluna.asc()
    # O id desempata, para a paginação não repetir nem pular tarefas.
    ordenada = consulta.order_by(direcao, Tarefa.id)

    # A paginação é opcional: só existe se um dos dois for informado.
    if filtro.pagina is None and filtro.limite is None:
        return list(session.scalars(ordenada))

    pagina = filtro.pagina or 1
    limite = filtro.limite or 5
    total = session.scalar(
        select(func.count()).select_from(consulta.subquery())
    )
    tarefas = session.scalars(
        ordenada.offset((pagina - 1) * limite).limit(limite)
    )
    return {
        'pagina': pagina,
        'limite': limite,
        'total': total,
        'tarefas': list(tarefas),
    }


def atualizar(
    session: Session,
    usuario: Usuario,
    id: UUID,
    dados: TarefaSchemaAtualizado,
) -> Tarefa:
    tarefa = buscar(session, usuario, id)
    tarefa.titulo = dados.titulo
    tarefa.descricao = dados.descricao
    tarefa.concluida = dados.concluida
    # Apaga as tags antigas antes de gravar as novas: elas reusam as mesmas
    # chaves (tarefa_id, posicao).
    tarefa.tags.clear()
    session.flush()
    tarefa.tags.extend(dados.tags)
    # Definida aqui porque mudar só as tags não dispara o onupdate.
    tarefa.data_atualizacao = func.now()
    session.commit()
    return tarefa


def excluir(session: Session, usuario: Usuario, id: UUID) -> None:
    session.delete(buscar(session, usuario, id))
    session.commit()
