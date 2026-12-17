# Erros de negócio: os services os lançam sem conhecer HTTP; cabe ao
# controller traduzir cada um para o status adequado.


class TarefaNaoEncontrada(Exception):
    pass


class PeriodoInvalido(Exception):
    pass


class UsuarioNaoEncontrado(Exception):
    pass


class EmailJaCadastrado(Exception):
    pass


class CredenciaisInvalidas(Exception):
    pass


class SemPermissao(Exception):
    pass


class SessaoExpirada(Exception):
    pass
