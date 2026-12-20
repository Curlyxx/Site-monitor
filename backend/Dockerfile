# syntax=docker/dockerfile:1
#
# Targets:
#   dev  -> uvicorn --reload, code is bind-mounted by docker-compose.yml
#   prod -> code baked in, no reload, non-root
#
# No application configuration lives here. Everything (DATABASE_URL, SECRET_KEY,
# REDIS_URL, ...) is injected at runtime through env_file / environment in compose.
ARG PYTHON_VERSION=3.12

# ---------- builder: resolve and install dependencies into a venv ----------
FROM python:${PYTHON_VERSION}-slim AS builder

WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip && \
    pip install -r requirements.txt

# ---------- runtime base: slim image + venv + unprivileged user ----------
FROM python:${PYTHON_VERSION}-slim AS runtime-base

# Interpreter behaviour only, not application config.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Drop setuptools/wheel from the system Python (not needed at runtime;
# not present in the venv; removes CVE-2025-47273).
RUN /usr/local/bin/python -m pip uninstall -y setuptools wheel || true

RUN groupadd --system --gid 10001 app && \
    useradd --system --uid 10001 --gid app --no-create-home \
            --shell /usr/sbin/nologin app

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv

# ---------- dev ----------
FROM runtime-base AS dev
COPY --chown=app:app . .
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ---------- prod ----------
# Worker count, proxy headers and trusted proxy IPs are read by uvicorn from
# UVICORN_WORKERS, UVICORN_PROXY_HEADERS and UVICORN_FORWARDED_ALLOW_IPS (set in compose).
# The ARQ worker reuses this image with: command: ["arq", "app.worker.WorkerSettings"]
FROM runtime-base AS prod
COPY --chown=app:app . .
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
