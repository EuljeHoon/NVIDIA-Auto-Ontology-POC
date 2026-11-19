"""Pipeline test without Bedrock: ingest + approve-by-default + candidate lookup + daily numbers, on a throwaway database.

Run: uv run python poc/test_pipeline.py      (needs poc/db_setup.sh first; no model or AWS calls)

Embeddings are replaced by a bag-of-words vector, and the extraction output is written by hand with real
quotes from the corpus. Checks:
- projects are matched by channel or name, not duplicated
- clear changes are applied at once (auto_rule) and flagged ones wait, writing nothing
- the candidate lookup for a new meeting only returns facts some attendee can see, current for them
"""
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path

DB = "leadership_pipeline_test"
os.environ["LEADERSHIP_DB"] = DB
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import extract  # noqa: E402
import ingest  # noqa: E402
from test_db import FAILS, expect, psql  # noqa: E402

ROOT = common.ROOT


def fake_embed(texts, input_type):
    out = []
    for t in texts:
        v = [0.0] * common.EMBED_DIM
        for w in re.findall(r"[a-z]+", t.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % common.EMBED_DIM] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append([x / n for x in v])
    return out


common.embed = ingest.embed = extract.embed = fake_embed


def q(doc, text):
    body = common.load_doc(common.doc_path(doc))[1]
    i = body.index(text)
    return {"quote": text, "quote_start": i, "quote_end": i + len(text)}


def meeting(doc):
    meta = common.load_doc(common.doc_path(doc))[0]
    people = extract.load_people()
    return {"meeting_id": meta["meeting_id"], "title": meta["title"], "date": meta["date"],
            "teams_channel": meta["teams_channel"] or None, "project": meta["project"],
            "level": min((people[a]["level"] for a in meta["attendees"]), key=common.RANK.get),
            "attendees": meta["attendees"]}


def fact(doc, n, kind, text, quote, **kw):
    key = {"decision": "summary", "action_item": "task", "risk": "description"}[kind]
    prefix = {"decision": "DE", "action_item": "A", "risk": "R"}[kind]
    return {"id": f"{doc}-{prefix}{n}", "kind": kind, "doc": doc, key: text, "project": "Service.AI", **q(doc, quote), **kw}


def change(doc, verb, target, kind, quote, frm=None, frm_kind=None, flags=()):
    return {"verb": verb, "target": target, "target_kind": kind, "from": frm, "from_kind": frm_kind,
            "new_value": None, "about": "", **q(doc, quote), "flags": list(flags)}


def metric(doc, n, measure, day, value, quote, who):
    return {"id": f"{doc}-M{n}", "doc": doc, "measure": measure, "for_date": day, "value": value,
            "reported_by": who, "project": "Service.AI", **q(doc, quote)}


PROV = {"kind": "llm_extracted", "generator": "poc/test_pipeline.py", "model_id": "fixture", "prompt_sha": "x", "git_commit": "x"}
OUT = {
    "D1": {"facts": [
        fact("D1", 1, "decision", "Start with a pilot of twenty dealers", "Then I'd propose we start with a pilot of twenty dealers.",
             status="proposed", proposed_by="Luis Moreno"),
        fact("D1", 2, "decision", "Support voice input so technicians can ask out loud",
             "I'd propose we support voice input, so a technician can just ask out loud.", status="proposed",
             proposed_by="Tomás Rivera"),
        fact("D1", 1, "action_item", "Rough year-one cost estimate",
             "Ana, your rough year-one cost estimate is due February twentieth.", owner="Ana Costa", due="2026-02-20")],
        "changes": []},
    "D2": {"facts": [], "changes": [
        change("D2", "completes", "D1-A1", "action_item", "Ana's rough year-one cost estimate is done, by the way")]},
    "D3": {"facts": [
        fact("D3", 1, "action_item", "Tell Luis the pilot is approved",
             "Elena, tell Luis the pilot is approved, with the June first date and the two million, by March seventeenth.",
             owner="Elena Park", due="2026-03-17")],
        "changes": []},
    "D4": {"facts": [
        fact("D4", 1, "decision", "Pilot of twenty dealers approved, may grow beyond twenty",
             "So decided: you may grow the pilot beyond twenty dealers if it fits the two million.", status="decided")],
        "changes": [
        change("D4", "approves", "D1-DE1", "decision", "Treat them as decided now, not as proposals.", "D4-DE1", "decision"),
        change("D4", "completes", "D3-A1", "action_item", "That's the thing I owed you, so that's done.")]},
    "D5": {"facts": [
        fact("D5", 1, "decision", "Pilot goes from twenty dealers to fifty dealers",
             "So decided: the pilot goes from twenty dealers to fifty dealers.", status="decided")],
        "changes": [
        change("D5", "replaces", "D4-DE1", "decision", "The pilot was twenty dealers.", "D5-DE1", "decision"),
        change("D5", "replaces", "D1-DE1", "decision", "The pilot was twenty dealers.", "D5-DE1", "decision"),
        change("D5", "rejects", "D1-DE2", "decision", "It's withdrawn, not postponed.", flags=["vague"])]},
    "D6": {"facts": [
        fact("D6", 1, "decision", "Lower the violence content filter on inputs from high to medium",
             "I'd propose we lower the violence content filter on inputs from high to medium.", status="proposed",
             proposed_by="Ben Carter")],
        "metrics": [metric("D6", 1, "daily_active_dealers", "2026-06-01", 12,
                           "Yesterday, June first, launch day: 12 dealers active", "Maya Brooks")],
        "changes": []},
    "D9": {"facts": [], "changes": [], "metrics": [
        metric("D9", 1, "daily_active_dealers", "2026-06-04", 62, "Yesterday, June fourth: 62 dealers active.", "Jordan Lee")]},
    "D10": {"facts": [], "changes": [], "metrics": [
        metric("D10", 1, "daily_active_dealers", "2026-06-04", 31,
               "A correction for Thursday, June fourth: it was 31 dealers active, not 62.", "Maya Brooks")]},
}


