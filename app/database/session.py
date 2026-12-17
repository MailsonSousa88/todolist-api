from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.config.settings import get_settings


@lru_cache
def get_engine():
    # hide_parameters impede que os valores das consultas (que podem conter
    # dados pessoais e hashes) apareçam nas mensagens de erro e nos logs.
    return create_async_engine(
        get_settings().DATABASE_URL.get_secret_value(),
        echo=False,
        hide_parameters=True,
        pool_pre_ping=True,
    )


# Uma sessão por requisição, fechada ao final.
# expire_on_commit=False: em modo assíncrono, ler um atributo expirado
# tentaria consultar o banco fora de um `await` e falharia.
async def get_db():
    async with AsyncSession(get_engine(), expire_on_commit=False) as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_db)]
