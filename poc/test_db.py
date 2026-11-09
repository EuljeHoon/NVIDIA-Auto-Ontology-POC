"""Access-control tests for the facts Postgres. Run: python3 poc/test_db.py   (needs poc/db_setup.sh first)

Builds a throwaway database `leadership_test` from db/01..03, loads a small fixture taken from
docs/scenario.md as ingest_writer, queries as each login, then drops the database.
Logins connect over the container's local socket, so session_user is the real login (what RLS keys on).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = "leadership_test"
FAILS = []


def psql(sql, user="postgres", db=DB, ok=True):
    r = subprocess.run(["finch", "exec", "-i", "leadership-pg", "psql", "-X", "-At", "-F", "|", "-v", "ON_ERROR_STOP=1",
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


# Minimal fixture: one quote span is enough, the tests are about rows, not text.
FIXTURE = """
INSERT INTO kb.runs (run_id, kind, generator) VALUES ('fx', 'fixture', 'poc/test_db.py');
INSERT INTO kb.meetings VALUES
 ('M2','ATO Steering Committee go/no-go','2026-03-12','Service.AI','director'),
 ('M3','ATO Executive Session','2026-03-12','Service.AI','ceo'),
 ('M4','VP Aftermarket & Service staff','2026-03-19','Service.AI','vp'),
 ('M5','GDS working session','2026-03-24','Service.AI','senior_director'),
 ('M6','ATO Steering Committee follow-up','2026-04-09','Service.AI','director');
INSERT INTO kb.attendance (meeting_id, person_id, classification) VALUES
 ('M2','P4','director'),('M2','P9','director'),('M2','P10','director'),('M2','P7','director'),
 ('M3','P1','ceo'),('M3','P4','ceo'),('M3','P2','ceo'),
 ('M4','P5','vp'),('M4','P6','vp'),('M4','P7','vp'),
 ('M5','P7','senior_director'),('M5','P8','senior_director'),('M5','P10','senior_director'),
 ('M6','P4','director'),('M6','P7','director'),('M6','P8','director'),('M6','P9','director'),('M6','P10','director');
INSERT INTO kb.documents (doc_id, meeting_id, title, doc_type, held_on, classification, body) VALUES
 ('D2','M2','Steering','transcript','2026-03-12','director','quote text'),
 ('D3','M3','Exec','transcript','2026-03-12','ceo','quote text'),
 ('D4','M4','VP staff','transcript','2026-03-19','vp','quote text'),
 ('D5','M5','GDS','transcript','2026-03-24','senior_director','quote text'),
 ('D6','M6','Steering follow-up','transcript','2026-04-09','director','quote text');
INSERT INTO kb.chunks (chunk_id, doc_id, meeting_id, ordinal, char_start, char_end, body, classification) VALUES
 ('D2-01','D2','M2',1,0,10,'twelve dealers torque','director'),
 ('D3-01','D3','M3',1,0,10,'tier-1 sixty-four roles','ceo');
INSERT INTO kb.topics VALUES
 ('T1','Service.AI pilot rollout','{pilot}','director','fx','fixture'),
 ('T10','Pilot success metrics and evaluation','{harness}','director','fx','fixture'),
 ('T12','Dealer subscription pricing','{pricing}','vp','fx','fixture'),
 ('T13','Tier-1 support workforce plan','{tier-1}','ceo','fx','fixture');
INSERT INTO kb.decisions VALUES
 ('DE3','M2','T1','Conditional go: 12 dealers','decided',NULL,'D2',0,5,'quote','director','fx','fixture'),
 ('DE11','M2','T1','Pilot dealers keep access after day 90','decided',NULL,'D2',0,5,'quote','director','fx','fixture'),
 ('DE12','M3','T13','Tier-1 64 to 46 roles','decided',NULL,'D3',0,5,'quote','ceo','fx','fixture'),
 ('DE19','M4','T1','Twelve named pilot dealers','decided',NULL,'D4',0,5,'quote','vp','fx','fixture'),
 ('DE21','M5','T10','Automated evaluation harness','proposed','P8','D5',0,5,'quote','senior_director','fx','fixture'),
 ('DE25','M6','T1','Pilot expands to 20 dealers','decided',NULL,'D6',0,5,'quote','director','fx','fixture'),
 ('DE26','M6','T10','Harness is a launch gate','decided',NULL,'D6',0,5,'quote','director','fx','fixture');