def main():
    psql(f"DROP DATABASE IF EXISTS {DB};", db="postgres")
    psql(f"CREATE DATABASE {DB};", db="postgres")
    try:
        psql("".join((ROOT / "db" / f).read_text() for f in ["01_schema.sql", "02_access.sql", "03_people.sql", "04_catalog.sql"]), db=DB)
        psql(f"GRANT CONNECT ON DATABASE {DB} TO PUBLIC;", db=DB)
        run()
    finally:
        psql(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE);", db="postgres")
    extract.close_lookups()
    print("OK" if not FAILS else f"{len(FAILS)} failed: {FAILS}")
    sys.exit(1 if FAILS else 0)


def as_(login, sql):
    with common.connect(login) as conn:
        return [r[0] if len(r) == 1 else r for r in conn.execute(sql).fetchall()]


def run():
    people = extract.load_people()
    with tempfile.TemporaryDirectory() as tmp, common.connect("ingest_writer") as conn:
        pmap = {n: (p["id"], p["level"]) for n, p in people.items()}
        for doc in ["D1", "D2", "D3", "D4"]:
            out = {"provenance": PROV, "doc_id": doc, "meeting": meeting(doc), "segments": [],
                   "unmatched_references": [], "rejected": [], **OUT[doc]}
            ingest.ingest_doc(conn, "fx", out, pmap)

        expect("one project for D1-D4 (channel, then name)", as_("ingest_writer", "SELECT project_id || ' ' || coalesce(teams_channel, '-') FROM kb.projects"),
               ["PR1 GDS / Service.AI"])
        expect("D1-D4 changes all applied automatically", as_("ingest_writer",
               "SELECT state || ' ' || count(*) FROM review.cards GROUP BY state"), ["auto_approved 3"])
        expect("auto_rule provenance on the events", as_("ingest_writer",
               "SELECT DISTINCT provenance FROM kb.fact_events"), ["auto_rule"])
        expect("embeddings stored", as_("ingest_writer", "SELECT count(*) FROM kb.decisions WHERE embedding IS NOT NULL"), [3])
        expect("Luis: proposal approved by D4", as_("u_p7", "SELECT status FROM kb.decisions_current WHERE decision_id='D1-DE1'"),
               ["approved"])
        expect("Ana: still a proposal (can't see D4)", as_("u_p8", "SELECT status FROM kb.decisions_current WHERE decision_id='D1-DE1'"),
               ["proposed"])
        expect("Karen: D3 task still open (D4 not visible)", as_("u_p1", "SELECT status FROM kb.action_items_current"), ["open"])
        expect("Elena: D3 task done", as_("u_p4", "SELECT status FROM kb.action_items_current WHERE action_id='D3-A1'"), ["done"])

        # Candidate lookup for D5 (Luis, Ana, Tomás): union of what each can see, current for them.
        [v] = fake_embed(["pilot of twenty dealers"], "search_query")
        c = extract.lookup(["svc_senior_director", "svc_director"], {"decision"}, {"PR1"}, v)
        with common.connect("ingest_writer") as c2:
            d5 = extract.lookup_logins(c2.cursor(), ["Luis Moreno", "Ana Costa", "Tomás Rivera"], people)
            d3 = extract.lookup_logins(c2.cursor(), ["Karen Holt", "Marcus Webb", "Elena Park"], people)
        expect("D5 looks up as 2 level logins, not 3 people", d5, ["svc_director", "svc_senior_director"])
        expect("D3 looks up as 2 level logins", d3, ["svc_ceo", "svc_vp"])
        expect("D5 candidates: D1 proposal (via directors) and D4 decision (via senior directors)", sorted(c), ["D1-DE1", "D1-DE2", "D4-DE1"])
        [v] = fake_embed(["Elena tells Luis the pilot is approved"], "search_query")
        expect("D5 candidates never include the CEO meeting's task", sorted(
            extract.lookup(["svc_senior_director", "svc_director"], {"action_item"}, {"PR1"}, v)), ["D1-A1"])
        [v] = fake_embed(["rough year-one cost estimate"], "search_query")
        expect("Elena+Luis candidates: none open (D1-A1 done for Luis, D3-A1 done in D4)", sorted(
            extract.lookup(["svc_vp", "svc_senior_director"], {"action_item"}, {"PR1"}, v)), [])
        expect("Ana alone: D1-A1 still open for her (D2 not visible)", sorted(
            extract.lookup(["svc_director"], {"action_item"}, {"PR1"}, v)), ["D1-A1"])

        out = {"provenance": PROV, "doc_id": "D5", "meeting": meeting("D5"), "segments": [],
               "unmatched_references": [], "rejected": [], **OUT["D5"]}
        ingest.ingest_doc(conn, "fx", out, pmap)
        expect("D5: two replaces applied, the vague one waits", as_("ingest_writer",
               "SELECT verb || ' ' || state FROM review.cards WHERE meeting_id='M5' ORDER BY review_id"),
               ["replaces auto_approved", "replaces auto_approved", "rejects pending"])
        expect("pending card wrote nothing", as_("ingest_writer",
               "SELECT count(*) FROM kb.fact_events WHERE fact_id='D1-DE2'"), [0])
        expect("Ana: 10-dealer proposal superseded by D5", as_("u_p8",
               "SELECT status FROM kb.decisions_current WHERE decision_id='D1-DE1'"), ["superseded"])
        expect("Ana: never sees the D4 link", as_("u_p8", "SELECT count(*) FROM kb.fact_links WHERE to_id='D4-DE1'"), [0])
        expect("Elena: D4 decision still stands (no D5)", as_("u_p4",
               "SELECT status FROM kb.decisions_current WHERE decision_id='D4-DE1'"), ["decided"])
        expect("Luis: thread D1 -> D4 -> D5", as_("u_p7",
               "SELECT thread_id || '/' || steps_from_start FROM kb.decision_threads WHERE decision_id='D5-DE1'"), ["D1-DE1/2"])
        expect("Ana: 50 dealers now", as_("u_p8", "SELECT summary FROM kb.decisions_current WHERE is_current AND summary ~ 'fifty'"),
               ["Pilot goes from twenty dealers to fifty dealers"])
        expect("Luis sees the pending card; Elena doesn't", (
            as_("u_p7", "SELECT count(*) FROM review.cards WHERE state='pending'"),
            as_("u_p4", "SELECT count(*) FROM review.cards WHERE state='pending'")), ([1], [0]))

        # Standups: engineers only. Their lookups run as svc_engineer and never reach a leadership fact.
        with common.connect("ingest_writer") as c2:
            eng = extract.lookup_logins(c2.cursor(), ["Priya Raman", "Ben Carter", "Sofia Mendes", "Jordan Lee",
                                                      "Maya Brooks"], people)
        expect("standup looks up as one login", eng, ["svc_engineer"])
        [v] = fake_embed(["pilot of twenty dealers"], "search_query")
        expect("standup candidates: no leadership decision", sorted(extract.lookup(eng, {"decision"}, {"PR1"}, v)), [])
        for doc in ["D6", "D9", "D10"]:
            out = {"provenance": PROV, "doc_id": doc, "meeting": meeting(doc), "segments": [],
                   "unmatched_references": [], "rejected": [], **OUT[doc]}
            ingest.ingest_doc(conn, "fx", out, pmap)
        expect("standups matched to Service.AI by name (own channel)", as_("ingest_writer",
               "SELECT DISTINCT project_id FROM kb.meetings WHERE classification='engineer'"), ["PR1"])
        expect("standup candidates now: the standup proposal only", sorted(extract.lookup(eng, {"decision"}, {"PR1"}, v)),
               ["D6-DE1"])
        expect("Priya: June 4 corrected to 31", as_("u_p11",
               "SELECT for_date::text || '=' || value::int || ' ' || corrected FROM kb.daily_metrics ORDER BY for_date"),
               ["2026-06-01=12 false", "2026-06-04=31 true"])
        expect("Luis and Ana: no standup, no daily number", (
            as_("u_p7", "SELECT count(*) FROM kb.daily_metrics"), as_("u_p8", "SELECT count(*) FROM kb.meetings WHERE classification='engineer'")),
            ([0], [0]))
        expect("Priya: no leadership decision", as_("u_p11", "SELECT decision_id FROM kb.decisions_current"), ["D6-DE1"])


if __name__ == "__main__":
    main()
