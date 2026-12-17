from fastapi import FastAPI

from app.routers import tarefas

app = FastAPI()
app.include_router(tarefas.router)


# Boas-vindas: não recebe parâmetros e não tem erros previstos.
@app.get(
    '/',
    summary='Mensagem de boas-vindas',
    description='Retorna uma mensagem de boas-vindas da API.',
)
def root():
    return {'mensagem': 'Ola, mundo!'}
