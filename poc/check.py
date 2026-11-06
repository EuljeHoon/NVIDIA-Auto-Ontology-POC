"""Assert-based checks over the corpus, the per-level DBs, and the demo traces. Run after ingest.py."""
import json, re, sqlite3
from ask import NOT_ANSWERABLE, PERSONAS, QUESTIONS, ask
from ingest import FACT_TABLES, LEVELS, load, rank, root_arg

root = root_arg().parse_args().root.resolve()
docs, chunks, facts = load(root)
body = {c["chunk_id"]: c["body"] for c in chunks}
doc_cls = {d["doc_id"]: d["classification"] for d in docs}
chunk_cls = {c["chunk_id"]: c["classification"] for c in chunks}
topic_cls = {t["topic_id"]: t["classification"] for t in facts["topics"]}
n = 0

for table, key in FACT_TABLES.items():
    for f in facts[table]:
        assert f["source_chunk"] in body, f"{f[key]}: source_chunk {f['source_chunk']} not in corpus"
        assert f["quote"] in body[f["source_chunk"]], f"{f[key]}: quote is not verbatim in {f['source_chunk']}"
        assert rank(f["classification"]) >= rank(chunk_cls[f["source_chunk"]]), f"{f[key]}: classified below its source doc"
        assert f.get("topic_id") is None or rank(topic_cls[f["topic_id"]]) <= rank(f["classification"]), f"{f[key]}: topic {f['topic_id']} hidden where fact is visible"
        n += 1
print(f"ok  {n} facts: quotes verbatim, classification >= source doc, topic visible wherever fact is")

for level in LEVELS:
    db = sqlite3.connect(root / "build" / "db" / f"{level}.sqlite")
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%classification%'"):
        bad = db.execute(f"SELECT count(*) FROM {table} WHERE classification NOT IN ({','.join('?' * (rank(level) + 1))})",
                         LEVELS[:rank(level) + 1]).fetchone()[0]
        assert bad == 0, f"{level}.sqlite: {bad} rows above {level} in {table}"
    fts_ids = {r[0] for r in db.execute("SELECT chunk_id FROM chunks_fts")}
    assert all(rank(chunk_cls[c]) <= rank(level) for c in fts_ids), f"{level}.sqlite: FTS index holds restricted chunks"
print(f"ok  each level DB holds no row (FTS included) above its level")

meet_cls = {m["meeting_id"]: doc_cls[m["doc_id"]] for m in facts["meetings"]}
ids = {**doc_cls, **chunk_cls, **topic_cls, **meet_cls,
       **{f[k]: f["classification"] for t, k in FACT_TABLES.items() for f in facts[t]}}
traces = {p: [ask(root, p, q) for q in QUESTIONS] for p in PERSONAS}
for p, (_, level) in PERSONAS.items():
    hidden = [i for i, c in ids.items() if rank(c) > rank(level)]
    for t in traces[p]:
        blob = json.dumps(t)
        leaks = [i for i in hidden if re.search(rf"(?<![\w-]){re.escape(i)}(?![\w])", blob)]
        assert not leaks, f"{p} ({level}) trace for {t['question']!r} mentions restricted ids {leaks}"
print("ok  no persona's trace mentions a doc/chunk/fact/topic/meeting id above its clearance")

q6 = traces["P1"][5]["passage"]
assert q6 and q6["doc_id"] == "D4", f"c_suite Q6 should end on a D4 chunk, got {q6 and q6['chunk_id']}"
assert traces["P4"][4]["answer"] != NOT_ANSWERABLE, "Q5 should be answerable for vp"
assert traces["P6"][4]["answer"] == NOT_ANSWERABLE, "Q5 should not be answerable for director"
print(f"ok  c_suite Q6 ends on {q6['chunk_id']}; Q5 answerable for vp, not for director")
for p in PERSONAS:
    print(f"    {p}: " + " | ".join("-" if t["answer"] == NOT_ANSWERABLE else t["passage"]["chunk_id"] for t in traces[p]))

luis, hannah = QUESTIONS.index("Which high severity risks did Luis raise?"), QUESTIONS.index("What decisions were made in meetings Hannah attended?")
m3 = {d["decision_id"] for d in facts["decisions"] if d["meeting_id"] == "M3"}
for p in PERSONAS:
    sql = next(s["sql"] for s in traces[p][luis]["steps"] if s["title"].startswith("SQL"))
    assert "risks.severity = 'high'" in sql, f"{p}: Luis question SQL lacks the high-severity predicate"
    hops = next(s["hops"] for s in traces[p][hannah]["steps"] if s["title"].startswith("Join"))
    assert [h["to"] for h in hops] == ["meetings", "attendance", "people"], f"{p}: Hannah join path should be decisions->meetings->attendance->people, got {hops}"
    for i in (luis, hannah):
        assert traces[p][i]["answer"] != NOT_ANSWERABLE, f"{p}: {QUESTIONS[i]!r} should be answerable"
hannah_p6 = traces["P6"][hannah]["answer"]
assert not [d for d in m3 if re.search(rf"\b{d}\b", hannah_p6)], f"director Hannah answer mentions M3 decisions: {hannah_p6}"
assert [d for d in m3 if re.search(rf"\b{d}\b", traces["P4"][hannah]["answer"])], "vp Hannah answer should include M3 decisions (control)"
print(f"ok  Luis SQL has severity predicate; Hannah path is 3 hops; director Hannah answer has none of M3's {sorted(m3)}, vp's does")
