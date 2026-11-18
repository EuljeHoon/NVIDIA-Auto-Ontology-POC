# Leadership meeting PoC: transcripts to facts, with a reporting-line access model

## What this is

Leaders ask questions like "how many dealers are in the pilot?" or "what are Luis's open tasks?". This PoC answers them from meeting transcripts, under four rules:

- **Cite the source.** Every fact keeps the verbatim quote it came from, with speaker, meeting and time.
- **Be complete.** Facts are database rows, so "all decisions about X" is a query, not a text search.
- **Know only what reached you.** You see a meeting if you attended it or someone at your level did. Seniority alone gives nothing: the CEO knows a project only from meetings a CEO was in. Postgres enforces this; the LLM is never trusted with it.
- **Follow change over time.** When a later meeting approves, replaces, withdraws or completes something, that is added as a new event. Nothing is overwritten, and your current picture changes only when you can see the meeting that changed it.

Everything is fictional. `PROVENANCE.md` explains what is synthetic and what is generated.

## Scenario: Service.AI, from idea to implementation

Service.AI is an assistant that answers Bobcat dealer technicians' repair questions from service manuals. Five short meetings (about 10 minutes each) follow it up the hierarchy and back down. Details and the expected facts are in `docs/scenario.md`.

| Doc | Date | Who | Visible to | What happens |
|---|---|---|---|---|
| D1 | Feb 10 | Luis Moreno (Senior Director, Global Data Science), Ana Costa (Director, GDS ML Platform), Tomás Rivera (Director, Technical Support) | directors, senior directors | The idea. Proposals only: build Service.AI, a 10-dealer pilot, build on Bedrock, voice input. |
| D2 | Feb 24 | Elena Park (VP, AI Transformation Office), Luis, David Okafor (VP Aftermarket & Service) | senior directors, VPs | The pitch: faster diagnosis, warranty savings. Elena sponsors it. |
| D3 | Mar 10 | Karen Holt (Chief Executive Officer), Marcus Webb (Chief Financial Officer), Elena | VPs, the CEO | The money: a $1.5M year-one cap, don't buy the vendor tool, an ROI check after launch. |
| D4 | Mar 17 | Elena, Luis | senior directors, VPs | The approval comes back down: 10 dealers, June 1, Bedrock, a $1.2M working budget. |
| D5 | Jun 16 | Luis, Ana, Tomás | directors, senior directors | Three months later: 20 dealers, launch moves to July 15, cost rises to $1.45M, voice input dropped. |

Each transcript has a header written by the uploader: title, date, Teams channel, project, attendees from the invite, and the lowest attendee's level (a label; access comes from attendance). Then timestamped speaker turns.

## Architecture

```mermaid
flowchart TB
    T["Transcript D#<br/>header: channel, project, attendees<br/>+ timestamped speaker turns"]

    subgraph S1["1. Extraction: poc/extract.py"]
        direction TB
        P1["Pass 1, Sonnet 5.5: reads ONLY the transcript<br/>new facts (one subject each)<br/>+ references to earlier work, with a verb"]
        LK["Candidate lookup in Postgres<br/>same project, current, pgvector similarity<br/>one login PER LEVEL in the room (RLS)"]
        P2["Pass 2, Sonnet 5.5: picks candidate ids<br/>confident? contradicts a current decision?"]
        G{"Gates in code<br/>exact quote, known person, real date,<br/>ids only from the candidate list"}
        RUN["extraction/runs/RUN/D#.json"]
        P1 --> LK --> P2 --> G --> RUN
    end

    subgraph S2["2. Ingestion: poc/ingest.py"]
        direction TB
        I["login ingest_writer, one transaction<br/>project by channel, then name similarity"]
        NEW["New facts + embeddings → tables"]
        CARD{"One card per change<br/>flagged? vague, unsure,<br/>conflict, changed later"}
        AUTO["No: applied now<br/>provenance auto_rule"]
        WAIT["Yes: waits for a person<br/>poc/review_app.py"]
        I --> NEW
        I --> CARD
        CARD --> AUTO
        CARD --> WAIT
    end

    subgraph DB["Facts Postgres: leadership-pg"]
        direction TB
        KB["projects, meetings, attendance, documents,<br/>chunks, decisions, action_items, risks"]
        EV["fact_events, fact_links<br/>(append-only; undo = revoked_at)"]
        RLS{"Row-level security:<br/>you or someone at your level attended"}
    end

    subgraph S3["3. Auto-Ontology: ao/"]
        direction TB
        AO["Auto-Ontology (submodule)<br/>catalog + compile"]
        UIAO["Its UI on :3000<br/>terms, joins, chat"]
        AO --> UIAO
    end

    ASK["poc/demo_questions.py --as P#<br/>answers as that person's login"]

    T --> P1
    DB -. "earlier facts,<br/>as the levels in the room" .-> LK
    RUN --> I
    NEW --> KB
    AUTO --> EV
    WAIT -- "approved" --> EV
    KB --> RLS --> ASK
    EV --> RLS
    KB -- "catalog: login ao_catalog<br/>director level, no quotes" --> AO
    RLS -- "chat: the signed-in<br/>person's own login" --> UIAO
```

