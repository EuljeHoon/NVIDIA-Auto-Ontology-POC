# Auto-Ontology for this PoC (step 3)

`./ao/up.sh` starts NVIDIA Auto-Ontology in Finch. The source is the git submodule `ao/auto-ontology`, pinned to upstream commit c4495670. Its files are not edited. After cloning this repo, run `git submodule update --init` (up.sh also does this).

- **Models:** a LiteLLM proxy in front of Bedrock, using the `gdsdev` profile. GPT-6.1 Terra does reasoning, GPT-5.6 Terra the fast steps, and Cohere embed v4 and rerank 3.5 do search. No NVIDIA endpoints are called.
- **Catalog access:** it catalogs our facts database as `ao_catalog`, which sees director rows only and never quotes or transcripts.
- **Chat access:** each question's SQL runs as the signed-in person's Postgres login, so row-level security decides the answer. See below.
- **Ports:** everything binds to 127.0.0.1. The backend (3001) is not published at all; only the frontend container calls it.

Per-person chat (`wrapper/`, backend container only):
- `sitecustomize.py` loads at Python startup (via `PYTHONPATH`) in the backend and its chat worker. After Auto-Ontology's modules import, it replaces `server.chat.router._subject_token` and `connectors.registry.get_connectors_for_subject_token`, the hook upstream uses to run Databricks queries as the signed-in user. If either name is missing it stops the backend instead of falling back to `ao_catalog`.
- `per_user_postgres.py`: signed-in user id → email in Auto-Ontology's user table → login from `PER_USER_PG_LOGINS` → a read-only connector checked with `session_user`. No user, a banned user, or an unmapped email is refused.
- `up.sh` writes the mapping and the people password to `.backend-users.env` (gitignored), which only the backend gets. `./ao/add_users.sh` creates the sign-in accounts through Auto-Ontology's invitation API and saves their passwords to `.users.env`.
- To turn it off, remove the `PYTHONPATH`, `volumes` and `.backend-users.env` lines from the backend in `compose.yaml`.

Catalog hints (`wrapper/catalog_hints.py`, backend and ingestion, `LEADERSHIP_CATALOG_HINTS=1`):
- Adds table and column descriptions from Postgres comments (`db/04_catalog.sql`) to what the connector returns.
- Reads foreign keys from `pg_constraint` instead of `information_schema` (which shows `ao_catalog` none), plus joins declared in column comments ("Joins kb.table.column."), limited to relations the login can SELECT.
- Keeps declared joins in upstream's "no shared values" pruning. `ao_catalog` sees only director rows, so the history views look empty to it; the joins are still real for people who can see the rows. Inferred joins are still pruned.
- Upstream keeps existing descriptions on re-catalog, so after editing the comments run `task ao:rebuild`.

Custom prompt: `custom_prompt.md` holds query rules (filter projects on `meetings.project`, order by `held_on`, how to build a timeline). `task ao:prompt` stores it in Auto-Ontology's own Custom Prompts setting, which chat adds to its system prompt. It guides the model; it does not guarantee a query shape.

Workarounds, each kept small:
- `pad_embeddings.py` pads embeddings from 1536 to the 2048 dimensions Auto-Ontology hardcodes. Zeros don't change cosine similarity.
- `Dockerfile.corp-ca` is the upstream Dockerfile plus the Zscaler root CA. Without it, image builds fail TLS.
- `./ao/up.sh --creds` refreshes the AWS SSO credentials, which last about 8 hours.

Optional pgAdmin: `./ao/pgadmin.sh` (or `task ao:pgadmin`) starts a web view on http://127.0.0.1:5050, pinned to 9.19. It is not started by `up.sh`. Its sign-in is created in `ao/.env` on first run. Three servers are pre-registered from `ao/pgadmin/servers.json`: the facts database as `postgres` (every row), the facts database as `ao_catalog` (what Auto-Ontology sees), and Auto-Ontology's own database. No database passwords are stored; pgAdmin asks on first connect. `./ao/pgadmin.sh stop` stops it.

To compile: `finch exec ao-backend python -m auto_ontology.semantic --database-name leadership`.
The output is exported to `ontology/generated/leadership.auto_ontology.json`.
