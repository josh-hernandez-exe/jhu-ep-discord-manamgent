ARG UV_VERSION=0.14.0
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH

COPY --from=uv /uv /uvx /bin/

WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
COPY bots/course-manager/pyproject.toml ./bots/course-manager/pyproject.toml
COPY bots/migration-bot/pyproject.toml ./bots/migration-bot/pyproject.toml
COPY bots/migration-bot/src ./bots/migration-bot/src
COPY migration ./migration
RUN uv sync --locked --no-dev --no-editable --package jhu-ep-migration-bot \
    --no-cache \
 && rm /bin/uv /bin/uvx

RUN useradd --uid 10001 --create-home migration-bot
RUN mkdir -p /data /config && chown 10001:10001 /data /config
USER 10001

CMD ["/opt/venv/bin/python", "-m", "migration_bot"]
