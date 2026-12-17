# Organização dos testes

Os testes usam um PostgreSQL 18 temporário, criado pelo testcontainers. **O Docker precisa estar aberto.** Um único contêiner é criado por execução, e as tabelas são criadas e removidas a cada teste.

```powershell
uv run task test
```

## Módulos

| Módulo | O que verifica |
| --- | --- |
| [test_criacao_tarefas.py](test_criacao_tarefas.py) | Criação e dados gerados |
| [test_consulta_tarefas.py](test_consulta_tarefas.py) | Listagem e consulta por identificador |
| [test_atualizacao_tarefas.py](test_atualizacao_tarefas.py) | Atualização dos dados e da situação |
| [test_exclusao_tarefas.py](test_exclusao_tarefas.py) | Exclusão |
| [test_consulta_filtro_tarefas.py](test_consulta_filtro_tarefas.py) | Filtros e combinações |
| [test_ordenacao_tarefas.py](test_ordenacao_tarefas.py) | Ordenação |
| [test_paginacao_periodo.py](test_paginacao_periodo.py) | Paginação, período e parâmetros inválidos |
| [test_validacao_tratamento_erros_tarefas.py](test_validacao_tratamento_erros_tarefas.py) | Requisições inválidas e respostas de erro |
| [test_persistencia_tarefas.py](test_persistencia_tarefas.py) | Tags no banco e limites de entrada |
| [test_tarefas_por_usuario.py](test_tarefas_por_usuario.py) | Isolamento entre usuários |
| [test_usuarios.py](test_usuarios.py) | Cadastro, hash de senha e permissões |
| [test_auth.py](test_auth.py) | Login e rejeição de tokens |
| [test_renovacao_token.py](test_renovacao_token.py) | Renovação e limite da sessão |
| [test_model_tarefa.py](test_model_tarefa.py) | Model e restrições do banco |
| [test_settings.py](test_settings.py) | Configuração sem vazamento de segredos |

## Fixtures principais ([conftest.py](conftest.py))

| Fixture | Entrega |
| --- | --- |
| `client` | Cliente HTTP ligado ao banco do contêiner |
| `session` | Sessão assíncrona para conferir o que foi gravado |
| `usuario`, `token`, `cabecalho` | Uma conta cadastrada e o token dela |
| `autenticado` | Faz o `client` enviar o token em toda requisição |
| `outro_usuario`, `cabecalho_outro` | Segunda conta, para testar o isolamento |
| `tarefa_criada`, `tarefas_criadas`, `tarefas_datadas` | Tarefas prontas para os cenários |

`UsuarioFactory` gera usuários com e-mails diferentes. Os testes de tempo usam `freezegun`, sem esperas reais.
