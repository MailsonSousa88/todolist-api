# Hash de senhas com Argon2id. A senha em texto puro nunca é guardada.
from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()


def get_password_hash(senha: str) -> str:
    return _hasher.hash(senha)


def verify_password(senha: str, senha_hash: str) -> bool:
    return _hasher.verify(senha, senha_hash)
