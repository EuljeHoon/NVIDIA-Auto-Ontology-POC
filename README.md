# Leadership meeting PoC: transcripts to facts, with clearance levels

## What this is

Leaders ask questions like "what did we decide about the pilot?" or "what are Priya's open tasks?". This PoC answers them from meeting transcripts, under four rules:

- **Cite the source.** Every answer shows the verbatim quote it came from: who said it, in which meeting, and when.
- **Be complete.** "All decisions about X" means all of them, so facts are stored as database rows, not left to text search alone.
- **Respect clearance.** Each person sees only what their level or their attendance allows. Postgres enforces this; the LLM is never trusted with it.
- **Follow change over time.** When a later meeting revises, withdraws or completes something, the next answer reflects it and shows what it replaced. Nothing is overwritten.

Everything is fictional and synthetic. Read `PROVENANCE.md` for what is real, synthetic, simulated or emulated. The old emulated version is frozen in `legacy/` and at tag `v0-emulated`.

## Scenario

A compact-equipment maker's AI Transformation Office decides whether to pilot **Service.AI**, an assistant that answers dealer technicians' repair questions from service manuals. Ten people at four nested levels: **director < senior director < VP < CEO**. A person also sees any meeting they attended. The full story and the expected facts are in `docs/scenario.md`.

| Doc | Date | Level | Meeting | What happens |
|---|---|---|---|---|
| D1 | Mar 5 | director | Business case review | Recommends building in-house; proposes a 10–15 dealer pilot; builds the risk register |
| D2 | Mar 12 | director | Steering Committee go/no-go | Conditional go with **12 dealers**; safety, legal and sign-in rules; "dealers keep access after day 90"; 11 tasks |
| D3 | Mar 12 | CEO | Executive session | Embargoed Tier-1 workforce plan, build-team budget, AWS commitment cap, contingency |
| D4 | Mar 19 | VP | VP Aftermarket staff | Dealer pricing tiers; the 12 pilot dealers by name |
| D5 | Mar 24 | senior director | GDS brainstorm | **No decisions**, only ideas, including an automated evaluation harness |
| D6 | Apr 9 | director | Steering follow-up | **The live demo meeting.** Pilot goes to **20 dealers**, the day-90 default is **withdrawn**, the harness idea is **adopted** as a launch gate, 7 tasks close, one due date moves |

All six are transcripts (timestamps and speakers, no headings), 5,400–9,200 words each.

## Architecture

```mermaid
flowchart TB
    T["Meeting transcript<br/>whole text + invite metadata<br/>(level, attendees)"]

    subgraph S1["Step 1: extraction - poc/extract.py"]
        direction TB
        M["Claude Sonnet 5.5 on Bedrock<br/>reads the whole transcript<br/>+ open earlier facts at or below its level"]
        UP["Extra small calls per higher level<br/>(only changes and links to those facts)"]
        G{"Quote gate<br/>exact quote, known people,<br/>real dates, real fact ids"}
        RUN["extraction/runs/RUN/D#.json<br/>facts, changes, links, segments<br/>+ provenance"]
        M --> UP --> G
        G -- "pass" --> RUN
        G -- "fail: retry once, then drop" --> M
    end

    subgraph S2["Step 2: ingest + human review"]
        direction TB
        I["poc/ingest.py<br/>login ingest_writer, insert-only"]
        NEW["New facts<br/>written directly"]
        CARD["Review cards<br/>anything touching an earlier fact"]
        UI{"poc/review_app.py<br/>Approve / Keep separate / Reject<br/>as the reviewer's own login"}
        I --> NEW
        I --> CARD --> UI
    end

    subgraph DB["Facts Postgres - leadership-pg"]
        direction TB
        KB["meetings, attendance, documents, chunks<br/>decisions, action_items, risks, topics"]
        EV["fact_events + fact_links<br/>(changes added, never overwritten)"]
        RLS{{"Row-level security<br/>your level OR you attended"}}
    end

    subgraph S3["Step 3: Auto-Ontology - Finch, 127.0.0.1 only"]
        direction TB
        AO["Auto-Ontology c4495670<br/>submodule ao/auto-ontology<br/>catalog ingest + compile"]
        LL["LiteLLM proxy"]
        BR["Bedrock<br/>GPT-6.1 / 5.6 Terra, Cohere embed + rerank"]
        ONT["9 terms, 10 join edges<br/>ontology/generated/"]
        AO --> LL --> BR
        AO --> ONT
    end

    ASK["Answer as a person<br/>poc/demo_questions.py --as P#<br/>status + quote + later changes"]
    NEXT["Next: agent planner<br/>Auto-Ontology maps the question,<br/>SQL runs as the user"]

    T --> M
    RUN --> I
    NEW --> KB
    UI -- "approved" --> EV
    KB -- "ao_catalog: director rows,<br/>no quotes or transcripts" --> AO
    KB --> RLS
    EV --> RLS
    RLS --> ASK
    ONT -.-> NEXT
    NEXT -.-> ASK
```