INSERT INTO kb.action_items VALUES
 ('A5','M2','T1','P5','Architecture and security review','2026-04-02','D2',0,5,'quote','director','fx','fixture'),
 ('A6','M2','T1','P5','Cost model','2026-03-26','D2',0,5,'quote','director','fx','fixture'),
 ('A16','M3','T13','P5','Negotiate AWS commitment','2026-03-27','D3',0,5,'quote','ceo','fx','fixture'),
 ('A22','M4','T12','P7','Usage telemetry for pricing tiers','2026-04-09','D4',0,5,'quote','vp','fx','fixture');
INSERT INTO kb.fact_events (fact_kind, fact_id, change, new_value, meeting_id, doc_id, quote_start, quote_end, quote, classification, run_id, provenance) VALUES
 ('decision','DE3','status','revised','M6','D6',0,5,'quote','director','fx','fixture'),
 ('decision','DE19','status','revised','M6','D6',0,5,'quote','vp','fx','fixture'),
 ('decision','DE11','status','scrapped','M6','D6',0,5,'quote','director','fx','fixture'),
 ('action_item','A6','status','done','M6','D6',0,5,'quote','director','fx','fixture'),
 ('action_item','A5','due','2026-04-23','M6','D6',0,5,'quote','director','fx','fixture'),
 ('decision','DE25','status','scrapped','M3','D3',0,5,'quote','ceo','fx','fixture');
INSERT INTO kb.fact_links (from_kind, from_id, relation, to_kind, to_id, meeting_id, doc_id, quote_start, quote_end, quote, classification, run_id, provenance) VALUES
 ('decision','DE25','revises','decision','DE3','M6','D6',0,5,'quote','director','fx','fixture'),
 ('decision','DE25','revises','decision','DE19','M6','D6',0,5,'quote','vp','fx','fixture'),
 ('decision','DE26','adopts','decision','DE21','M6','D6',0,5,'quote','senior_director','fx','fixture');
INSERT INTO review.runs (doc_id, model_id) VALUES ('D6','us.anthropic.claude-sonnet-5-5');
INSERT INTO review.cards (run_id, meeting_id, headline, new_quote, operation, classification) VALUES
 (1,'M6','The pilot grows from 12 to 20 dealers.','quote','{}','director'),
 (1,'M6','The harness proposal from the GDS session becomes a launch gate.','quote','{}','senior_director'),
 (1,'M3','Executive change.','quote','{}','ceo');
