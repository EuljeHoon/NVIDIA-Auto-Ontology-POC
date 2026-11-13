# Leadership meeting PoC: transcripts to facts, with clearance levels

## What this is

Leaders ask questions like "how many dealers are in the pilot?" or "what are Luis's open tasks?". This PoC answers them from meeting transcripts, under four rules:

- **Cite the source.** Every fact keeps the verbatim quote it came from, with speaker, meeting and time.
- **Be complete.** Facts are database rows, so "all decisions about X" is a query, not a text search.
- **Respect clearance.** Each person sees only what their level, or their attendance, allows. Postgres enforces this; the LLM is never trusted with it.
- **Follow change over time.** When a later meeting changes, withdraws or completes something, that is added as a new event. Nothing is overwritten, so you can see what changed and when.

Everything is fictional. `PROVENANCE.md` explains what is synthetic and what is generated.

## Scenario: Service.AI, from idea to implementation

Service.AI is an assistant that answers Bobcat dealer technicians' repair questions from service manuals. Five short meetings (about 10 minutes each) follow it up and down the hierarchy. The levels are nested: **director < senior director < VP < CEO**. Details and the expected facts are in `docs/scenario.md`.

| Doc | Date | Level | Who | What happens |
|---|---|---|---|---|
| D1 | Feb 10 | director | Luis (senior director), Ana, Tomás | The idea. Proposals only: build Service.AI, a 10-dealer pilot, build on Bedrock, voice input. |
| D2 | Feb 24 | senior director | Elena (VP), Luis, David | The pitch: faster diagnosis, warranty savings, fewer support calls. Elena sponsors it. |
| D3 | Mar 10 | CEO | Karen (CEO), Marcus (CFO, VP level; sees D3 because he attended), Elena | The money: a year-one budget cap, don't buy the vendor tool, an ROI check after launch. |
| D4 | Mar 17 | VP | Elena, Luis | The approval comes back down: 10 dealers, June 1, Bedrock, a $1.2M working budget. |
| D5 | Jun 16 | director | Luis, Ana, Tomás | Three months later: 20 dealers, launch moves to July 15, cost rises to $1.45M, voice input dropped. |

Each transcript has a header written by the uploader (title, date, level, project, attendees from the invite), then timestamped speaker turns.

## Architecture

```mermaid
flowchart TB
    T["Transcript D#<br/>header: level, project, attendees<br/>+ timestamped speaker turns"]

    subgraph S1["1. Extraction: poc/extract.py"]
        direction TB
        CTX["Earlier facts from the same run<br/>(open ones, at or below this level)"]
        M["Claude Sonnet 5.5 on Bedrock<br/>reads the WHOLE transcript once"]
        UP["One small extra call per higher level<br/>(only changes/links to that level's facts)"]
        G{"Quote gate in code<br/>exact quote? known person?<br/>real date? real fact id?"}
        RUN["extraction/runs/RUN/D#.json"]
        CTX --> M --> UP --> G
        G -- "fails: retry once, then drop" --> M
        G -- "passes" --> RUN
    end

    subgraph S2["2. Ingestion: poc/ingest.py"]
        direction TB
        I["login ingest_writer<br/>one transaction per meeting"]
        NEW["New facts → tables directly"]
        CARD["Changes to earlier facts<br/>→ review cards (not written yet)"]
        UI{"poc/review_app.py<br/>a person approves or rejects"}
        I --> NEW
        I --> CARD --> UI
    end

    subgraph DB["Facts Postgres: leadership-pg"]
        direction TB
        KB["meetings, attendance, documents, chunks,<br/>decisions, action_items, risks, topics"]
        EV["fact_events, fact_links<br/>(append-only history)"]
        RLS{{"Row-level security:<br/>your level OR you attended"}}
    end

    subgraph S3["3. Auto-Ontology: ao/"]
        direction TB
        AO["Auto-Ontology (submodule)<br/>catalog + compile"]
        LL["LiteLLM → Bedrock<br/>GPT-6.1 / 5.6 Terra, Cohere"]
        UIAO["Its UI on :3000<br/>terms, joins, chat"]
        AO --> LL
        AO --> UIAO
    end

    ASK["poc/demo_questions.py --as P#<br/>answers as that person's login"]

    T --> M
    RUN --> I
    NEW --> KB
    UI -- "approved" --> EV
    KB --> RLS --> ASK
    EV --> RLS
    KB -- "catalog: login ao_catalog<br/>director rows only,<br/>no quotes or transcripts" --> AO
    RLS -- "chat: the signed-in<br/>person's own login" --> UIAO
```

