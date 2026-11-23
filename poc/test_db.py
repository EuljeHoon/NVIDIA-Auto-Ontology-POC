"""Access-control tests for the facts Postgres. Run: uv run python poc/test_db.py   (needs poc/db_setup.sh first)

Builds a throwaway database `leadership_test` from db/01..04, loads a small fixture shaped like the
D1-D15 story (docs/scenario.md) as ingest_writer, queries as each login, then drops the database.
Logins connect over the container's local socket, so session_user is the real login (what RLS keys on).

Reporting model: a meeting is visible to its attendees and to everyone at an attendee's level.
  M1, M5 (Luis sd, Ana dir, Tomás dir)  -> directors and senior directors
  M2 (Elena vp, Luis sd, David vp)      -> senior directors and VPs
  M3 (Karen ceo, Marcus vp, Elena vp)   -> VPs and the CEO
  M4 (Elena vp, Luis sd)                -> senior directors and VPs
  M6, M10 (Priya, Ben: engineers)       -> engineers only; no leader, and engineers see no leadership meeting
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = "leadership_test"
FAILS = []


def psql(sql, user="postgres", db=DB, ok=True):
    r = subprocess.run([os.environ.get("CTR", "finch"), "exec", "-i", "leadership-pg", "psql", "-X", "-At", "-F", "|", "-v", "ON_ERROR_STOP=1",
                        "-U", user, "-d", db], input=sql, capture_output=True, text=True)
    if ok and r.returncode:
        sys.exit(f"psql as {user} failed:\n{sql[:300]}\n{r.stderr[-800:]}")
    return r


def rows(sql, user):
    return [line for line in psql(sql, user).stdout.splitlines() if line]


def ids(sql, user):
    return sorted(line.split("|")[0] for line in rows(sql, user))


def expect(name, got, want):
    status = "ok  " if got == want else "FAIL"
    if got != want:
        FAILS.append(name)
    print(f"{status} {name}: {got}" + ("" if got == want else f"   want {want}"))


def denied(name, sql, user):
    r = psql(sql, user, ok=False)
    expect(name, "denied" if r.returncode and "permission denied" in r.stderr else f"allowed ({r.stderr.strip()[:60]})", "denied")


Q = "'quote text'"
FIXTURE = f"""
INSERT INTO kb.runs (run_id, kind, generator) VALUES ('fx', 'fixture', 'poc/test_db.py');
INSERT INTO kb.projects VALUES ('PR1','Service.AI','{{service ai}}','GDS / Service.AI'), ('PR2','Secret project','{{}}',NULL);
INSERT INTO kb.meetings VALUES
 ('M1','Idea session','2026-02-10','GDS / Service.AI','PR1','director'),
 ('M2','Pitch to the VP','2026-02-24',NULL,'PR1','senior_director'),
 ('M3','CEO review','2026-03-10','Executive staff','PR1','vp'),
 ('M4','Approval and plan','2026-03-17',NULL,'PR1','senior_director'),
 ('M5','Delivery check-in','2026-05-18','GDS / Service.AI','PR1','director'),
 ('M6','Engineering standup','2026-06-02','Service.AI Engineering','PR1','engineer'),
 ('M10','Engineering standup','2026-06-08','Service.AI Engineering','PR1','engineer');
INSERT INTO kb.attendance VALUES
 ('M1','P7','chair','senior_director'),('M1','P8','attendee','director'),('M1','P10','attendee','director'),
 ('M2','P4','chair','vp'),('M2','P7','attendee','senior_director'),('M2','P5','attendee','vp'),
 ('M3','P1','chair','ceo'),('M3','P2','attendee','vp'),('M3','P4','attendee','vp'),
 ('M4','P4','chair','vp'),('M4','P7','attendee','senior_director'),
 ('M5','P7','chair','senior_director'),('M5','P8','attendee','director'),('M5','P10','attendee','director'),
 ('M6','P11','chair','engineer'),('M6','P12','attendee','engineer'),
 ('M10','P11','chair','engineer'),('M10','P12','attendee','engineer');
