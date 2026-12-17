from fastapi import FastAPI

from app.config.erros import registrar_tratadores
from app.routers import auth, tarefas, usuarios

app = FastAPI()
app.include_router(tarefas.router)
app.include_router(usuarios.router)
app.include_router(auth.router)
registrar_tratadores(app)


# Boas-vindas: não recebe parâmetros e não tem erros previstos.
@app.get(
    '/',
    summary='Mensagem de boas-vindas',
    description='Retorna uma mensagem de boas-vindas da API.',
)
def root():
    return {'mensagem': 'Ola, mundo!'}
