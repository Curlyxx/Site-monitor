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
(Vite), Caddy, Docker Compose, Terraform (libvirt), GitHub Actions, Dependabot.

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
- **Dependencias:** Dependabot abre PRs de actualización y el CI los valida.

## Estructura

```
backend/    API FastAPI, modelos, servicios (checker, ssrf, alerts), worker, tests
frontend/   React + TypeScript, Dockerfile (dev y prod con Caddy)
infra/      Terraform: VM en libvirt/KVM con cloud-init (Docker, Git, llave SSH)
scripts/    deploy.sh (actualiza la VM)
.github/    Workflows de CI y Dependabot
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

## Producción en una VM local (Terraform)

Pensado para un laboratorio con KVM/libvirt. No requiere dominio.

1. Crear la VM (necesita un pool de libvirt y una cloud image de Ubuntu; las
   rutas y nombres son variables en `infra/terraform/variables.tf`):

   ```bash
   cd infra/terraform
   cp terraform.tfvars.example terraform.tfvars   # pega tu llave pública
   terraform init && terraform apply
   ```

   La salida `ssh` muestra cómo entrar. cloud-init instala Docker y Git.

2. En la VM, clonar y configurar:

   ```bash
   git clone https://github.com/Curlyxx/site-monitor.git && cd site-monitor
   cp .env.prod.example .env.prod      # SITE_ADDRESS=site-monitor.lab, secretos nuevos
   docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
   ```

3. En tu equipo, resolver el nombre y confiar en la CA interna de Caddy:

   ```bash
   echo "IP_DE_LA_VM site-monitor.lab" | sudo tee -a /etc/hosts
   docker compose -f docker-compose.prod.yml cp caddy:/data/caddy/pki/authorities/local/root.crt .
   ```

   Importa `root.crt` como autoridad en el sistema o el navegador y abre
   https://site-monitor.lab.

El `Caddyfile` usa `tls internal`. Con un dominio público, cambia `SITE_ADDRESS`
y quita `tls internal`: Caddy obtendrá el certificado de Let's Encrypt.

## Actualizar el despliegue

```bash
ssh usuario@IP_DE_LA_VM 'bash ~/site-monitor/scripts/deploy.sh'
```

Hace `git pull`, reconstruye y recrea solo los servicios que cambiaron. Los datos
viven en volúmenes y no se pierden; las migraciones corren en cada despliegue.

## Pruebas

```bash
cd backend && pytest
```

Cubren SSRF, autenticación, rate limit, IDOR y límite de monitores. Se ejecutan
en CI en cada push.