from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models import Usuario
from app.security import get_password_hash, verify_password
from app.services import usuario_service
from app.services.exceptions import CredenciaisInvalidas, SessaoExpirada

# Tempo máximo renovando o token antes de pedir a senha de novo. Sem isso, um
# token roubado poderia ser renovado para sempre.
SESSAO_MAXIMA = timedelta(hours=8)

# Verificado quando o e-mail não existe, para a resposta demorar o mesmo e não
# revelar quem tem conta.
_HASH_FALSO = get_password_hash('senha-que-nenhuma-conta-usa')


async def autenticar(session: AsyncSession, email: str, senha: str) -> Usuario:
    usuario = await usuario_service.buscar_por_email(session, email.lower())
    # Senhas acima do limite do cadastro não chegam ao hash.
    if len(senha) > 128:  # noqa: PLR2004
        raise CredenciaisInvalidas
    senha_hash = usuario.senha_hash if usuario else _HASH_FALSO
    confere = await run_in_threadpool(verify_password, senha, senha_hash)
    if not confere or usuario is None:
        raise CredenciaisInvalidas
    return usuario


def fim_da_sessao(auth_time: int) -> datetime:
    return datetime.fromtimestamp(auth_time, UTC) + SESSAO_MAXIMA


def validar_renovacao(auth_time: int) -> None:
    if datetime.now(UTC) >= fim_da_sessao(auth_time):
        raise SessaoExpirada
