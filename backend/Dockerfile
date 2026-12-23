# Image de l'API ProjectHub (FastAPI). Construite par la CI (workflow Déploiement), déployée par
# Ansible (infra/ansible). Reprise de LearnHub (ADR-003).
FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev

FROM python:3.13-slim
# Correctifs de sécurité Debian avant de figer l'image d'exécution.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 10001 projecthub
WORKDIR /app
COPY --from=build --chown=projecthub /app /app
# Version déployée (SHA du commit), exposée par /healthz.
ARG PROJECTHUB_RELEASE=""
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PROJECTHUB_RELEASE=${PROJECTHUB_RELEASE}
USER projecthub
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
# --proxy-headers : l'adresse du client vient de Caddy, seul à joindre l'API (limites de débit).
CMD ["uvicorn", "projecthub.entrypoints.web:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