INSERT INTO kb.documents (doc_id, meeting_id, title, doc_type, held_on, body) VALUES
 ('D1','M1','Idea','transcript','2026-02-10',{Q}), ('D2','M2','Pitch','transcript','2026-02-24',{Q}),
 ('D3','M3','CEO','transcript','2026-03-10',{Q}), ('D4','M4','Approval','transcript','2026-03-17',{Q}),
 ('D5','M5','Check-in','transcript','2026-05-18',{Q}),
 ('D6','M6','Standup','transcript','2026-06-02',{Q}), ('D10','M10','Standup','transcript','2026-06-08',{Q});
INSERT INTO kb.chunks (chunk_id, doc_id, meeting_id, ordinal, char_start, char_end, body) VALUES
 ('D1-01','D1','M1',1,0,10,'ten dealers'), ('D3-01','D3','M3',1,0,10,'one point five cap');
INSERT INTO kb.decisions (decision_id, meeting_id, project_id, summary, initial_status, proposed_by, doc_id,
                          quote_start, quote_end, quote, run_id, provenance) VALUES
 ('DE1','M1','PR1','Pilot of 20 dealers','proposed','P7','D1',0,5,'quote','fx','fixture'),
 ('DE2','M1','PR1','Voice input','proposed','P10','D1',0,5,'quote','fx','fixture'),
 ('DE3','M2','PR1','Elena sponsors Service.AI','decided',NULL,'D2',0,5,'quote','fx','fixture'),
 ('DE4','M3','PR1','Year-one funding of 2M','decided',NULL,'D3',0,5,'quote','fx','fixture'),
 ('DE5','M4','PR1','Pilot approved at 20 dealers','decided',NULL,'D4',0,5,'quote','fx','fixture'),
 ('DE6','M5','PR1','Pilot expands to 50 dealers','decided',NULL,'D5',0,5,'quote','fx','fixture'),
 ('DE7','M6','PR1','Lower the violence filter on inputs to medium','proposed','P12','D6',0,5,'quote','fx','fixture');
INSERT INTO kb.action_items (action_id, meeting_id, project_id, owner_id, task, initial_due, doc_id,
                             quote_start, quote_end, quote, run_id, provenance) VALUES
 ('A1','M1','PR1','P8','Cost estimate','2026-02-20','D1',0,5,'quote','fx','fixture'),
 ('A2','M2','PR1','P7','Business case','2026-03-06','D2',0,5,'quote','fx','fixture'),
 ('A3','M3','PR1','P4','Tell Luis it is approved','2026-03-17','D3',0,5,'quote','fx','fixture'),
 ('A4','M4','PR1','P7','Implementation plan','2026-04-30','D4',0,5,'quote','fx','fixture');
INSERT INTO review.runs (doc_id, model_id) VALUES ('D5','fixture');
INSERT INTO review.cards (run_id, meeting_id, target_kind, target_id, verb, headline, new_quote, operation, state, applied_at) VALUES
 (1,'M5','decision','DE5','replaces','The pilot grows from 10 to 20 dealers.','quote','{{}}','pending',NULL),
 (1,'M5','decision','DE2','rejects','Voice input is dropped.','quote','{{}}','pending',NULL),
 (1,'M3','action_item','A2','completes','Luis''s business case is done.','quote','{{}}','auto_approved',now()),
 (1,'M5','action_item','A4','completes','Luis''s plan is done.','quote','{{}}','auto_approved',now()),
 (1,'M10','decision','DE7','approves','The violence filter change is decided.','quote','{{}}','pending',NULL);
INSERT INTO kb.fact_events (fact_kind, fact_id, change, new_value, verb, meeting_id, doc_id, quote_start, quote_end,
                            quote, run_id, provenance, review_id, revoked_at, revoked_by) VALUES
 ('action_item','A1','status','done','completes','M2','D2',0,5,'quote','fx','fixture',NULL,NULL,NULL),
 ('action_item','A2','status','done','completes','M3','D3',0,5,'quote','fx','fixture',3,NULL,NULL),
 ('decision','DE1','status','approved','approves','M4','D4',0,5,'quote','fx','fixture',NULL,NULL,NULL),
 ('action_item','A3','status','done','completes','M4','D4',0,5,'quote','fx','fixture',NULL,NULL,NULL),
 ('decision','DE5','status','superseded','replaces','M5','D5',0,5,'quote','fx','fixture',NULL,NULL,NULL),
 ('decision','DE1','status','superseded','replaces','M5','D5',0,5,'quote','fx','fixture',NULL,NULL,NULL),
 ('decision','DE2','status','withdrawn','rejects','M5','D5',0,5,'quote','fx','fixture',NULL,NULL,NULL),
 ('action_item','A4','status','done','completes','M5','D5',0,5,'quote','fx','fixture',4,now(),'u_p7'),
 ('action_item','A2','due','2026-03-09','reschedules','M2','D2',0,5,'quote','fx','fixture',NULL,NULL,NULL),
 ('action_item','A2','owner','P8','reassigns','M2','D2',0,5,'quote','fx','fixture',NULL,NULL,NULL);