## How it works

### 1. Reading the transcript and Sonnet 5.5's output (`poc/extract.py`)

1. **Read the file.** The header gives the meeting's level, date and attendees. The body is kept whole. It is never split for the model, so nothing is cut mid-conversation.
2. **Collect earlier context.** The script reads the earlier documents' results from the same run folder. It keeps facts that are still open (not done, replaced or withdrawn) and at or below this meeting's level. Each becomes one line, for example `D1-A2 [action_item, Feb 10, open] Ana Costa: rough year-one cost estimate (due 2026-02-20)`.
3. **Main call.** Sonnet 5.5 gets the instructions, the list of valid names, the known topics, the earlier facts and the whole transcript. It must answer through a tool with a fixed structure, so the output is always JSON with these lists:

   | List | What one item holds | Example from D5 |
   |---|---|---|
   | `decisions` | summary, `decided` or `proposed`, proposer, topic, quote | "Pilot expands from 10 to 20 dealers" |
   | `action_items` | owner, task, due date, topic, quote | Ana: Bedrock guardrails, 2026-07-01 |
   | `risks` | description, severity, raised by, mitigation, quote | Ana: usage cost per conversation, medium |
   | `changes` | earlier fact id, what changes (status or due date), reason, quote | `D1-DE4` status → `scrapped` (voice input) |
   | `links` | new fact, relation (`revises`, `adopts`, `confirms`, `follows_up`), earlier fact, quote | new 20-dealer decision *revises* `D1-DE2` |
   | `segments` | timestamp where an agenda topic starts, title | `00:01:55` "What changed" |

   Every item's quote must be copied exactly from one speaker turn.
4. **Higher-level passes.** If there are open facts at levels above this meeting, one small call per such level sees only those facts and returns only changes and links touching them. Their results are stamped at that higher level. For example, D5 is director level, but its 20-dealer decision also replaces the VP-level D4 approval. That link is found in the VP pass and stamped VP, so a director never sees the VP fact through it.
5. **Quote gate.** Code, not the model, checks:
   - every quote appears exactly in the transcript; its character position is stored
   - owners and proposers are in the directory, and dates are real `YYYY-MM-DD` values
   - every change or link points to a fact that exists, and the change makes sense for it (a task can be "done", not "revised")

   A failed item goes back to the model once, with the error. If it still fails, it's dropped and listed under `rejected`. An item the model leaves out of its retry is dropped without being listed; `raw.jsonl` still has both answers.
6. **Rules in code.** If a decision revises or adopts an earlier one, the earlier one also gets the status `revised`. Each change takes the strictest level of everything it touches.
7. **Saved output.** `extraction/runs/RUN/D#.json` holds the facts, changes, links, segments and rejected items, plus provenance (model, prompt hash, git commit, transcript hash). Every raw model call is in `raw.jsonl`.

### 2. Ingestion (`poc/ingest.py`) and review (`poc/review_app.py`)

Ingestion makes no model calls. It loads one saved document into Postgres as the insert-only login `ingest_writer`, in a single transaction.

