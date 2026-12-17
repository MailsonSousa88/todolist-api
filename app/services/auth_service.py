from sqlalchemy.orm import Session

from app.models import Usuario
from app.security import get_password_hash, verify_password
from app.services import usuario_service
from app.services.exceptions import CredenciaisInvalidas

# Verificado quando o e-mail não existe, para a resposta demorar o mesmo e não
# revelar quem tem conta.
_HASH_FALSO = get_password_hash('senha-que-nenhuma-conta-usa')


def autenticar(session: Session, email: str, senha: str) -> Usuario:
    usuario = usuario_service.buscar_por_email(session, email.lower())
    # Senhas acima do limite do cadastro não chegam ao hash.
    if len(senha) > 128:  # noqa: PLR2004
        raise CredenciaisInvalidas
    senha_hash = usuario.senha_hash if usuario else _HASH_FALSO
    if not verify_password(senha, senha_hash) or usuario is None:
        raise CredenciaisInvalidas
    return usuario
