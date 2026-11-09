#!/usr/bin/env bash
# Create Auto-Ontology sign-in accounts for the demo people (viewer role), through its own API:
# sign in as the admin, create an invitation, accept it with a generated password.
# Emails match PER_USER_PG_LOGINS (ao/up.sh), so each account's chat runs as that person's Postgres login.
# Passwords go to ao/.users.env (chmod 600, gitignored). Safe to rerun: existing accounts are skipped.
# Usage: ./ao/add_users.sh [first-name ...]     default: karen elena luis ana
set -euo pipefail
cd "$(dirname "$0")"
APP=http://localhost:3000
users=("${@:-karen elena luis ana}"); read -r -a users <<< "${users[*]}"
declare -A NAMES=([karen]="Karen Holt" [marcus]="Marcus Webb" [elena]="Elena Park" [david]="David Okafor"
  [hannah]="Hannah Brandt" [luis]="Luis Moreno" [ana]="Ana Costa" [grace]="Grace Liu" [tomas]="Tomás Rivera")

admin_email=$(grep '^AUTO_ONTOLOGY_ADMIN_EMAIL=' .env | cut -d= -f2)
admin_pw=$(grep '^AUTO_ONTOLOGY_ADMIN_PASSWORD=' .env | cut -d= -f2)
jar=$(mktemp); trap 'rm -f "$jar"' EXIT
api() { curl -sS -b "$jar" -c "$jar" -H "Origin: $APP" -H 'Content-Type: application/json' "$@"; }
json() { uv run --no-project python -c 'import json,sys;print(json.dumps(dict(zip(sys.argv[1::2],sys.argv[2::2]))))' "$@"; }

api -o /dev/null -w '%{http_code}' "$APP/api/auth/sign-in/email" -d "$(json email "$admin_email" password "$admin_pw")" \
  | grep -q '^200$' || { echo "admin sign-in failed" >&2; exit 1; }

umask 077; touch .users.env
for u in "${users[@]}"; do
  name=${NAMES[$u]:?unknown person $u}; email="$u@leadership-poc.local"
  if grep -q "^$email=" .users.env; then echo "$email: already created"; continue; fi
  resp=$(api "$APP/api/invitations" -d "$(json email "$email" name "$name" role viewer)")
  url=$(printf '%s' "$resp" | uv run --no-project python -c 'import json,sys;print(json.load(sys.stdin).get("url") or "")')
  [ -n "$url" ] || { echo "$email: invitation failed: $resp" >&2; exit 1; }
  pw=$(uv run --no-project python -c 'import secrets;print(secrets.token_urlsafe(18))')
  api -o /dev/null -w '%{http_code}' "$APP/api/invitations/${url##*/}/accept" -d "$(json password "$pw")" \
    | grep -q '^200$' || { echo "$email: accept failed" >&2; exit 1; }
  echo "$email=$pw" >> .users.env
  echo "$email: created"
done
echo "Sign-in passwords are in ao/.users.env"
