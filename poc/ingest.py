"""Load one extracted meeting into Postgres. One Bedrock call (embeddings), no model judgement.

Run:  uv run python poc/ingest.py --run demo --docs D1

Per meeting, in one transaction, as login ingest_writer (insert-only):
1. Project: matched by Teams channel, then by name similarity; created if nothing matches.
2. Meeting, attendance (from the invite, with each person's level), the whole transcript, search chunks.
3. New facts, each with an embedding of its wording (Cohere embed v4) for later lookups, and daily numbers.
4. Changes to earlier facts, one card each. Approve by default: a card with no flags is applied at once
   (provenance auto_rule, state auto_approved) and listed in the review page's audit tab, where a
   reviewer can undo it. A flagged card (vague, unsure_match, conflict, changed_later) waits as pending;
   nothing is written until a person approves it in poc/review_app.py.
"""
import argparse
import json
import sys

from psycopg.types.json import Jsonb

from common import ROOT, TURN, connect, doc_path, embed, load_doc, nice_date, speaker_at, vec
from extract import resolve_project

# verb -> (status change on the earlier fact by kind, link relation written when the change has a "from")
EFFECT = {
    "approves": ({"decision": "approved"}, "approves"),
    "replaces": ({"decision": "superseded", "action_item": "superseded"}, "replaces"),
    "reaffirms": ({}, "reaffirms"),
    "rejects": ({"decision": "withdrawn", "action_item": "dropped"}, "rejects"),
    "defers": ({"decision": "deferred"}, "defers"),
    "continues": ({}, "continues"),
    "resolves": ({"risk": "closed"}, "resolves"),
    "completes": ({"action_item": "done"}, None),
    "reschedules": ({}, None),
    "reassigns": ({}, None),
}
FLAG_WORDS = {"vague": "the statement is hedged or has no clear outcome",
              "unsure_match": "the system is not sure which earlier item is meant",
              "conflict": "a new decision contradicts this one without saying it replaces it",
              "changed_later": "a later meeting already changed this item"}


def make_chunks(doc, body, segments):
    turns = [m.start() for m in TURN.finditer(body)]
    ts = [m[1] for m in TURN.finditer(body)]
    seg = {ts.index(s["start"]): s["title"] for s in segments if s["start"] in ts}
    starts = sorted(set(seg) | {0})
    out = []
    for n, i in enumerate(starts):
        j = starts[n + 1] if n + 1 < len(starts) else len(turns)
        a = turns[i - 1] if i > 0 else 0
        b = turns[j] if j < len(turns) else len(body)
        out.append((f"{doc}-{n + 1:02d}", n + 1, a, b, seg.get(i, "Opening"), body[a:b]))
    return out


def project_for(cur, channel, name):
    pid, pname = resolve_project(cur, channel, name)
    if pid:
        return pid
    cur.execute("SELECT 'PR' || (coalesce(max(substr(project_id, 3)::int), 0) + 1) FROM kb.projects")
    pid = cur.fetchone()[0]
    cur.execute("INSERT INTO kb.projects (project_id, name, teams_channel) VALUES (%s, %s, %s)",
                (pid, pname, channel or None))
    print(f"  new project {pid} {pname}" + (f" (channel {channel})" if channel else ""))
    return pid


def fact_view(cur, kind, fid):
    """Plain-English description of an existing fact (ingest_writer sees all rows)."""
    table, col, text = {"decision": ("decisions", "decision_id", "summary"),
                        "action_item": ("action_items", "action_id", "task"),
                        "risk": ("risks", "risk_id", "description")}[kind]
    cur.execute(f"""SELECT f.{text}, f.meeting_id, m.title, m.held_on, f.quote, f.quote_start, f.doc_id
                    FROM kb.{table} f JOIN kb.meetings m USING (meeting_id) WHERE f.{col} = %s""", (fid,))
    row = cur.fetchone()
    if not row:
        return None
    text, mid, title, held, quote, qstart, did = row
    owner = due = None
    if kind == "action_item":
        cur.execute("""SELECT p.name, a.initial_due FROM kb.action_items a JOIN kb.people p ON p.person_id = a.owner_id
                       WHERE a.action_id = %s""", (fid,))
        owner, due = cur.fetchone()
    cur.execute("SELECT body FROM kb.documents WHERE doc_id = %s", (did,))
    speaker, _ = speaker_at(cur.fetchone()[0], qstart)
    return {"kind": kind, "text": text, "meeting_id": mid, "meeting": f"{title}, {nice_date(held)}",
            "when": nice_date(held), "held_on": held, "quote": quote, "speaker": speaker, "owner": owner, "due": due}


