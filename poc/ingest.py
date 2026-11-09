"""Load a saved extraction run into Postgres. Makes no model calls.

Run:  uv run python poc/ingest.py --run RUN --docs D1,D2,D3,D4,D5 --baseline   # build the starting state
      uv run python poc/ingest.py --run RUN --docs D6                           # a new meeting arrives

Per meeting, in one transaction, as login ingest_writer (insert-only):
1. Meeting, attendance (from the invite), the whole transcript, and search chunks cut at speaker turns
   on the topic segments the model proposed (one turn of overlap with the previous chunk).
2. New facts (decisions, proposals, action items, risks) go in directly: they change nothing earlier.
3. Anything that touches an EARLIER fact (done, due date moved, revised, scrapped, adopted, linked)
   becomes a card in the human review queue, written in plain sentences. Nothing earlier changes until a
   person approves the card in poc/review_app.py.
   --baseline is for building history only: the cards are stored as approved by "baseline-setup" and
   applied at once. Their events keep provenance llm_extracted, because no person reviewed them.
"""
import argparse
import json
import sys

from psycopg.types.json import Jsonb

from common import RANK, ROOT, TURN, connect, doc_path, load_doc, nice_date, speaker_at

BASELINE_REVIEWER = "baseline-setup"


def strictest(*levels):
    return max(levels, key=RANK.get)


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


def fact_view(cur, fid):
    """Plain-English description of an existing fact (ingest_writer sees all rows)."""
    cur.execute("""
        SELECT 'decision', d.summary, d.meeting_id, m.title, m.held_on, d.quote, d.quote_start, d.doc_id, NULL, NULL
          FROM kb.decisions d JOIN kb.meetings m USING (meeting_id) WHERE d.decision_id = %(id)s
        UNION ALL
        SELECT 'action_item', a.task, a.meeting_id, m.title, m.held_on, a.quote, a.quote_start, a.doc_id, p.name, c.due
          FROM kb.action_items a JOIN kb.meetings m USING (meeting_id) JOIN kb.people p ON p.person_id = a.owner_id
          JOIN kb.action_items_current c USING (action_id) WHERE a.action_id = %(id)s
        UNION ALL
        SELECT 'risk', r.description, r.meeting_id, m.title, m.held_on, r.quote, r.quote_start, r.doc_id, NULL, NULL
          FROM kb.risks r JOIN kb.meetings m USING (meeting_id) WHERE r.risk_id = %(id)s""", {"id": fid})
    row = cur.fetchone()
    if not row:
        return None
    kind, text, mid, title, held, quote, qstart, did, owner, due = row
    cur.execute("SELECT body FROM kb.documents WHERE doc_id = %s", (did,))
    speaker, _ = speaker_at(cur.fetchone()[0], qstart)
    return {"kind": kind, "text": text, "meeting_id": mid, "meeting": f"{title}, {nice_date(held)}",
            "when": nice_date(held), "quote": quote, "speaker": speaker, "owner": owner, "due": due}


def headline(op, F):
    kind, x = op
    if kind == "link":
        new, old = F[x["from"]], F[x["to"]]
        return {
            "revises": f"An earlier decision is replaced. Before ({old['when']}): “{old['text']}” "
                       f"Now: “{new['text']}”",
            "adopts": f"An idea from {old['when']} becomes a decision. The idea: “{old['text']}” "
                      f"The decision: “{new['text']}”",
            "confirms": f"An earlier recommendation is made final: “{new['text']}”",
            "follows_up": f"New work continues something from {old['when']}. New: “{new['text']}” "
                          f"Earlier: “{old['text']}”",
        }[x["relation"]]
    old = F[x["target"]]
    if x["change"] == "due":
        return (f"{old['owner']}'s task moves from {nice_date(old['due'])} to {nice_date(x['new_value'])}: "
                f"“{old['text']}”")
    v = x["new_value"]
    if old["kind"] == "action_item":
        return f"{old['owner']}'s task is reported {'done' if v == 'done' else 'dropped'}: “{old['text']}”"
    if old["kind"] == "risk":
        return f"A risk is closed: “{old['text']}”"
    return {"scrapped": f"An earlier decision is withdrawn, with nothing replacing it: “{old['text']}”",
            "revised": f"An earlier decision is changed by this meeting: “{old['text']}”",
            "decided": f"An earlier idea becomes a decision: “{old['text']}”"}.get(v, f"Status becomes {v}: “{old['text']}”")


