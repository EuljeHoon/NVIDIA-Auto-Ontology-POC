# Handoff: leadership meeting PoC

Context for whoever picks this up. Read this file first, then `README.md`, `docs/architecture.md` and `PROVENANCE.md`.

## Goal

An agent answers leadership questions over meeting transcripts. It cites the exact passage, gives complete answers ("all decisions about X"), and shows each person only what their clearance allows. When a later meeting changes a decision, the next answer reflects the change and shows what it replaced.

## Design decisions (agreed with the user)

1. **Structured facts in Postgres, not a merged knowledge graph.** Decisions, proposals, action items and risks are rows. Each row points to a verbatim quote, located by character offsets in the whole transcript. Foreign keys plus `fact_links` form the graph.
2. **Access is enforced by Postgres, never by the LLM.** Levels are strictly nested: director < senior_director < vp < ceo. A row is visible at your level or below, or if you attended its meeting, capped at that meeting's level. There is one login per person.
3. **Facts are never overwritten.** Later meetings add `fact_events` (done, due date moved, revised, scrapped) and `fact_links` (revises, adopts, confirms, follows_up). Views compute current state.
4. **A human reviews every change to an earlier fact** on a plain-language page before it's written. New facts go in automatically.
5. **Transcripts are stored whole.** Chunks exist only for search. They're cut at speaker turns with one turn of overlap.
6. **Auto-Ontology is a semantic layer only.** It gets terms, descriptions and join paths, reading a restricted login. Our code runs the SQL as the user. It is not modified, and it can't see quotes or transcripts.
7. **Models:** extraction uses Claude Sonnet 5.5. Auto-Ontology uses GPT-6.1 and 5.6 Terra plus Cohere embed and rerank. All of them run on Bedrock (`gdsdev`, us-east-1).
8. **Everything runs in Finch, and all Python runs through uv.**

## Scenario

See `docs/scenario.md`. It has 10 fictional people at 4 levels and 6 transcripts (D1–D6) in date order. D5 is a brainstorm with no decisions. D6 is the follow-up meeting used for the live before/after demo: the pilot goes from 12 to 20 dealers, the day-90 default is withdrawn, and the harness idea is adopted.

## State

| Step | Tag | What |
|---|---|---|
| 0 | `v0-emulated` | Old SQLite PoC with an emulated ontology. Frozen in `legacy/`. |
| 1 | `step-1` | Extraction plus quote gate. 99% of expected facts found, 93–97% of extracted facts correct, 13/13 changes, 0 leaks. |
| 2 | `step-2` | Ingest, review queue and before/after demo (`docs/step2/`) |
| 3 | `step-3` | Auto-Ontology running. First compile produced 9 terms and 10 join edges (`ontology/generated/`). |

## Known limits

- **Demo questions are fixed SQL.** There's no agent planner yet.
- **No embeddings on chunks yet.** Only full-text search works.
- **The review page sign-in is a name picker,** for local use only.
- **Topics are the model's free-text names,** with no merging.
- **Links are the weakest extraction output** (43–50% correct). The review queue is where people catch the wrong ones.
- **Scores are likely optimistic,** because the same kind of LLM wrote the transcripts and extracts from them.
- **Auto-Ontology quirks:** embeddings are zero-padded to its hardcoded 2048 dimensions. The image build needs the corporate CA. The AWS SSO credentials need refreshing every ~8 h (`./ao/up.sh --creds`).

## Next

1. An agent planner that calls Auto-Ontology (`search_terms`, `check_answerable`) for mapping, runs SQL as the user's login, and falls back to chunk search.
2. Certify the Auto-Ontology terms in its UI, and diff them against `legacy/ontology.emulated.json`.
3. Embeddings for chunks (Cohere via Bedrock) for hybrid search.
4. Rebuild the visualization from the trace format.
