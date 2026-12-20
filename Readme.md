# site-monitor

[![CI](https://github.com/Curlyxx/site-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/Curlyxx/site-monitor/actions)

Monitor de disponibilidad de sitios web: registras URLs, un worker las revisa
periódicamente, guarda el historial y te avisa por Discord **solo cuando cambia
el estado** (🔴 Down / 🟢 Recovered).

![Monitores](docs/screenshots/monitors.png)
![Detalle](docs/screenshots/detail.png)

## Características

- Registro e inicio de sesión (argon2 + JWT).
- CRUD de monitores por usuario, con pausa/activación. Intervalo de 60 s a 24 h.
- Historial de chequeos y estadísticas (uptime, fallos, latencia promedio).
- Alertas por webhook de Discord, solo en cambio de estado.
- Límite de 10 monitores por usuario y rate limiting en el login.

## Arquitectura

```mermaid
flowchart LR
  U[Navegador] -->|HTTPS| C[Caddy]
  C -->|/| F[React estático]
  C -->|/api/*| B[FastAPI + uvicorn]
  B --> P[(PostgreSQL)]
  B --> R[(Redis)]
  W[Worker ARQ] --> R
  W --> P
  W -->|chequeos| S[Sitios monitoreados]
  W -->|alertas| D[Discord]
```

Stack: FastAPI, SQLAlchemy, Alembic, PostgreSQL, Redis, ARQ, React + TypeScript
(Vite), Caddy, Docker Compose, GitHub Actions.

## Seguridad

- **Anti-SSRF:** el checker resuelve el host, valida la IP y se conecta a esa IP;
  revalida cada redirect y limita tiempo y tamaño de respuesta.
- **Autorización:** todas las consultas de monitores y resultados están acotadas
  al usuario (sin IDOR); hay pruebas para esto.
- **Credenciales:** contraseñas con argon2; secretos solo por variables de entorno,
  nunca dentro de las imágenes.
- **Abuso:** rate limiting en `/login` con Redis y límite de monitores por usuario.
- **Contenedores:** en producción solo Caddy publica puertos; `cap_drop: ALL` y
  `no-new-privileges` en backend y worker; Caddy con no-new-privileges;
  Postgres y Redis en red interna.
- **Web:** Caddy añade cabeceras de seguridad (CSP, X-Frame-Options, etc.).

## Estructura

```
backend/    API FastAPI, modelos, servicios (checker, ssrf, alerts), worker, tests
frontend/   React + TypeScript, Dockerfile (dev y prod con Caddy)
infra/      Terraform
.github/    Workflows de CI
docker-compose.yml        desarrollo
docker-compose.prod.yml   producción
```

## Desarrollo

```bash
cp .env.example .env            # completa los valores
docker compose up -d            # solo Postgres + Redis
docker compose --profile app --profile worker up --build
```

- Frontend: http://127.0.0.1:5173
- API y docs: http://127.0.0.1:8000/docs

## Producción (local)

```bash
cp .env.prod.example .env.prod      # SITE_ADDRESS=localhost, secretos nuevos
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

Abre https://localhost (certificado interno de Caddy). Con un dominio real,
cambia `SITE_ADDRESS` y Caddy obtiene el certificado de Let's Encrypt.

## Pruebas

```bash
cd backend && pytest
```

Cubren SSRF, autenticación, rate limit, IDOR y límite de monitores. Se ejecutan
en CI en cada push.