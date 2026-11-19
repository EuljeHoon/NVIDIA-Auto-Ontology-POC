"""Review page for non-engineers: check the changes a new meeting makes to earlier facts.

Run: uv run python poc/review_app.py      then open http://127.0.0.1:8765

Approve by default: changes the system is sure about are applied at ingest (provenance auto_rule) and
listed under "Applied automatically", where a reviewer can undo one. Changes flagged as vague, unsure or
conflicting wait under "Waiting for you" until a person approves or rejects them.
Each reviewer's actions run as their own Postgres login, so they only see cards about meetings and facts
they can see, and cannot sign as someone else. After an approval, the change is written as ingest_writer.
PoC sign-in is a name picker with no password check: local demo only, put real SSO in front before sharing.
"""
import html
import sys
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from common import connect, nice_date
from ingest import apply_card, close_run_if_done

HOST, PORT = "127.0.0.1", 8765
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}  # a DNS-rebinding page arrives with its own Host
REVIEWERS = {"u_p1": "Karen Holt", "u_p4": "Elena Park", "u_p7": "Luis Moreno", "u_p11": "Priya Raman"}
BUTTONS = {"approved": ("Approve this change", "go"), "kept_separate": ("Keep both as separate decisions", "mid"),
           "rejected": ("Reject — this isn't right", "stop")}
STATE_WORDS = {"approved": "Approved", "kept_separate": "Kept as separate decisions", "rejected": "Rejected",
               "auto_approved": "Applied automatically", "undone": "Undone"}
e = html.escape

CSS = """
body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f4f5f7;color:#1d2330}
header{background:#1d2330;color:#fff;padding:12px 24px;display:flex;justify-content:space-between;align-items:center}
header a{color:#cfd6e4;margin-left:16px}
main{max-width:900px;margin:24px auto;padding:0 16px}
.card{background:#fff;border-radius:10px;padding:20px 24px;margin:0 0 20px;box-shadow:0 1px 3px #0002}
.meta{font-size:13px;color:#5b6475;margin-bottom:6px}
h2{font-size:19px;margin:4px 0 14px;font-weight:600}
.q{border-left:4px solid #3a7bd5;background:#f2f6fc;padding:8px 14px;margin:8px 0}
.q.old{border-color:#9aa3b2;background:#f6f7f9}
.q label{display:block;font-size:13px;color:#5b6475}
.why{font-size:14px;color:#5b6475}
textarea{width:100%;box-sizing:border-box;min-height:40px;font:inherit;margin:8px 0}
button{font:inherit;border:0;border-radius:6px;padding:8px 14px;margin-right:8px;cursor:pointer}
.go{background:#1f8a4c;color:#fff}.mid{background:#e3e7ee}.stop{background:#c0392b;color:#fff}
.added li{margin:4px 0}.done{opacity:.85}.badge{font-size:13px;padding:2px 8px;border-radius:10px;background:#e3e7ee}
.flash{background:#e6f4ea;border-radius:8px;padding:10px 14px;margin-bottom:16px}
.flag{background:#fdf1e3;border-radius:6px;padding:6px 12px;margin:8px 0;font-size:14px}
"""


def page(title, body, who=None):
    nav = (f"<span>Signed in as <b>{e(REVIEWERS[who])}</b><a href='/'>Waiting for you</a>"
           f"<a href='/auto'>Applied automatically</a><a href='/history'>Already decided</a>"
           f"<a href='/signout'>Switch person</a></span>") if who else ""
    return (f"<!doctype html><meta charset=utf-8><title>{e(title)}</title><style>{CSS}</style>"
            f"<header><b>Meeting record review</b>{nav}</header><main>{body}</main>")


def added_list(cur, meeting_id):
    cur.execute("""SELECT 'Decision' AS k, summary, NULL, NULL FROM kb.decisions WHERE meeting_id=%(m)s AND initial_status='decided'
                   UNION ALL SELECT 'Idea (not decided)', summary, NULL, NULL FROM kb.decisions WHERE meeting_id=%(m)s AND initial_status='proposed'
                   UNION ALL SELECT 'Task', a.task, p.name, a.initial_due::text FROM kb.action_items a JOIN kb.people p ON p.person_id=a.owner_id WHERE meeting_id=%(m)s
                   UNION ALL SELECT 'Risk (' || severity || ')', description, NULL, NULL FROM kb.risks WHERE meeting_id=%(m)s""",
                {"m": meeting_id})
    items = []
    for kind, text, owner, due in cur.fetchall():
        extra = f" — {e(owner)}, due {nice_date(due)}" if owner else ""
        items.append(f"<li><b>{e(kind)}:</b> {e(text)}{extra}</li>")
    return "".join(items)


