# A mesma versão de Python do .python-version.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

WORKDIR /app

# As dependências vêm antes do código: assim o Docker reaproveita esta camada
# quando só o código muda.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --compile-bytecode

COPY alembic.ini entrypoint.sh ./
COPY migrations ./migrations
COPY app ./app

# A API não precisa (nem deve) rodar como root.
RUN useradd --system --no-create-home apiuser
USER apiuser

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000

CMD ["./entrypoint.sh"]
