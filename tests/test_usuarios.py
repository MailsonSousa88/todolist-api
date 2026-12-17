from http import HTTPStatus

import pytest
from sqlalchemy import select

from app.models import Usuario


def test_cadastro(client, dados_usuario):
    response = client.post('/usuarios/', json=dados_usuario)

    assert response.status_code == HTTPStatus.CREATED
    assert set(response.json()) == {'id', 'email', 'data_criacao'}
    assert response.json()['email'] == dados_usuario['email']


def test_senha_gravada_como_hash_argon2(
    client, usuario, session, dados_usuario
):
    gravado = session.scalar(select(Usuario))

    assert gravado.senha_hash.startswith('$argon2id$')
    assert dados_usuario['senha'] not in gravado.senha_hash


@pytest.mark.parametrize('email', ['ana@exemplo.com', 'ANA@Exemplo.com'])
def test_cadastro_com_email_repetido(client, usuario, dados_usuario, email):
    response = client.post('/usuarios/', json=dados_usuario | {'email': email})

    assert response.status_code == HTTPStatus.CONFLICT


def test_listagem_nao_expoe_senha(client, usuario):
    response = client.get('/usuarios/')

    assert response.status_code == HTTPStatus.OK
    assert response.json() == [usuario]


def test_atualizacao_refaz_o_hash(client, usuario, session):
    antes = session.scalar(select(Usuario.senha_hash))

    response = client.put(
        f'/usuarios/{usuario["id"]}',
        json={'email': 'nova@exemplo.com', 'senha': 'outra-senha-123'},
    )
    session.expire_all()
    depois = session.scalar(select(Usuario.senha_hash))

    assert response.status_code == HTTPStatus.OK
    assert response.json()['email'] == 'nova@exemplo.com'
    assert depois.startswith('$argon2id$')
    assert depois != antes


def test_atualizacao_com_email_de_outra_conta(client, usuario):
    dados = {'email': 'bia@exemplo.com', 'senha': 'senha-da-bia'}
    bia = client.post('/usuarios/', json=dados).json()

    response = client.put(
        f'/usuarios/{bia["id"]}',
        json=dados | {'email': usuario['email']},
    )

    assert response.status_code == HTTPStatus.CONFLICT


def test_remocao(client, usuario):
    response = client.delete(f'/usuarios/{usuario["id"]}')

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert client.get('/usuarios/').json() == []


def test_usuario_inexistente(client, dados_usuario):
    url = '/usuarios/00000000-0000-0000-0000-000000000000'

    assert client.delete(url).status_code == HTTPStatus.NOT_FOUND
    assert client.put(url, json=dados_usuario).status_code == (
        HTTPStatus.NOT_FOUND
    )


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