## How it works

### 1. Extraction (`poc/extract.py`)

Extraction reads one transcript and the database. It never reads earlier run files. Each document must be ingested before the next one is extracted.

1. **Project.** The header's Teams channel is looked up in `kb.projects`. If there's no channel or no match, the project name is compared with project names and aliases (`pg_trgm` similarity). An unknown name becomes a new project at ingest.
2. **Pass 1: the transcript alone.** Sonnet 5.5 gets the instructions, the people directory, the project names and the whole transcript, and nothing from earlier meetings. It returns, through a fixed tool schema:

   | List | What one item holds | Example from D5 |
   |---|---|---|
   | `decisions` | one subject each: summary, `decided` or `proposed`, proposer, quote | "Pilot goes from 10 to 20 dealers" |
   | `action_items` | owner, task, due date, quote | Ana: Bedrock guardrails, 2026-07-01 |
   | `risks` | description, severity, raised by, mitigation, quote | Ana: cost per conversation, medium |
   | `references` | a statement acting on something earlier: a verb, what it's about, the new fact it comes from, `vague`, quote | `replaces` "the agreed pilot of ten dealers", from the 20-dealer decision |
   | `segments` | timestamp where an agenda topic starts, title | `00:01:55` "What changed" |

   Because this model never sees an earlier fact, a summary can't repeat something the audience isn't cleared for.
3. **Candidates from Postgres.** Each reference, and each new decision, is embedded (Cohere embed v4). The script then queries as **one service login per level present in the meeting** (`svc_director`, `svc_senior_director`, `svc_vp`, `svc_ceo`; none has attendance of its own). Since you see a meeting when someone at your level attended, a level's login sees exactly what any attendee at that level sees, so D5 (Luis, Ana, Tomás) needs two logins, and a 20-person meeting needs at most four. Each login keeps one connection for the document. It asks for the closest current facts in the same project (`pgvector`), and row-level security filters each answer. The union, top 5, is the candidate list, so nothing outside what someone in the room could see is ever a candidate. An attendee whose level changed since an earlier meeting is also looked up as their own login, because they still see that meeting through their own attendance.
4. **Pass 2: match by id.** A small call sees each reference with its candidates and returns ids only: which candidates it acts on, whether it's confident, and which current decisions a new decision contradicts without saying so.
5. **Gates in code.** Quotes must appear exactly in the transcript (position stored), people must be in the directory, dates must be real, verbs must fit the kind of fact, and pass-2 ids must come from that item's candidate list. A failing item goes back to the model once, then is dropped and listed under `rejected`. References with no match go to `unmatched_references`.
6. **Saved output.** `extraction/runs/RUN/D#.json` (facts, changes with flags, provenance: model, prompt hash, git commit, transcript hash) and `raw.jsonl` (every model call).

**Verbs** and their effect on the earlier fact: `approves` (proposal → approved), `replaces` (→ superseded), `reaffirms` (none), `rejects` (decision → withdrawn, task → dropped), `defers` (→ deferred), `continues` (none), `resolves` (risk → closed), `completes` (task → done), `reschedules` (due date), `reassigns` (owner).