def card_html(c, decided=False, undo=False):
    rid, headline, new_q, old_q, op, state, reviewer, note, decided_at, undone_at, undone_by = c
    d = op["display"]
    old_block = (f"<div class='q old'><label>The earlier statement — {e(d['old_meeting'])}"
                 f"{', ' + e(d['old_speaker']) if d.get('old_speaker') else ''}</label>“{e(old_q)}”</div>") if old_q else ""
    why = f"<p class=why>Why the system suggests this: {e(d['reason'])}</p>" if d.get("reason") else ""
    flags = "".join(f"<div class=flag>Needs a person: {e(f)}</div>" for f in d.get("flags", []))
    top = (f"<div class=meta>From the meeting: {e(d['new_meeting'])} · Visible to people who can see both "
           f"this meeting and {e(d['old_meeting'])}</div>"
           f"<h2>{e(headline)}</h2>{flags}"
           f"<div class=q><label>What was said — {e(d.get('new_speaker') or '')}, at {e(d.get('new_time') or '')}</label>“{e(new_q)}”</div>"
           f"{old_block}{why}")
    if undo:
        return (f"<div class=card>{top}<form method=post action=/undo><input type=hidden name=id value={rid}>"
                f"<textarea name=note placeholder='Why is this wrong? (kept with the undo)'></textarea>"
                f"<button class=stop>Undo — this isn't right</button></form></div>")
    if decided:
        who = REVIEWERS.get(reviewer, reviewer)
        undone = (f" · <span class=badge>Undone</span> by {e(REVIEWERS.get(undone_by, undone_by))}, {undone_at:%B %d %H:%M}"
                  if undone_at else "")
        return (f"<div class='card done'>{top}<p><span class=badge>{STATE_WORDS[state]}</span> by {e(who)}, "
                f"{decided_at:%B %d %H:%M}{' — “' + e(note) + '”' if note else ''}{undone}</p></div>")
    buttons = "".join(f"<button class={BUTTONS[ch][1]} name=choice value={ch}>{BUTTONS[ch][0]}</button>" for ch in d["choices"])
    return (f"<div class=card>{top}<form method=post action=/decide><input type=hidden name=id value={rid}>"
            f"<textarea name=note placeholder='Optional note, for example why you rejected it'></textarea>{buttons}</form></div>")


COLS = "review_id, headline, new_quote, old_quote, operation, state, reviewer, note, decided_at, undone_at, undone_by"


