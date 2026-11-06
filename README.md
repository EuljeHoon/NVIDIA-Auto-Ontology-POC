# Leadership meeting PoC: transcripts to facts, with clearance levels

An agent answers questions over leadership meeting transcripts, cites the exact passage, and shows each user only what their clearance allows. Facts (decisions, proposals, action items, risks) live in Postgres. Each fact points to a verbatim quote in the full transcript. Later meetings change facts by adding events and never overwrite them.

Design diagram: `docs/architecture.md`. Read `PROVENANCE.md` first to see what is real, synthetic, simulated or emulated. The old emulated PoC is frozen in `legacy/` and at git tag `v0-emulated`.

## Status

| Step | State |
|---|---|
| Corpus: 6 synthetic transcripts, D1–D6 in date order, 4 clearance levels | done, `uv run python poc/check_corpus.py` |
| Postgres: row-level security (level or attendance), facts never overwritten, review queue, Auto-Ontology login | done, `uv run python poc/test_db.py` (36 checks) |
| Step 1: extraction with Claude Sonnet 5.5 on Bedrock, verbatim-quote gate, scored against the answer key | done, see below |
| Step 2: ingest into Postgres, plus a review page for non-engineers | done, see below |
| Step 3: Auto-Ontology (LiteLLM in front of Bedrock, run in Finch) | done, see `ao/README.md` |

## Run

All Python runs through uv (`uv sync` once). Bedrock uses AWS profile `gdsdev` in `us-east-1`.

```
./poc/db_setup.sh                                  # Postgres in Finch on 127.0.0.1:55432; passwords go to .env
uv run python poc/test_db.py                       # access-rule tests on a throwaway database
uv run python poc/check_corpus.py                  # transcript format and restricted-content checks
uv run python poc/build_answer_key.py              # docs/scenario.md + turn anchors -> extraction/answer_key.json
uv run python poc/extract.py                       # all transcripts -> extraction/runs/<run>/   (~4 min, ~13 Bedrock calls)
uv run python poc/extract.py --run RUN --docs D6   # add one meeting to an existing run
uv run python poc/score_extraction.py RUN          # recall, precision, field errors, leaks

# Step 3: Auto-Ontology (UI on http://localhost:3000, login in ao/.env)
./ao/up.sh                                         # build + start in Finch (first build ~9 min)
./ao/up.sh --creds                                 # refresh AWS SSO creds (~8 h)
finch exec ao-backend python -m auto_ontology.semantic --database-name leadership   # compile

# Step 2 demo (no model calls; uses the saved run)
./poc/db_setup.sh --recreate                       # empty database (everything in it is regenerable)
uv run python poc/ingest.py --run ext-20261106T134856 --docs D1,D2,D3,D4,D5 --baseline
uv run python poc/demo_questions.py --as P9        # "before" answers, as Grace (director)
uv run python poc/ingest.py --run ext-20261106T134856 --docs D6   # the new meeting arrives
uv run python poc/review_app.py                    # http://127.0.0.1:8765, review as Luis / Elena / Karen
uv run python poc/demo_questions.py --as P9        # "after" answers
```

## Step 1 results (prompt 5cc8f1411ab1, two runs of the same prompt)

| | Run ext-…134854 | Run ext-…134856 |
|---|---|---|
| Facts found (68 expected) | 67 (99%) | 67 (99%) |
| Facts correct | 93% | 97% |
| Changes to earlier facts (13 expected) | 13, all correct | 13, all correct |
| Cross-meeting links (3 expected) | 3 found, 50% correct | 3 found, 43% correct |
| Wrong owner, date, severity or status | 3 | 2 |
| Gate rejects / leaks | 0 / 0 | 0 / 0 |

Caveat: the transcripts and the extractor are both LLMs, so these scores are likely higher than on real transcripts.

## Step 2 results

- **Ingest** (`poc/ingest.py`): per meeting, one transaction as `ingest_writer`. It writes the meeting, attendance, the whole transcript, 48 search chunks cut at speaker turns, and the new facts. Anything touching an earlier fact becomes a review card. Nothing earlier changes until a person approves the card.
- **Review page** (`poc/review_app.py`): plain-sentence cards showing the new quote and the earlier quote side by side, with Approve / Keep separate / Reject and an optional note. Each reviewer acts as their own Postgres login.
- **D6 demo**: 14 cards. Luis approved 13, and Elena rejected one VP-level card (a loose "follows up" link). Luis can't see or answer that card.
- **Before/after answers** as Grace are in `docs/step2/answers-*.txt`, with screenshots in `docs/step2/*.png`. Pilot 12 → 20 dealers (12 marked replaced), the day-90 default is withdrawn, the harness is a launch gate, and Priya's open tasks go from 3 to 1 (security review moved to April 23).
- **Access**: Grace doesn't see the link from the harness decision to the senior-director brainstorm idea. Ana and Luis do: Ana by attendance, Luis by level.
- **Baseline caveat**: D1–D5 cards were auto-approved as `baseline-setup` to build history. Their events keep provenance `llm_extracted` because no person reviewed them. Only D6 changes carry provenance `reviewer`.