### 2. Ingestion (`poc/ingest.py`) and review (`poc/review_app.py`)

Ingestion writes one document as the insert-only login `ingest_writer`, in one transaction. Its only Bedrock call is the batch of fact embeddings.

1. **The meeting.** One row in `meetings` (with project and channel), one per invitee in `attendance` (with their level), the whole transcript in `documents`, and search `chunks` cut on speaker turns along the model's segments.
2. **New facts** go into `decisions`, `action_items` and `risks`, each with its quote and position, project, embedding, run id and `provenance = llm_extracted`.
3. **Each change to an earlier fact becomes a card.** A card is visible to people who can see both the meeting and the earlier fact.
   - **Not flagged:** applied at once as rows in `fact_events` (status, due date, owner) and `fact_links`, with `provenance = auto_rule`. The card shows in the review page's **Applied automatically** tab.
   - **Flagged** (`vague`, `unsure_match`, `conflict`, or `changed_later` when a later meeting already changed the fact): nothing is written. It waits under **Waiting for you**.
4. **Review** runs as the reviewer's own Postgres login (Luis, Elena or Karen).
   - **Approve** writes the rows with `provenance = reviewer`. **Keep both** (for `replaces`) and **Reject** write nothing; the name and note are kept.
   - **Undo** (on an automatic or approved change) calls `review.undo_card`, which sets `revoked_at` and `revoked_by` on the card's rows. Nothing is deleted, and the views ignore revoked rows.

   Postgres stops a reviewer from editing what a card writes, signing as someone else, answering a card twice, or touching a card about a meeting or fact they can't see.

### 3. Tables and access (`db/`, `poc/db_setup.sh`)

`./poc/db_setup.sh` starts Postgres 17 with pgvector in Finch (port 55432 on localhost) and runs five SQL files:

