# Esse SCHEMA representa o contrato que os objetos do tipo tarefa devem seguir
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

# O PostgreSQL não aceita o caractere nulo: recusar aqui evita um erro 500.
SEM_CARACTERE_NULO = r'^[^\x00]*$'

Tag = Annotated[str, Field(max_length=50, pattern=SEM_CARACTERE_NULO)]


# Base do schema das tarefas
class TarefaSchema(BaseModel):
    titulo: Annotated[
        str,
        Field(min_length=10, max_length=80, pattern=SEM_CARACTERE_NULO),
    ]
    descricao: Annotated[
        str | None, Field(max_length=2000, pattern=SEM_CARACTERE_NULO)
    ] = None
    tags: Annotated[list[Tag], Field(max_length=20)] = []


# O Schema de tarefa publico vai servir como base para as respostas
class TarefaSchemaPublico(BaseModel):
    # Permite montar a resposta a partir do model do banco.
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    titulo: str
    descricao: str | None
    tags: list[str] = []
    concluida: bool = False
    data_criacao: datetime
    data_atualizacao: datetime

    # No model, as tags são uma coleção do SQLAlchemy, e não uma lista.
    @field_validator('tags', mode='before')
    @classmethod
    def converter_tags(cls, tags):
        return list(tags)


# Permite atualizar a tarefa
class TarefaSchemaAtualizado(TarefaSchema):
    concluida: bool


# Permite o retorno das respostas paginadas
class TarefaSchemaPaginada(BaseModel):
    pagina: int
    limite: int
    total: int
    tarefas: list[TarefaSchemaPublico]


# Query parameters da listagem. Parâmetros desconhecidos são recusados (422).
class FiltroTarefa(BaseModel):
    model_config = ConfigDict(extra='forbid')

    concluida: bool | None = Field(
        None, description='Filtra pela situação da tarefa'
    )
    tag: str | None = Field(
        None, pattern=SEM_CARACTERE_NULO, description='Filtra pela tag exata'
    )
    titulo: str | None = Field(
        None,
        pattern=SEM_CARACTERE_NULO,
        description='Trecho do título, sem diferenciar maiúsculas',
    )
    data_inicio: date | None = Field(
        None, description='Data inicial de criação, inclusive (YYYY-MM-DD)'
    )
    data_fim: date | None = Field(
        None, description='Data final de criação, inclusive (YYYY-MM-DD)'
    )
    # Literal limita a ordenação aos campos permitidos.
    ordenar_por: Literal[
        'id', 'titulo', 'data_criacao', 'data_atualizacao'
    ] = Field('id', description='Campo usado na ordenação')
    ordem: Literal['asc', 'desc'] = Field(
        'asc', description='Direção da ordenação'
    )
    # O teto de página evita estourar o OFFSET do banco.
    pagina: int | None = Field(
        None, ge=1, le=1_000_000, description='Número da página'
    )
    # O teto evita que uma única requisição peça uma página gigante.
    limite: int | None = Field(
        None, ge=1, le=100, description='Tarefas por página (máximo 100)'
    )
