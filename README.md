# Leadership docs PoC: structured-first retrieval with clearance levels

An agent answers questions over leadership meeting documents and cites the exact passage, and users only see what their clearance allows.
Facts (decisions, action items, risks, topics, people, meetings) live in SQL tables, and each fact points to its source chunk.
The planner maps the question onto an ontology, runs SQL, then keyword-searches only the chunks those facts came from.
`build/index.html` has two modes. Ingestion replays, per document, how it becomes rows: parse, LLM extraction (simulated), clearance split, ontology compile (emulated). Question answering replays each planner step on the schema graph, with a plain-language what and why per step, and ends on the highlighted quote.

## Run

```
python3 poc/ingest.py                 # corpus/ + extraction/facts.json -> build/db/{director,vp,c_suite}.sqlite
python3 poc/ask.py --as P6 "What are Priya's open action items?"   # prints the trace; omit the question for all demo questions
python3 poc/build_viz.py              # build/index.html, every persona x demo question precomputed
python3 poc/check.py                  # assert-based checks
uv run --with playwright python poc/screenshot.py   # headless check of both modes -> build/screenshot-qa.png, build/screenshot-ingest.png
```
Every script takes `--root DIR` to run against another corpus (same layout). Python stdlib only. The page loads Cytoscape.js from unpkg.
Personas: P1 Elena Park (c_suite), P4 David Okafor (vp), P6 Luis Moreno (director).

## Emulated vs real

- Emulated: NVIDIA Auto-Ontology. `ontology.json` is hand-written in its shape (terms with synonyms, attributes as SQL predicates, relationships). The planner in `poc/ask.py` imitates its steps deterministically, with no LLM. The steps are classify intent, map terms, validate values, write SQL, and execute.
- Simulated: the LLM fact extraction (`extraction/facts.json` is given, not produced here).
- Real: SQLite, FTS5 with bm25 ranking, the SQL that runs, and access enforcement.

## Layers

1. **Access.** Ingest writes one SQLite file per clearance holding only rows at or below it. The planner opens only the caller's file, read-only. A wrong query cannot reach restricted rows.
2. **Ontology.** Terms, attributes, and intents map words to tables and columns. Relationships form the schema graph.
3. **Facts.** `decisions`, `action_items`, and `risks`, each row with `source_chunk`, `quote`, and `classification`.
4. **Evidence.** `chunks` plus the `chunks_fts` FTS5 index. Search is restricted to the facts' source chunks. If there are no facts, a fallback search runs over all permitted chunks and requires every keyword to match.
5. **Trace.** Each step lists the nodes and edges it lights (`nodes`, `edges`, `soft` for available but unmatched), a `what` and `why` sentence, and structured `matches` (concept, attribute, value, evidence) or `hops` (join path, one per SQL JOIN line). The UI dims everything else.

Limits: synonym matching is exact phrase matching, people are visible at every level, and the page embeds all personas' traces (a real deployment serves only the caller's).
