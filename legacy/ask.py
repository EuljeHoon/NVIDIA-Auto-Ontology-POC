"""Deterministic structured-first planner, Auto-Ontology-style (emulated). Returns a step-by-step trace."""
import json, re, sqlite3
from collections import deque
from ingest import PROJECT, root_arg

ONTO = json.loads((PROJECT / "ontology.json").read_text())
TABLES = ONTO["tables"]
PERSONAS = {"P1": ("Elena Park", "c_suite"), "P4": ("David Okafor", "vp"), "P6": ("Luis Moreno", "director")}
QUESTIONS = [
    "What did we decide about the Service.AI pilot?",
    "What are Priya's open action items?",
    "Why did we decide to build Service.AI in-house?",
    "What risks were raised about wrong torque specs?",
    "What is the dealer subscription price?",
    "What happens to Tier-1 support headcount?",
    "Which high severity risks did Luis raise?",
    "What decisions were made in meetings Hannah attended?",
]
NOT_ANSWERABLE = "Not answerable from documents you can access."
STOP = set("""a an the of to in on for at by with and or is are was were be been did do does done we our us what which who
whom when where why how about it its this that these those there their they i me my you your happen happens happened any
all from as has have had will would should can could s t""".split())


def norm(s):
    return " " + re.sub(r"[^a-z0-9]+", " ", s.lower()).strip() + " "


# shortcut: exact normalized-phrase synonym matching (no stemming/fuzzy), upgrade to embeddings or an LLM mapper when real questions miss terms
def has(q, phrase):
    p = norm(phrase)
    return p.strip() != "" and p in q


def rel_id(r):
    return f"{r['from']}->{r['to']}"


def join_path(src, dst, prefer=()):
    """BFS over ontology relationships (undirected) from src table to dst table; returns relationship list.
    Among equally short paths, edges touching `prefer` tables (named in the question) win."""
    rels = sorted(ONTO["relationships"], key=lambda r: -sum(c.split(".")[0] in prefer for c in (r["from"], r["to"])))
    prev, todo = {src: None}, deque([src])
    while todo:
        t = todo.popleft()
        if t == dst:
            break
        for r in rels:
            a, b = r["from"].split(".")[0], r["to"].split(".")[0]
            for x, y in ((a, b), (b, a)):
                if x == t and y not in prev:
                    prev[y] = (t, r)
                    todo.append(y)
    path, t = [], dst
    while prev.get(t):
        t, r = prev[t]
        path.insert(0, r)
    return path


def lookup(db, table, q):
    """Value lookup: rows of `table` whose name/aliases(/title) phrase appears in q; keep the longest matches."""
    best, hits = 0, []
    for row in db.execute(f"SELECT * FROM {table}"):
        phrases = [row["name"], *json.loads(row["aliases"] or "[]")]
        if table == "people":
            phrases += [row["name"].split()[0], row["title"]]  # full title only: single title words ("service") over-match
        hit = max((p for p in phrases if has(q, p)), key=lambda p: len(norm(p).split()), default=None)
        n = len(norm(hit).split()) if hit else 0
        if n and n >= best:
            hits = (hits if n == best else []) + [dict(row) | {"matched": hit}]
            best = n
    return hits


