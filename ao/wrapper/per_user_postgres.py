"""Per-person Postgres logins for Auto-Ontology chat (leadership-poc wrapper, no upstream edits).

Auto-Ontology already swaps in per-user connectors for each chat question, but only for Databricks:
the router computes a "subject token" for the request, and the chat worker passes it to
``registry.get_connectors_for_subject_token``. sitecustomize.py replaces both hooks:

  router._subject_token(request)              -> the signed-in Auto-Ontology user id
  registry.get_connectors_for_subject_token(id) -> connectors where our facts database is opened
                                                   as that person's own Postgres login

Postgres row-level security then decides every row the chat can read, keyed on session_user.
Catalog ingestion, semantic compilation and the ontology pages keep the shared ao_catalog login.

Settings (backend container only, written by ao/up.sh into ao/.backend-users.env):
  PER_USER_PG_LOGINS    email=login pairs, comma separated
  PER_USER_PG_PASSWORD  password for those logins
  PER_USER_PG_DATABASE  database name of the connection to swap (leadership)

Fail closed: no user id, an unknown or banned account, or an email with no mapping raises
PermissionError. It never falls back to ao_catalog.
"""
from __future__ import annotations

import logging
import os
import re
import threading
from urllib.parse import quote, urlparse, urlunparse

logger = logging.getLogger("leadership_poc.per_user_postgres")

USER_HEADER = "x-auto-ontology-user-id"  # set by the Next.js frontend from the signed-in session
_LOGIN_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
_cache: dict = {}
_lock = threading.Lock()


def enabled() -> bool:
    return bool(os.environ.get("PER_USER_PG_LOGINS", "").strip())


def subject_from_request(http_request):
    """Replacement for router._subject_token: the signed-in user id, required."""
    from fastapi import HTTPException

    user_id = (http_request.headers.get(USER_HEADER) or "").strip()
    if not user_id:
        raise HTTPException(status_code=401, detail="Sign in first: answers are run as your own database login.")
    return user_id


def _mapping() -> dict[str, str]:
    out = {}
    for pair in re.split(r"[,\s]+", os.environ.get("PER_USER_PG_LOGINS", "")):
        email, sep, login = pair.partition("=")
        if not sep:
            continue
        if not _LOGIN_RE.match(login):
            raise ValueError(f"PER_USER_PG_LOGINS: invalid login {login!r}")
        out[email.strip().lower()] = login
    return out


def _email_for(user_id: str) -> str | None:
    """Email of an active Auto-Ontology account (its own Postgres, frontend."user"), or None."""
    import psycopg
    from auto_ontology.infra.postgres import FRONTEND_SCHEMA, get_postgres_connection_string

    with psycopg.connect(get_postgres_connection_string(), connect_timeout=3) as conn:
        row = conn.execute(
            f'SELECT email, coalesce(banned, false) FROM {FRONTEND_SCHEMA}."user" WHERE id = %s', (user_id,)
        ).fetchone()
    return None if not row or row[1] else row[0]


def _base_url(database: str) -> str:
    from auto_ontology.connectors.registry import parse_connection_strings

    for url in parse_connection_strings(os.environ.get("CONNECTION_STRINGS", "")):
        p = urlparse(url)
        if p.scheme.startswith("postgres") and p.path.lstrip("/") == database:
            return url
    raise RuntimeError(f"PER_USER_PG_DATABASE={database!r} is not in CONNECTION_STRINGS")


def _connector_for(login: str, database: str):
    with _lock:
        if login in _cache:
            return _cache[login]
        from auto_ontology.connectors.registry import create_connector

        base = urlparse(_base_url(database))
        password = quote(os.environ["PER_USER_PG_PASSWORD"], safe="")
        netloc = f"{login}:{password}@{base.hostname}:{base.port or 5432}"
        # Read-only sessions. The person logins only have SELECT anyway; this is a second guard.
        url = urlunparse((base.scheme, netloc, base.path, "", "options=-c%20default_transaction_read_only%3Don", ""))
        connector = create_connector(url)
        who = connector.execute("SELECT session_user").iloc[0, 0]
        if who != login:
            raise RuntimeError(f"connected as {who!r}, expected {login!r}")
        _cache[login] = connector
        return connector


def connectors_for_user(user_id):
    """Replacement for registry.get_connectors_for_subject_token."""
    from auto_ontology.connectors.registry import get_connectors

    base = get_connectors()
    if not user_id:
        raise PermissionError("No signed-in user, so the question was not run.")
    email = _email_for(user_id)
    login = _mapping().get(email.lower()) if email else None
    if not login:
        raise PermissionError(f"No database login is mapped to {email or 'this account'}, so the question was not run.")
    mine = _connector_for(login, os.environ.get("PER_USER_PG_DATABASE", "").strip())
    logger.info("chat SQL for %s runs as Postgres login %s", email, login)
    swapped = [mine if c.database_name == mine.database_name else c for c in base]
    return swapped if mine in swapped else [mine, *swapped]
