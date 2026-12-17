from datetime import UTC, datetime, time
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Tarefa, TarefaTag, Usuario
from app.schemas.tarefa import (
    FiltroTarefa,
    TarefaSchema,
    TarefaSchemaAtualizado,
)
from app.services.exceptions import PeriodoInvalido, TarefaNaoEncontrada


async def criar(
    session: AsyncSession, usuario: Usuario, dados: TarefaSchema
) -> Tarefa:
    tarefa = Tarefa(**dados.model_dump(), usuario_id=usuario.id)
    session.add(tarefa)
    await session.commit()
    await session.refresh(tarefa)
    return tarefa


# Toda consulta de tarefas parte daqui: cada um só enxerga as próprias.
def _do_usuario(usuario: Usuario):
    return select(Tarefa).where(Tarefa.usuario_id == usuario.id)


async def buscar(session: AsyncSession, usuario: Usuario, id: UUID) -> Tarefa:
    # A tarefa de outro usuário é tratada como inexistente.
    tarefa = await session.scalar(_do_usuario(usuario).where(Tarefa.id == id))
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


async def listar(
    session: AsyncSession, usuario: Usuario, filtro: FiltroTarefa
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
        return list(await session.scalars(ordenada))

    pagina = filtro.pagina or 1
    limite = filtro.limite or 5
    total = await session.scalar(
        select(func.count()).select_from(consulta.subquery())
    )
    tarefas = await session.scalars(
        ordenada.offset((pagina - 1) * limite).limit(limite)
    )
    return {
        'pagina': pagina,
        'limite': limite,
        'total': total,
        'tarefas': list(tarefas),
    }


async def atualizar(
    session: AsyncSession,
    usuario: Usuario,
    id: UUID,
    dados: TarefaSchemaAtualizado,
) -> Tarefa:
    tarefa = await buscar(session, usuario, id)
    tarefa.titulo = dados.titulo
    tarefa.descricao = dados.descricao
    tarefa.concluida = dados.concluida
    # Apaga as tags antigas antes de gravar as novas: elas reusam as mesmas
    # chaves (tarefa_id, posicao).
    tarefa.tags.clear()
    await session.flush()
    tarefa.tags.extend(dados.tags)
    # Definida aqui porque mudar só as tags não dispara o onupdate.
    tarefa.data_atualizacao = func.now()
    await session.commit()
    # A data foi calculada pelo banco: é preciso lê-la de volta.
    await session.refresh(tarefa)
    return tarefa


async def excluir(session: AsyncSession, usuario: Usuario, id: UUID) -> None:
    await session.delete(await buscar(session, usuario, id))
    await session.commit()
