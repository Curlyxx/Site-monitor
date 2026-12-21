#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE="docker compose -f docker-compose.prod.yml --env-file .env.prod"

git pull --ff-only
$COMPOSE up -d --build
docker image prune -f
$COMPOSE ps