class App(BaseHTTPRequestHandler):
    def who(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        w = c["who"].value if "who" in c else None
        return w if w in REVIEWERS else None

    def send(self, body, status=200, headers=()):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode())

    def redirect(self, to, cookie=None):
        self.send("", 303, [("Location", to)] + ([("Set-Cookie", cookie)] if cookie else []))

    def do_GET(self):
        if self.headers.get("Host") not in ALLOWED_HOSTS:
            return self.send("Unknown host", 421)
        url, who = urlparse(self.path), self.who()
        if url.path == "/signin":
            w = parse_qs(url.query).get("who", [""])[0]
            return self.redirect("/", f"who={w}; Path=/; HttpOnly; SameSite=Strict") if w in REVIEWERS else self.redirect("/")
        if url.path == "/signout":
            return self.redirect("/", "who=; Path=/; Max-Age=0")
        if not who:
            links = "".join(f"<p><a href='/signin?who={k}'>{e(v)}</a></p>" for k, v in REVIEWERS.items())
            return self.send(page("Sign in", f"<div class=card><h2>Who is reviewing?</h2>{links}"
                                  "<p class=why>Local demo sign-in. You will only see changes you are cleared to see.</p></div>"))
        flash = parse_qs(url.query).get("msg", [""])[0]
        with connect(who) as conn:
            cur = conn.cursor()
            if url.path == "/auto":
                cur.execute(f"""SELECT {COLS} FROM review.cards WHERE state = 'auto_approved' AND undone_at IS NULL
                                ORDER BY meeting_id DESC, review_id""")
                cards = cur.fetchall()
                body = "".join(card_html(c, undo=True) for c in cards) or "<div class=card>Nothing was applied automatically.</div>"
                msg = f"<div class=flash>{e(flash)}</div>" if flash else ""
                return self.send(page("Applied automatically", msg + f"<h1>Applied automatically ({len(cards)})</h1>"
                                      "<p>These changes were clear and applied without review. Spot-check them; undo any "
                                      "that is wrong.</p>" + body, who))
            if url.path == "/history":
                cur.execute(f"""SELECT {COLS} FROM review.cards WHERE state <> 'pending' ORDER BY decided_at DESC""")
                cards = cur.fetchall()
                body = "".join(card_html(c, decided=True) for c in cards) or "<div class=card>Nothing decided yet.</div>"
                return self.send(page("Already decided", f"<h1>Already decided ({len(cards)})</h1>{body}", who))
            cur.execute(f"""SELECT meeting_id, {COLS} FROM review.cards WHERE state = 'pending'
                            ORDER BY meeting_id, review_id""")
            rows = cur.fetchall()
            parts, seen = [], []
            for r in rows:
                if r[0] not in seen:
                    seen.append(r[0])
            for mid in seen:
                cards = [r[1:] for r in rows if r[0] == mid]
                name = cards[0][4]["display"]["new_meeting"]
                parts.append(f"<h1>{e(name)}</h1><p>{len(cards)} change(s) from this meeting need a person. "
                             "Please check each one against what was said.</p>")
                parts += [card_html(c) for c in cards]
                added = added_list(cur, mid)
                if added:
                    parts.append(f"<div class='card added'><div class=meta>Added from this meeting automatically "
                                 f"(new items, nothing earlier changes)</div><ul>{added}</ul></div>")
            body = "".join(parts) or "<div class=card><h2>Nothing is waiting for you.</h2></div>"
            msg = f"<div class=flash>{e(flash)}</div>" if flash else ""
            return self.send(page("Waiting for you", msg + body, who))

    def do_POST(self):
        if self.headers.get("Host") not in ALLOWED_HOSTS:
            return self.send("Unknown host", 421)
        who = self.who()
        if not who or self.path not in ("/decide", "/undo"):
            return self.redirect("/")
        form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        if self.path == "/undo":
            with connect(who) as conn:  # as the reviewer: the function checks they can see the card
                cur = conn.cursor()
                cur.execute("SELECT review.undo_card(%s, %s)", (int(form["id"][0]), form.get("note", [""])[0].strip() or None))
                ok = cur.fetchone()[0]
            return self.redirect("/auto?msg=" + ("Undone.+The+change+no+longer+counts." if ok else
                                                 "That+change+was+already+undone+or+is+not+yours+to+review."))
        rid, choice, note = int(form["id"][0]), form["choice"][0], form.get("note", [""])[0].strip() or None
        if choice not in BUTTONS:
            return self.redirect("/")
        with connect(who) as conn:  # as the reviewer: RLS decides if they may answer this card
            cur = conn.cursor()
            cur.execute("""UPDATE review.cards SET state = %s, reviewer = session_user, note = %s, decided_at = now()
                           WHERE review_id = %s AND state = 'pending'""", (choice, note, rid))
            ok = cur.rowcount == 1
        if not ok:
            return self.redirect("/?msg=That+card+was+already+decided+or+is+not+yours+to+review.")
        with connect("ingest_writer") as conn:
            cur = conn.cursor()
            if choice == "approved":
                # Approval commits before this write, so also catch up on approvals whose write failed earlier.
                cur.execute("SELECT review_id FROM review.cards WHERE state = 'approved' AND applied_at IS NULL "
                            "ORDER BY review_id")
                for (card,) in cur.fetchall():
                    apply_card(cur, card, provenance="reviewer")
            else:
                close_run_if_done(cur, rid)
        return self.redirect("/?msg=" + STATE_WORDS[choice].replace(" ", "+") + ".+The+record+is+updated.")

    def log_message(self, fmt, *args):
        sys.stderr.write(f"{self.address_string()} {fmt % args}\n")


if __name__ == "__main__":
    print(f"review page on http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), App).serve_forever()
