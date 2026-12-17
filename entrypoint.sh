#!/bin/sh
# Para no primeiro erro: se a migração falhar, a API não sobe.
set -e

alembic upgrade head

# exec faz a API receber os sinais do Docker e encerrar corretamente.
exec fastapi run app/main.py --host 0.0.0.0 --port 8000