def headline(verb, old, new, value, names):
    o, n = f"“{old['text']}”", f"“{new['text']}”" if new else ""
    return {  # lambdas: build only the chosen verb's text (a reassign's value is a person id, not a date)
        "approves": lambda: f"An idea from {old['when']} becomes a decision. The idea: {o} The decision: {n}",
        "replaces": lambda: f"An earlier item is replaced. Before ({old['when']}): {o} Now: {n}",
        "reaffirms": lambda: f"An earlier decision is restated unchanged: {o}",
        "rejects": lambda: f"An earlier item is turned down or dropped: {o}",
        "defers": lambda: f"An earlier decision is put on hold: {o}",
        "continues": lambda: f"New work continues something from {old['when']}. Earlier: {o} New: {n}",
        "resolves": lambda: f"A risk is closed: {o}",
        "completes": lambda: f"{old['owner']}'s task is reported done: {o}",
        "reschedules": lambda: f"{old['owner']}'s task moves to {nice_date(value) if value else '?'}: {o}",
        "reassigns": lambda: f"{old['owner']}'s task goes to {names.get(value, value)}: {o}",
    }[verb]()


def operations(c, doc):
    """The rows an approved card writes."""
    status, rel = EFFECT[c["verb"]]
    quote = {"doc_id": doc, "quote_start": c["quote_start"], "quote_end": c["quote_end"], "quote": c["quote"]}
    ops = []
    if c["target_kind"] in status:
        ops.append({"type": "event", "fact_kind": c["target_kind"], "fact_id": c["target"], "change": "status",
                    "new_value": status[c["target_kind"]], "verb": c["verb"], **quote})
    if c["verb"] in ("reschedules", "reassigns"):
        ops.append({"type": "event", "fact_kind": "action_item", "fact_id": c["target"],
                    "change": "due" if c["verb"] == "reschedules" else "owner", "new_value": c["new_value"],
                    "verb": c["verb"], **quote})
    if rel and c.get("from"):
        ops.append({"type": "link", "from_kind": c["from_kind"], "from_id": c["from"], "relation": rel,
                    "to_kind": c["target_kind"], "to_id": c["target"], **quote})
    return ops


