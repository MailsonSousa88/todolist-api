# API de Lista de Tarefas (To-Do)

API REST em FastAPI para gerenciar tarefas pessoais. Cada usuário se cadastra, faz login e enxerga somente as próprias tarefas, gravadas em PostgreSQL.

- **Professor:** Jonathas Jivago
- **Aluno:** F. Mailson da Silva Sousa
- **Disciplina:** Programação para Internet II

## Sumário

- [Tecnologias](#tecnologias)
- [Como executar](#como-executar)
- [Comandos do projeto](#comandos-do-projeto)
- [Arquitetura](#arquitetura)
- [Conceitos de HTTP usados](#conceitos-de-http-usados)
- [Autenticação](#autenticação)
- [Rotas](#rotas)
- [Tarefas](#tarefas)
- [Banco de dados](#banco-de-dados)
- [Testes](#testes)
- [Segurança](#segurança)

## Tecnologias

| Ferramenta | Papel no projeto |
| --- | --- |
| Python 3.12 | Linguagem |
| FastAPI | Rotas, injeção de dependências e documentação automática |
| Pydantic | Validação de entrada, saída e configuração |
| SQLAlchemy 2 (async) | ORM: mapeia classes para tabelas |
| PostgreSQL 18 e psycopg | Banco de dados e driver |
| Alembic | Versionamento do esquema do banco |
| PyJWT e pwdlib (Argon2) | Tokens de acesso e hash de senha |
| Pytest, testcontainers, freezegun e factory-boy | Testes |
| Ruff e Taskipy | Lint, formatação e atalhos de comandos |
| uv | Ambiente e dependências |
| Docker Compose | Banco e API em contêineres |

## Como executar

É preciso ter Git, [uv](https://docs.astral.sh/uv/) e Docker (aberto).

```powershell
git clone https://github.com/MailsonSousa88/todolist-api.git
cd todolist-api
Copy-Item .env.example .env
uv sync
```

Antes de continuar, edite o `.env`: troque a senha nas **duas** linhas em que ela aparece e coloque uma `SECRET_KEY` gerada assim:

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

| Variável | Para que serve |
| --- | --- |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Criação do banco no Docker |
| `DATABASE_URL` | Endereço do banco quando a API roda fora do Docker |
| `SECRET_KEY` | Assina os tokens; no mínimo 32 caracteres aleatórios |
| `ALGORITHM` | Algoritmo da assinatura: `HS256`, `HS384` ou `HS512` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade do token, de 1 a 60 minutos |

Os valores vão **sem aspas**. Use na senha apenas letras e números, porque ela faz parte de uma URL. O `.env` não é versionado.

### Opção 1: tudo com Docker

```powershell
docker compose up -d --build
```

O Compose sobe o banco, espera ele ficar pronto, aplica as migrações e inicia a API. Se a migração falhar, a API não sobe.

Para parar, use `docker compose down`; os dados ficam no volume. **Não use `-v`, que apaga o banco.** As portas podem ser trocadas com as variáveis `API_PORT` (8000) e `DB_PORT` (5433).

### Opção 2: API na máquina e banco no Docker

```powershell
docker compose up -d banco
uv run alembic upgrade head
uv run task run
```

No Windows, o driver assíncrono do PostgreSQL exige o `SelectorEventLoop`. O `task run` já o usa; para rodar sem recarga automática:

```powershell
uv run uvicorn app.main:app --loop asyncio:SelectorEventLoop
```

### Endereços

| Endereço | Finalidade |
| --- | --- |
| [API](http://127.0.0.1:8000/) | Mensagem de boas-vindas |
| [Swagger UI](http://127.0.0.1:8000/docs) | Documentação interativa, com o botão **Authorize** |
| [ReDoc](http://127.0.0.1:8000/redoc) | Documentação para leitura |

## Comandos do projeto

| Comando | O que faz |
| --- | --- |
| `uv run task run` | Sobe a API em modo de desenvolvimento |
| `uv run task lint` | Verifica o código e a formatação |
| `uv run task format` | Corrige os avisos automáticos e formata |
| `uv run task test` | Roda o lint e os testes e gera a cobertura em `htmlcov/` |

## Arquitetura

O projeto segue o padrão **MVC** adaptado a uma API REST. Não há telas: a **view são as rotas**, e os schemas definem o que entra e o que sai.

```mermaid
flowchart LR
    C[Cliente] --> R[Router<br/>view]
    R --> CT[Controller]
    CT --> S[Service<br/>caso de uso]
    S --> M[Model]
    M --> B[(PostgreSQL)]
```

| Camada | Pasta | Responsabilidade | O que não faz |
| --- | --- | --- | --- |
| Router | [app/routers/](app/routers) | Caminho, parâmetros, status e documentação | Regra de negócio |
| Controller | [app/controllers/](app/controllers) | Aciona o service e traduz erros de negócio em HTTP | Consultar o banco |
| Service | [app/services/](app/services) | Regras de negócio e consultas | Importar o FastAPI |
| Model | [app/models/](app/models) | Tabelas e restrições | Validar a requisição |
| Schema | [app/schemas/](app/schemas) | Valida a entrada e filtra a saída | Acessar o banco |

Apoio:

| Caminho | Conteúdo |
| --- | --- |
| [app/main.py](app/main.py) | Cria a aplicação e registra os routers |
| [app/auth.py](app/auth.py) | Criação e verificação dos tokens; dependência do usuário atual |
| [app/security.py](app/security.py) | Hash de senha |
| [app/config/](app/config) | Variáveis de ambiente e tratamento do erro de validação |
| [app/database/](app/database) | Classe base, conexão e sessão |
| [migrations/](migrations) | Versões do esquema do banco |

O caminho de um `GET /tarefas/{id}`: o router recebe o UUID e o usuário logado; o controller chama o service; o service busca a tarefa **daquele usuário** e, se não encontrar, lança `TarefaNaoEncontrada`; o controller transforma o erro em `404`; o schema `TarefaSchemaPublico` monta a resposta.

A **injeção de dependências** entrega a cada rota uma sessão do banco (`SessionDep`) e o usuário do token (`CurrentUser`), o que permite trocá-los nos testes.

## Conceitos de HTTP usados

| Método | Uso nesta API |
| --- | --- |
| `GET` | Consultar |
| `POST` | Criar, fazer login e renovar token |
| `PUT` | Substituir os dados de um recurso |
| `DELETE` | Remover |

| Status | Quando aparece |
| --- | --- |
| `200` OK | Consulta ou atualização feita |
| `201` Created | Recurso criado |
| `204` No Content | Exclusão feita |
| `307` Temporary Redirect | Endereço sem a barra final, como `/tarefas` |
| `400` Bad Request | Período com data inicial depois da final |
| `401` Unauthorized | Sem token, token inválido ou vencido, ou login incorreto |
| `403` Forbidden | Alterar a conta de outro usuário |
| `404` Not Found | O recurso não existe, ou é a tarefa de outro usuário |
| `409` Conflict | E-mail já cadastrado |
| `422` Unprocessable Content | Dados que não passam na validação |

- **Parâmetros de caminho** identificam um recurso (`/tarefas/{id}`).
- **Query parameters** filtram e ordenam uma coleção (`?tag=python&ordem=desc`).
- **Corpo** leva os dados em JSON; o login usa formulário, como pede o padrão OAuth2.
- **Cabeçalho** `Authorization: Bearer <token>` identifica o usuário.

A resposta de erro `422` traz só o tipo, o local e a mensagem de cada problema. O que foi enviado não é repetido, para uma senha nunca voltar na resposta.

## Autenticação

1. Cadastre-se em `POST /usuarios/` com `email` e `senha` (8 a 128 caracteres).
2. Faça login em `POST /auth/token`, com o e-mail no campo `username` e a senha em `password`.
3. Envie o `access_token` recebido no cabeçalho `Authorization: Bearer <token>`.
4. Antes de vencer, troque-o em `POST /auth/refresh_token`.

No Swagger, basta cadastrar o usuário e usar o botão **Authorize** com o e-mail e a senha.

O token é um **JWT**: assinado, para não ser forjado, mas não cifrado. Por isso ele leva só o identificador do usuário, os horários e a versão das credenciais, sem dados pessoais.

- vale 30 minutos (configurável);
- pode ser renovado por até 8 horas depois do login; passado isso, é preciso informar a senha de novo;
- deixa de valer quando o usuário atualiza a conta (e-mail ou senha) ou é removido.

## Rotas

| Método | Caminho | Operação | Token | Sucesso |
| --- | --- | --- | --- | --- |
| GET | `/` | Boas-vindas | Não | 200 |
| POST | `/usuarios/` | Cadastrar | Não | 201 |
| GET | `/usuarios/` | Listar usuários (`pagina`, `limite`) | Sim | 200 |
| PUT | `/usuarios/{id}` | Atualizar a própria conta | Sim | 200 |
| DELETE | `/usuarios/{id}` | Remover a própria conta e as tarefas dela | Sim | 204 |
| POST | `/auth/token` | Login | Não | 200 |
| POST | `/auth/refresh_token` | Renovar o token | Sim | 200 |
| GET | `/tarefas/` | Listar com filtros | Sim | 200 |
| POST | `/tarefas/` | Criar | Sim | 201 |
| GET | `/tarefas/{id}` | Consultar | Sim | 200 |
| PUT | `/tarefas/{id}` | Atualizar | Sim | 200 |
| DELETE | `/tarefas/{id}` | Excluir | Sim | 204 |

## Tarefas

### Criar

```json
{
  "titulo": "Estudar FastAPI",
  "descricao": "Revisar rotas, schemas e parâmetros de consulta",
  "tags": ["python", "fastapi"]
}
```

| Campo | Obrigatório | Regra |
| --- | --- | --- |
| `titulo` | Sim | 10 a 80 caracteres |
| `descricao` | Não | Até 2000 caracteres ou `null` |
| `tags` | Não | Até 20 textos de no máximo 50 caracteres |

O servidor define `id` (UUID), `concluida` (`false`), `data_criacao` e `data_atualizacao`.

### Atualizar

O `PUT` substitui a tarefa: `titulo` e `concluida` são obrigatórios, e `descricao` ou `tags` omitidos voltam para vazio. A data de criação é preservada.

### Filtrar, ordenar e paginar

| Parâmetro | Valores | Efeito |
| --- | --- | --- |
| `concluida` | `true` ou `false` | Situação |
| `tag` | Texto | Tag exata, diferenciando maiúsculas |
| `titulo` | Texto | Trecho do título, ignorando maiúsculas |
| `data_inicio` | `YYYY-MM-DD` | Criadas a partir desse dia, inclusive |
| `data_fim` | `YYYY-MM-DD` | Criadas até esse dia, inclusive |
| `ordenar_por` | `id`, `titulo`, `data_criacao`, `data_atualizacao` | Campo de ordenação (padrão `id`) |
| `ordem` | `asc` ou `desc` | Direção (padrão `asc`) |
| `pagina` | 1 a 1.000.000 | Página (padrão 1) |
| `limite` | 1 a 100 | Itens por página (padrão 5) |

Todos os filtros informados precisam ser atendidos. Parâmetro desconhecido responde `422`. As datas são registradas e filtradas em **UTC**.

A paginação é opcional. Sem `pagina` e `limite`, a resposta é uma lista; com um deles, é um objeto:

```json
{ "pagina": 1, "limite": 5, "total": 0, "tarefas": [] }
```

```text
/tarefas/?concluida=false&tag=python&titulo=estudar
/tarefas/?data_inicio=2026-01-01&data_fim=2026-01-31
/tarefas/?ordenar_por=data_criacao&ordem=desc&pagina=2&limite=10
```

## Banco de dados

```mermaid
erDiagram
    usuarios ||--o{ tarefas : possui
    tarefas ||--o{ tarefa_tags : tem
    usuarios {
        uuid id PK
        string email UK
        string senha_hash
        int token_version
        datetime data_criacao
    }
    tarefas {
        uuid id PK
        uuid usuario_id FK
        string titulo
        text descricao
        bool concluida
        datetime data_criacao
        datetime data_atualizacao
    }
    tarefa_tags {
        uuid tarefa_id PK
        int posicao PK
        string tag
    }
```

O **ORM** representa cada tabela como uma classe (model). Algumas regras também são garantidas pelo banco: e-mail único, título com pelo menos 10 caracteres e exclusão em cascata. As tags ficam em tabela própria, o que permite filtrar pela tag exata e preservar a ordem.

`usuario_id` é opcional: tarefas gravadas antes de existirem usuários continuam no banco, mas não aparecem na API.

O esquema é versionado com **Alembic**. Depois de alterar um model:

```powershell
uv run alembic revision --autogenerate -m "descricao da mudanca"
```

Revise o arquivo gerado e aplique com `uv run alembic upgrade head`.

## Testes

```powershell
uv run task test
```

Os testes rodam em um PostgreSQL temporário criado pelo **testcontainers** (o Docker precisa estar aberto) e não tocam no banco de desenvolvimento. A cobertura mínima é de 80%. A organização está em [tests/README.md](tests/README.md).

## Segurança

O que a API faz:

- guarda senhas apenas como hash **Argon2id**;
- filtra cada consulta de tarefas pelo dono; a tarefa de outro usuário responde `404`, sem revelar que existe;
- responde o login com a mesma mensagem e o mesmo custo para e-mail inexistente e senha errada;
- usa token assinado, de vida curta e revogado quando a conta muda;
- limita o tamanho das entradas e usa consultas parametrizadas pelo ORM;
- mantém segredos fora do código, da imagem Docker e dos logs;
- roda o contêiner da API sem usuário root e abre as portas só para a própria máquina.

Limites conhecidos, importantes antes de publicar a API:

- **O dono do navegador sempre consegue ver o próprio token** no DevTools. Um cliente deve guardá-lo apenas em memória, nunca em `localStorage`.
- **Não há HTTPS.** Fora da própria máquina, a API precisa ficar atrás de um proxy com TLS.
- **Não há limite de tentativas de login**, então senhas fracas podem ser adivinhadas por repetição.
- O cadastro responde `409` para e-mail existente, o que revela que ele tem conta.
- Qualquer usuário logado pode listar os e-mails cadastrados.