## How it works, step by step

### Step 1: extraction (`poc/extract.py`)

Turns one transcript into candidate facts with exact quotes. Writes nothing to the database.

1. **Read** the transcript and its metadata (title, date, level, attendees).
2. **Load earlier facts.** It loads the still-open facts from earlier meetings in the same run, only those at or below this meeting's level. D6 is director level, so it doesn't see VP pricing or the senior-director brainstorm here.
3. **Main call.** Sonnet 5.5 gets the whole transcript (never split), the directory of valid names, the known topics, and the earlier facts with their ids. It returns six lists:

   | List | D6 example |
   |---|---|
   | decisions (decided or only proposed) | "Pilot expands from 12 to 20 dealers" |
   | action items (owner, due date) | Hannah: recruit 8 dealers by April 30 |
   | risks (severity, raised by) | Tomás: escalation volume, medium |
   | changes to earlier facts | security review due date → April 23 |
   | links between facts | the 20-dealer decision *revises* the 12-dealer one |
   | segments (agenda topics) | 00:11:50 "Pilot scope" |

4. **Quote gate (code, not the model).**
   - Every quote must appear exactly in the transcript, and its character position is stored.
   - People must be in the directory, and dates must be real.
   - Changes and links must point to facts that exist.

   Failures go back to the model once with the exact error. Anything still failing is dropped and listed under `rejected`.
5. **Higher-level passes.** For each higher level that has open facts, a separate small call sees only that level's facts. It may return only changes or links touching them, stamped at that level. This is how D6's harness decision was linked to the D5 brainstorm idea at senior-director level, so a director-only person never sees the link.
6. **Rules in code.**
   - If a decision revises or adopts another, the other gets the status "revised".
   - Each item takes the strictest level of everything it touches.
7. **Save** to `extraction/runs/RUN/D#.json`, with provenance (model, prompt hash, git commit, transcript hash). Every model call is logged in `raw.jsonl`.

### Step 2: ingest and review (`poc/ingest.py`, `poc/review_app.py`)

Loads a saved run. No model calls. Each meeting goes in as one transaction under the insert-only `ingest_writer` login.

1. **Meeting record.**
   - One meeting row, plus attendance from the invite.
   - The whole transcript, stored once.
   - Search chunks cut between speaker turns, one turn of overlap, each with its character range.
2. **New facts go in directly.** Each row carries its quote, its position in the transcript, its level, `run_id` and `provenance = llm_extracted`. New facts change nothing earlier.
3. **Changes to earlier facts become review cards and are not written yet.** Each card has:
   - a plain-sentence headline
   - the new quote next to the earlier quote, with speakers and times
   - the model's reason
   - the exact rows to write if approved
4. **A person reviews each card** as their own Postgres login, so they only see cards they're cleared for.
   - **Approve:** writes a `fact_events` or `fact_links` row with `provenance = reviewer`. The original fact is untouched. "Current state" views read the newest visible event.
   - **Keep both as separate decisions:** nothing is linked; both stay active.
   - **Reject:** nothing is written; the reviewer's name and note are kept.

   Reviewers can't edit what a card writes, can't sign as someone else, and can't answer a card twice. Postgres enforces all three.
5. **Answering today** (`poc/demo_questions.py --as P#`) runs fixed SQL as that person's login. Row-level security picks the rows and changes they see. Each answer shows status, quote and later changes.

`--baseline` (for building D1–D5 history only) approves cards automatically as `baseline-setup`. Those rows keep `provenance = llm_extracted`.

### Step 3: Auto-Ontology (`ao/`)

Auto-Ontology reads the structure and meaning of our tables, not the transcripts.

1. **Setup.** The source is the git submodule `ao/auto-ontology`, pinned to c4495670 and not modified. It runs in Finch:
   - backend, ingestion service and web UI
   - its own Postgres
   - a LiteLLM proxy to Bedrock

   It reads our database as `ao_catalog`: director rows only, structural columns only, never quotes, transcripts or chunks.
2. **Catalog ingest.** It lists the 9 tables and views it can see (55 columns), profiles them, samples values, and embeds the descriptions with Cohere.
3. **Compile.**
   - GPT-6.1 Terra names a business term for each table, with a description and column mappings.
   - It infers joins from keys and matching values.
   - It would suggest reusable SQL (such as "open" or "high severity") from query history; there is none yet.
4. **Its own chat** answers from the director view only, with no per-person access and no quotes.

**Planned role:** Auto-Ontology maps a question to terms, tables and joins, and checks whether it is answerable. Our code then runs the SQL as the user and adds quotes and history. This connection isn't built yet.

## Results

