from http import HTTPStatus

import pytest

# As rotas de tarefas exigem token.
pytestmark = pytest.mark.usefixtures('autenticado')


def test_atualizar_mantendo_e_reordenando_tags(client, tarefa_criada):
    tarefa = tarefa_criada.json()
    dados = {
        'titulo': tarefa['titulo'],
        'tags': ['fastapi', 'python', 'nova'],
        'concluida': False,
    }

    client.put(f'/tarefas/{tarefa["id"]}', json=dados)
    response = client.get(f'/tarefas/{tarefa["id"]}')

    assert response.json()['tags'] == ['fastapi', 'python', 'nova']


def test_curingas_na_busca_sao_texto_comum(client, tarefas_criadas):
    for trecho in ['%', '_', "' OR '1'='1"]:
        response = client.get('/tarefas/', params={'titulo': trecho})

        assert response.json() == []


@pytest.mark.parametrize(
    'campos',
    [
        {'titulo': 'Titulo com \x00 nulo'},
        {'descricao': 'a' * 2001},
        {'descricao': 'nulo \x00'},
        {'tags': ['a' * 51]},
        {'tags': ['a'] * 21},
    ],
)
def test_entrada_fora_dos_limites(client, dados_tarefa, campos):
    response = client.post('/tarefas/', json=dados_tarefa | campos)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.parametrize(
    'query', ['pagina=99999999999999999999', 'titulo=%00', 'tag=%00']
)
def test_consulta_fora_dos_limites(client, query):
    response = client.get(f'/tarefas/?{query}')

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_data_final_maxima(client, tarefa_criada):
    response = client.get('/tarefas/?data_fim=9999-12-31')

    assert response.status_code == HTTPStatus.OK
    assert len(response.json()) == 1