def ask(root, person_id, question):
    _, level = PERSONAS[person_id]
    # the planner only ever opens the caller's clearance file, read-only
    db = sqlite3.connect(f"file:{root / 'build' / 'db' / (level + '.sqlite')}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    q, steps, elements = norm(question), [], {}
    dbn = f"db:{level}"

    def node(id, label, layer):
        elements[id] = {"data": {"id": id, "label": label, "layer": layer}}
        return id

    def edge(id, src, tgt, label=""):
        elements[id] = {"data": {"id": id, "source": src, "target": tgt, "label": label}}
        return id

    def step(title, what, why, detail, nodes=(), edges=(), **extra):
        steps.append({"step": len(steps) + 1, "title": title, "what": what, "why": why, "detail": detail,
                      "nodes": list(nodes), "edges": list(edges), **extra})

    def row_node(table, row_id, label):
        return node(f"row:{row_id}", f"{row_id} {label or ''}"[:120], "entity" if table in ("topics", "people") else "fact"), \
            edge(f"inst:{row_id}", f"row:{row_id}", f"table:{table}", "row of")

    # 1. intent + concept mapping
    intent, cue = next(((i, c) for i in ONTO["intents"] for c in i["cues"] if has(q, c)), (ONTO["intents"][-1], None))
    matches = [{"word": s, "term": t["name"], "table": t["maps_to"]} for t in ONTO["terms"] for s in t["synonyms"] if has(q, s)]
    matched = [t for t in ONTO["terms"] if any(m["term"] == t["name"] for m in matches)]
    facts = [t for t in matched if t.get("fact")]
    explicit = bool(facts)
    target = facts[0] if facts else next(t for t in ONTO["terms"] if t["name"] == intent["default_target"])
    tt = target["maps_to"]
    step("Intent + concept mapping",
         (f"Intent '{intent['name']}' (cue \"{cue}\"). " if cue else f"No intent cue, so intent '{intent['name']}'. ")
         + ("Words matched term synonyms: " + "; ".join(f"\"{m['word']}\" → {m['term']} → {m['table']}" for m in matches) + "."
            if matches else "No question word matched a term synonym."),
         (f"{target['name']} is the first fact term (decision, action item, risk) in the question, so answer rows come from {tt}. "
          "Other matched terms only say which tables a join may pass through." if explicit else
          f"No fact term in the question, so the '{intent['name']}' intent's default target {target['name']} → {tt} is used."),
         f"Target fact: {target['name']} -> {tt}",
         [f"intent:{intent['name']}", *{f"term:{t['name']}" for t in matched + [target]}, f"table:{tt}"],
         [f"map:{t['name']}" for t in {t["name"]: t for t in matched + [target]}.values()], matches=matches)

    # 2. attribute mapping: every attribute of the target table, matched or not
    avail = [a for a in ONTO["attributes"] if a["applies_to"] == tt]
    hit_words = {a["name"]: next((s for s in a["synonyms"] if has(q, s)), None) for a in avail}
    attrs = [a for a in avail if hit_words[a["name"]]]
    step("Attribute mapping",
         ("; ".join(f"\"{hit_words[a['name']]}\" → {a['sql']}" for a in attrs) + "." if attrs else
          f"No filter words for {tt}; predicates available: " + (", ".join(a["sql"] for a in avail) or "none defined") + "."),
         "Attributes turn filter words in the question into WHERE predicates on the target table, so only rows in that state come back.",
         f"Predicates: {[a['sql'] for a in attrs] or 'none'}",
         [f"attr:{a['name']}" for a in attrs] + [f"table:{tt}"], [f"amap:{a['name']}" for a in attrs],
         soft=[f"attr:{a['name']}" for a in avail if a not in attrs],
         matches=[{"attribute": a["name"], "sql": a["sql"], "matched": "yes" if hit_words[a["name"]] else "no",
                   "word": hit_words[a["name"]] or ""} for a in avail])

    # 3. value lookup inside the caller's DB
    filters, ns, es, found = {}, [dbn], [], []
    for table in ("topics", "people"):
        hits = lookup(db, table, q)
        if hits:
            key = TABLES[table]["key"]
            filters[table] = [h[key] for h in hits]
            ns.append(f"table:{table}")
            for h in hits:
                n, e = row_node(table, h[key], h["name"])
                ns.append(n), es.append(e), found.append({"phrase": h["matched"], "table": table, "id": h[key], "name": h["name"]})
    step("Value lookup",
         ("; ".join(f"\"{f['phrase']}\" matched {f['table']} row {f['id']} {f['name']}" for f in found) + "."
          if found else "No topic or person name in the question matched a row."),
         f"Names and aliases were compared only inside {level}.sqlite, your clearance database. "
         "Rows you cannot see are not in that file, so they can never match. Matched rows become WHERE filters.",
         f"Matched in your permitted data: {[f'{f['name']} ({f['id']})' for f in found] or 'nothing'}",
         ns, es, sql="SELECT topic_id, name, aliases FROM topics;  SELECT person_id, name, title, aliases FROM people", matches=found)

    rows = []
    if explicit or filters or attrs:
        # 4. join path, hop by hop from the target table to each filter table
        prefer = {t["maps_to"] for t in matched if not t.get("fact")}
        hops, joined = [], {tt}
        for t in filters:
            cur = tt
            for r in join_path(tt, t, prefer):
                a, b = r["from"].split(".")[0], r["to"].split(".")[0]
                nxt = b if a == cur else a
                if nxt not in joined:
                    hops.append({"hop": len(hops) + 1, "from": cur, "to": nxt, "on": f"{r['from']} = {r['to']}", "rel": f"rel:{rel_id(r)}"})
                    joined.add(nxt)
                cur = nxt
        step("Join path (BFS over ontology relationships)",
             (f"{tt} reaches {', '.join(filters)} in {len(hops)} hop(s): " + "; ".join(f"{h['hop']}. {h['on']}" for h in hops) + "."
              if hops else f"No join: the query filters {tt} directly."),
             (f"The filter rows live in {', '.join(filters)}, not in {tt}, so SQL must follow foreign keys to them. "
              "BFS over the ontology relationships finds the shortest chain, preferring tables the question named"
              + (f" ({', '.join(sorted(prefer))})." if prefer else ".") if hops else
              f"{'Attribute predicates apply to ' + tt + ' itself' if attrs else 'No value matched'}"
              + (", and the value filters are on " + tt if filters else "") + ", so there is nothing to join."),
             "; ".join(h["on"] for h in hops) or f"no joins, filter {tt} directly",
             [f"table:{tt}", *{f"table:{h['to']}" for h in hops}], [h["rel"] for h in hops], hops=hops)

        # 5. SQL generation + execution
        key, label = TABLES[tt]["key"], TABLES[tt]["label"]
        joins = [f"JOIN {h['to']} ON {h['on']}  -- hop {h['hop']}" for h in hops]
        where = [f"{t}.{TABLES[t]['key']} IN ({', '.join('?' * len(ids))})" for t, ids in filters.items()]
        args = [i for ids in filters.values() for i in ids]
        where += [a["sql"] for a in attrs]
        sql = "\n".join([f"SELECT DISTINCT {tt}.{key} AS id, {tt}.{label} AS label, {tt}.source_chunk, {tt}.quote",
                         f"FROM {tt}", *joins] + (["WHERE " + "\n  AND ".join(where)] if where else []))
        rows = [dict(r) for r in db.execute(sql, args)]
        ns, es = [f"table:{tt}", dbn], []
        for r in rows:
            n, e = row_node(tt, r["id"], r["label"])
            ns.append(n), es.append(e)
        step("SQL generation + execution",
             f"Ran the SQL against {level}.sqlite and got {len(rows)} {tt} row(s).",
             "JOIN lines are the hops from the join step, WHERE holds the value filters and attribute predicates. "
             "Each result row carries source_chunk, the passage it was extracted from.",
             f"{len(rows)} {tt} row(s) in your {level} database", ns, es,
             sql=sql + (f"\n-- params: {args}" if args else ""), rows=[{k: r[k] for k in ("id", "label", "source_chunk")} for r in rows][:20])
    else:
        step("Structured path skipped", "No fact term, value, or attribute matched.",
             "Without one there is nothing to constrain SQL with, so the planner goes straight to keyword search.",
             "No fact term, value, or attribute matched; nothing to constrain SQL with.")

    # 6. evidence: FTS5 restricted to the result rows' source chunks
    words = [w for w in re.findall(r"[a-z0-9]+", question.lower()) if w not in STOP]

    def fts(op, chunk_ids=None):
        if not words:
            return []
        sql = "SELECT chunk_id, bm25(chunks_fts) AS score FROM chunks_fts WHERE chunks_fts MATCH ?"
        args = [f" {op} ".join(f'"{w}"' for w in words)]
        if chunk_ids is not None:
            sql += f" AND chunk_id IN ({','.join('?' * len(chunk_ids))})"
            args += chunk_ids
        return [dict(r) for r in db.execute(sql + " ORDER BY score LIMIT 5", args)]

    top, mode = None, None
    if rows:
        cands = list(dict.fromkeys(r["source_chunk"] for r in rows))
        hits = fts("OR", cands)
        ns, es = [], []
        for r in rows:
            ns += [f"row:{r['id']}", node(f"chunk:{r['source_chunk']}", r["source_chunk"], "chunk")]
            es.append(edge(f"src:{r['id']}", f"row:{r['id']}", f"chunk:{r['source_chunk']}", "source_chunk"))
        if hits or filters:
            top, mode = (hits[0]["chunk_id"] if hits else cands[0]), "structured"
        score = {h["chunk_id"]: round(h["score"], 2) for h in hits}
        step("Evidence search (FTS5, restricted)",
             f"Keywords {words} were searched only in the {len(cands)} source chunk(s) of the result rows. "
             + (f"bm25 ranked {top} first." if hits else f"No keyword hit, so the first row's chunk {top} is used." if top else
                "No keyword hit and no value filter: the result is too loose, so the planner falls back."),
             "Searching only the facts' own chunks means the cited passage is one the facts were extracted from. "
             "bm25 scores are negative; lower means a better match.",
             f"Keywords {words} searched only in {cands}. " + (f"Best bm25 hit: {top}" if top else "No keyword hit and no value filter: result too loose, falling back."),
             ns, es, sql=f"chunks_fts MATCH '{' OR '.join(words)}' AND chunk_id IN {tuple(cands)}", rows=hits,
             matches=[{"chunk_id": c, "from rows": ", ".join(r["id"] for r in rows if r["source_chunk"] == c),
                       "bm25": score.get(c, "no hit"), "chosen": "yes" if c == top else ""} for c in cands])
    if not top:
        hits = fts("AND")  # shortcut: all keywords required so unrelated chunks never answer, upgrade to a relevance threshold once a labelled eval set exists
        if hits:
            top, mode = hits[0]["chunk_id"], "fallback"
        step("Fallback keyword search (all permitted chunks)",
             f"Searched every chunk in {level}.sqlite for chunks holding all of {words}. " + (f"bm25 ranked {top} first." if top else "No chunk holds them all."),
             "No fact pinned the answer, so plain keyword search is the last resort. Requiring every keyword keeps unrelated chunks from answering.",
             f"All of {words} must appear. " + (f"Best bm25 hit: {top}" if top else "No hit."),
             [dbn] + [node(f"chunk:{h['chunk_id']}", h["chunk_id"], "chunk") for h in hits],
             sql=f"chunks_fts MATCH '{' AND '.join(words)}'", rows=hits)

    # 7. answer
    if not top:
        step("Answer", NOT_ANSWERABLE,
             f"Nothing in {level}.sqlite matched. Documents above your clearance are not in that file, so they were never searched.",
             NOT_ANSWERABLE, [dbn])
        return {"persona": person_id, "level": level, "question": question, "steps": steps,
                "elements": list(elements.values()), "answer": NOT_ANSWERABLE, "passage": None}
    c = dict(db.execute("SELECT c.*, d.title FROM chunks c JOIN documents d USING(doc_id) WHERE chunk_id = ?", [top]).fetchone())
    here = [r for r in rows if r["source_chunk"] == top]
    if here:
        quote = here[0]["quote"]
        answer = "; ".join(f"{r['id']}: {r['label'].rstrip('.')}" for r in rows) + f'. Evidence: "{quote}"'
    else:  # fallback: quote the sentence with the most query words
        sents = re.split(r"(?<=[.!?])\s+", c["body"])
        quote = max(sents, key=lambda s: sum(w in s.lower() for w in words))
        answer = f'"{quote}"'
    ns = [node(f"chunk:{top}", top, "chunk"), node(f"doc:{c['doc_id']}", f"{c['doc_id']} {c['title']}", "doc")]
    es = [edge(f"in:{top}", f"chunk:{top}", f"doc:{c['doc_id']}", "in doc")] + [f"src:{r['id']}" for r in here]
    passage = {k: c[k] for k in ("chunk_id", "doc_id", "title", "section", "heading", "classification", "body")} | {"quote": quote}
    step("Answer",
         f"Answer built from {len(rows)} row(s), citing {top}." if here else f"No fact row; quoted the sentence of {top} with the most keywords.",
         "The highlighted quote is the verbatim text the fact was extracted from, so a reader can check the answer at its source."
         if here else "The fallback has no extracted fact, so it can only point at the closest sentence.",
         f"{answer} [{c['title']} §{c['section']} {c['heading']}, {c['classification']}, via {mode}]",
         [f"row:{r['id']}" for r in here] + ns, es, passage=passage)
    return {"persona": person_id, "level": level, "question": question, "steps": steps,
            "elements": list(elements.values()), "answer": answer, "passage": passage}


def print_trace(t):
    print(f"\n=== {t['persona']} ({t['level']}): {t['question']}")
    for s in t["steps"]:
        print(f"{s['step']}. {s['title']}: {s['what']}\n   why: {s['why']}")
        if s.get("sql"):
            print("   SQL: " + s["sql"].replace("\n", "\n        "))
    print(f"-> {t['answer']}")


if __name__ == "__main__":
    p = root_arg()
    p.add_argument("--as", dest="who", default="P6", choices=PERSONAS)
    p.add_argument("question", nargs="?", help="free text; omit to run the demo questions")
    a = p.parse_args()
    for question in [a.question] if a.question else QUESTIONS:
        print_trace(ask(a.root.resolve(), a.who, question))
