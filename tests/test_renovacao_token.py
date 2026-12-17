from http import HTTPStatus

import jwt
import pytest
from freezegun import freeze_time


def _claims(token):
    return jwt.decode(token, options={'verify_signature': False})


def _renovar(client, token):
    return client.post(
        '/auth/refresh_token', headers={'Authorization': f'Bearer {token}'}
    )


def _login(client, dados):
    return client.post(
        '/auth/token',
        data={'username': dados['email'], 'password': dados['senha']},
    ).json()['access_token']


def test_validade_conta_a_partir_da_renovacao(client, usuario, dados_usuario):
    with freeze_time('2026-01-01 12:00:00'):
        antigo = _login(client, dados_usuario)
    with freeze_time('2026-01-01 12:20:00'):
        response = _renovar(client, antigo)
    novo = _claims(response.json()['access_token'])

    assert response.status_code == HTTPStatus.OK
    assert response.json()['token_type'] == 'bearer'
    assert novo['exp'] - novo['iat'] == 30 * 60
    assert novo['exp'] > _claims(antigo)['exp']
    assert novo['auth_time'] == _claims(antigo)['auth_time']


def test_token_vencido_nao_renova(client, usuario, dados_usuario):
    with freeze_time('2026-01-01 12:00:00'):
        token = _login(client, dados_usuario)
    with freeze_time('2026-01-01 12:31:00'):
        response = _renovar(client, token)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_renovacoes_param_no_limite_da_sessao(client, usuario, dados_usuario):
    with freeze_time('2026-01-01 08:00:00') as relogio:
        token = _login(client, dados_usuario)
        inicio = _claims(token)['auth_time']
        # Renova a cada 25 minutos até ser recusado.
        for _ in range(30):
            relogio.tick(25 * 60)
            response = _renovar(client, token)
            if response.status_code != HTTPStatus.OK:
                break
            token = response.json()['access_token']
            assert _claims(token)['exp'] <= inicio + 8 * 60 * 60

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_usuario_removido_nao_renova(client, usuario, token, cabecalho):
    client.delete(f'/usuarios/{usuario["id"]}', headers=cabecalho)

    assert _renovar(client, token).status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.parametrize('token', ['invalido', ''])
def test_token_invalido_nao_renova(client, token):
    assert _renovar(client, token).status_code == HTTPStatus.UNAUTHORIZED