| File | Creates |
|---|---|
| `00_roles.sql` | Logins: one per person (`u_p1`…`u_p10`, no `u_p3`), one per level (`svc_director`, `svc_senior_director`, `svc_vp`, `svc_ceo`; no attendance; extraction's lookups and tests), `ingest_writer`, `ao_catalog`, and the owner role. Passwords come from `.env`, generated on first run. |
| `01_schema.sql` | `levels`, `people`, `projects`, `meetings`, `attendance`, `documents`, `chunks`, `runs`, `decisions`, `action_items`, `risks`, `fact_events`, `fact_links`, `review.runs`, `review.cards`. |
| `02_access.sql` | The access rule (`kb.can_see_meeting`: you or someone at your level attended), row-level security on every table, both-ends rules for changes, links and cards, `review.undo_card`, the `*_current` views (with `is_current`), the history views, `decision_threads`, and grants: no login can delete; `ao_catalog` gets only structural columns. |
| `03_people.sql` | The nine people and their levels, standing in for an HR directory. |
| `04_catalog.sql` | Descriptions of every table and column Auto-Ontology catalogs. A comment ending in "Joins kb.table.column." declares a join. |

**Measures.** `kb.measures` lists the quantities leaders ask about (pilot dealers, launch date, year-one cost, budget cap, …). A decision that fixes one stores the value in `measure`, `amount` and `on_date`, checked in code against the list. So "how many dealers?" is a column read, and a same-measure, different-value decision is flagged as a conflict by a rule, not by the model.

**Threads.** `kb.decision_threads` follows visible `approves` and `replaces` links back to the earliest decision, so the D1 proposal, the D4 decision and the D5 decision share one `thread_id` for Luis. For Ana, who can't see D4, the D1 proposal and the D5 decision form the thread.

**Tests**, all on throwaway databases: `uv run python poc/test_db.py` (66 access checks on the D1–D5 story), `poc/test_pipeline.py` (ingest, auto-approval, flags and candidate visibility, with fake embeddings), `poc/test_extract.py` (the gates, no database or model).

### 4. How Auto-Ontology connects (`ao/`)

Auto-Ontology builds a description of what our tables mean and how they join. It never reads transcripts.

1. **Running it.** `./ao/up.sh` starts it in Finch from the git submodule `ao/auto-ontology` (upstream commit c4495670; its code is not edited, see step 5). That brings up its backend, catalog ingestion service, web UI, its own Postgres, and a LiteLLM proxy that sends its model calls to Bedrock (GPT-6.1 Terra, GPT-5.6 Terra, Cohere embed and rerank). Everything listens only on localhost.
2. **The catalog connection.** It catalogs our database with the `ao_catalog` login. That login is director level with no attendance, so it sees the meetings a director attended (D1 and D5), and only structural columns: never quotes, transcript text, chunks or embeddings.
3. **Catalog ingest** (at startup, daily, or `task ao:refresh`): lists the tables and views it can see (reference tables, projects, the `*_current` views, the change history views, `decision_threads`), profiles the columns, samples values, and embeds them. A wrapper hook (`ao/wrapper/catalog_hints.py`) adds our descriptions from `db/04_catalog.sql` and the joins: real foreign keys from `pg_constraint` (upstream reads `information_schema`, which hides them from `ao_catalog`) plus the joins declared in view column comments.
4. **Compile** (`task ao:refresh`, or `task ao:rebuild` from scratch): the model names a business term for each table ("Current Decision", "Decision Change", "Leadership Meeting", …), writes descriptions, maps columns, and turns the joins into the join paths chat uses. The hook keeps declared joins that look empty to `ao_catalog` (most changes happen in meetings no director attended).
5. **Chat runs as the person asking.** Its chat writes SQL from the catalog, then runs it as the signed-in person's own Postgres login (Karen → `u_p1`, Ana → `u_p8`), so our row-level security decides every answer, the same rule `demo_questions.py` shows. A small startup wrapper in `ao/wrapper/` does this without editing Auto-Ontology's files. It reuses the hook Auto-Ontology has for running Databricks queries as the signed-in user, maps the account's email to a login, opens that login read-only, and refuses any account with no mapping (including the admin). The backend port 3001 is not published, so only the signed-in UI can reach it.
6. **What you see in its UI** (http://localhost:3000): the terms, their columns and joins, and the chat. Sign in at http://localhost:3000 (not 127.0.0.1, which the sign-in rejects as "Invalid origin") as a person with `ao/.users.env` (created by `./ao/add_users.sh`: Karen, Elena, Luis, Ana); the admin login in `ao/.env` can manage the ontology but not chat.

The catalog stays at director level on purpose. Tables, columns and joins are the same for everyone, and the catalog's sample values are shown to every user and given to the model, so a catalog that saw more meetings would leak.


## Scalability

What holds up as meetings grow:

- **Extraction cost is flat.** Pass 1 sees one transcript. Pass 2 sees about 5 candidates per reference, found by an indexed vector search. History no longer goes into the prompt.
- **Postgres is fine** at thousands of meetings and tens of thousands of facts. Writes are append-only and per meeting.
- **Auto-Ontology scales with the number of tables**, not meetings.
- **Review load is only the flagged changes.** Clear ones are applied and can be undone.

What needs work:

1. **Auto-approval accuracy is the new limit.** Errors no longer pile up as cards; they become wrong facts until someone undoes them. The audit tab needs regular spot-checks, weighted toward `replaces` and `rejects`, and link accuracy needs measuring against a labelled set before relying on it.
2. **Access checks are per row.** Every row read checks attendance. Indexes on attendance exist; load-test before large volumes. The rule is "you or your level attended"; departments or deal teams would need a new policy.
3. **Teams metadata.** Projects rely on channels. Meetings outside a channel fall back to name similarity, and one channel can hold several projects. Transcript access for private-channel meetings needs to be confirmed with the Teams admin.
4. **Auto-Ontology's chat trusts its own sign-in.** Answers are per person, but all person logins share one password in this PoC, its admins can read stored conversations, and chat answers carry no quotes.
5. **Real transcripts are messier.** Speech-to-text errors will make exact-quote matching fail more often. These transcripts were written by an LLM, so accuracy here is likely optimistic.
6. **It runs on one laptop**, with SSO credentials that expire about every 8 hours (`task creds`).

## Running with Docker Desktop instead of Finch (Windows)

The scripts call `finch`. If the Finch VM won't start (on one corporate laptop `finch vm init` created the WSL distro but never finished provisioning, so `finch version` failed with `Permission denied (publickey)`), Docker Desktop runs the same compose files. Nothing in the repo is changed; a `finch` wrapper forwards to `docker`.

**Needs:** Docker Desktop running (`docker version` shows a Server), Git for Windows (use **Git Bash**, not the `bash.exe` on PATH, which is the WSL launcher), `uv`, the AWS CLI, and `aws sso login` for the `gdsdev` profile.

1. **Make a `finch` wrapper** outside the repo (PowerShell, once):

   ```powershell
   New-Item -ItemType Directory -Force "$env:TEMP\finch-shim" | Out-Null
   Set-Content -NoNewline "$env:TEMP\finch-shim\finch" "#!/usr/bin/env bash`nexec docker `"`$@`"`n"
   ```

   In Git Bash, put it first on PATH for each session: `export PATH="$(cygpath "$TEMP")/finch-shim:$PATH"`.

2. **Trust the corporate CA for image builds.** `ao/up.sh` copies certificates from `/usr/local/share/ca-certificates`, which Windows doesn't have, and the Dockerfile's `cat …/*.crt` then fails. Export the root CA your proxy uses (here Zscaler) into the two git-ignored folders (PowerShell):

   ```powershell
   $c = Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -like '*Zscaler Root CA*' | Select-Object -First 1
   $pem = "-----BEGIN CERTIFICATE-----`n" + [Convert]::ToBase64String($c.RawData, 'InsertLineBreaks').Replace("`r`n","`n") + "`n-----END CERTIFICATE-----`n"
   foreach ($d in "ao\auto-ontology\.corp-ca", "ao\auto-ontology\frontend\.corp-ca") {
     New-Item -ItemType Directory -Force $d | Out-Null; [IO.File]::WriteAllText("$d\zscaler-root.crt", $pem)
   }
   ```

3. **Fix line endings of one script.** With `core.autocrlf=true`, the submodule's `frontend/prisma/migrate.sh` is checked out with CRLF and `frontend-migrate` fails (`: not found`, `set: Illegal option -`). Convert it to LF. `git diff` stays empty.

   ```powershell
   $f = (Resolve-Path "ao\auto-ontology\frontend\prisma\migrate.sh").Path
   [IO.File]::WriteAllText($f, [IO.File]::ReadAllText($f).Replace("`r`n","`n"), (New-Object Text.UTF8Encoding $false))
   ```

4. **Start everything** in Git Bash, with the wrapper on PATH:

   ```bash
   aws sso login --profile gdsdev      # browser opens
   ./poc/db_setup.sh                   # facts database, 127.0.0.1:55432
   ./ao/up.sh                          # builds two images, then starts Auto-Ontology; UI on http://localhost:3000
   ./ao/add_users.sh                   # sign-in accounts; passwords go to ao/.users.env
   ```

   The first `up.sh` takes several minutes (image builds and pulls). Re-running it is safe.

5. **Load the chat prompt and compile** (the `ao:prompt` and `ao:refresh` tasks, as plain `docker` commands, PowerShell):

   ```powershell
   Get-Content ao\custom_prompt.md -Raw | docker exec -i ao-backend python -c "import sys, psycopg; from auto_ontology.infra.postgres import get_postgres_connection_string as cs; text = sys.stdin.read(); c = psycopg.connect(cs()); c.execute('INSERT INTO frontend.prompts (id, content) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET content = EXCLUDED.content', ('4c0a5e1e-0000-4000-8000-00000000c0de', text)); c.commit()"
   docker exec ao-backend python -m auto_ontology.semantic --database-name leadership
   ```

   After editing `db/04_catalog.sql`, or after a compile that ran with expired credentials, rebuild instead (`ao:rebuild`): run `delete_all_data('leadership')` and `run_ingest` as in `Taskfile.yml`, then the compile line above.

6. **Load documents and refresh Auto-Ontology** (PowerShell, repo root). `extract.py` and `ingest.py` run on the host with `uv` and connect to `127.0.0.1:55432`, so they behave the same under Finch or Docker. Do documents in order (D1, then D2, ...): extraction reads the earlier ones from Postgres.

   ```powershell
   # Extract one document (2 Sonnet calls on Bedrock, gdsdev). Skip if extraction/runs/demo/D1.json is current.
   uv run python poc/extract.py --run demo --docs D1
   # Load it into Postgres (one Bedrock call for embeddings)
   uv run python poc/ingest.py --run demo --docs D1
   # Re-catalog, then recompile Auto-Ontology (ao:refresh)
   docker exec ao-ingestion python -c "from auto_ontology.connectors.registry import get_connectors; from auto_ontology.ingestion_service.ingest import run_ingest; [run_ingest(c) for c in get_connectors()]; print('catalog refreshed')"
   docker exec ao-backend python -m auto_ontology.semantic --database-name leadership
   ```

   Check what is loaded (`task status`):

   ```powershell
   docker exec leadership-pg psql -X -At -U postgres -d leadership -c "select doc_id, count(*) from kb.chunks group by 1 order by 1"
   docker ps -a --format "table {{.Names}}\t{{.Status}}"
   ```

   Stop everything, keeping data and accounts (`task down`; the `docker compose` form was not run, only derived from the Taskfile). In Git Bash, from the repo root:

   ```bash
   export AO_SRC="$PWD/ao/auto-ontology"
   docker compose -f ao/compose.yaml --env-file ao/.env stop
   docker compose -f db/compose.yaml --env-file .env stop
   ```

**Things to know**

- **After a reboot or a Docker Desktop restart, start the facts database again:** `docker start leadership-pg`. Its restart policy is `no`, while the Auto-Ontology containers restart by themselves. Until you do, catalog ingest fails with `failed to resolve host 'leadership-pg'`. The data is kept in the `db_leadership-pgdata` volume.
- **Old extraction files can break ingest.** A file written by an older version of `extract.py` fails with `KeyError: 'project'` in `ingest.py`. Re-run `extract.py` for that document; nothing is written to the database when ingest fails, because it runs in one transaction.
- **Data lives in Docker's volumes.** Switching back to Finch later starts with an empty `leadership` database. The extraction files stay on disk, so re-run `ingest.py`.

- **AWS credentials expire (about 8 hours).** Calls then fail with `403` and "security token … expired" in `docker logs ao-litellm`. Run `aws sso login --profile gdsdev`, then `./ao/up.sh --creds` in Git Bash.
- **A compile that ran during an expired-credentials window leaves tables half-processed.** The next compile only handles the rest. Use the rebuild above.
- **Ports.** The stack uses 55432 (facts DB), 55433 (Auto-Ontology's Postgres), 3000, 3002, 4000 and 5050 (optional pgAdmin), all on 127.0.0.1. A local Windows Postgres on 5432 doesn't conflict.
- **Compile warnings.** A few `FkHitSelection` validation errors appear while resolving semantic FK edges ("none of the candidates matches"). The compile still finishes.
- **Not tested with Docker:** the `task` commands (the Taskfile uses bash features such as `grep` and `||`). Use the commands above, or run `task` from Git Bash with the wrapper on PATH.
- **Checked on one run:** catalog ingest found 15 tables and 93 columns, and the compile finished with 15 tables and 26 semantic FK edges, with every Bedrock call returning 200. The sign-in and chat flows in the UI were not verified.

## Short commands

`Taskfile.yml` wraps the steps below ([go-task](https://taskfile.dev); `task --list` shows them all).

| Command | What it does |
|---|---|
| `task up` / `task down` | Start, or remove, every container (`down` frees the ports). Data, accounts and images are kept. |
| `task creds` | Refresh the AWS SSO credentials (about every 8 hours). |
| `task status` | Running containers, loaded documents, pending review cards. |
| `task load DOCS=D1,D2` | Extract, then ingest, each document in order. Extraction reads the earlier documents from Postgres, so order matters. Skips work already done. |
| `task extract DOCS=D2` / `task ingest DOCS=D2` | The two halves on their own. |
| `task review` | Review page: flagged changes, and an audit tab of automatic ones with Undo. |
| `task ask AS=P1` / `task compare` | Demo questions as one person, or as one person per level. |
| `task snapshot NAME=before` / `task diff` | Save every level's answers, then show what changed between two saves. |
| `task ao:refresh` | Re-catalog and recompile Auto-Ontology after ingesting. |
| `task ao:prompt` | Load `ao/custom_prompt.md` (how to filter by project and build timelines) into Auto-Ontology's chat prompt. `ao:rebuild` runs it too. |
| `task ao:rebuild` | Rebuild the ontology from scratch, after editing `db/04_catalog.sql` or a compile that ran while credentials were expired. |
| `task reset` | Wipe the facts database back to the people (asks first). |
| `task test` | The access tests (`poc/test_db.py`) on a throwaway database. |
| `task ao:users` | Create Auto-Ontology sign-in accounts (default Karen, Elena, Luis, Ana). Passwords go to `ao/.users.env`. |
| `task ao:logins` | Which Postgres login each recent chat question ran as. |
| `task ao:pgadmin` | Optional pgAdmin web view of both databases on http://127.0.0.1:5050 (sign-in in `ao/.env`). `STOP=1` stops it. |


### Demo 1: what each person knows (D1 to D4)

Step-by-step script with what to say and the Auto-Ontology questions to ask: `docs/demo-script.md`.

```bash
task creds           # if AWS SSO has expired
task demo:upto4      # wipe, extract+ingest D1-D4 in order, refresh Auto-Ontology, compare four people
```

| Person | Sees | So "how many dealers?" | "What is the year-one cost?" |
|---|---|---|---|
| Ana (director) | D1 | 10, only a proposal | not in her meetings |
| Luis (senior director) | D1, D2, D4 | 10, decided in D4 (approving his D1 proposal) | $1.2M working budget |
| Elena (VP) | D2, D3, D4 | 10, decided in D4 | $1.2M budget, and the CEO's $1.5M cap |
| Karen (CEO) | D3 | 10, decided in D3 (from Elena's readout) | $1.5M cap |

In the Auto-Ontology UI, sign in as Karen and as Ana (passwords in `ao/.users.env`) and ask the same question.

### Demo 2: what one new meeting changes (D5)

```bash
task demo:d5             # save everyone's answers, extract + ingest D5, refresh Auto-Ontology
task review              # sign in as Luis: check flagged cards and the automatic ones
task snapshot NAME=after
task diff                # per person: what changed
```

D5's audience is directors and senior directors. Ana and Luis see 20 dealers, July 15 and $1.45M. Luis also sees them replace the D4 decisions. Elena and Karen see no change: nobody at their level was in D5. Their picture updates only when someone takes D5's news into one of their meetings.

## Run it yourself, one document at a time

After a fresh setup (or `task reset`), the database holds only the nine people, and Auto-Ontology's catalog is empty.

```bash
git submodule update --init          # once, if you cloned without --recurse-submodules
uv sync                              # once
./poc/db_setup.sh                    # start the facts database (add --recreate to wipe it)
./ao/up.sh                           # start Auto-Ontology (first build ~9 min); task creds every ~8 h
./ao/add_users.sh                    # once: sign-in accounts for Karen, Elena, Luis, Ana
uv run python poc/check_corpus.py    # check the transcripts' format and what each audience may know
```

Then, for each document in order (D1, D2, … D5):

```bash
# 1. Extract (two Sonnet 5.5 calls; reads earlier facts from Postgres as the attendees)
uv run python poc/extract.py --run demo --docs D1
python3 -m json.tool extraction/runs/demo/D1.json | less

# 2. Ingest (clear changes applied, flagged ones wait)
uv run python poc/ingest.py --run demo --docs D1
task status

# 3. Review flagged cards, or spot-check automatic ones
uv run python poc/review_app.py      # http://127.0.0.1:8765

# 4. Ask as a person
uv run python poc/demo_questions.py --as P8    # Ana; also P7 Luis, P4 Elena, P1 Karen

# 5. Refresh Auto-Ontology, then ask in its UI as different people
task ao:refresh
```

Only D1 and D5 change what Auto-Ontology's catalog can see (it's director level). Always ingest a document before extracting the next one.
