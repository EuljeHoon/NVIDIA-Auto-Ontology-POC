"""Ingest corpus/*.md + extraction/facts.json into one SQLite file per clearance level."""
import argparse, json, re, sqlite3
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
LEVELS = ["director", "vp", "c_suite"]  # ordered: index = clearance rank
FACT_TABLES = {"decisions": "decision_id", "action_items": "action_id", "risks": "risk_id"}

SCHEMA = """
CREATE TABLE documents(doc_id TEXT PRIMARY KEY, title TEXT, doc_type TEXT, date TEXT, classification TEXT, meeting_id TEXT);
CREATE TABLE chunks(chunk_id TEXT PRIMARY KEY, doc_id TEXT, section TEXT, heading TEXT, body TEXT, classification TEXT);
CREATE VIRTUAL TABLE chunks_fts USING fts5(chunk_id UNINDEXED, heading, body, tokenize='porter');
CREATE TABLE meetings(meeting_id TEXT PRIMARY KEY, doc_id TEXT, title TEXT, date TEXT, series TEXT, classification TEXT);
CREATE TABLE people(person_id TEXT PRIMARY KEY, name TEXT, title TEXT, aliases TEXT);
CREATE TABLE attendance(meeting_id TEXT, person_id TEXT, classification TEXT);
CREATE TABLE topics(topic_id TEXT PRIMARY KEY, name TEXT, aliases TEXT, classification TEXT);
CREATE TABLE decisions(decision_id TEXT PRIMARY KEY, meeting_id TEXT, topic_id TEXT, summary TEXT, decided_on TEXT, source_chunk TEXT, quote TEXT, classification TEXT);
CREATE TABLE action_items(action_id TEXT PRIMARY KEY, meeting_id TEXT, topic_id TEXT, owner_id TEXT, task TEXT, due TEXT, status TEXT, source_chunk TEXT, quote TEXT, classification TEXT);
CREATE TABLE risks(risk_id TEXT PRIMARY KEY, topic_id TEXT, description TEXT, severity TEXT, raised_by TEXT, mitigation TEXT, source_chunk TEXT, quote TEXT, classification TEXT);
"""


def rank(level):
    return LEVELS.index(level)


def parse_doc(path):
    text = path.read_text()
    _, front, body = text.split("---", 2)
    meta = dict(line.split(":", 1) for line in front.strip().splitlines() if ":" in line)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    assert meta["classification"] in LEVELS, f"{path}: bad classification {meta['classification']}"
    parts = re.split(r"^## \[(S\d+)\] (.*)$", body, flags=re.M)
    chunks = [{"chunk_id": f"{meta['doc_id']}-{sec}", "doc_id": meta["doc_id"], "section": sec, "heading": head.strip(),
               "body": text_.strip(), "classification": meta["classification"]}
              for sec, head, text_ in zip(parts[1::3], parts[2::3], parts[3::3])]
    return meta, chunks


def load(root):
    docs, chunks = [], []
    for p in sorted((root / "corpus").glob("*.md")):
        meta, cs = parse_doc(p)
        docs.append(meta)
        chunks += cs
    facts = json.loads((root / "extraction" / "facts.json").read_text())
    doc_cls = {d["doc_id"]: d["classification"] for d in docs}
    for m in facts["meetings"]:
        m["classification"] = doc_cls[m["doc_id"]]  # a meeting is visible iff its doc is
    meet_cls = {m["meeting_id"]: m["classification"] for m in facts["meetings"]}
    for a in facts["attendance"]:
        a["classification"] = meet_cls[a["meeting_id"]]
    return docs, chunks, facts


def insert(db, table, rows):
    cols = [c[1] for c in db.execute(f"PRAGMA table_info({table})")]
    db.executemany(f"INSERT INTO {table}({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                   [[json.dumps(r[c]) if isinstance(r.get(c), list) else r.get(c) for c in cols] for r in rows])


def ingest(root):
    docs, chunks, facts = load(root)
    out = root / "build" / "db"
    out.mkdir(parents=True, exist_ok=True)
    # shortcut: one DB copy per nested level, upgrade to Postgres RLS when access is a matrix (department/deal team) rather than a strict hierarchy
    for level in LEVELS:
        path = out / f"{level}.sqlite"
        path.unlink(missing_ok=True)
        db = sqlite3.connect(path)
        db.executescript(SCHEMA)
        ok = lambda rows: [r for r in rows if rank(r["classification"]) <= rank(level)]
        insert(db, "documents", ok(docs))
        insert(db, "chunks", ok(chunks))
        insert(db, "chunks_fts", ok(chunks))
        insert(db, "meetings", ok(facts["meetings"]))
        # shortcut: people are visible to every clearance, upgrade when a person's existence is itself sensitive
        insert(db, "people", facts["people"])
        insert(db, "attendance", ok(facts["attendance"]))
        insert(db, "topics", ok(facts["topics"]))
        for table in FACT_TABLES:
            insert(db, table, ok(facts[table]))
        db.commit()
        db.close()
        print(f"{path}: {len(ok(docs))} docs, {len(ok(chunks))} chunks")


def root_arg(p=None):
    p = p or argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=PROJECT, help="dir holding corpus/, extraction/; build/ is written here")
    return p


if __name__ == "__main__":
    ingest(root_arg().parse_args().root.resolve())
