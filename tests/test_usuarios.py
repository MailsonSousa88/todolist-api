from http import HTTPStatus

import pytest
from sqlalchemy import select

from app.models import Usuario


def test_cadastro(client, dados_usuario):
    response = client.post('/usuarios/', json=dados_usuario)

    assert response.status_code == HTTPStatus.CREATED
    assert set(response.json()) == {'id', 'email', 'data_criacao'}
    assert response.json()['email'] == dados_usuario['email']


async def test_senha_gravada_como_hash_argon2(
    client, usuario, session, dados_usuario
):
    gravado = await session.scalar(select(Usuario))

    assert gravado.senha_hash.startswith('$argon2id$')
    assert dados_usuario['senha'] not in gravado.senha_hash


@pytest.mark.parametrize('email', ['ana@exemplo.com', 'ANA@Exemplo.com'])
def test_cadastro_com_email_repetido(client, usuario, dados_usuario, email):
    response = client.post('/usuarios/', json=dados_usuario | {'email': email})

    assert response.status_code == HTTPStatus.CONFLICT


def test_listagem_nao_expoe_senha(client, usuario, cabecalho):
    response = client.get('/usuarios/', headers=cabecalho)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == [usuario]


async def test_atualizacao_refaz_o_hash(client, usuario, session, cabecalho):
    antes = await session.scalar(select(Usuario.senha_hash))

    response = client.put(
        f'/usuarios/{usuario["id"]}',
        json={'email': 'nova@exemplo.com', 'senha': 'outra-senha-123'},
        headers=cabecalho,
    )
    session.expire_all()
    depois = await session.scalar(select(Usuario.senha_hash))

    assert response.status_code == HTTPStatus.OK
    assert response.json()['email'] == 'nova@exemplo.com'
    assert depois.startswith('$argon2id$')
    assert depois != antes


def test_atualizacao_com_email_de_outra_conta(
    client, usuario, outro_usuario, cabecalho
):

    response = client.put(
        f'/usuarios/{usuario["id"]}',
        json={'email': outro_usuario.email, 'senha': 'senha-nova-123'},
        headers=cabecalho,
    )

    assert response.status_code == HTTPStatus.CONFLICT


async def test_remocao(client, usuario, cabecalho, session):
    response = client.delete(f'/usuarios/{usuario["id"]}', headers=cabecalho)

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert await session.scalar(select(Usuario)) is None


@pytest.mark.parametrize('metodo', ['put', 'delete'])
def test_nao_altera_conta_de_outro(
    client, outro_usuario, cabecalho, dados_usuario, metodo
):
    corpo = {'json': dados_usuario} if metodo == 'put' else {}

    response = client.request(
        metodo, f'/usuarios/{outro_usuario.id}', headers=cabecalho, **corpo
    )

    assert response.status_code == HTTPStatus.FORBIDDEN


@pytest.mark.parametrize(
    ('metodo', 'url'),
    [
        ('get', '/usuarios/'),
        ('put', '/usuarios/00000000-0000-0000-0000-000000000000'),
        ('delete', '/usuarios/00000000-0000-0000-0000-000000000000'),
    ],
)
def test_rotas_protegidas_sem_token(client, metodo, url):
    response = client.request(metodo, url)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.parametrize(
    'corpo',
    [
        {'email': 'sem-arroba', 'senha': 'segredo-enviado'},
        {'senha': 'segredo-enviado'},
        {'email': 'ana@exemplo.com', 'senha': 'curta'},
        {'email': 'ana@exemplo.com', 'senha': 'x' * 129},
    ],
)
def test_erro_de_validacao_nao_devolve_a_senha(client, corpo):
    response = client.post('/usuarios/', json=corpo)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert corpo['senha'] not in response.text
