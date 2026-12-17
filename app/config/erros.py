from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


# A resposta padrão de erro 422 repete o que foi enviado, o que devolveria
# senhas. Aqui só vão o tipo, o local e a mensagem de cada erro.
def _erro_de_validacao(_request: Request, erro: RequestValidationError):
    detalhes = [
        {'type': e['type'], 'loc': e['loc'], 'msg': e['msg']}
        for e in erro.errors()
    ]
    return JSONResponse(
        status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
        content={'detail': detalhes},
    )


def registrar_tratadores(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _erro_de_validacao)
