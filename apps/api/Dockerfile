FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /bin/uv

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PORT=8080

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY alembic.ini ./
COPY migrations migrations
COPY app app

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8080
# Cloud Run sets PORT; shell form so it expands at start.
CMD exec gunicorn --bind ":$PORT" --workers 2 --threads 4 --timeout 60 "app.main:create_app()"
