# Leadership meeting PoC: transcripts to facts, with clearance levels

An agent answers questions over leadership meeting transcripts, cites the exact passage, and shows each user only what their clearance allows. Facts (decisions, proposals, action items, risks) live in Postgres. Each fact points to a verbatim quote in the full transcript. Later meetings change facts by adding events and never overwrite them.

Read `PROVENANCE.md` first to see what is real, synthetic, simulated or emulated. Auto-Ontology has **not** run yet. The old emulated PoC is frozen in `legacy/` and at git tag `v0-emulated`.

## Status

| Step | State |
|---|---|
| Corpus: 6 synthetic transcripts, D1–D6 in date order, 4 clearance levels | done, `uv run python poc/check_corpus.py` |
| Postgres: row-level security (level or attendance), facts never overwritten, review queue, Auto-Ontology login | done, `uv run python poc/test_db.py` (36 checks) |
| Step 1: extraction with Claude Sonnet 5.5 on Bedrock, verbatim-quote gate, scored against the answer key | done, see below |
| Step 2: ingest into Postgres, plus a review page for non-engineers | next |
| Step 3: Auto-Ontology (LiteLLM in front of Bedrock, run in Finch) | later |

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
