# syntax=docker/dockerfile:1
#
# Targets:
#   dev  -> Vite dev server with HMR (source is bind-mounted by docker-compose.yml)
#   prod -> Caddy image with the built static site in /srv. Caddy is the only web server:
#           it serves the React app and proxies /api to the backend. The Caddyfile is
#           mounted at runtime from ./Caddyfile (see docker-compose.prod.yml).
#
# Vite bakes VITE_* values into the bundle at build time, so the prod build takes
# them as a build ARG that compose fills from .env. No default is set here.

ARG NODE_VERSION=22

# ---------- dependencies ----------
FROM node:${NODE_VERSION}-alpine AS deps
WORKDIR /app

COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci

# ---------- development ----------
FROM deps AS dev

RUN chown -R node:node /app
USER node

COPY --chown=node:node . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

# ---------- production build ----------
FROM deps AS build

COPY . .

# No default is set here
ARG VITE_API_URL=""
ENV VITE_API_URL=${VITE_API_URL}

RUN npm run build

# ---------- production ----------
FROM caddy:2-alpine AS prod

RUN apk upgrade --no-cache

COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv

