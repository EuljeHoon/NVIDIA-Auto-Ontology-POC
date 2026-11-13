"""The before/after demo questions, answered from Postgres as a given person. No model calls.

Run: uv run python poc/demo_questions.py --as P8        (P8 Ana, director; P7 Luis; P4 Elena; P1 Karen)

Each answer runs as that person's own login, so row-level security decides what they see: meetings they
attended, or that someone at their level attended. Current facts come first (marked NOW), then earlier
versions with the change that replaced them and its quote. The questions are fixed SQL here.
"""
import argparse
import textwrap

from common import connect, nice_date

QUESTIONS = [
    ("How many dealers are in the Service.AI pilot?", "decision", "c.measure = 'pilot_dealers'"),
    ("When does the pilot launch?", "decision", "c.measure = 'launch_date'"),
    ("What is the year-one cost?", "decision", "c.measure IN ('year_one_cost', 'year_one_budget_cap')"),
    ("Is voice input in the pilot?", "decision", "d.summary ~* 'voice'"),
    ("What are Luis's open action items?", "action_item", "c.owner_id = 'P7' AND c.is_current"),
]
STATUS = {"decided": "NOW: DECIDED", "proposed": "NOW: PROPOSED (idea, not decided)", "deferred": "NOW: ON HOLD",
          "approved": "EARLIER: an idea later approved as a decision", "superseded": "EARLIER: replaced by a later decision",
          "withdrawn": "WITHDRAWN", "open": "NOW: OPEN", "done": "DONE", "dropped": "DROPPED",
          "closed": "CLOSED"}


def show_changes(cur, kind, fid):
    cur.execute("""SELECT e.verb, e.change, e.new_value, m.title, m.held_on, e.quote, e.provenance
                   FROM kb.fact_events e JOIN kb.meetings m USING (meeting_id)
                   WHERE e.fact_kind = %s AND e.fact_id = %s AND e.revoked_at IS NULL
                   ORDER BY m.held_on, e.event_id""", (kind, fid))
    for verb, change, value, title, held, quote, prov in cur.fetchall():
        what = (f"due date moved to {nice_date(value)}" if change == "due" else
                f"reassigned to {value}" if change == "owner" else f"{verb} -> {value}")
        print(f"      changed: {what} in {title}, {nice_date(held)} [{prov}]")
        print(textwrap.indent(textwrap.fill(f"“{quote}”", 96), "        "))
    cur.execute("""SELECT l.relation, l.from_id, l.to_id FROM kb.fact_links l
                   WHERE l.revoked_at IS NULL
                     AND ((l.from_kind = %(k)s AND l.from_id = %(i)s) OR (l.to_kind = %(k)s AND l.to_id = %(i)s))""",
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
        cur.execute("SELECT string_agg(doc_id, ', ' ORDER BY held_on) FROM kb.documents")
        print(f"Answering as {name} ({level}); meetings visible: {cur.fetchone()[0] or 'none'}\n")
        for q, kind, where in QUESTIONS:
            print(f"Q: {q}")
            if kind == "decision":
                cur.execute(f"""SELECT d.decision_id, c.status,
                                coalesce(c.measure || ' = ' || coalesce(to_char(c.amount, 'FM999,999,999,990.##'),
                                         c.on_date::text) || ': ', '') || d.summary,
                                m.title, m.held_on, d.quote
                                FROM kb.decisions d JOIN kb.decisions_current c USING (decision_id)
                                JOIN kb.meetings m ON m.meeting_id = d.meeting_id WHERE {where}
                                ORDER BY c.is_current DESC, m.held_on DESC""")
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
