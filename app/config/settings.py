from functools import lru_cache

from pydantic import SecretStr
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


# Lida uma única vez, e só quando alguém precisa dela.
@lru_cache
def get_settings() -> Settings:
    return Settings()
