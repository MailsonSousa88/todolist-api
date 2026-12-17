import pytest
from pydantic import ValidationError

from app.config.settings import Settings


@pytest.fixture
def ambiente_limpo(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.setenv('SECRET_KEY', 'x' * 32)
    return monkeypatch


def test_sem_database_url_falha(ambiente_limpo):
    with pytest.raises(ValidationError, match='Field required'):
        Settings(_env_file=None)


def test_url_nao_aparece_ao_imprimir(ambiente_limpo):
    ambiente_limpo.setenv('DATABASE_URL', 'postgresql://u:senha-secreta@h/db')

    settings = Settings(_env_file=None)

    assert 'senha-secreta' not in f'{settings!r} {settings}'
    assert 'senha-secreta' in settings.DATABASE_URL.get_secret_value()


def test_erro_de_validacao_nao_expoe_valores(ambiente_limpo, tmp_path):
    arquivo = tmp_path / '.env'
    arquivo.write_text('POSTGRES_PASSWORD=senha-secreta\n', encoding='utf-8')

    with pytest.raises(ValidationError) as erro:
        Settings(_env_file=arquivo)

    assert 'senha-secreta' not in str(erro.value)