def build_cards(out, F):
    """Group a revises/adopts link with the matching status change on the same earlier fact."""
    changes, cards, used = out["changes"], [], set()
    for l in out["links"]:
        ops = [("link", l)]
        if l["relation"] in ("revises", "adopts"):
            for i, c in enumerate(changes):
                if i not in used and c["target"] == l["to"] and c["change"] == "status":
                    ops.append(("change", c))
                    used.add(i)
        cards.append(ops)
    cards += [[("change", c)] for i, c in enumerate(changes) if i not in used]
    return cards


def ingest_doc(conn, run_id, out, people, baseline):
    doc, m = out["doc_id"], out["meeting"]
    level = m["level"]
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

    # 1. meeting, attendance, transcript, chunks
    cur.execute("INSERT INTO kb.meetings VALUES (%s, %s, %s, %s, %s)",
                (m["meeting_id"], m["title"], m["date"], m.get("project") or meta["project"], level))
    for i, name in enumerate(m["attendees"]):
        cur.execute("INSERT INTO kb.attendance VALUES (%s, %s, %s, %s)",
                    (m["meeting_id"], people[name], "chair" if i == 0 else "attendee", level))
    cur.execute("INSERT INTO kb.documents (doc_id, meeting_id, title, doc_type, held_on, classification, body) "
                "VALUES (%s, %s, %s, 'transcript', %s, %s, %s)", (doc, m["meeting_id"], m["title"], m["date"], level, body))
    chunks = make_chunks(doc, body, out["segments"])
    for cid, n, a, b, title, text in chunks:
        cur.execute("INSERT INTO kb.chunks (chunk_id, doc_id, meeting_id, ordinal, char_start, char_end, segment_title, "
                    "body, classification) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (cid, doc, m["meeting_id"], n, a, b, title, text, level))

    # 2. new facts
    cur.execute("SELECT lower(name), topic_id FROM kb.topics")
    topics = dict(cur.fetchall())
    cur.execute("SELECT coalesce(max(substr(topic_id, 2)::int), 0) FROM kb.topics")
    next_topic = cur.fetchone()[0] + 1
    counts = {"decision": 0, "action_item": 0, "risk": 0}
    for f in out["facts"]:
        if f["topic"].lower() not in topics:
            tid = f"T{next_topic}"
            next_topic += 1
            cur.execute("INSERT INTO kb.topics VALUES (%s, %s, '{}', %s, %s, 'llm_extracted')", (tid, f["topic"], level, run_id))
            topics[f["topic"].lower()] = tid
        common = (m["meeting_id"], topics[f["topic"].lower()])
        tail = (doc, f["quote_start"], f["quote_end"], f["quote"], level, run_id)
        if f["kind"] == "decision":
            cur.execute("INSERT INTO kb.decisions VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'llm_extracted')",
                        (f["id"], *common, f["summary"], f["status"], people.get(f.get("proposed_by")), *tail))
        elif f["kind"] == "action_item":
            cur.execute("INSERT INTO kb.action_items VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'llm_extracted')",
                        (f["id"], *common, people[f["owner"]], f["task"], f["due"], *tail))
        else:
            cur.execute("INSERT INTO kb.risks VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'llm_extracted')",
                        (f["id"], *common, people.get(f.get("raised_by")), f["description"], f["severity"],
                         f.get("mitigation"), *tail))
        counts[f["kind"]] += 1

    # 3. review cards for anything touching earlier facts
    cur.execute("INSERT INTO review.runs (doc_id, model_id, state) VALUES (%s, %s, 'awaiting_review') RETURNING run_id",
                (doc, pv["model_id"]))
    review_run = cur.fetchone()[0]
    ids = {x["to"] for x in out["links"]} | {x["from"] for x in out["links"]} | {x["target"] for x in out["changes"]}
    F = {i: fact_view(cur, i) for i in ids}
    n_cards = 0
    for ops in build_cards(out, F):
        primary = ops[0][1]
        old_id = primary.get("to") or primary["target"]
        old = F[old_id]
        new_speaker, new_ts = speaker_at(body, primary["quote_start"])
        apply = []
        for kind, x in ops:
            if kind == "change":
                apply.append({"type": "change", "fact_kind": F[x["target"]]["kind"], "fact_id": x["target"],
                              "change": x["change"], "new_value": x["new_value"], "reason": x.get("reason"),
                              "doc_id": doc, "quote_start": x["quote_start"], "quote_end": x["quote_end"],
                              "quote": x["quote"], "classification": x["level"]})
            else:
                apply.append({"type": "link", "from_kind": x["from_kind"], "from_id": x["from"], "relation": x["relation"],
                              "to_kind": x["to_kind"], "to_id": x["to"], "doc_id": doc, "quote_start": x["quote_start"],
                              "quote_end": x["quote_end"], "quote": x["quote"], "classification": x["level"]})
        revises = primary.get("relation") == "revises"
        display = {"new_meeting": f"{m['title']}, {nice_date(m['date'])}", "meeting_level": level, "new_speaker": new_speaker, "new_time": new_ts,
                   "old_meeting": old["meeting"], "old_speaker": old["speaker"],
                   "reason": next((x.get("reason") for _, x in ops if x.get("reason") and not x.get("derived")), None),
                   "choices": ["approved", "kept_separate", "rejected"] if revises else ["approved", "rejected"]}
        level_card = strictest(*(a["classification"] for a in apply))
        state = "approved" if baseline else "pending"
        cur.execute("""INSERT INTO review.cards (run_id, meeting_id, headline, new_quote, old_quote, old_meeting_id,
                         operation, classification, state, reviewer, note, decided_at)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CASE WHEN %s THEN now() END)
                       RETURNING review_id""",
                    (review_run, m["meeting_id"], headline(ops[0], F), primary["quote"], old["quote"], old["meeting_id"],
                     Jsonb({"apply": apply, "display": display, "run_id": run_id}), level_card, state,
                     BASELINE_REVIEWER if baseline else None,
                     "Approved in bulk to build the starting state; no person reviewed it." if baseline else None, baseline))
        card_id = cur.fetchone()[0]
        if baseline:
            apply_card(cur, card_id, provenance="llm_extracted")
        n_cards += 1
    if baseline or not n_cards:
        cur.execute("UPDATE review.runs SET state = 'applied' WHERE run_id = %s", (review_run,))
    conn.commit()
    print(f"{doc} ({level}): {len(chunks)} chunks, {counts['decision']} decisions, {counts['action_item']} action items, "
          f"{counts['risk']} risks added; {n_cards} review cards " + ("applied as baseline" if baseline else "waiting for review"))


def apply_card(cur, card_id, provenance):
    """Write an approved card's changes. Runs as ingest_writer. Safe to call twice."""
    cur.execute("SELECT operation, meeting_id, state, applied_at FROM review.cards WHERE review_id = %s", (card_id,))
    op, meeting_id, state, applied_at = cur.fetchone()
    if state != "approved" or applied_at:
        return False
    for a in op["apply"]:
        if a["type"] == "change":
            cur.execute("""INSERT INTO kb.fact_events (fact_kind, fact_id, change, new_value, reason, meeting_id, doc_id,
                             quote_start, quote_end, quote, classification, run_id, provenance, review_id)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (a["fact_kind"], a["fact_id"], a["change"], a["new_value"], a["reason"], meeting_id, a["doc_id"],
                         a["quote_start"], a["quote_end"], a["quote"], a["classification"], op["run_id"], provenance, card_id))
        else:
            cur.execute("""INSERT INTO kb.fact_links (from_kind, from_id, relation, to_kind, to_id, meeting_id, doc_id,
                             quote_start, quote_end, quote, classification, run_id, provenance, review_id)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING""",
                        (a["from_kind"], a["from_id"], a["relation"], a["to_kind"], a["to_id"], meeting_id, a["doc_id"],
                         a["quote_start"], a["quote_end"], a["quote"], a["classification"], op["run_id"], provenance, card_id))
    cur.execute("UPDATE review.cards SET applied_at = now() WHERE review_id = %s", (card_id,))
    close_run_if_done(cur, card_id)
    return True


def close_run_if_done(cur, card_id):
    """Mark the meeting's review run applied once no card in it is still pending."""
    cur.execute("""UPDATE review.runs r SET state = 'applied' FROM review.cards c
                   WHERE c.review_id = %s AND r.run_id = c.run_id
                     AND NOT EXISTS (SELECT 1 FROM review.cards p WHERE p.run_id = r.run_id AND p.state = 'pending')""",
                (card_id,))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--docs", required=True, help="comma-separated, e.g. D1,D2")
    ap.add_argument("--baseline", action="store_true", help="auto-approve review cards (building history only)")
    args = ap.parse_args()
    run_dir = ROOT / "extraction" / "runs" / args.run
    with connect("ingest_writer") as conn:
        cur = conn.cursor()
        cur.execute("SELECT name, person_id FROM kb.people")
        people = dict(cur.fetchall())
        for doc in sorted(args.docs.split(","), key=lambda d: int(d[1:])):
            out = json.loads((run_dir / f"{doc}.json").read_text())
            ingest_doc(conn, args.run, out, people, args.baseline)


if __name__ == "__main__":
    sys.exit(main())
