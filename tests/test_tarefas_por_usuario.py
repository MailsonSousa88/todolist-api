from http import HTTPStatus

import pytest
from sqlalchemy import func, select

from app.models import Tarefa

ID = '00000000-0000-0000-0000-000000000000'


@pytest.mark.parametrize(
    ('metodo', 'url'),
    [
        ('get', '/tarefas/'),
        ('post', '/tarefas/'),
        ('get', f'/tarefas/{ID}'),
        ('put', f'/tarefas/{ID}'),
        ('delete', f'/tarefas/{ID}'),
    ],
)
def test_sem_token(client, metodo, url):
    response = client.request(metodo, url)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


@pytest.mark.parametrize('metodo', ['get', 'put', 'delete'])
def test_tarefa_de_outro_usuario_responde_404(
    client, autenticado, tarefa_criada, cabecalho_outro, metodo
):
    url = f'/tarefas/{tarefa_criada.json()["id"]}'
    corpo = {}
    if metodo == 'put':
        dados = {'titulo': 'Tentativa de invasao', 'concluida': True}
        corpo = {'json': dados}

    response = client.request(metodo, url, headers=cabecalho_outro, **corpo)

    assert response.status_code == HTTPStatus.NOT_FOUND
    # A tarefa do dono continua igual.
    assert client.get(url).json() == tarefa_criada.json()


@pytest.mark.parametrize('query', ['', '?pagina=1'])
def test_listagem_e_total_so_do_usuario_atual(
    client, autenticado, tarefa_criada, cabecalho_outro, query
):
    response = client.get(f'/tarefas/{query}', headers=cabecalho_outro)
    corpo = response.json()

    if query:
        assert corpo['total'] == 0
        assert corpo['tarefas'] == []
    else:
        assert corpo == []


async def test_remover_usuario_remove_as_tarefas(
    client, autenticado, tarefa_criada, usuario, session
):
    client.delete(f'/usuarios/{usuario["id"]}')

    assert await session.scalar(select(func.count()).select_from(Tarefa)) == 0


async def test_tarefa_sem_dono_fica_no_banco_e_fora_da_api(
    client, autenticado, session
):
    tarefa = Tarefa(titulo='Tarefa de antes dos usuarios')
    session.add(tarefa)
    await session.commit()

    assert client.get('/tarefas/').json() == []
    assert client.get(f'/tarefas/{tarefa.id}').status_code == (
        HTTPStatus.NOT_FOUND
    )
