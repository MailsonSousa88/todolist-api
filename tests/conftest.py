from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database.repositorio import listaDeTarefas
from app.main import app
from app.models import Base
from app.schemas.tarefa import TarefaSchemaBD


@pytest.fixture(autouse=True)
def limpar_repositorio():
    listaDeTarefas.clear()

    yield

    listaDeTarefas.clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def dados_tarefa():
    return {
        'titulo': 'Estudar programação para internet II',
        'descricao': (
            'Revisar e praticar os ensinamentos sobre programação para '
            'internet II'
        ),
        'tags': ['python', 'fastapi'],
    }


@pytest.fixture
def dados_tarefa_tags():
    return {
        'titulo': 'Estudar programação para internet II',
        'descricao': (
            'Revisar e praticar os ensinamentos sobre programação para '
            'internet II'
        ),
        'tags': [
            'python',
            'fastapi',
            'pytest',
            'ruff',
            'prática',
            'backend',
            'revisão',
        ],
    }


@pytest.fixture
def tarefa_criada(client, dados_tarefa):
    response = client.post('/tarefas/', json=dados_tarefa)

    return response


@pytest.fixture
def dados_atualizacao():
    return {
        'titulo': 'Estudar testes com Pytest',
        'descricao': 'Praticar os testes de atualização da API',
        'tags': ['python', 'pytest', 'atualização'],
        'concluida': True,
    }


@pytest.fixture
def dados_varias_tarefas():
    return [
        {
            'titulo': 'Estudar Python avançado',
            'descricao': 'Praticar os recursos da linguagem Python',
            'tags': ['python', 'backend'],
        },
        {
            'titulo': 'Revisar documentação FastAPI',
            'descricao': 'Ler a documentação oficial do FastAPI',
            'tags': ['python', 'fastapi'],
        },
        {
            'titulo': 'Organizar atividades pessoais',
            'descricao': 'Organizar as atividades da semana',
            'tags': ['pessoal', 'organização', 'python'],
        },
    ]


@pytest.fixture
def tarefas_criadas(client, dados_varias_tarefas):
    tarefas = []

    for dados in dados_varias_tarefas:
        response = client.post('/tarefas/', json=dados)
        tarefas.append(response.json())

    return tarefas


@pytest.fixture
def tarefas_para_filtros(client, tarefas_criadas):
    tarefa = tarefas_criadas[1]

    response = client.put(
        f'/tarefas/{tarefa["id"]}',
        json={
            'titulo': tarefa['titulo'],
            'descricao': tarefa['descricao'],
            'tags': tarefa['tags'],
            'concluida': True,
        },
    )

    tarefas_criadas[1] = response.json()

    return tarefas_criadas


# Tarefas com datas fixas, para os testes não dependerem do dia da execução.
# O dia final usa 23:59 para provar que o período é inclusivo.
@pytest.fixture
def tarefas_datadas():
    for dia, hora in [(10, 0), (20, 23), (30, 12)]:
        listaDeTarefas.append(
            TarefaSchemaBD(
                titulo=f'Tarefa do dia {dia}',
                data_criacao=datetime(2025, 1, dia, hora, 59),
            )
        )


# Banco em memória, novo e vazio a cada teste.
@pytest.fixture
def engine():
    engine = create_engine(
        'sqlite://',
        connect_args={'check_same_thread': False},
        poolclass=StaticPool,
    )

    # O SQLite só respeita chaves estrangeiras se isto for ligado.
    @event.listens_for(engine, 'connect')
    def ligar_chaves_estrangeiras(conexao, _registro):
        conexao.execute('PRAGMA foreign_keys=ON')

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session
