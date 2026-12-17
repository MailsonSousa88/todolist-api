from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
)

# Em minúsculas, para o mesmo e-mail não virar duas contas.
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class UsuarioSchema(BaseModel):
    email: Email
    # O máximo impede que uma senha enorme ocupe o servidor no hash.
    senha: Annotated[SecretStr, Field(min_length=8, max_length=128)]


# Resposta da API: não tem senha nem hash.
class UsuarioPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    data_criacao: datetime


class PaginacaoUsuarios(BaseModel):
    model_config = ConfigDict(extra='forbid')

    pagina: int = Field(1, ge=1, le=1_000_000, description='Número da página')
    limite: int = Field(20, ge=1, le=100, description='Usuários por página')
