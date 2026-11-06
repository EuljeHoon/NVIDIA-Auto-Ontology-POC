# Handoff: leadership meeting docs PoC

Context for an agent picking up this project. Read this file, then `README.md`.

## Goal

A proof of concept for agent-driven storage and lookup over leadership meeting documents. There is a leadership hierarchy, and some members must not see some documents. Answers have to be easy to follow and complete ("all decisions about X"), and cite the exact source passage. The PoC also has to show the whole pipeline to stakeholders as a step-by-step graph visualization.

## Design decisions (agreed with the user, and why)

1. **Not a merged knowledge graph.** Merging entities across documents leaks restricted facts through shared nodes. GraphRAG-style community summaries mix clearance levels. So every derived artifact keeps a record of its source chunk and takes the strictest classification among its sources.
2. **Chosen architecture.**
   - **C, structured extraction.** Decisions, action items, risks, topics, people, meetings and attendance go into SQL tables. Each fact row has `source_chunk`, a verbatim `quote` and a `classification`.
   - **D, an agent with permission-scoped tools.**
   - **A, hybrid text search over chunks, as the fallback.** Only keyword search (SQLite FTS5 with bm25) is implemented here; there are no embeddings yet.
3. **Structured-first retrieval.** Concept mapping, then value lookup, then a join path, then SQL that returns fact ids and their source chunks, then keyword search limited to those chunks, then the answer and its trace.
4. **Access is enforced in the data layer, never by the LLM.** The hierarchy is assumed strictly nested (director < vp < c_suite). So ingest writes one SQLite file per level, holding only rows at or below that level. The planner opens only the caller's file, read-only. When access becomes a matrix (departments, deal teams), upgrade to Postgres row-level security.
5. **NVIDIA Auto-Ontology** (github.com/NVIDIA/auto-ontology, Apache-2.0).
   - **What it does.** It is a semantic layer over SQL databases only: terms, SQL attributes and relationships. It answers questions with a text-to-SQL agent, served over MCP, REST and a UI, on Postgres with pgvector and NIM models. **It does not read documents.**
   - **Its permission gaps.**
     - Each connection uses one database credential shared by every user, and there is no row-level security.
     - Its roles control actions in the app, not data visibility.
     - The backend trusts a user-ID header from the frontend.
     - The ingestion endpoints have no authentication.
     - Ingestion may sample column values into shared metadata.
   - **Intended use.** Use it only for concept mapping (terms, synonyms, join paths, answerability). Run the SQL ourselves under the user's role. Leave free-text columns out of its catalog. Turn off KumoRFM. Keep it behind our own authentication.
   - **In this PoC it is emulated, not run.** `ontology.json` is hand-written in its format.

## Scenario in the corpus (all names fictional)

- **Setting.** The AI Transformation Office (ATO) at a compact-equipment maker, before Service.AI is implemented.
- **What Service.AI is.** An assistant that answers dealer service technicians' repair and diagnostic questions from service manuals and knowledge articles.
- **The build decision.** It is **built in-house by the Global Data Science team** on the company's own AWS account. Bedrock AgentCore gets one passing mention. Buying a vendor product and outsourcing to a partner are the rejected options. The real engineering repo is `../db-gds-aws-service-ai-2`; it was used for context only.

| Doc | Level | Content |
|---|---|---|
| D1 Steering Committee transcript, M1, 2026-03-12 | director | About 9,300 words over 60 minutes, 11 sections. Build in-house vs buy vs outsource, ROI, pilot scope (12 dealers), data readiness, torque-spec risk, guardrails, liability, Bobcat Direct sign-in, cost, conditional go. The Tier-1 headcount question is moved to the exec session with no details. |
| D2 Business case pre-read | director | Options, costs, risk register, pilot proposal |
| D3 VP Aftermarket staff minutes, M3, 2026-03-19 | vp | Dealer pricing $249/$449/$699 per rooftop per month, named pilot dealers |
| D4 ATO executive session minutes, M2 | c_suite | Tier-1 support cut from 64 to 46 roles with no involuntary separations, embargoed. Build team +6 with a $1.10M ceiling. AWS commitment capped at $1.45M. |

People:
- **c_suite:** P1 Elena Park (Chief Transformation Officer), P2 Marcus Webb (CFO), P3 Priya Nair (CIO).
- **vp:** P4 David Okafor (VP Aftermarket & Service), P5 Hannah Brandt (VP Dealer Network).
- **director:** P6 Luis Moreno (Global Data Science), P7 Grace Liu (Legal), P8 Tomás Rivera (Technical Support).

Demo personas: P1 (c_suite), P4 (vp), P6 (director).

Facts: 14 topics, 14 decisions, 19 action items, 12 risks.

## Files

- `corpus/*.md`
  - Front matter: `doc_id, title, doc_type, date, classification, meeting_id?`.
  - Sections are `## [Sxx] Heading`. A chunk id is `{doc_id}-{Sxx}`, and each chunk takes its document's classification.
