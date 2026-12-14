FROM python:3.13.18-slim-bookworm AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.13.18-slim-bookworm
ENV PATH="/app/.venv/bin:$PATH" HOME=/tmp PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY src/__init__.py src/features.py src/scoring.py src/api.py src/
COPY model/forest.json model/
COPY web/index.html web/
USER 10001
EXPOSE 8000
CMD ["uvicorn","src.api:app","--host","0.0.0.0","--port","8000","--no-access-log"]
