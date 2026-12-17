from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config.settings import get_settings


@lru_cache
def get_engine():
    # hide_parameters impede que os valores das consultas (que podem conter
    # dados pessoais e hashes) apareçam nas mensagens de erro e nos logs.
    return create_engine(
        get_settings().DATABASE_URL.get_secret_value(),
        echo=False,
        hide_parameters=True,
        pool_pre_ping=True,
    )


# Uma sessão por requisição, fechada ao final.
def get_db():
    with Session(get_engine()) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_db)]
