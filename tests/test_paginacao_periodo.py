from datetime import datetime
from http import HTTPStatus

import pytest

# As rotas de tarefas exigem token.
pytestmark = pytest.mark.usefixtures('autenticado')


# esperado = (pagina, limite, quantidade de tarefas devolvidas)
@pytest.mark.parametrize(
    ('query', 'esperado'),
    [
        ('pagina=1&limite=2', (1, 2, 2)),
        ('pagina=2&limite=2', (2, 2, 1)),
        ('pagina=1', (1, 5, 3)),
        ('limite=2', (1, 2, 2)),
        ('pagina=9&limite=2', (9, 2, 0)),
    ],
)
def test_paginacao(client, tarefas_criadas, query, esperado):
    pagina, limite, quantidade = esperado
    response = client.get(f'/tarefas/?ordenar_por=data_criacao&{query}')
    corpo = response.json()
    inicio = (pagina - 1) * limite

    assert response.status_code == HTTPStatus.OK
    assert corpo['pagina'] == pagina
    assert corpo['limite'] == limite
    assert corpo['total'] == len(tarefas_criadas)
    assert len(corpo['tarefas']) == quantidade
    assert corpo['tarefas'] == tarefas_criadas[inicio : inicio + limite]


@pytest.mark.parametrize(
    ('query', 'dias'),
    [
        ('data_inicio=2025-01-20', [20, 30]),
        ('data_fim=2025-01-20', [10, 20]),
        ('data_inicio=2025-01-20&data_fim=2025-01-20', [20]),
        ('data_inicio=2025-01-11&data_fim=2025-01-19', []),
    ],
)
def test_filtro_por_periodo(client, tarefas_datadas, query, dias):
    response = client.get(f'/tarefas/?ordenar_por=data_criacao&{query}')
    datas = [
        datetime.fromisoformat(t['data_criacao']) for t in response.json()
    ]

    assert response.status_code == HTTPStatus.OK
    assert [data.day for data in datas] == dias


def test_periodo_invertido(client):
    response = client.get(
        '/tarefas/?data_inicio=2025-02-01&data_fim=2025-01-01'
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {
        'detail': 'A data inicial não pode ser posterior à data final.'
    }


@pytest.mark.parametrize(
    'query', ['pagina=0', 'pagina=-1', 'pagina=a', 'limite=0', 'limite=1.5']
)
def test_paginacao_invalida(client, query):
    response = client.get(f'/tarefas/?{query}')

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()['detail'][0]['loc'] == [
        'query',
        query.split('=')[0],
    ]


@pytest.mark.parametrize('query', ['cor=azul', 'Tag=python', 'limite=101'])
def test_parametro_desconhecido_ou_acima_do_teto(client, query):
    response = client.get(f'/tarefas/?{query}')

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
