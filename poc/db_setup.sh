#!/usr/bin/env bash
# Start our facts Postgres in Finch and apply db/*.sql. Safe to rerun.
# Usage: ./poc/db_setup.sh [--recreate]
# Passwords live in the repo-root .env (gitignored). Missing ones are generated locally.
set -euo pipefail
CTR="${CTR:-finch}"   # container CLI: finch (default) or docker; set CTR=docker to use Docker
cd "$(dirname "$0")/.."

ENV=.env
touch "$ENV"; chmod 600 "$ENV"
for key in PG_SUPERUSER_PASSWORD PG_INGEST_PASSWORD PG_AO_CATALOG_PASSWORD PG_SERVICE_PASSWORD PG_PEOPLE_PASSWORD; do
  grep -q "^${key}=" "$ENV" || echo "${key}=$(uv run --no-project python -c 'import secrets;print(secrets.token_urlsafe(24))')" >> "$ENV"
done
set -a; . "./$ENV"; set +a

$CTR compose -f db/compose.yaml --env-file "$ENV" up -d
for _ in $(seq 1 30); do  # wait for Postgres
  $CTR exec leadership-pg pg_isready -U postgres -d leadership -q 2>/dev/null && break
  sleep 1
done

# --recreate: drop and rebuild the `leadership` database. Everything in it is rebuilt from git
# (db/*.sql) and saved extraction runs (poc/ingest.py), so nothing is lost that can't be regenerated.
if [ "${1:-}" = "--recreate" ]; then
  $CTR exec leadership-pg psql -X -q -U postgres -d postgres -c "DROP DATABASE IF EXISTS leadership WITH (FORCE)"
  $CTR exec leadership-pg psql -X -q -U postgres -d postgres -c "CREATE DATABASE leadership"
fi

# Feed passwords as psql variables on stdin so they never appear in a process list.
{
  printf "\\\\set pw_ingest '%s'\n\\\\set pw_ao_catalog '%s'\n\\\\set pw_service '%s'\n\\\\set pw_people '%s'\n" \
    "$PG_INGEST_PASSWORD" "$PG_AO_CATALOG_PASSWORD" "$PG_SERVICE_PASSWORD" "$PG_PEOPLE_PASSWORD"
  cat db/00_roles.sql db/01_schema.sql db/02_access.sql db/03_people.sql db/04_catalog.sql
} | $CTR exec -i leadership-pg psql -X -q -v ON_ERROR_STOP=1 -U postgres -d leadership

echo "leadership-pg ready on 127.0.0.1:55432 (database leadership)"
