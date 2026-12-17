from datetime import UTC, datetime, timedelta
from itertools import count
from uuid import UUID

import factory
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config.settings import get_settings
from app.database.session import get_db
from app.main import app
from app.models import Base, Tarefa, Usuario
from app.security import get_password_hash


# Gera usuários com e-mails diferentes a cada chamada.
class UsuarioFactory(factory.Factory):
    class Meta:
        model = Usuario

    email = factory.Sequence(lambda n: f'usuario{n}@exemplo.com')
    senha_hash = 'sem-login'


# Datas previsíveis e sempre crescentes: o relógio do SQLite só tem precisão
# de segundo, o que deixaria a ordenação por data instável.
@pytest.fixture(autouse=True)
def relogio():
    instantes = (
        datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=n)
        for n in count()
    )

    def ao_inserir(_mapper, _conexao, tarefa):
        agora = next(instantes)
        tarefa.data_criacao = tarefa.data_criacao or agora
        tarefa.data_atualizacao = tarefa.data_atualizacao or agora

    def ao_atualizar(_mapper, _conexao, tarefa):
        tarefa.data_atualizacao = next(instantes)

    event.listen(Tarefa, 'before_insert', ao_inserir)
    event.listen(Tarefa, 'before_update', ao_atualizar)
    yield
    event.remove(Tarefa, 'before_insert', ao_inserir)
    event.remove(Tarefa, 'before_update', ao_atualizar)


# Configuração própria dos testes: eles não dependem do .env de ninguém.
@pytest.fixture(autouse=True)
def ambiente(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'sqlite://')
    monkeypatch.setenv('SECRET_KEY', 'chave-usada-somente-nos-testes-123456')
    monkeypatch.setenv('ALGORITHM', 'HS256')
    monkeypatch.setenv('ACCESS_TOKEN_EXPIRE_MINUTES', '30')
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


# A API dos testes usa o banco em memória no lugar do PostgreSQL.
@pytest.fixture
def client(engine):
    async def get_db_de_teste():
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_db] = get_db_de_teste
    yield TestClient(app)
    app.dependency_overrides.clear()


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
async def tarefas_datadas(session, usuario):
    for dia, hora in [(10, 0), (20, 23), (30, 12)]:
        tarefa = Tarefa(
            titulo=f'Tarefa do dia {dia}', usuario_id=UUID(usuario['id'])
        )
        tarefa.data_criacao = datetime(2025, 1, dia, hora, 59, tzinfo=UTC)
        session.add(tarefa)
    await session.commit()


# Banco em memória, novo e vazio a cada teste.
@pytest.fixture
async def engine():
    engine = create_async_engine(
        'sqlite+aiosqlite://',
        connect_args={'check_same_thread': False},
        poolclass=StaticPool,
    )

    # O SQLite só respeita chaves estrangeiras se isto for ligado.
    @event.listens_for(engine.sync_engine, 'connect')
    def ligar_chaves_estrangeiras(conexao, _registro):
        cursor = conexao.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()

    async with engine.begin() as conexao:
        await conexao.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def session(engine):
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def dados_usuario():
    return {'email': 'ana@exemplo.com', 'senha': 'senha-da-ana'}


@pytest.fixture
def usuario(client, dados_usuario):
    return client.post('/usuarios/', json=dados_usuario).json()


@pytest.fixture
async def outro_usuario(session):
    usuario = UsuarioFactory(
        senha_hash=get_password_hash('senha-do-outro-usuario')
    )
    session.add(usuario)
    await session.commit()
    return usuario


@pytest.fixture
def token(client, usuario, dados_usuario):
    response = client.post(
        '/auth/token',
        data={
            'username': dados_usuario['email'],
            'password': dados_usuario['senha'],
        },
    )
    return response.json()['access_token']


@pytest.fixture
def cabecalho(token):
    return {'Authorization': f'Bearer {token}'}


# Faz o client dos testes de tarefas enviar o token em todas as requisições.
@pytest.fixture
def autenticado(client, cabecalho):
    client.headers.update(cabecalho)


@pytest.fixture
def cabecalho_outro(client, outro_usuario):
    response = client.post(
        '/auth/token',
        data={
            'username': outro_usuario.email,
            'password': 'senha-do-outro-usuario',
        },
    )
    return {'Authorization': f'Bearer {response.json()["access_token"]}'}
