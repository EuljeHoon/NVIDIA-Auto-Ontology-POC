#!/usr/bin/env bash
# Optional pgAdmin web view of both databases on http://127.0.0.1:5050 (compose profile "pgadmin").
# Usage: ./ao/pgadmin.sh         start it (creates its login in ao/.env on first run)
#        ./ao/pgadmin.sh stop    stop it
# The servers come pre-registered from ao/pgadmin/servers.json, without passwords: pgAdmin asks for each
# database password on first connect (they are in .env and ao/.env). Secrets are never printed.
set -euo pipefail
CTR="${CTR:-finch}"   # container CLI: finch (default) or docker; set CTR=docker to use Docker
# Git Bash: with MSYS_NO_PATHCONV=1 (e.g. from ~/.bashrc) Windows git/docker get /c/... paths they cannot open.
unset MSYS_NO_PATHCONV
cd "$(dirname "$0")"
export AO_SRC="$PWD/auto-ontology"
[ -f .env ] || { echo "ao/.env is missing: run ./ao/up.sh first"; exit 1; }

if [ "${1:-}" = "stop" ]; then
  $CTR stop ao-pgadmin >/dev/null 2>&1 || true
  echo "pgAdmin stopped"
  exit 0
fi

if ! grep -q '^PGADMIN_PASSWORD=' .env; then
  umask 077
  printf 'PGADMIN_EMAIL=admin@example.com\nPGADMIN_PASSWORD=%s\n' \
    "$(uv run --no-project python -c 'import secrets;print(secrets.token_urlsafe(24))')" >> .env
  chmod 600 .env
fi

# the container CLI logs the full run command, password included, so show its output only if the start fails.
if ! out=$($CTR compose -f compose.yaml --env-file .env --profile pgadmin up -d pgadmin 2>&1); then
  echo "$out" | sed -E 's/(PASSWORD|SECRET|KEY|STRINGS)=[^ ]*/\1=***/g'
  exit 1
fi
echo "pgAdmin on http://127.0.0.1:5050"
echo "  sign in: PGADMIN_EMAIL / PGADMIN_PASSWORD in ao/.env"
echo "  database passwords when asked: PG_SUPERUSER_PASSWORD, PG_AO_CATALOG_PASSWORD in .env; POSTGRES_PASSWORD in ao/.env"
