# Site Monitor

A self-hosted website health and security monitor. Register your domains or URLs, and the system checks them periodically: availability, response time, TLS certificate expiry, and security headers. When something degrades, it records the incident and sends an alert.

> **Status:** in development.

## Features

- User accounts with JWT authentication (access + refresh tokens)
- Per-user monitors (each user only sees their own data)
- Scheduled checks running in a background worker:
  - HTTP status code and latency
  - TLS certificate expiration
  - Security headers (HSTS, CSP, X-Frame-Options, etc.)
- Check history stored in PostgreSQL
- Simple alert rules (for example: 3 consecutive failures) with email or webhook delivery
- Dashboard with latency charts and uptime
- SSRF protection: the service fetches user-supplied URLs, so private, loopback and cloud-metadata addresses are blocked

## Architecture

```
Browser ──► Reverse proxy (Caddy/Nginx in prod, Vite proxy in dev)
                │
                ├──► React SPA (static files)
                └──► /api ──► FastAPI ──► PostgreSQL
                                 │
                                 └──► Redis (job queue) ──► ARQ worker ──► target websites
                                                                   │
                                                                   └──► PostgreSQL (results)
```

- **API (FastAPI):** handles auth, CRUD and reads. It never performs slow network checks itself.
- **Worker (ARQ):** pulls jobs from Redis, runs the checks, writes results to PostgreSQL.
- **Frontend (React):** consumes the API and renders the dashboard.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy 2.0 (async), Pydantic, Alembic |
| Database | PostgreSQL |
| Queue | Redis + ARQ |
| Frontend | React, Vite, TypeScript, TanStack Query, Recharts |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions (self-hosted runner) |
| Security tooling | Ruff, Bandit, Trivy, gitleaks |
| Infrastructure | Terraform (libvirt provider) on a local KVM lab |

## Project structure

```
site-monitor/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config.py, security.py
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── routes/    # auth.py, monitors.py, results.py
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # checker.py, ssrf.py, alerts.py
│   │   └── worker.py      # ARQ tasks
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── infra/terraform/
├── .github/workflows/
├── docker-compose.yml          # development (Postgres + Redis)
├── docker-compose.prod.yml     # full stack
├── .env.example
└── README.md
```

## Getting started (development)

### Prerequisites

- Docker and Docker Compose
- Python 3.12+
- Node.js 20+

### 1. Environment variables

```bash
cp .env.example .env
```

Edit `.env` with your own values. Never commit this file.

### 2. Start the database and Redis

```bash
docker compose up -d
docker compose ps
```

### 3. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

alembic upgrade head
fastapi dev app/main.py
```

The API runs at `http://localhost:8000` and the interactive docs at `http://localhost:8000/docs`.

### 4. Worker

In another terminal, with the virtual environment active:

```bash
cd backend
arq app.worker.WorkerSettings
```

### 5. Frontend

```bash
cd frontend
npm install
npm run dev
```

The app runs at `http://localhost:5173`. Requests to `/api` are proxied to the backend.

## Environment variables

| Variable | Used by | Description |
|---|---|---|
| `DATABASE_URL` | backend, worker | `postgresql+asyncpg://user:pass@host:5432/dbname` |
| `REDIS_URL` | backend, worker | `redis://host:6379/0` |
| `SECRET_KEY` | backend | Key used to sign JWTs (long random string) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | backend | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | backend | Refresh token lifetime |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Compose | Database container credentials |
| `VITE_API_URL` | frontend | API base path (public, never put secrets here) |

## Common commands

```bash
# Backend
pytest -q                                   # run tests
ruff check . && ruff format .               # lint and format
bandit -r app                               # static security analysis
alembic revision --autogenerate -m "msg"    # create a migration
alembic upgrade head                        # apply migrations
alembic downgrade -1                        # roll back one migration

# Frontend
npm run lint
npm run build
```

## CI/CD

GitHub Actions pipeline:

1. Lint (Ruff) and tests (pytest)
2. Static analysis (Bandit)
3. Secret scanning (gitleaks)
4. Dependency and image scanning (Trivy)
5. Build Docker images
6. Deploy to the lab through a self-hosted runner

## Security considerations

- **SSRF:** target URLs are resolved and rejected if they point to private, loopback, link-local or metadata ranges. Redirects are limited and re-validated, and timeouts are enforced.
- **Authorization:** every query on monitors and results is scoped to the authenticated user.
- **Secrets:** configuration comes from environment variables, nothing is hardcoded, and secrets are scanned for in CI.
- **Containers:** multi-stage builds, minimal images, non-root user.
- **Rate limiting** on authentication and sensitive endpoints.

