# Esse SCHEMA representa o contrato que os objetos do tipo tarefa devem seguir
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


# Base do schema das tarefas
class TarefaSchema(BaseModel):
    titulo: Annotated[str, Field(min_length=10, max_length=80)]
    descricao: str | None = None
    tags: list[str] = []


# As datas e o ID não devem ser especificamente para o banco de dados!
class TarefaSchemaBD(TarefaSchema):
    id: UUID = Field(default_factory=uuid4)
    concluida: bool = False
    data_criacao: datetime = Field(default_factory=datetime.now)
    data_atualizacao: datetime = Field(default_factory=datetime.now)


# O Schema de tarefa publico vai servir como base para as respostas
class TarefaSchemaPublico(BaseModel):
    id: UUID
    titulo: str
    descricao: str | None
    tags: list[str] = []
    concluida: bool = False
    data_criacao: datetime
    data_atualizacao: datetime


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
    tag: str | None = Field(None, description='Filtra pela tag exata')
    titulo: str | None = Field(
        None, description='Trecho do título, sem diferenciar maiúsculas'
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
    pagina: int | None = Field(None, ge=1, description='Número da página')
    # O teto evita que uma única requisição peça uma página gigante.
    limite: int | None = Field(
        None, ge=1, le=100, description='Tarefas por página (máximo 100)'
    )