1. **The meeting.** One row in `meetings`, one row per invitee in `attendance`, the whole transcript in `documents`, and search `chunks`. Chunks follow the model's segments, start and end on speaker turns, overlap by one turn, and record their character range.
2. **New facts go straight in** as rows in `decisions`, `action_items` and `risks`. Each row keeps its quote and position, its level, the run id and `provenance = llm_extracted`. A new topic name creates a row in `topics`.
3. **Changes to earlier facts become review cards**, not table changes. A card holds a plain-sentence headline, the new quote and the earlier quote side by side, the model's reason, who can see the card, and the exact rows it would write.
4. **A person reviews the card** in the browser, as their own Postgres login, so they only see cards they're cleared for.
   - **Approve:** writes one row to `fact_events` (status or due date) or `fact_links`, with `provenance = reviewer`. The original fact row is never edited. The `*_current` views show the newest change.
   - **Keep both as separate decisions:** nothing is linked; both stay active.
   - **Reject:** nothing is written; the reviewer's name and note are kept.

   Postgres stops a reviewer from editing what a card writes, signing as someone else, or answering a card twice.

`--baseline` approves a document's cards automatically as `baseline-setup`. It exists only to load history quickly; those rows keep `provenance = llm_extracted`.

### 3. How the tables are created (`db/`, `poc/db_setup.sh`)

`./poc/db_setup.sh` starts Postgres 17 with pgvector in Finch (port 55432 on localhost) and runs five SQL files in order:

| File | Creates |
|---|---|
| `00_roles.sql` | Logins: one per person (`u_p1`…`u_p10`, no `u_p3`), `svc_director` (a director-level login with no attendance, for the access tests), `ingest_writer`, `ao_catalog`, and the owner role that owns every table. Passwords come from `.env`, generated on first run. |
| `01_schema.sql` | Tables: `levels`, `people`, `meetings`, `attendance`, `documents`, `chunks`, `topics`, `runs`, `decisions`, `action_items`, `risks`, `fact_events`, `fact_links`, plus `review.runs` and `review.cards`. Every fact row has a quote, a level, a run id and a provenance. |
| `02_access.sql` | The access rule as one function: a row is visible if its level is at or below yours, or you attended its meeting (up to that meeting's level). Row-level security on every table, the `*_current` views, the change history views (`decision_changes`, `action_item_changes`, `risk_changes`, `fact_relations`, without quotes), and grants: no login can delete; `ao_catalog` gets only structural columns. |
| `03_people.sql` | The nine people and their levels, standing in for an HR directory. Karen is the only CEO. |
| `04_catalog.sql` | Descriptions of every table and column Auto-Ontology catalogs, as `COMMENT ON`. A comment ending in "Joins kb.table.column." declares a join, because views have no foreign keys. |

`./poc/db_setup.sh --recreate` drops the database and rebuilds it empty, with only the people loaded. `uv run python poc/test_db.py` runs 44 access tests on a throwaway copy. `uv run python poc/test_extract.py` tests the quote gate, with no model or database calls.

### 4. How Auto-Ontology connects (`ao/`)

Auto-Ontology builds a description of what our tables mean and how they join. It never reads transcripts.

1. **Running it.** `./ao/up.sh` starts it in Finch from the git submodule `ao/auto-ontology` (upstream commit c4495670; its code is not edited, see step 5). That brings up its backend, catalog ingestion service, web UI, its own Postgres, and a LiteLLM proxy that sends its model calls to Bedrock (GPT-6.1 Terra, GPT-5.6 Terra, Cohere embed and rerank). Everything listens only on localhost.
2. **The catalog connection.** It catalogs our database with the `ao_catalog` login. That login sees only director-level rows and only structural columns, never quotes, transcript text or chunks. Higher-level facts are invisible to it by design.
3. **Catalog ingest** (at startup, daily, or `task ao:refresh`): lists the 13 tables and views it can see (reference tables, the `*_current` views, the change history views), profiles the columns, samples values, and embeds them. A wrapper hook (`ao/wrapper/catalog_hints.py`) adds our descriptions from `db/04_catalog.sql` and the joins: real foreign keys from `pg_constraint` (upstream reads `information_schema`, which hides them from `ao_catalog`) plus the joins declared in view column comments.
4. **Compile** (`task ao:refresh`, or `task ao:rebuild` from scratch): the model names a business term for each table ("Current Decision", "Decision Change", "Leadership Meeting", …), writes descriptions, maps columns, and turns the joins into the join paths chat uses. The hook keeps declared joins that look empty to `ao_catalog` (most changes are above director level).
5. **Chat runs as the person asking.** Its chat writes SQL from the catalog, then runs it as the signed-in person's own Postgres login (Karen → `u_p1`, Ana → `u_p8`), so our row-level security decides every answer, the same rule `demo_questions.py` shows. A small startup wrapper in `ao/wrapper/` does this without editing Auto-Ontology's files. It reuses the hook Auto-Ontology has for running Databricks queries as the signed-in user, maps the account's email to a login, opens that login read-only, and refuses any account with no mapping (including the admin). The backend port 3001 is not published, so only the signed-in UI can reach it.
6. **What you see in its UI** (http://localhost:3000): the terms, their columns and joins, and the chat. Sign in as a person with `ao/.users.env` (created by `./ao/add_users.sh`: Karen, Elena, Luis, Ana); the admin login in `ao/.env` can manage the ontology but not chat.

The catalog stays at director level on purpose. Tables, columns and joins are the same at every level, and the catalog's sample values are shown to every user and given to the model, so a higher-level catalog would leak.

## Scalability: an honest review

What holds up as the number of meetings grows:

- **Postgres is fine.** Thousands of meetings and tens of thousands of facts are small for Postgres. Inserts are append-only and per meeting.
- **Auto-Ontology scales with the number of tables, not meetings.** Its compile cost stays about the same whether there are 5 meetings or 5,000.
- **Ingestion makes no model calls**, so its cost is flat.

What breaks or needs work:

1. **Extraction context grows with history. This is the biggest problem.** Each new meeting's prompt includes every still-open earlier fact. With hundreds of meetings that becomes thousands of lines per call: slower, more expensive, and worse at picking the right fact. The fix we agreed on, **not built yet**: pass 1 reads only the new transcript and extracts its facts plus references to earlier work; a lookup in Postgres (by project, owner and embedding similarity) finds the few earlier facts each reference could mean; pass 2 is one small call that matches them. Cost per meeting then stays flat.
2. **Extraction reads earlier results from files, not the database.** A reviewer's reject or "keep separate" doesn't affect the next extraction. The two-pass fix would read reviewed state from Postgres instead.
3. **People are the bottleneck.** A busy meeting produces 10–15 review cards. Links are the least accurate output (about half correct in earlier runs), so many cards are noise. At scale this needs better precision, card batching, or auto-approval of low-risk cards (a task reported done by its owner, for example).
4. **Topics are free text.** Every model run can invent new topic names, so topics multiply and "everything about X" gets weaker. They need a fixed list or a merge step.
5. **Access rules are per row.** The visibility check runs for every row read. It is fine at this size. With much more data it needs indexes on attendance and fact ids, and it should be load-tested. It also only supports nested levels; departments or deal teams would need a new policy.
6. **Search is keyword only.** Chunks have no embeddings yet.
7. **Auto-Ontology's chat trusts its own sign-in.** Answers are per person, but Auto-Ontology decides who you are, all person logins share one password in this PoC, its admins can read stored conversations, and chat answers carry no verbatim quotes (the catalog has no quote columns). The wrapper depends on two upstream function names; it stops the backend if they disappear, and the log line `chat SQL for … runs as Postgres login …` confirms it on each question.
8. **Real transcripts are messier.** Speech-to-text errors and wrong speaker labels will make exact-quote matching fail more often. The transcripts here were written by an LLM, so current accuracy is likely optimistic.
9. **It runs on one laptop.** Finch, local ports and SSO credentials that expire about every 8 hours (`./ao/up.sh --creds`). A shared deployment needs a server, real sign-in for the review page, and managed credentials.

## Short commands

`Taskfile.yml` wraps the steps below ([go-task](https://taskfile.dev); `task --list` shows them all).

| Command | What it does |
|---|---|
| `task up` / `task down` | Start or stop every container. Data and accounts are kept. |
| `task creds` | Refresh the AWS SSO credentials (about every 8 hours). |
| `task status` | Running containers, loaded documents, pending review cards. |
| `task load DOCS=D2` | Extract, then ingest, one document at a time. Skips work already done. `BASELINE=1` auto-approves the review cards. |
| `task extract DOCS=D2` / `task ingest DOCS=D2` | The two halves on their own. |
| `task review` | Review page. |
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

### Demo 1: answers differ by level (D1 to D4)

```bash
task demo:upto4      # wipe, load D1-D4 with cards auto-approved, refresh Auto-Ontology, compare
```

With D1-D4 loaded, each person sees:

| Person | Level | Sees | Why |
|---|---|---|---|
| Ana (P8) | director | D1 | her level; she attended only D1 |
| Luis (P7) | senior director | D1, D2, D4 | D2 by level, D4 because he attended it |
| David (P5) | VP | D1, D2, D4 | his level; not D3 (CEO), which he didn't attend |
| Elena (P4) | VP | D1-D4 | D3 because she attended it |
| Karen (P1) | CEO | D1-D4 | her level |

So "What is the year-one cost?" has no answer for Ana, gives the $1.2M working budget for Luis and David, and adds the $1.5M hard cap for Elena and Karen. In the Auto-Ontology UI, sign in as Karen and as Ana (passwords in `ao/.users.env`) and ask the same question.

### Demo 2: what one new meeting changes (D5)

Run after Demo 1:

```bash
task demo:d5             # save everyone's answers, extract + ingest D5, refresh Auto-Ontology
task review              # approve D5's changes; sign in as Elena or Karen to see every card
task snapshot NAME=after
task diff                # per level: what each person's answers gained or lost
```

D5 is director level, so everyone gets its new facts (20 dealers, July 15, $1.45M, voice input dropped). Its changes to earlier facts follow each fact's own level. For example, only people who could see the D4 approval see it marked as replaced. Ana sees the new numbers without the VP decision they replace.

## Run it yourself, one document at a time

After a fresh setup (or `task reset`), the database holds only the nine people, and Auto-Ontology's catalog is empty.

```bash
git submodule update --init          # once, if you cloned without --recurse-submodules
uv sync                              # once
./poc/db_setup.sh                    # start the facts database (add --recreate to wipe it)
./ao/up.sh                           # start Auto-Ontology (first build ~9 min); ./ao/up.sh --creds every ~8 h
./ao/add_users.sh                    # once: sign-in accounts for Karen, Elena, Luis, Ana (passwords in ao/.users.env)
uv run python poc/check_corpus.py    # check the transcripts' format and restricted content
```

Then, for each document in order (D1, D2, … D5):

```bash
# 1. Extract (Sonnet 5.5 on Bedrock: 1 call, plus 1 per higher level with open facts)
uv run python poc/extract.py --run demo --docs D1
#    read what the model produced:
python3 -m json.tool extraction/runs/demo/D1.json | less

# 2. Ingest into Postgres (no model calls)
uv run python poc/ingest.py --run demo --docs D1
#    see what was written:
finch exec leadership-pg psql -U postgres -d leadership -c "select decision_id, initial_status, summary from kb.decisions"
finch exec leadership-pg psql -U postgres -d leadership -c "select action_id, owner_id, initial_due, task from kb.action_items"

# 3. Review cards, if this document changed earlier facts (from D2 on)
uv run python poc/review_app.py      # http://127.0.0.1:8765, sign in as Luis, Elena or Karen

# 4. Ask as a person
uv run python poc/demo_questions.py --as P8    # Ana (director); also P7 Luis, P4 Elena, P1 Karen

# 5. Refresh Auto-Ontology, then ask in its UI (http://localhost:3000) as Karen and as Ana and compare
task ao:refresh                      # re-catalog what ao_catalog can see, then recompile
```

Two things to watch while you go:
- D2, D3 and D4 are above director level, so they add nothing Auto-Ontology can see. Its terms and sample values only change after D1 and D5.
- Extraction for D2 onward reads the earlier documents from `extraction/runs/demo/`, so always use the same `--run` name and go in order.
