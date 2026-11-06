# Legacy: v0-emulated PoC (frozen)

These files are kept for reference. They don't run against the current corpus, and they're not evidence of anything Auto-Ontology or an LLM did.

- `ontology.emulated.json`: **emulated.** Hand-written in Auto-Ontology's shape. Auto-Ontology never ran.
- `facts.simulated.json`: **simulated.** Hand-written as if an LLM had extracted it, from the old four-document corpus.
- `ask.py`, `ingest.py`, `check.py`, `build_viz.py`, `screenshot.py`, `_selfcheck.py`: the old SQLite pipeline and a deterministic planner with no LLM.
- The old outputs are in `build/legacy-emulated/`, which is gitignored. Its `index.html` has a red LEGACY banner.

To run the old version, use `git checkout v0-emulated`.