def ingest_doc(conn, run_id, out, people):
    doc, m = out["doc_id"], out["meeting"]
    meta, body = load_doc(doc_path(doc))
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM kb.documents WHERE doc_id = %s", (doc,))
    if cur.fetchone():
        print(f"{doc}: already ingested, skipped")
        return
    pv = out["provenance"]
    cur.execute("""INSERT INTO kb.runs (run_id, kind, generator, model_id, prompt_sha, git_commit)
                   VALUES (%s, 'llm_extracted', %s, %s, %s, %s) ON CONFLICT DO NOTHING""",
                (run_id, pv["generator"], pv["model_id"], pv["prompt_sha"], pv["git_commit"]))

    # 1-2. project, meeting, attendance, transcript, chunks
    project_id = project_for(cur, m.get("teams_channel"), m["project"])
    cur.execute("INSERT INTO kb.meetings VALUES (%s, %s, %s, %s, %s, %s)",
                (m["meeting_id"], m["title"], m["date"], m.get("teams_channel"), project_id, m["level"]))
    for i, name in enumerate(m["attendees"]):
        pid, level = people[name]
        cur.execute("INSERT INTO kb.attendance VALUES (%s, %s, %s, %s)",
                    (m["meeting_id"], pid, "chair" if i == 0 else "attendee", level))
    cur.execute("INSERT INTO kb.documents (doc_id, meeting_id, title, doc_type, held_on, body) "
                "VALUES (%s, %s, %s, 'transcript', %s, %s)", (doc, m["meeting_id"], m["title"], m["date"], body))
    chunks = make_chunks(doc, body, out["segments"])
    for cid, n, a, b, title, text in chunks:
        cur.execute("INSERT INTO kb.chunks (chunk_id, doc_id, meeting_id, ordinal, char_start, char_end, segment_title, body) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)", (cid, doc, m["meeting_id"], n, a, b, title, text))

    # 3. new facts, with embeddings
    facts = out["facts"]
    vectors = embed([f.get("summary") or f.get("task") or f.get("description") for f in facts], "search_document") if facts else []
    counts = {"decision": 0, "action_item": 0, "risk": 0}
    for f, v in zip(facts, vectors):
        pid = project_id if f["project"] == m["project"] else project_for(cur, None, f["project"])
        tail = (f["doc"], f["quote_start"], f["quote_end"], f["quote"], vec(v), run_id)
        if f["kind"] == "decision":
            cur.execute("""INSERT INTO kb.decisions (decision_id, meeting_id, project_id, summary, initial_status, proposed_by,
                             measure, amount, on_date, doc_id, quote_start, quote_end, quote, embedding, run_id, provenance)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'llm_extracted')""",
                        (f["id"], m["meeting_id"], pid, f["summary"], f["status"],
                         people[f["proposed_by"]][0] if f.get("proposed_by") else None,
                         f.get("measure"), f.get("amount") if f.get("measure") else None,
                         f.get("on_date") if f.get("measure") else None, *tail))
        elif f["kind"] == "action_item":
            cur.execute("""INSERT INTO kb.action_items (action_id, meeting_id, project_id, owner_id, task, initial_due,
                             doc_id, quote_start, quote_end, quote, embedding, run_id, provenance)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'llm_extracted')""",
                        (f["id"], m["meeting_id"], pid, people[f["owner"]][0], f["task"], f["due"], *tail))
        else:
            cur.execute("""INSERT INTO kb.risks (risk_id, meeting_id, project_id, raised_by, description, severity, mitigation,
                             doc_id, quote_start, quote_end, quote, embedding, run_id, provenance)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'llm_extracted')""",
                        (f["id"], m["meeting_id"], pid, people[f["raised_by"]][0] if f.get("raised_by") else None,
                         f["description"], f["severity"], f.get("mitigation"), *tail))
        counts[f["kind"]] += 1
    for r in out.get("metrics", []):
        pid = project_id if r["project"] == m["project"] else project_for(cur, None, r["project"])
        cur.execute("""INSERT INTO kb.metric_readings (reading_id, meeting_id, project_id, measure, for_date, value, breakdown,
                         reported_by, doc_id, quote_start, quote_end, quote, run_id, provenance)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'llm_extracted')""",
                    (r["id"], m["meeting_id"], pid, r["measure"], r["for_date"], r["value"], r.get("breakdown") or None,
                     people[r["reported_by"]][0] if r.get("reported_by") else None,
                     r["doc"], r["quote_start"], r["quote_end"], r["quote"], run_id))

    # 4. one card per change to an earlier fact; applied at once unless flagged
    cur.execute("INSERT INTO review.runs (doc_id, model_id) VALUES (%s, %s) RETURNING run_id", (doc, pv["model_id"]))
    review_run = cur.fetchone()[0]
    names = {pid: name for name, (pid, _) in people.items()}
    new_by_id = {f["id"]: {"text": f.get("summary") or f.get("task") or f.get("description")} for f in facts}
    n_auto = n_pending = 0
    for c in out["changes"]:
        old = fact_view(cur, c["target_kind"], c["target"])
        cur.execute("""SELECT 1 FROM kb.fact_events e JOIN kb.meetings x USING (meeting_id)
                       WHERE e.fact_kind = %s AND e.fact_id = %s AND x.held_on > %s AND e.revoked_at IS NULL""",
                    (c["target_kind"], c["target"], m["date"]))
        flags = c["flags"] + (["changed_later"] if cur.fetchone() else [])
        speaker, ts = speaker_at(body, c["quote_start"])
        display = {"new_meeting": f"{m['title']}, {nice_date(m['date'])}", "new_speaker": speaker, "new_time": ts,
                   "old_meeting": old["meeting"], "old_speaker": old["speaker"], "about": c.get("about"),
                   "flags": [FLAG_WORDS[f] for f in flags],
                   "choices": ["approved", "kept_separate", "rejected"] if c["verb"] == "replaces" else ["approved", "rejected"]}
        state = "pending" if flags else "auto_approved"
        cur.execute("""INSERT INTO review.cards (run_id, meeting_id, target_kind, target_id, verb, headline, new_quote,
                         old_quote, old_meeting_id, flags, operation, state, reviewer, decided_at)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CASE WHEN %s THEN now() END)
                       RETURNING review_id""",
                    (review_run, m["meeting_id"], c["target_kind"], c["target"], c["verb"],
                     headline(c["verb"], old, new_by_id.get(c.get("from")), c.get("new_value"), names),
                     c["quote"], old["quote"], old["meeting_id"], flags,
                     Jsonb({"apply": operations(c, doc), "display": display, "run_id": run_id}), state,
                     None if flags else "auto_rule", not flags))
        card_id = cur.fetchone()[0]
        if flags:
            n_pending += 1
        else:
            apply_card(cur, card_id, provenance="auto_rule")
            n_auto += 1
    close_run_if_done(cur, review_run=review_run)
    conn.commit()
    print(f"{doc}: {len(chunks)} chunks; {counts['decision']} decisions, {counts['action_item']} action items, "
          f"{counts['risk']} risks, {len(out.get('metrics', []))} daily numbers added; {n_auto} changes applied automatically, {n_pending} waiting for review")