INSERT INTO kb.fact_links (from_kind, from_id, relation, to_kind, to_id, meeting_id, doc_id, quote_start, quote_end,
                           quote, run_id, provenance, revoked_at, revoked_by) VALUES
 ('decision','DE5','approves','decision','DE1','M4','D4',0,5,'quote','fx','fixture',NULL,NULL),
 ('decision','DE6','replaces','decision','DE5','M5','D5',0,5,'quote','fx','fixture',NULL,NULL),
 ('decision','DE6','replaces','decision','DE1','M5','D5',0,5,'quote','fx','fixture',NULL,NULL),
 ('decision','DE6','reaffirms','decision','DE2','M5','D5',0,5,'quote','fx','fixture',now(),'u_p7');
 INSERT INTO kb.metric_readings (reading_id, meeting_id, project_id, measure, for_date, value, breakdown, reported_by,
                              doc_id, quote_start, quote_end, quote, run_id, provenance) VALUES
 ('D6-M1','M6','PR1','daily_active_dealers','2026-06-01',12,NULL,'P11','D6',0,5,'quote','fx','fixture'),
 ('D6-M2','M6','PR1','daily_active_dealers','2026-06-04',62,NULL,'P12','D6',0,5,'quote','fx','fixture'),
 ('D6-M3','M6','PR1','guardrail_interventions','2026-06-01',9,NULL,'P12','D6',0,5,'quote','fx','fixture'),
 ('D6-M4','M6','PR1','guardrail_interventions','2026-06-01',6,'violence filter','P12','D6',0,5,'quote','fx','fixture'),
 ('D10-M1','M10','PR1','daily_active_dealers','2026-06-04',31,NULL,'P11','D10',0,5,'quote','fx','fixture');
