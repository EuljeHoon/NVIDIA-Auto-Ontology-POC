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

`docs/scenario.md`: 12 fictional people at 5 levels (seven leaders, five engineers) and 15 transcripts of about 5 minutes. D1–D5 follow Service.AI from idea (directors) to pitch (VP), CEO approval with $2M and June 1, back down, and delivery (50 dealers, voice input dropped, warranty and parts lookup deferred, $1.8M). D6–D15 are the engineering team's daily standups after launch, with daily numbers (`kb.metric_readings`, `kb.daily_metrics`) and guardrail stories. Leaders and engineers never share a meeting, so neither sees the other's.

## State

- Clean slate: the database holds only the people, and there are no extraction runs and no Auto-Ontology catalog. The user runs each document step by step (README, "Run it yourself").
- Earlier versions are in git history: `v0-emulated` (SQLite, emulated), `step-1`/`step-2` (six-meeting corpus, scored extraction, review demo), `step-3` (Auto-Ontology first compile).
- `extract.py` is still one-pass. Two-pass with a Postgres lookup is agreed but not built (README, Scalability item 1).

## Next

1. An agent planner that calls Auto-Ontology (`search_terms`, `check_answerable`) for mapping, runs SQL as the user's login, and falls back to chunk search.
2. Certify the Auto-Ontology terms in its UI, and diff them against `legacy/ontology.emulated.json`.
3. Embeddings for chunks (Cohere via Bedrock) for hybrid search.
4. Rebuild the visualization from the trace format.
