from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        # O .env também guarda variáveis usadas só pelo Docker Compose.
        extra='ignore',
        # Sem isto, o erro de validação imprime os valores recebidos, o que
        # colocaria segredos nos logs.
        hide_input_in_errors=True,
    )

    # SecretStr aparece como '**********' se o objeto for impresso. A URL
    # carrega a senha do banco.
    DATABASE_URL: SecretStr
    # Chave que assina os tokens: curta demais, poderia ser adivinhada.
    SECRET_KEY: SecretStr = Field(min_length=32)
    # Só algoritmos HMAC: nunca "none".
    ALGORITHM: Literal['HS256', 'HS384', 'HS512'] = 'HS256'
    # Validade curta limita o estrago de um token roubado.
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(30, ge=1, le=60)


# Lida uma única vez, e só quando alguém precisa dela.
@lru_cache
def get_settings() -> Settings:
    return Settings()
