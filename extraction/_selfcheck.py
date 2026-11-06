"""Throwaway self-check for the simulated corpus and extraction. Run: python3 extraction/_selfcheck.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEVEL = {"director": 0, "vp": 1, "c_suite": 2}
FM_KEYS = ["doc_id", "title", "doc_type", "date", "classification", "meeting_id"]
SECTION = re.compile(r"^## \[(S\d{2})\] (.+)$", re.M)
errors = []


def check(ok, msg):
    if not ok:
        errors.append(msg)


def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    check(m is not None, f"{path.name}: missing front matter")
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines())
    body = text[m.end():]
    check(body.count("## [") == len(SECTION.findall(body)), f"{path.name}: stray '## ['")
    heads = list(SECTION.finditer(body))
    check(body[:heads[0].start()].strip() == "", f"{path.name}: text before first section")
    chunks = {}
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        cid = f"{meta['doc_id']}-{h.group(1)}"
        check(cid not in chunks, f"duplicate chunk {cid}")
        chunks[cid] = body[h.end():end].strip()
    check([h.group(1) for h in heads] == [f"S{i:02d}" for i in range(1, len(heads) + 1)],
          f"{path.name}: sections not numbered S01..")
    return meta, chunks, len(text.split())


docs = {}
for p in sorted((ROOT / "corpus").glob("*.md")):
    meta, chunks, words = parse(p)
    docs[meta["doc_id"]] = {"meta": meta, "chunks": chunks, "words": words, "file": p.name}
    expected = [k for k in FM_KEYS if not (k == "meeting_id" and meta["doc_type"] == "memo")]
    check(list(meta) == expected, f"{p.name}: front matter keys {list(meta)}")
    check(meta["doc_type"] in ("transcript", "memo", "minutes"), f"{p.name}: doc_type")
    check(meta["classification"] in LEVEL, f"{p.name}: classification")
    lo, hi = (8, 12) if meta["doc_id"] == "D1" else (4, 8)
    check(lo <= len(chunks) <= hi, f"{p.name}: {len(chunks)} sections, want {lo}-{hi}")

check(sorted(docs) == ["D1", "D2", "D3", "D4"], f"docs found: {sorted(docs)}")
check(docs["D1"]["words"] >= 7500, "D1 under 7,500 words")
expected_cls = {"D1": "director", "D2": "director", "D3": "vp", "D4": "c_suite"}
for d, c in expected_cls.items():
    check(docs[d]["meta"]["classification"] == c, f"{d} classification")

facts = json.loads((ROOT / "extraction" / "facts.json").read_text(encoding="utf-8"))
check(list(facts) == ["people", "meetings", "attendance", "topics", "decisions", "action_items", "risks"],
      f"facts keys {list(facts)}")
people = {p["person_id"]: p for p in facts["people"]}
meetings = {m["meeting_id"]: m for m in facts["meetings"]}
topics = {t["topic_id"]: t for t in facts["topics"]}
chunk_doc = {cid: d for d, doc in docs.items() for cid in doc["chunks"]}
attend = {(a["meeting_id"], a["person_id"]) for a in facts["attendance"]}

for m in meetings.values():
    check(docs.get(m["doc_id"], {}).get("meta", {}).get("meeting_id") == m["meeting_id"],
          f"meeting {m['meeting_id']} doc mismatch")
    check(docs[m["doc_id"]]["meta"]["date"] == m["date"], f"meeting {m['meeting_id']} date")
for mid, pid in attend:
    check(mid in meetings and pid in people, f"attendance {mid}/{pid} unresolved")
for t in topics.values():
    check(all(a == a.lower() for a in t["aliases"]), f"{t['topic_id']} alias not lowercase")
for p in people.values():
    check(all(a == a.lower() for a in p["aliases"]), f"{p['person_id']} alias not lowercase")

ID_FIELD = {"decisions": "decision_id", "action_items": "action_id", "risks": "risk_id"}
topic_levels = {t: [] for t in topics}
for kind, idf in ID_FIELD.items():
    ids = [f[idf] for f in facts[kind]]
    check(len(ids) == len(set(ids)), f"duplicate ids in {kind}")
    for f in facts[kind]:
        fid, cid = f[idf], f["source_chunk"]
        check(cid in chunk_doc, f"{fid}: chunk {cid} missing")
        if cid not in chunk_doc:
            continue
        doc = docs[chunk_doc[cid]]
        q = f["quote"]
        check(q in doc["chunks"][cid], f"{fid}: quote not verbatim in {cid}: {q[:60]}")
        check(1 <= len(re.findall(r"[.!?](\s|$)", q)) <= 3, f"{fid}: quote not 1-3 sentences")
        check(f["classification"] == doc["meta"]["classification"], f"{fid}: classification != doc")
        check(f["topic_id"] in topics, f"{fid}: topic {f['topic_id']} missing")
        topic_levels.setdefault(f["topic_id"], []).append(LEVEL[f["classification"]])
        if "meeting_id" in f:
            check(f["meeting_id"] == doc["meta"].get("meeting_id"), f"{fid}: meeting != source doc")
        if kind == "decisions":
            check(f["decided_on"] == meetings[f["meeting_id"]]["date"], f"{fid}: decided_on")
        if kind == "action_items":
            o = f["owner_id"]
            check(o in people and f["status"] in ("open", "done"), f"{fid}: owner/status")
            check((f["meeting_id"], o) in attend, f"{fid}: owner {o} not at {f['meeting_id']}")
            check(re.fullmatch(r"2026-\d\d-\d\d", f["due"]) is not None, f"{fid}: due")
        if kind == "risks":
            check(f["severity"] in ("high", "medium", "low"), f"{fid}: severity")
            check(f["raised_by"] is None or f["raised_by"] in people, f"{fid}: raised_by")

for tid, levels in topic_levels.items():
    check(bool(levels), f"{tid} has no facts")
    if levels:
        want = min(levels)
        check(LEVEL[topics[tid]["classification"]] == want, f"{tid}: classification should be level {want}")

LEAKS = ["$249", "$449", "$699", "$39", "64 roles", "18 roles", "46 roles", "$1.10M", "$350K", "embargo",
         "$1.24M", "$1.45M", "4 contract engineers", "2 permanent hires",
         "Prairie Compact", "Magnolia Equipment", "involuntary"]
for d in ("D1", "D2"):
    text = (ROOT / "corpus" / docs[d]["file"]).read_text(encoding="utf-8")
    for s in LEAKS:
        check(s not in text, f"{d} leaks restricted detail '{s}'")


def visible(level):
    return lambda f: LEVEL[f["classification"]] <= LEVEL[level]


priya = [a for a in facts["action_items"] if a["owner_id"] == "P3" and a["status"] == "open"]
check(len([a for a in priya if visible("c_suite")(a)]) > len([a for a in priya if visible("director")(a)]),
      "CIO should see more of Priya's open actions than a director")
by_topic = lambda kind, tid: [f for f in facts[kind] if f["topic_id"] == tid]
check(any(visible("director")(d) for d in by_topic("decisions", "T1")), "Q1 pilot decision not director-visible")
q3 = [f for f in by_topic("decisions", "T3") if f["source_chunk"] == "D1-S03" and visible("director")(f)]
check(bool(q3) and all(s in q3[0]["quote"] for s in ("in-house", "prototypes", "lock-in", "cost per conversation")),
      "Q3 in-house decision with reasons missing")
check({"in-house", "build in-house", "build vs buy"} <= set(topics["T3"]["aliases"]), "Q3 T3 aliases")
check(any("torque" in r["quote"] for r in by_topic("risks", "T4")), "Q4 torque risk missing")
check(all(f["classification"] == "vp" for f in by_topic("decisions", "T12")) and by_topic("decisions", "T12"),
      "Q5 pricing must be vp-only")
check(all(f["classification"] == "c_suite" for f in by_topic("decisions", "T13")) and by_topic("decisions", "T13"),
      "Q6 Tier-1 must be c_suite-only")
check(any(r["severity"] == "high" and r["raised_by"] == "P6" and visible("director")(r) for r in facts["risks"]),
      "Q7 Luis high-severity risk not director-visible")
hannah = {a["meeting_id"] for a in facts["attendance"] if a["person_id"] == "P5"}
seen = lambda level: {d["meeting_id"] for d in facts["decisions"] if d["meeting_id"] in hannah and visible(level)(d)}
check(seen("director") == {"M1"} and seen("vp") == {"M1", "M3"}, f"Q8 Hannah meetings: {seen('director')}, {seen('vp')}")

corpus = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "corpus").glob("*.md"))
for s in ("14 FTE", "fourteen people", "partner's", "statement of work", "with an integration partner, and"):
    check(s not in corpus, f"stale outsourcing story: '{s}'")
check(corpus.count("AgentCore") == 1 and "AgentCore" in docs["D1"]["chunks"]["D1-S03"], "AgentCore: one CIO mention in D1-S03")

for d, doc in sorted(docs.items()):
    print(f"{doc['file']}: {doc['words']} words, {len(doc['chunks'])} sections, {doc['meta']['classification']}")
print({k: len(v) for k, v in facts.items()})
if errors:
    print(f"\nFAIL ({len(errors)})")
    print("\n".join(errors))
    sys.exit(1)
print("\nPASS")
