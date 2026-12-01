#!/usr/bin/env bash
# Bring up Auto-Ontology (git submodule ao/auto-ontology, pinned to c4495670) with Finch (or Docker: CTR=docker),
# models on Bedrock via LiteLLM.
# Usage: ./ao/up.sh            build if needed, write ao/.env if missing, start in order
#        ./ao/up.sh --creds    only refresh the short-lived AWS credentials and restart LiteLLM
# Secrets are generated into ao/.env (chmod 600, gitignored) and never printed.
set -euo pipefail
CTR="${CTR:-finch}"   # container CLI: finch (default) or docker; set CTR=docker to use Docker
# Git Bash: with MSYS_NO_PATHCONV=1 (e.g. from ~/.bashrc) Windows git/docker get /c/... paths they cannot open.
unset MSYS_NO_PATHCONV
cd "$(dirname "$0")"
export AO_SRC="$PWD/auto-ontology"
gen() { uv run --no-project python -c 'import secrets;print(secrets.token_urlsafe(24))'; }

# Short-lived Bedrock credentials from the gdsdev SSO profile (LiteLLM can't refresh SSO itself).
umask 077
aws configure export-credentials --profile gdsdev --format env-no-export > .aws-creds.env
if [ "${1:-}" = "--creds" ]; then
  $CTR compose -f compose.yaml --env-file .env up -d --force-recreate litellm
  exit 0
fi

[ -f "$AO_SRC/Dockerfile" ] || git -C .. submodule update --init ao/auto-ontology

# Corporate TLS inspection (Zscaler) breaks HTTPS inside image builds. Add the host's extra CA certs
# to generated Dockerfiles next to the upstream ones; upstream files stay untouched.
mkdir -p "$AO_SRC/.corp-ca" "$AO_SRC/frontend/.corp-ca"
cp /usr/local/share/ca-certificates/*.crt "$AO_SRC/.corp-ca/" 2>/dev/null || true
cp /usr/local/share/ca-certificates/*.crt "$AO_SRC/frontend/.corp-ca/" 2>/dev/null || true
grep -qx '.corp-ca/' "$(git -C "$AO_SRC" rev-parse --git-path info/exclude)" || printf '.corp-ca/\nDockerfile.corp-ca\nfrontend/.corp-ca/\nfrontend/Dockerfile.corp-ca\n' >> "$(git -C "$AO_SRC" rev-parse --git-path info/exclude)"
inject='COPY .corp-ca/ /usr/local/share/ca-certificates/\nRUN mkdir -p /etc/ssl/certs && cat /usr/local/share/ca-certificates/*.crt >> /etc/ssl/certs/ca-certificates.crt\nENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt'
sed -E "/^FROM \\\$BASE_IMG:\\\$BASE_IMG_TAG/a $inject" "$AO_SRC/Dockerfile" > "$AO_SRC/Dockerfile.corp-ca"
sed -E "/^FROM \\\$BASE_IMG:\\\$BASE_IMG_TAG/a $inject" "$AO_SRC/frontend/Dockerfile" > "$AO_SRC/frontend/Dockerfile.corp-ca"

if ! grep -q '^AUTH_SECRET=' .env 2>/dev/null; then
  touch .env
  key=$(grep '^LITELLM_MASTER_KEY=' .env | cut -d= -f2 || true)
  [ -n "$key" ] || key="sk-$(gen)"
  ao_catalog_pw=$(grep '^PG_AO_CATALOG_PASSWORD=' ../.env | cut -d= -f2)
  cat > .env <<EOF
LITELLM_MASTER_KEY=$key
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=$(gen)
POSTGRES_DATABASE=auto_ontology
# Our facts database, read as the restricted login (director rows, no quotes or transcripts).
CONNECTION_STRINGS=postgresql://ao_catalog:$ao_catalog_pw@leadership-pg:5432/leadership
# Models: all through LiteLLM -> Bedrock. Names must start with aws/ (see ao/litellm.yaml).
DEFAULT_MODELS_API_KEY=$key
DEFAULT_MODELS_ENDPOINT=http://litellm:4000/v1
DEFAULT_MODELS_MODEL=aws/gpt-6.1-terra
NON_REASONING_MODEL=aws/gpt-5.6-terra
EMBED_MODEL=aws/cohere-embed-v4
RERANK_ENDPOINT=http://litellm:4000/rerank
RERANK_MODEL=aws/cohere-rerank-v3-5
LLM_MAX_INFLIGHT=4
APP_URL=http://localhost:3000
AUTO_ONTOLOGY_MCP_PUBLIC_URL=http://localhost:3003
AUTO_ONTOLOGY_ADMIN_EMAIL=admin@leadership-poc.local
AUTO_ONTOLOGY_ADMIN_PASSWORD=$(gen)
AUTH_SECRET=$(gen)$(gen)
EOF
  chmod 600 .env
fi

# Chat runs as the signed-in person's own Postgres login (ao/wrapper). Auto-Ontology account email ->
# login. Rewritten every run from the people password in ../.env. Only the backend container reads it.
people_pw=$(grep '^PG_PEOPLE_PASSWORD=' ../.env | cut -d= -f2)
cat > .backend-users.env <<EOF
PER_USER_PG_DATABASE=leadership
PER_USER_PG_PASSWORD=$people_pw
PER_USER_PG_LOGINS=karen@leadership-poc.local=u_p1,marcus@leadership-poc.local=u_p2,elena@leadership-poc.local=u_p4,david@leadership-poc.local=u_p5,luis@leadership-poc.local=u_p7,ana@leadership-poc.local=u_p8,tomas@leadership-poc.local=u_p10,priya@leadership-poc.local=u_p11,ben@leadership-poc.local=u_p12,sofia@leadership-poc.local=u_p13,jordan@leadership-poc.local=u_p14,maya@leadership-poc.local=u_p15
EOF
chmod 600 .backend-users.env

$CTR compose -f compose.yaml --env-file .env build auto-ontology-migrate frontend-migrate
$CTR compose -f compose.yaml --env-file .env up -d postgres litellm
for _ in $(seq 1 30); do $CTR exec ao-postgres pg_isready -q 2>/dev/null && break; sleep 1; done
$CTR compose -f compose.yaml --env-file .env up auto-ontology-migrate frontend-migrate   # one-shot, in foreground
$CTR compose -f compose.yaml --env-file .env up -d ingestion-service auto-ontology auto-ontology-frontend
echo "Auto-Ontology UI on http://localhost:3000 (admin login is in ao/.env)"
