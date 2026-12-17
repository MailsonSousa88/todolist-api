from datetime import datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Tarefa, TarefaTag


def test_grava_e_busca_tarefa(session):
    session.add(
        Tarefa(titulo='Estudar SQLAlchemy', tags=['python', 'orm', 'python'])
    )
    session.commit()
    session.expire_all()

    tarefa = session.scalar(select(Tarefa))

    assert tarefa.titulo == 'Estudar SQLAlchemy'
    assert tarefa.descricao is None
    assert tarefa.concluida is False
    assert list(tarefa.tags) == ['python', 'orm', 'python']
    assert isinstance(tarefa.data_criacao, datetime)
    assert isinstance(tarefa.data_atualizacao, datetime)


@pytest.mark.parametrize('campo', ['id', 'data_criacao', 'data_atualizacao'])
def test_campos_gerados_nao_entram_no_construtor(campo):
    with pytest.raises(TypeError):
        Tarefa(titulo='Estudar SQLAlchemy', **{campo: None})


def test_banco_recusa_titulo_curto(session):
    session.add(Tarefa(titulo='curto'))

    with pytest.raises(IntegrityError):
        session.commit()


def test_excluir_tarefa_remove_as_tags(session):
    tarefa = Tarefa(titulo='Estudar SQLAlchemy', tags=['python'])
    session.add(tarefa)
    session.commit()

    session.delete(tarefa)
    session.commit()

    assert session.scalar(select(func.count()).select_from(TarefaTag)) == 0