"""

MEASURE_FIXTURE = """UPDATE kb.decisions SET measure = 'pilot_dealers', amount = 20 WHERE decision_id IN ('DE1', 'DE5');
UPDATE kb.decisions SET measure = 'pilot_dealers', amount = 50 WHERE decision_id = 'DE6';
UPDATE kb.decisions SET measure = 'year_one_budget', amount = 2000000 WHERE decision_id = 'DE4';
"""  # fixture setup only, as the owner

DECISIONS = "SELECT decision_id FROM kb.decisions"
MEETINGS = "SELECT meeting_id FROM kb.meetings"
STATUS = "SELECT decision_id || '=' || status FROM kb.decisions_current ORDER BY 1"
ACTIONS = "SELECT action_id || '=' || status FROM kb.action_items_current ORDER BY 1"
LINKS = "SELECT from_id || ' ' || relation || ' ' || to_id FROM kb.fact_links WHERE revoked_at IS NULL ORDER BY 1"
THREADS = "SELECT decision_id || '>' || thread_id || '/' || steps_from_start FROM kb.decision_threads ORDER BY 1"


def main():
    psql(f"DROP DATABASE IF EXISTS {DB};", db="postgres")
    psql(f"CREATE DATABASE {DB};", db="postgres")
    try:
        psql("".join((ROOT / "db" / f).read_text() for f in ["01_schema.sql", "02_access.sql", "03_people.sql", "04_catalog.sql"]))
        psql(f"GRANT CONNECT ON DATABASE {DB} TO PUBLIC;")
        psql(FIXTURE, user="ingest_writer")
        psql(MEASURE_FIXTURE)
        run_tests()
    finally:
        psql(f"DROP DATABASE IF EXISTS {DB};", db="postgres")
    print("OK" if not FAILS else f"{len(FAILS)} failed: {FAILS}")
    sys.exit(1 if FAILS else 0)


def run_tests():
    # Who sees which meeting: attended, or someone at your level attended. Rank gives nothing.
    expect("Ana (director, attended M1, M5) meetings", ids(MEETINGS, "u_p8"), ["M1", "M5"])
    expect("Tomás (director) meetings", ids(MEETINGS, "u_p10"), ["M1", "M5"])
    expect("Luis (senior director) meetings", ids(MEETINGS, "u_p7"), ["M1", "M2", "M4", "M5"])
    expect("Elena (vp) meetings", ids(MEETINGS, "u_p4"), ["M2", "M3", "M4"])
    expect("Marcus (vp, attended only M3) meetings by level", ids(MEETINGS, "u_p2"), ["M2", "M3", "M4"])
    expect("Karen (ceo) meetings: only the one a CEO attended", ids(MEETINGS, "u_p1"), ["M3"])
    expect("svc_director meetings", ids(MEETINGS, "svc_director"), ["M1", "M5"])
    # Level logins (used by extraction) see exactly what anyone at that level sees.
    for svc, person in [("svc_engineer", "u_p11"), ("svc_director", "u_p8"), ("svc_senior_director", "u_p7"), ("svc_vp", "u_p4"), ("svc_ceo", "u_p1")]:
        expect(f"{svc} sees what {person} sees", (ids(MEETINGS, svc), rows(STATUS, svc)),
               (ids(MEETINGS, person), rows(STATUS, person)))
    expect("Karen decisions", ids(DECISIONS, "u_p1"), ["DE4"])

    # Engineers and leaders never share a meeting, so neither sees the other's.
    expect("Priya (engineer) meetings: standups only", ids(MEETINGS, "u_p11"), ["M10", "M6"])
    expect("Maya (engineer, attended nothing here) sees standups by level", ids(MEETINGS, "u_p15"), ["M10", "M6"])
    expect("Priya decisions: no leadership decisions", ids(DECISIONS, "u_p11"), ["DE7"])
    for login, who in [("u_p1", "Karen"), ("u_p4", "Elena"), ("u_p7", "Luis"), ("u_p8", "Ana"), ("u_p10", "Tomás")]:
        expect(f"{who} sees no standup and no daily number", (
            [m for m in ids(MEETINGS, login) if m in ("M6", "M10")],
            rows("SELECT count(*) FROM kb.metric_readings", login), rows("SELECT count(*) FROM kb.daily_metrics", login)),
            ([], ["0"], ["0"]))
    expect("ao_catalog (director level) sees no daily number", rows("SELECT count(*) FROM kb.daily_metrics", "ao_catalog"), ["0"])
    denied("ao_catalog reads metric quotes", "SELECT quote FROM kb.metric_readings", "ao_catalog")

    # Daily numbers: the latest report per day wins; the corrected flag shows a change.
    DAILY = ("SELECT measure || ' ' || for_date || ' ' || coalesce(breakdown, 'total') || '=' || value::int || "
             "CASE WHEN corrected THEN ' corrected' ELSE '' END FROM kb.daily_metrics ORDER BY 1")
    expect("Priya daily numbers (June 4 corrected from 62 to 31)", rows(DAILY, "u_p11"), [
        "daily_active_dealers 2026-06-01 total=12", "daily_active_dealers 2026-06-04 total=31 corrected",
        "guardrail_interventions 2026-06-01 total=9", "guardrail_interventions 2026-06-01 violence filter=6"])
    expect("all readings kept, including the wrong one", rows("SELECT count(*) FROM kb.metric_readings", "u_p11"), ["5"])
    expect("Ana decisions", ids(DECISIONS, "u_p8"), ["DE1", "DE2", "DE6"])
    expect("Ana chunks", ids("SELECT chunk_id FROM kb.chunks", "u_p8"), ["D1-01"])
    expect("Karen chunks", ids("SELECT chunk_id FROM kb.chunks", "u_p1"), ["D3-01"])
    expect("Karen attendance rows (only M3)", len(rows("SELECT 1 FROM kb.attendance", "u_p1")), 3)
    expect("projects with no visible meeting are hidden", ids("SELECT project_id FROM kb.projects", "u_p1"), ["PR1"])

    # Current state moves only with changes whose meeting AND target you can see.
    expect("Ana current decisions", rows(STATUS, "u_p8"), ["DE1=superseded", "DE2=withdrawn", "DE6=decided"])
    expect("Luis current decisions", rows(STATUS, "u_p7"),
           ["DE1=superseded", "DE2=withdrawn", "DE3=decided", "DE5=superseded", "DE6=decided"])
    expect("Elena current decisions (no D5: still 10 dealers)", rows(STATUS, "u_p4"),
           ["DE3=decided", "DE4=decided", "DE5=decided"])
    expect("Karen current decisions (frozen at D3)", rows(STATUS, "u_p1"), ["DE4=decided"])
    expect("Luis is_current", ids("SELECT decision_id FROM kb.decisions_current WHERE is_current", "u_p7"), ["DE3", "DE6"])
    expect("Ana tasks (A1 done in M2, which she can't see)", rows(ACTIONS, "u_p8"), ["A1=open"])
    expect("Luis tasks (A2 done in M3 he can't see; A4 done was undone)", rows(ACTIONS, "u_p7"),
           ["A1=done", "A2=open", "A4=open"])
    expect("Elena tasks", rows(ACTIONS, "u_p4"), ["A2=done", "A3=done", "A4=open"])
    expect("Karen tasks (A3 done in M4, which she can't see)", rows(ACTIONS, "u_p1"), ["A3=open"])
    expect("Luis A2 rescheduled and reassigned", rows(
        "SELECT due || ' ' || owner_id || ' was ' || initial_due || ' ' || initial_owner_id FROM kb.action_items_current WHERE action_id='A2'",
        "u_p7"), ["2026-03-09 P8 was 2026-03-06 P7"])

    # Measures: "how many dealers" is a column read, current per person.
    DEALERS = "SELECT decision_id || '=' || amount::int FROM kb.decisions_current WHERE measure='pilot_dealers' AND is_current ORDER BY 1"
    expect("Ana dealers now", rows(DEALERS, "u_p8"), ["DE6=50"])
    expect("Luis dealers now", rows(DEALERS, "u_p7"), ["DE6=50"])
    expect("Elena dealers now (no D5)", rows(DEALERS, "u_p4"), ["DE5=20"])
    expect("Karen dealers (not in D3)", rows(DEALERS, "u_p1"), [])
    expect("Priya dealers (no leadership meeting)", rows(DEALERS, "u_p11"), [])
    expect("ao_catalog reads measure values", rows(DEALERS, "ao_catalog"), ["DE6=50"])

    # Links: both ends and the meeting visible; revoked links never count.
    expect("Ana links", rows(LINKS, "u_p8"), ["DE6 replaces DE1"])
    expect("Luis links", rows(LINKS, "u_p7"), ["DE5 approves DE1", "DE6 replaces DE1", "DE6 replaces DE5"])
    expect("Elena links (no D1, no D5)", rows(LINKS, "u_p4"), [])
    expect("revoked link hidden from fact_relations", rows(
        "SELECT count(*) FROM kb.fact_relations WHERE relation='reaffirms'", "u_p7"), ["0"])

    # Threads follow only visible approves/replaces links.
    expect("Luis threads", rows(THREADS, "u_p7"),
           ["DE1>DE1/0", "DE2>DE2/0", "DE3>DE3/0", "DE5>DE1/1", "DE6>DE1/2"])
    expect("Ana threads", rows(THREADS, "u_p8"), ["DE1>DE1/0", "DE2>DE2/0", "DE6>DE1/1"])
    expect("Elena threads", rows(THREADS, "u_p4"), ["DE3>DE3/0", "DE4>DE4/0", "DE5>DE5/0"])

    # History views (what chat sees): no quotes, no revoked rows.
    expect("Ana decision changes", rows("SELECT decision_id || ' ' || verb || '=' || new_status FROM kb.decision_changes ORDER BY 1", "u_p8"),
           ["DE1 replaces=superseded", "DE2 rejects=withdrawn"])
    expect("Luis action changes skip the undone one", rows(
        "SELECT action_id || ' ' || verb FROM kb.action_item_changes ORDER BY 1", "u_p7"),
        ["A1 completes", "A2 reassigns", "A2 reschedules"])
    expect("history views have no quote columns", rows(
        "SELECT count(*) FROM information_schema.columns WHERE table_schema='kb' AND column_name LIKE 'quote%' "
        "AND table_name IN ('decision_changes','action_item_changes','risk_changes','fact_relations','decision_threads')",
        "postgres"), ["0"])

    # Auto-Ontology's login: director level, no attendance, structural columns only.
    expect("ao_catalog decisions", ids("SELECT decision_id FROM kb.decisions_current", "ao_catalog"), ["DE1", "DE2", "DE6"])
    expect("ao_catalog threads", rows(THREADS, "ao_catalog"), ["DE1>DE1/0", "DE2>DE2/0", "DE6>DE1/1"])
    denied("ao_catalog reads quotes", "SELECT quote FROM kb.decisions", "ao_catalog")
    denied("ao_catalog reads embeddings", "SELECT embedding FROM kb.decisions", "ao_catalog")
    denied("ao_catalog reads transcript bodies", "SELECT body FROM kb.documents", "ao_catalog")
    denied("ao_catalog reads chunks", "SELECT chunk_id FROM kb.chunks", "ao_catalog")
    expect("ao_catalog sees no quote/body/embedding columns", rows(
        "SELECT count(*) FROM information_schema.columns WHERE table_schema='kb' AND column_name IN ('quote','body','embedding')",
        "ao_catalog"), ["0"])

    # Nobody erases; nobody reads who-is-who; readers cannot write.
    denied("ingest_writer deletes a decision", "DELETE FROM kb.decisions WHERE decision_id='DE1'", "ingest_writer")
    denied("ingest_writer rewrites a quote", "UPDATE kb.decisions SET quote='x' WHERE decision_id='DE1'", "ingest_writer")
    denied("reader inserts a decision", "INSERT INTO kb.decisions (decision_id) VALUES ('X')", "u_p1")
    denied("reviewer revokes a link directly", "UPDATE kb.fact_links SET revoked_at=now() WHERE link_id=1", "u_p7")
    denied("reader reads principals", "SELECT * FROM kb_private.principals", "u_p1")
    expect("whoami", rows("SELECT * FROM kb.whoami()", "u_p7"), ["u_p7|P7|senior_director"])

    # Review cards: visible when you can see the card's meeting AND the fact it changes.
    expect("Luis cards", ids("SELECT review_id FROM review.cards", "u_p7"), ["1", "2", "4"])
    expect("Elena cards (A2 card only: no D5)", ids("SELECT review_id FROM review.cards", "u_p4"), ["3"])
    expect("Karen cards (A2 is a D2 task she can't see)", ids("SELECT review_id FROM review.cards", "u_p1"), [])
    expect("Priya cards: the standup card only", ids("SELECT review_id FROM review.cards", "u_p11"), ["5"])
    denied("Ana (not a reviewer) reads cards", "SELECT headline FROM review.cards", "u_p8")
    psql("UPDATE review.cards SET state='approved', reviewer='u_p7', decided_at=now() WHERE review_id=1", "u_p7")
    expect("Luis approves a card", rows("SELECT state || ' by ' || reviewer FROM review.cards WHERE review_id=1", "u_p7"),
           ["approved by u_p7"])
    expect("Elena cannot answer a card she can't see", psql(
        "UPDATE review.cards SET state='approved', reviewer='u_p4' WHERE review_id=2", "u_p4").stdout.strip(), "UPDATE 0")
    r = psql("UPDATE review.cards SET state='approved', reviewer='u_p1' WHERE review_id=2", "u_p7", ok=False)
    expect("Luis cannot sign as someone else", "rejected" if r.returncode else "allowed", "rejected")
    r = psql("UPDATE review.cards SET state='pending', reviewer='u_p7' WHERE review_id=1", "u_p7")
    expect("an answered card cannot be reopened", r.stdout.strip(), "UPDATE 0")
    denied("reviewer edits the operation", "UPDATE review.cards SET operation='{}' WHERE review_id=2", "u_p7")

    # Undo: revokes the card's rows; only for cards you can see; only once.
    expect("Luis cannot undo a card he can't see", rows("SELECT review.undo_card(3, NULL)", "u_p7"), ["f"])
    expect("Elena undoes the A2 completion", rows("SELECT review.undo_card(3, 'not done yet')", "u_p4"), ["t"])
    expect("A2 open again for Elena", rows("SELECT status FROM kb.action_items_current WHERE action_id='A2'", "u_p4"), ["open"])
    expect("undo twice does nothing", rows("SELECT review.undo_card(3, NULL)", "u_p4"), ["f"])
    expect("undone event kept, marked revoked", rows(
        "SELECT revoked_by FROM kb.fact_events WHERE review_id=3", "postgres"), ["u_p4"])
    denied("non-reviewer cannot call undo", "SELECT review.undo_card(4, NULL)", "u_p8")


if __name__ == "__main__":
    main()
