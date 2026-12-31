FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
COPY catalog.csv ./
RUN python -m pip install --no-cache-dir .

RUN useradd --uid 10001 --create-home course-manager
RUN mkdir -p /data && chown 10001:10001 /data
USER 10001

CMD ["python", "-m", "course_manager"]
