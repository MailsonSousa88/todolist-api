# API de Lista de Tarefas (To-Do)

API REST desenvolvida como atividade acadêmica para praticar CRUD, métodos HTTP, validação de dados e filtros com Query Parameters usando FastAPI.

- **Professor:** Jonathas Jivago
- **Aluno:** F. Mailson da Silva Sousa
- **Disciplina:** Programação para Internet II
- **Atividade 02:** Desenvolvimento de uma API de Lista de Tarefas

## Tecnologias

- Python 3.12 ou superior (o projeto utiliza 3.12 em `.python-version`).
- FastAPI para criação das rotas e documentação automática.
- Pydantic para validação dos dados.
- uv para gerenciamento do ambiente e das dependências.

## Como executar

Com Git e uv instalados, clone o projeto e entre na pasta:

```powershell
git clone https://github.com/MailsonSousa88/todolist-api.git
cd todolist-api
```

Instale as dependências definidas no projeto:

```powershell
uv sync
```

Crie o arquivo `.env` a partir do exemplo e troque a senha:

```powershell
Copy-Item .env.example .env
```

| Variável | Para que serve |
| --- | --- |
| `DATABASE_URL` | Endereço do banco usado pela API |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Criação do banco no Docker |
| `SECRET_KEY` | Assina os tokens; no mínimo 32 caracteres aleatórios |
| `ALGORITHM` | Algoritmo da assinatura (`HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do token, de 1 a 60 minutos |

Os valores vão sem aspas. O `.env` não é versionado.

### Tudo com Docker

Sobe o banco e a API, já com as migrações aplicadas:

```powershell
docker compose up -d --build
```

Para parar, use `docker compose down`; os dados ficam no volume. **Não use `-v`**, que apaga o banco.

### API na máquina e banco no Docker

Suba o banco (exige Docker) e crie as tabelas:

```powershell
docker compose up -d banco
uv run alembic upgrade head
```

Inicie o servidor de desenvolvimento:

```powershell
uv run task run
```

Não é necessário ativar o ambiente virtual manualmente ao usar `uv run`.

No Windows, o driver assíncrono do PostgreSQL exige o `SelectorEventLoop`. O `task run` já o usa; para rodar sem recarga automática, use:

```powershell
uv run uvicorn app.main:app --loop asyncio:SelectorEventLoop
```

Com o servidor em execução, acesse:

| Endereço | Finalidade |
| --- | --- |
| [API](http://127.0.0.1:8000/) | Mensagem de boas-vindas |
| [Swagger UI](http://127.0.0.1:8000/docs) | Documentação e execução de requisições com **Try it out** |
| [ReDoc](http://127.0.0.1:8000/redoc) | Consulta da documentação |

As tarefas são gravadas no PostgreSQL e continuam disponíveis depois de reiniciar o servidor. As datas são registradas e filtradas em UTC.

## Comandos do projeto

| Comando | O que faz |
| --- | --- |
| `uv run task run` | Sobe a API em modo de desenvolvimento |
| `uv run task lint` | Verifica o código e a formatação com o Ruff |
| `uv run task format` | Corrige os avisos automáticos e formata o código |
| `uv run task test` | Roda o lint e os testes e gera a cobertura em `htmlcov/` |

Os testes usam um PostgreSQL temporário, criado pelo testcontainers: **o Docker precisa estar aberto**.

## Rotas

| Método | Caminho | Operação | Status de sucesso |
| --- | --- | --- | --- |
| GET | `/` | Exibir mensagem de boas-vindas | 200 |
| GET | `/tarefas/` | Listar tarefas e receber filtros | 200 |
| GET | `/tarefas/{id}` | Consultar uma tarefa pelo UUID | 200 |
| POST | `/tarefas/` | Criar uma tarefa | 201 |
| PUT | `/tarefas/{id}` | Atualizar uma tarefa | 200 |
| DELETE | `/tarefas/{id}` | Excluir uma tarefa, sem corpo na resposta | 204 |

Nas rotas com `{id}`, utilize o UUID retornado ao criar ou listar uma tarefa. Um UUID válido que não existe no banco gera `404`. Dados que não atendem ao schema, como um ID malformado ou um título curto demais, geram `422`.

## Criar uma tarefa

Envie um JSON para `POST /tarefas/`:

```json
{
  "titulo": "Estudar FastAPI",
  "descricao": "Revisar rotas, schemas e parâmetros de consulta",
  "tags": ["python", "fastapi", "estudos"]
}
```

| Campo | Obrigatório | Regra |
| --- | --- | --- |
| `titulo` | Sim | Texto com 10 a 80 caracteres |
| `descricao` | Não | Texto de até 2000 caracteres ou `null`; padrão `null` |
| `tags` | Não | Até 20 strings de no máximo 50 caracteres; padrão `[]` |

O servidor gera o `id` como UUID, define `concluida` como `false` e preenche `data_criacao` e `data_atualizacao` automaticamente. As datas são geradas separadamente e podem diferir em microssegundos na criação.

## Atualizar uma tarefa

Envie um JSON para `PUT /tarefas/{id}`, substituindo `{id}` pelo UUID da tarefa:

```json
{
  "titulo": "Estudar FastAPI",
  "descricao": "Revisão de rotas e schemas concluída",
  "tags": ["python", "fastapi"],
  "concluida": true
}
```

Na atualização, `titulo` e `concluida` são obrigatórios. O ID e a data de criação são preservados, e a data de atualização é renovada.

Se `descricao` ou `tags` forem omitidos, recebem os padrões `null` e `[]`; os valores anteriores desses campos não são preservados.

## Filtros de consulta

A rota `GET /tarefas/` recebe os seguintes parâmetros opcionais:

| Parâmetro | Tipo | Critério |
| --- | --- | --- |
| `concluida` | Booleano | Situação igual a `true` ou `false` |
| `tag` | Texto | Tag exata presente na lista de tags, distinguindo maiúsculas e minúsculas |
| `titulo` | Texto | Trecho contido no título, ignorando maiúsculas e minúsculas |
| `data_inicio` | Data `YYYY-MM-DD` | Criadas a partir desta data, inclusive |
| `data_fim` | Data `YYYY-MM-DD` | Criadas até esta data, inclusive |
| `ordenar_por` | `id`, `titulo`, `data_criacao`, `data_atualizacao` | Campo de ordenação (padrão `id`) |
| `ordem` | `asc` ou `desc` | Direção da ordenação (padrão `asc`) |
| `pagina` | Inteiro a partir de 1 | Página desejada (padrão 1) |
| `limite` | Inteiro de 1 a 100 | Tarefas por página (padrão 5) |

A paginação é opcional. Sem `pagina` e `limite`, a resposta é a lista de tarefas; com um deles, é um objeto com `pagina`, `limite`, `total` e `tarefas`. Um período invertido responde `400`, e um parâmetro desconhecido ou inválido responde `422`.

Exemplos de URLs:

```text
/tarefas/?concluida=false&tag=python&titulo=estudar
/tarefas/?data_inicio=2026-01-01&data_fim=2026-01-31
/tarefas/?ordenar_por=data_criacao&ordem=desc&pagina=2&limite=10
```

Quando combinados com `&`, todos os filtros informados precisam ser atendidos. A busca por título ignora maiúsculas e minúsculas, mas não remove acentos.

## Estrutura do projeto

| Caminho | Responsabilidade |
| --- | --- |
| [app/main.py](app/main.py) | Criação da aplicação e registro dos routers |
| [app/routers/](app/routers) | Endpoints (a view da API) |
| [app/controllers/](app/controllers) | Acionam os services e traduzem erros para HTTP |
| [app/services/](app/services) | Regras de negócio |
| [app/schemas/](app/schemas) | Entrada e saída da API |
| [app/database/](app/database) | Conexão, sessão e classe base dos models |
| [app/models/](app/models) | Tabelas do banco |
| [migrations/](migrations) | Versões do esquema do banco (Alembic) |
| [tests/](tests) | Testes automatizados |
| [pyproject.toml](pyproject.toml) | Dependências e configuração das ferramentas |
