ARG UV_VERSION=0.14.0
FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH

COPY --from=uv /uv /uvx /bin/

WORKDIR /app
COPY pyproject.toml uv.lock .python-version ./
COPY bots/course-manager/pyproject.toml ./bots/course-manager/pyproject.toml
COPY bots/migration-bot/pyproject.toml ./bots/migration-bot/pyproject.toml
COPY migration/pyproject.toml ./migration/pyproject.toml
COPY bots/course-manager/src ./bots/course-manager/src
COPY bots/course-manager/catalog.csv ./catalog.csv
RUN uv sync --locked --no-dev --no-editable --package jhu-ep-course-manager \
    --no-cache \
 && rm /bin/uv /bin/uvx

RUN useradd --uid 10001 --create-home course-manager
RUN mkdir -p /data && chown 10001:10001 /data
USER 10001

CMD ["/opt/venv/bin/python", "-m", "course_manager"]
