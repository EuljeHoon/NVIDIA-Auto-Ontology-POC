"""The before/after demo questions, answered from Postgres as a given person. No model calls.

Run: uv run python poc/demo_questions.py --as P8        (P8 Ana, director; P7 Luis; P4 Elena; P1 Karen)

Each answer runs as that person's own login, so row-level security decides what they see. Every row
shows its current status, where it was said, the verbatim quote, and, if a later meeting changed it, the
change with its own quote. The questions are fixed SQL here; the agent planner replaces them later.
"""
import argparse
import textwrap

from common import connect, nice_date

QUESTIONS = [
    ("How many dealers are in the Service.AI pilot?", "decision",
     "d.summary ~* '\\m(10|20|ten|twenty)\\M[^.]*dealer'"),
    ("When does the pilot launch?", "decision", "d.summary ~* 'launch|june|july'"),
    ("What is the year-one cost?", "decision", "d.summary ~* 'budget|cost|\\$[0-9]'"),
    ("Is voice input in the pilot?", "decision", "d.summary ~* 'voice'"),
    ("What are Luis's open action items?", "action_item", "a.owner_id = 'P7' AND c.status = 'open'"),
]
STATUS = {"decided": "DECIDED", "proposed": "PROPOSED (idea, not decided)", "revised": "REPLACED by a later decision", "adopted": "ADOPTED (an idea that became a decision)",
          "scrapped": "WITHDRAWN", "open": "OPEN", "done": "DONE", "dropped": "DROPPED"}


def show_changes(cur, kind, fid):
    cur.execute("""SELECT e.change, e.new_value, m.title, m.held_on, e.quote, e.provenance
                   FROM kb.fact_events e JOIN kb.meetings m USING (meeting_id)
                   WHERE e.fact_kind = %s AND e.fact_id = %s ORDER BY m.held_on, e.event_id""", (kind, fid))
    for change, value, title, held, quote, prov in cur.fetchall():
        what = f"due date moved to {nice_date(value)}" if change == "due" else STATUS.get(value, value).lower()
        print(f"      changed: {what} in {title}, {nice_date(held)} [{prov}]")
        print(textwrap.indent(textwrap.fill(f"“{quote}”", 96), "        "))
    cur.execute("""SELECT l.relation, l.from_id, l.to_id FROM kb.fact_links l
                   WHERE (l.from_kind = %(k)s AND l.from_id = %(i)s) OR (l.to_kind = %(k)s AND l.to_id = %(i)s)""",
                {"k": kind, "i": fid})
    for rel, frm, to in cur.fetchall():
        print(f"      link: {frm} {rel} {to}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--as", dest="person", required=True)
    args = ap.parse_args()
    with connect("u_" + args.person.lower()) as conn:
        cur = conn.cursor()
        cur.execute("SELECT p.name, w.level FROM kb.whoami() w JOIN kb.people p USING (person_id)")
        name, level = cur.fetchone()
        cur.execute("SELECT count(*) FROM kb.documents")
        print(f"Answering as {name} ({level}); meetings visible: {cur.fetchone()[0]}\n")
        for q, kind, where in QUESTIONS:
            print(f"Q: {q}")
            if kind == "decision":
                cur.execute(f"""SELECT d.decision_id,
                                CASE WHEN d.initial_status = 'proposed' AND c.status = 'revised' THEN 'adopted' ELSE c.status END,
                                d.summary, m.title, m.held_on, d.quote
                                FROM kb.decisions d JOIN kb.decisions_current c USING (decision_id)
                                JOIN kb.meetings m ON m.meeting_id = d.meeting_id WHERE {where} ORDER BY m.held_on""")
            else:
                cur.execute(f"""SELECT a.action_id, c.status, a.task || ' (due ' || c.due || ')', m.title, m.held_on, a.quote
                                FROM kb.action_items a JOIN kb.action_items_current c USING (action_id)
                                JOIN kb.meetings m ON m.meeting_id = a.meeting_id WHERE {where} ORDER BY c.due""")
            rows = cur.fetchall()
            if not rows:
                print("   Not answerable from the meetings you can see.")
            for fid, status, text, title, held, quote in rows:
                print(f"   [{STATUS.get(status, status)}] {text}")
                print(f"      {fid}, said in {title}, {nice_date(held)}:")
                print(textwrap.indent(textwrap.fill(f"“{quote}”", 96), "        "))
                show_changes(cur, kind, fid)
            print()


if __name__ == "__main__":
    main()