def apply_card(cur, card_id, provenance):
    """Write an approved card's rows. Runs as ingest_writer. Safe to call twice."""
    cur.execute("SELECT operation, meeting_id, state, applied_at FROM review.cards WHERE review_id = %s", (card_id,))
    op, meeting_id, state, applied_at = cur.fetchone()
    if state not in ("approved", "auto_approved") or applied_at:
        return False
    for a in op["apply"]:
        if a["type"] == "event":
            cur.execute("""INSERT INTO kb.fact_events (fact_kind, fact_id, change, new_value, verb, meeting_id, doc_id,
                             quote_start, quote_end, quote, run_id, provenance, review_id)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (a["fact_kind"], a["fact_id"], a["change"], a["new_value"], a["verb"], meeting_id, a["doc_id"],
                         a["quote_start"], a["quote_end"], a["quote"], op["run_id"], provenance, card_id))
        else:
            cur.execute("""INSERT INTO kb.fact_links (from_kind, from_id, relation, to_kind, to_id, meeting_id, doc_id,
                             quote_start, quote_end, quote, run_id, provenance, review_id)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING""",
                        (a["from_kind"], a["from_id"], a["relation"], a["to_kind"], a["to_id"], meeting_id, a["doc_id"],
                         a["quote_start"], a["quote_end"], a["quote"], op["run_id"], provenance, card_id))
    cur.execute("UPDATE review.cards SET applied_at = now() WHERE review_id = %s", (card_id,))
    close_run_if_done(cur, card_id=card_id)
    return True


def close_run_if_done(cur, card_id=None, review_run=None):
    """Mark the meeting's review run applied once no card in it is still pending."""
    cur.execute("""UPDATE review.runs r SET state = 'applied'
                   WHERE r.run_id = coalesce(%s, (SELECT run_id FROM review.cards WHERE review_id = %s))
                     AND NOT EXISTS (SELECT 1 FROM review.cards p WHERE p.run_id = r.run_id AND p.state = 'pending')""",
                (review_run, card_id))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--docs", required=True, help="comma-separated, e.g. D1,D2")
    args = ap.parse_args()
    run_dir = ROOT / "extraction" / "runs" / args.run
    with connect("ingest_writer") as conn:
        cur = conn.cursor()
        cur.execute("SELECT name, person_id, level FROM kb.people")
        people = {n: (p, lv) for n, p, lv in cur.fetchall()}
        for doc in args.docs.split(","):
            out = json.loads((run_dir / f"{doc}.json").read_text())
            ingest_doc(conn, args.run, out, people)


if __name__ == "__main__":
    sys.exit(main())
