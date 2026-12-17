from datetime import UTC, datetime, timedelta
from http import HTTPStatus

import jwt
import pytest

from app.config.settings import get_settings


def _login(client, email, senha):
    return client.post(
        '/auth/token', data={'username': email, 'password': senha}
    )


def _assinar(dados, chave=None, algoritmo='HS256'):
    chave = chave or get_settings().SECRET_KEY.get_secret_value()
    return jwt.encode(dados, chave, algorithm=algoritmo)


def _claims(usuario, **mudancas):
    agora = datetime.now(UTC)
    return {
        'sub': usuario['id'],
        'iat': agora,
        'exp': agora + timedelta(minutes=5),
        'auth_time': int(agora.timestamp()),
        'ver': 0,
    } | mudancas


def _listar(client, token):
    return client.get(
        '/usuarios/', headers={'Authorization': f'Bearer {token}'}
    )


def test_login(client, usuario, dados_usuario):
    response = _login(client, 'ANA@exemplo.com', dados_usuario['senha'])

    assert response.status_code == HTTPStatus.OK
    assert response.json()['token_type'] == 'bearer'
    assert response.json()['access_token']
    assert response.headers['cache-control'] == 'no-store'


@pytest.mark.parametrize(
    ('email', 'senha'),
    [
        ('ana@exemplo.com', 'senha-errada'),
        ('ninguem@exemplo.com', 'senha-da-ana'),
        ('ana@exemplo.com', 'x' * 5000),
    ],
)
def test_login_recusado(client, usuario, email, senha):
    response = _login(client, email, senha)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'E-mail ou senha incorretos.'}


def test_token_nao_carrega_dados_pessoais(token, usuario):
    claims = jwt.decode(token, options={'verify_signature': False})

    assert set(claims) == {'sub', 'iat', 'exp', 'auth_time', 'ver'}
    assert claims['sub'] == usuario['id']


def test_token_montado_a_mao_e_valido(client, usuario):
    # Garante que os casos abaixo falham pelo motivo alterado, e não por
    # outro erro na montagem.
    token = _assinar(_claims(usuario))

    assert _listar(client, token).status_code == HTTPStatus.OK


@pytest.mark.parametrize(
    'mudancas',
    [
        {'exp': datetime(2020, 1, 1, tzinfo=UTC)},
        {'sub': 'nao-e-um-uuid'},
        {'sub': '00000000-0000-0000-0000-000000000000'},
        {'ver': 1},
    ],
)
def test_claims_invalidas(client, usuario, mudancas):
    token = _assinar(_claims(usuario, **mudancas))

    assert _listar(client, token).status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.parametrize('claim', ['sub', 'exp', 'iat', 'auth_time', 'ver'])
def test_claim_obrigatoria_ausente(client, usuario, claim):
    claims = _claims(usuario)
    del claims[claim]

    response = _listar(client, _assinar(claims))

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_token_forjado_ou_malformado(client, usuario):
    forjados = [
        'isto-nao-e-um-token',
        _assinar(_claims(usuario), chave='chave-de-um-atacante-qualquer-123'),
        jwt.encode(_claims(usuario), None, algorithm='none'),
    ]
    for token in forjados:
        response = _listar(client, token)

        assert response.status_code == HTTPStatus.UNAUTHORIZED
        assert response.headers['www-authenticate'] == 'Bearer'


def test_trocar_a_senha_invalida_o_token_antigo(client, usuario, cabecalho):
    client.put(
        f'/usuarios/{usuario["id"]}',
        json={'email': usuario['email'], 'senha': 'senha-trocada'},
        headers=cabecalho,
    )

    response = client.get('/usuarios/', headers=cabecalho)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_token_de_usuario_removido(client, usuario, cabecalho):
    client.delete(f'/usuarios/{usuario["id"]}', headers=cabecalho)

    response = client.get('/usuarios/', headers=cabecalho)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_botao_authorize_do_docs(client):
    esquema = client.get('/openapi.json').json()
    fluxo = esquema['components']['securitySchemes']['OAuth2PasswordBearer']

    assert fluxo['flows']['password']['tokenUrl'] == 'auth/token'