"""

DECISIONS = "SELECT decision_id FROM kb.decisions"
STATUS = "SELECT decision_id || '=' || status FROM kb.decisions_current ORDER BY 1"
LINKS = "SELECT from_id || '>' || to_id FROM kb.fact_links ORDER BY 1"


def main():
    psql(f"DROP DATABASE IF EXISTS {DB};", db="postgres")
    psql(f"CREATE DATABASE {DB};", db="postgres")
    try:
        psql("".join((ROOT / "db" / f).read_text() for f in ["01_schema.sql", "02_access.sql", "03_people.sql", "04_catalog.sql"]))
        psql("GRANT CONNECT ON DATABASE leadership_test TO PUBLIC;")
        psql(FIXTURE, user="ingest_writer")
        run_tests()
    finally:
        psql(f"DROP DATABASE IF EXISTS {DB};", db="postgres")
    print("OK" if not FAILS else f"{len(FAILS)} failed: {FAILS}")
    sys.exit(1 if FAILS else 0)


def run_tests():
    # Level, plus attendance up to the meeting's own stamp.
    expect("Grace (director) decisions", ids(DECISIONS, "u_p9"), ["DE11", "DE25", "DE26", "DE3"])
    expect("Ana (director, attended GDS session) decisions", ids(DECISIONS, "u_p8"), ["DE11", "DE21", "DE25", "DE26", "DE3"])
    expect("Luis (senior_director, attended VP staff) decisions", ids(DECISIONS, "u_p7"),
           ["DE11", "DE19", "DE21", "DE25", "DE26", "DE3"])
    expect("Elena (vp, attended exec session) decisions", ids(DECISIONS, "u_p4"),
           ["DE11", "DE12", "DE19", "DE21", "DE25", "DE26", "DE3"])
    expect("Hannah (vp, no exec session) decisions", ids(DECISIONS, "u_p6"),
           ["DE11", "DE19", "DE21", "DE25", "DE26", "DE3"])
    expect("Karen (ceo) decisions", len(ids(DECISIONS, "u_p1")), 7)
    expect("svc_director decisions", ids(DECISIONS, "svc_director"), ["DE11", "DE25", "DE26", "DE3"])
    expect("Grace sees exec meeting exists", ids("SELECT meeting_id FROM kb.meetings", "u_p9"), ["M2", "M6"])
    expect("Grace chunks", ids("SELECT chunk_id FROM kb.chunks", "u_p9"), ["D2-01"])

    # Current state follows only changes you can see.
    expect("Grace current status", rows(STATUS, "u_p9"),
           ["DE11=scrapped", "DE25=decided", "DE26=decided", "DE3=revised"])
    expect("Karen current status (exec session scrapped DE25)", [r for r in rows(STATUS, "u_p1") if r.startswith("DE25")],
           ["DE25=scrapped"])
    expect("Luis sees DE19 revised", [r for r in rows(STATUS, "u_p7") if r.startswith("DE19")], ["DE19=revised"])
    expect("Grace David's open actions", rows(
        "SELECT action_id || ' ' || due FROM kb.action_items_current WHERE owner_id='P5' AND status='open' ORDER BY 1", "u_p9"),
        ["A5 2026-04-23"])
    expect("Karen David's open actions", ids(
        "SELECT action_id FROM kb.action_items_current WHERE owner_id='P5' AND status='open'", "u_p1"), ["A16", "A5"])

    # Links: visible only when every fact they touch is visible.
    expect("Grace links", rows(LINKS, "u_p9"), ["DE25>DE3"])
    expect("Ana links (sees the proposal, so sees the adoption)", rows(LINKS, "u_p8"), ["DE25>DE3", "DE26>DE21"])
    expect("Luis links", rows(LINKS, "u_p7"), ["DE25>DE19", "DE25>DE3", "DE26>DE21"])

    # Topics: own level, or a visible fact filed under it.
    expect("Grace topics", ids("SELECT topic_id FROM kb.topics", "u_p9"), ["T1", "T10"])
    expect("Luis topics (pricing via his own action item)", ids("SELECT topic_id FROM kb.topics", "u_p7"), ["T1", "T10", "T12"])

    # First status / first due date stay visible next to the current ones.
    expect("Grace DE3 initial vs current", rows("SELECT initial_status || '>' || status FROM kb.decisions_current WHERE decision_id='DE3'", "u_p9"),
           ["decided>revised"])
    expect("Grace A5 initial vs current due", rows("SELECT initial_due || '>' || due FROM kb.action_items_current WHERE action_id='A5'", "u_p9"),
           ["2026-04-02>2026-04-23"])

    # Change history views (what chat sees): same rows as the base tables, no quotes.
    expect("Grace decision changes", rows("SELECT decision_id || '=' || new_status FROM kb.decision_changes ORDER BY 1", "u_p9"),
           ["DE11=scrapped", "DE3=revised"])
    expect("Luis decision changes", rows("SELECT decision_id || '=' || new_status FROM kb.decision_changes ORDER BY 1", "u_p7"),
           ["DE11=scrapped", "DE19=revised", "DE3=revised"])
    expect("Karen sees the exec-session change", len(rows("SELECT event_id FROM kb.decision_changes", "u_p1")), 4)
    expect("Grace action item changes", rows("SELECT action_id || ' ' || change || '=' || new_value FROM kb.action_item_changes ORDER BY 1", "u_p9"),
           ["A5 due=2026-04-23", "A6 status=done"])
    expect("Grace relations", rows("SELECT from_id || ' ' || relation || ' ' || to_id FROM kb.fact_relations", "u_p9"), ["DE25 revises DE3"])
    expect("ao_catalog relations (director only)", rows("SELECT from_id || '>' || to_id FROM kb.fact_relations", "ao_catalog"), ["DE25>DE3"])
    expect("history views have no quote columns", rows(
        "SELECT count(*) FROM information_schema.columns WHERE table_schema='kb' AND column_name LIKE 'quote%' "
        "AND table_name IN ('decision_changes','action_item_changes','risk_changes','fact_relations')", "postgres"), ["0"])

    # Auto-Ontology's login: director rows, structural columns only.
    expect("ao_catalog decisions", ids("SELECT decision_id FROM kb.decisions_current", "ao_catalog"),
           ["DE11", "DE25", "DE26", "DE3"])
    denied("ao_catalog reads quotes", "SELECT quote FROM kb.decisions", "ao_catalog")
    denied("ao_catalog reads transcript bodies", "SELECT body FROM kb.documents", "ao_catalog")
    denied("ao_catalog reads chunks", "SELECT chunk_id FROM kb.chunks", "ao_catalog")
    expect("ao_catalog sees only allowed columns in information_schema", rows(
        "SELECT count(*) FROM information_schema.columns WHERE table_schema='kb' AND column_name IN ('quote','body','embedding')",
        "ao_catalog"), ["0"])

    # Nobody erases; nobody reads who-is-who; readers cannot write.
    denied("ingest_writer deletes a decision", "DELETE FROM kb.decisions WHERE decision_id='DE3'", "ingest_writer")
    denied("ingest_writer rewrites a quote", "UPDATE kb.decisions SET quote='x' WHERE decision_id='DE3'", "ingest_writer")
    denied("reader inserts a decision",
           "INSERT INTO kb.decisions VALUES ('X','M2','T1','x','decided',NULL,'D2',0,1,'x','director')", "u_p1")
    denied("reader reads principals", "SELECT * FROM kb_private.principals", "u_p1")
    expect("whoami", rows("SELECT * FROM kb.whoami()", "u_p7"), ["u_p7|P7|senior_director"])

    # Review queue.
    expect("Luis review cards", rows("SELECT headline FROM review.cards ORDER BY review_id", "u_p7"),
           ["The pilot grows from 12 to 20 dealers.", "The harness proposal from the GDS session becomes a launch gate."])
    denied("Grace (not a reviewer) reads cards", "SELECT headline FROM review.cards", "u_p9")
    psql("UPDATE review.cards SET state='approved', reviewer='u_p7', decided_at=now() WHERE review_id=1", "u_p7")
    expect("Luis approves a card", rows("SELECT state || ' by ' || reviewer FROM review.cards WHERE review_id=1", "u_p7"),
           ["approved by u_p7"])
    expect("Luis cannot answer the exec card", psql(
        "UPDATE review.cards SET state='approved', reviewer='u_p7' WHERE review_id=3", "u_p7").stdout.strip(), "UPDATE 0")
    r = psql("UPDATE review.cards SET state='approved', reviewer='u_p1' WHERE review_id=2", "u_p7", ok=False)
    expect("Luis cannot sign as someone else", "rejected" if r.returncode else "allowed", "rejected")
    denied("reviewer edits the operation", "UPDATE review.cards SET operation='{}' WHERE review_id=2", "u_p7")


if __name__ == "__main__":
    main()