- `extraction/facts.json`: simulated LLM extraction output. It holds people, meetings, attendance, topics (with aliases), decisions, action_items and risks.
- `extraction/_selfcheck.py`: checks the corpus and facts. It confirms quotes are verbatim, ids resolve, classifications follow the rules, nothing restricted appears in lower-level docs, and the demo questions are covered.
- `ontology.json`: tables (key and label column), terms (synonyms, maps_to, `fact` flag), attributes (SQL predicates such as open, done, high severity), intents (explain, lookup), and 14 relationships.
- `poc/ingest.py`: parses the corpus and facts and builds `build/db/{director,vp,c_suite}.sqlite`, including the FTS5 index. Reruns are safe.
- `poc/ask.py`: the deterministic 7-step planner, with `PERSONAS`, `QUESTIONS` (8 demo questions) and the CLI.
  - The steps: intent and concept mapping, attribute mapping, value lookup, join path, SQL, evidence search, answer.
  - Join paths come from breadth-first search over the relationships. Ties go to tables the question names.
  - Each step record carries `step, title, what, why, detail, nodes, edges, soft, matches, hops, sql, rows, passage`.
- `poc/build_viz.py`: writes the self-contained `build/index.html` (Cytoscape.js from unpkg). It has two modes.
  - **Ingestion**, per document: A parse, B LLM extraction with highlighted quotes and row tables, C clearance split into the DB files, D Auto-Ontology compile.
  - **Question answering**, per persona and question.
- `poc/check.py`: assertion checks.
  - Quotes are verbatim.
  - No level DB holds a row above its level.
  - No persona's trace contains a restricted id.
  - Q5 is answerable for vp but not director, and Q6 ends on D4 for c_suite.
  - The Luis question's SQL has the severity predicate.
  - The Hannah path has 3 hops, and the director's answer has no M3 decisions while the vp's does.
- `poc/screenshot.py`: headless Chromium test of both modes. It writes `build/screenshot-qa.png` and `build/screenshot-ingest.png`.

## Run

```
python3 poc/ingest.py && python3 poc/check.py && python3 poc/build_viz.py
python3 poc/ask.py --as P6 "What are Priya's open action items?"
python3 -m http.server 8000 -d build      # open http://localhost:8000
uv run --with playwright python poc/screenshot.py
```
Python stdlib only. Requires SQLite with FTS5.

## Status

- **All checks pass:** `extraction/_selfcheck.py`, `poc/check.py`, and the screenshot test with no console errors.
- **Demo questions and expected behaviour:**
  1. "What did we decide about the Service.AI pilot?" A director gets DE1. A vp and above also get DE10.
  2. "What are Priya's open action items?" A director or vp gets A1–A3. c_suite also gets A16 and A19.
  3. "Why did we decide to build Service.AI in-house?" DE2, from D1-S03.
  4. "What risks were raised about wrong torque specs?" R1 and R7.
  5. "What is the dealer subscription price?" vp and above get DE9 and DE11. A director gets "Not answerable from documents you can access".
  6. "What happens to Tier-1 support headcount?" c_suite gets DE12 and DE13 from D4. Lower levels get only the D1 line where the question is asked.
  7. "Which high severity risks did Luis raise?" R7.
  8. "What decisions were made in meetings Hannah attended?" A director gets the M1 decisions DE1–DE8. A vp also gets the M3 decisions DE9–DE11.

## Known limits

- **Emulated and simulated parts.** Auto-Ontology is emulated and extraction is simulated. The planner uses no LLM, and synonym and value matching is exact phrase matching.
- **Fallback search.** It requires every keyword to match. There are no embeddings.
- **People rows** are visible at every level.
- **One owner can't see their own task.** A14 belongs to Luis, a director, but sits in a vp document.
- **The page embeds every persona's trace.** That's acceptable for a local demo; a real deployment would serve only the caller's.
- **Display issues.** The ingestion relationships step has overlapping edge labels, and there is no "fit all" button.

## Open questions for the user

1. Is the hierarchy strictly nested, or a matrix (department or deal-team based)?
2. Is the existence of a document or topic sensitive in itself?
3. What is the real corpus size and format?
4. What are the 5–10 real questions leaders would ask?
5. What are the hosting and LLM constraints for restricted documents?
6. Should owners always see their own action items, even when they sit in documents above their level?

## Suggested next steps

1. Replace `facts.json` with real LLM extraction, for example Claude on Bedrock. Keep the verbatim-quote check as a gate on what the extraction returns.
2. Move to Postgres: row-level security keyed on the user's role, plus pgvector for the embedding half of hybrid search.
3. Swap the deterministic planner for an LLM agent that has permission-scoped tools (`search_terms`, `lookup_value`, `run_sql` as the user's role, `search_chunks`). Keep the trace format so the visualization still works.
4. Optionally run real Auto-Ontology over the Postgres tables. Catalog only the structural columns, and compare its concept mapping against `ontology.json`.