### Step 1: extraction (prompt `5cc8f1411ab1`, two runs of the same prompt)

| | Run ext-…134854 | Run ext-…134856 |
|---|---|---|
| Expected facts found (68) | 67 (99%) | 67 (99%) |
| Extracted facts that are correct | 93% | 97% |
| Changes to earlier facts found (13) | 13, all correct | 13, all correct |
| Cross-meeting links found (3) | 3, but 50% of proposed links correct | 3, 43% correct |
| Wrong owner, date, severity or status | 3 | 2 |
| Gate rejects / leaks to a lower level | 0 / 0 | 0 / 0 |

The one consistent miss: "English first, French in phase two" (D2). Links are the weakest output; the review queue catches the loose ones. The transcripts and the extractor are both LLMs, so real transcripts will likely score lower. Earlier tuning runs are in `extraction/runs/obsolete/`.

### Step 2: before/after D6, answered as Grace (director)

D6 produced 14 review cards. Luis approved 13. Elena rejected 1 VP-level card (a loose "follows up" link), which Luis couldn't see.

| Question | Before D6 | After D6 |
|---|---|---|
| How many dealers are in the pilot? | 12 | 20; the 12-dealer decision shows as *replaced*, with April 9's quote |
| What happens after day 90? | Dealers keep access | *Withdrawn*: "…is scrapped. It has no successor." |
| Is the harness a launch gate? | Not answerable from what she can see | Decided as a launch gate |
| Priya's open tasks | 3 | 1, with the security review moved to April 23 and the reason quoted |

Grace doesn't see that the harness came from the senior-director brainstorm. Ana sees it because she attended. Luis sees it because of his level. Full answers and screenshots are in `docs/step2/`.

### Step 3: Auto-Ontology's first compile

- **9 terms:** Meeting, Person, Attendance, Topic, Current Decision, Current Action Item, Risk, Leadership Level, Run, each with a plain description.
- **10 join edges**, from the declared foreign keys.
- **No SQL attributes yet** (no query history) and no bridge tables.
- **About 21 seconds.** One join-selection step failed validation three times and was skipped; the compile still finished.
- **Export:** `ontology/generated/leadership.auto_ontology.json`, marked `kind: auto_ontology`.
- **Workarounds:** embeddings are zero-padded from 1536 to Auto-Ontology's hardcoded 2048 dimensions (similarity is unchanged), and image builds include the corporate Zscaler CA. Details are in `ao/README.md`.

## Run it

Clone with `git clone --recurse-submodules` (or run `git submodule update --init`). All Python runs through uv (`uv sync` once). Bedrock uses AWS profile `gdsdev` in `us-east-1`. Containers run in Finch.

```bash
# Database and checks
./poc/db_setup.sh                                  # facts Postgres on 127.0.0.1:55432; passwords go to .env
uv run python poc/test_db.py                       # 36 access-rule tests on a throwaway database
uv run python poc/check_corpus.py                  # transcript format and restricted-content checks

# Step 1 (costs Bedrock calls)
uv run python poc/build_answer_key.py              # docs/scenario.md -> extraction/answer_key.json
uv run python poc/extract.py                       # all transcripts, ~4 min, ~13 calls
uv run python poc/extract.py --run RUN --docs D6   # add one meeting to a run
uv run python poc/score_extraction.py RUN          # recall, precision, field errors, leaks

# Step 2 demo (no model calls; uses the saved run)
./poc/db_setup.sh --recreate
uv run python poc/ingest.py --run ext-20261106T134856 --docs D1,D2,D3,D4,D5 --baseline
uv run python poc/demo_questions.py --as P9        # "before", as Grace
uv run python poc/ingest.py --run ext-20261106T134856 --docs D6
uv run python poc/review_app.py                    # http://127.0.0.1:8765, review as Luis / Elena / Karen
uv run python poc/demo_questions.py --as P9        # "after"

# Step 3: Auto-Ontology (UI on http://localhost:3000, admin login in ao/.env)
./ao/up.sh                                         # build + start (first build ~9 min)
./ao/up.sh --creds                                 # refresh AWS SSO creds (every ~8 h)
finch exec ao-backend python -m auto_ontology.semantic --database-name leadership
```

People for `--as`: P1 Karen (CEO), P4 Elena (VP), P7 Luis (senior director), P8 Ana (director, attended the brainstorm), P9 Grace (director).

## Limits and next steps

- **Answers are fixed SQL today.** Next is an agent planner that uses Auto-Ontology for mapping and runs SQL as the user.
- **Chunks have no embeddings yet**, so search is full-text only.
- **The review page sign-in is a name picker**, for local use only.
- **Topics are the model's free-text names**, not yet merged.
- **Auto-Ontology's terms aren't certified yet** and haven't been compared with `legacy/ontology.emulated.json`.

More context is in `HANDOFF.md`.
