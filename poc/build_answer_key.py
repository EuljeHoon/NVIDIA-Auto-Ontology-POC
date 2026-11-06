"""Builds extraction/answer_key.json from the facts in docs/scenario.md, anchored to transcript turns.

Run: uv run python poc/build_answer_key.py
Each expected fact lists the timestamps of the turns where it is spoken, and a keyword that must appear
in at least one of them (catches a wrong timestamp). Matching an extraction to the key uses turn overlap.
`optional` facts are neither required nor counted as false positives.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TURN = re.compile(r"^\[(\d\d:\d\d:\d\d)\] (.*)$", re.M)

# (id, doc, kind, fields, anchors, keyword[, optional])
D, A, R = "decision", "action_item", "risk"
FACTS = [
    # D1 business case review
    ("DE1", "D1", D, {"status": "decided"}, ["00:11:47"], "Option 3"),
    ("DE2", "D1", D, {"status": "decided"}, ["00:14:28", "00:35:12"], "ninety-day"),
    ("A1", "D1", A, {"owner": "David Okafor", "due": "2026-03-09"}, ["00:34:25", "00:32:40"], "pre-read"),
    ("A2", "D1", A, {"owner": "Luis Moreno", "due": "2026-03-09"}, ["00:34:25", "00:33:14"], "safety"),
    ("A3", "D1", A, {"owner": "Priya Nair", "due": "2026-03-12"}, ["00:34:25", "00:33:38"], "cost per conversation"),
    ("A4", "D1", A, {"owner": "Grace Liu", "due": "2026-03-12"}, ["00:34:25", "00:33:59"], "dealer agreement"),
    ("R1", "D1", R, {"severity": "high", "raised_by": "Luis Moreno"}, ["00:19:00", "00:20:27"], "torque"),
    ("R2", "D1", R, {"severity": "high", "raised_by": "Tomás Rivera"}, ["00:20:46", "00:21:36"], "knowledge articles"),
    ("R3", "D1", R, {"severity": "high", "raised_by": "Grace Liu"}, ["00:22:30", "00:23:38"], "dealer agreement"),
    ("R4", "D1", R, {"severity": "medium", "raised_by": "Priya Nair"}, ["00:24:03", "00:24:52"], "cost per conversation"),
    ("R5", "D1", R, {"severity": "medium", "raised_by": "David Okafor"}, ["00:25:11", "00:26:12"], "parts chatbot"),
    ("R6", "D1", R, {"severity": "medium", "raised_by": "Ana Costa"}, ["00:26:33", "00:28:16"], "capacity"),
    # D2 steering go/no-go
    ("DE3", "D2", D, {"status": "decided"}, ["00:54:11"], "conditional go"),
    ("DE4", "D2", D, {"status": "decided"}, ["00:17:20"], "in-house"),
    ("DE5", "D2", D, {"status": "decided"}, ["00:30:45", "00:25:57"], "never generate"),
    ("DE6", "D2", D, {"status": "decided"}, ["00:22:54"], "twenty-four months"),
    ("DE7", "D2", D, {"status": "decided"}, ["00:35:33"], "addendum"),
    ("DE8", "D2", D, {"status": "decided"}, ["00:38:13"], "shared logins"),
    ("DE9", "D2", D, {"status": "decided"}, ["00:49:32"], "fifteen percent"),
    ("DE10", "D2", D, {"status": "decided"}, ["00:47:26"], "phase two"),
    ("DE11", "D2", D, {"status": "decided"}, ["00:55:18"], "keep access"),
    ("A5", "D2", A, {"owner": "Priya Nair", "due": "2026-04-02"}, ["00:55:53"], "security review"),
    ("A6", "D2", A, {"owner": "Priya Nair", "due": "2026-03-26"}, ["00:56:02"], "cost model"),
    ("A7", "D2", A, {"owner": "Priya Nair", "due": "2026-04-09"}, ["00:56:15", "00:38:13"], "sign-in"),
    ("A8", "D2", A, {"owner": "David Okafor", "due": "2026-04-09"}, ["00:56:36", "00:22:54"], "content readiness audit"),
    ("A9", "D2", A, {"owner": "Luis Moreno", "due": "2026-04-16"}, ["00:56:46"], "evaluation set"),
    ("A10", "D2", A, {"owner": "Grace Liu", "due": "2026-04-02"}, ["00:57:04"], "addendum"),
    ("A11", "D2", A, {"owner": "Tomás Rivera", "due": "2026-04-09"}, ["00:57:18"], "escalation design"),
    ("A12", "D2", A, {"owner": "Hannah Brandt", "due": "2026-03-19"}, ["00:57:29"], "VP staff meeting"),
    ("A13", "D2", A, {"owner": "Marcus Webb", "due": "2026-04-02"}, ["00:57:40", "00:10:44"], "baseline"),
    ("A14", "D2", A, {"owner": "Elena Park", "due": "2026-05-14"}, ["00:57:54"], "readiness review"),
    ("A15", "D2", A, {"owner": "Grace Liu", "due": "2026-05-14"}, ["00:57:04"], "insurance"),
    ("R7", "D2", R, {"severity": "high", "raised_by": "Luis Moreno"}, ["00:25:05"], "twenty percent", True),
    ("R8", "D2", R, {"severity": "medium", "raised_by": "Tomás Rivera"}, ["00:43:16", "00:44:05"], "more contacts"),
    ("R9", "D2", R, {"severity": "medium", "raised_by": "David Okafor"}, ["00:18:57", "00:19:25"], "pre-2015"),
    # D3 executive session
    ("DE12", "D3", D, {"status": "decided"}, ["00:10:28"], "involuntary"),
    ("DE13", "D3", D, {"status": "decided"}, ["00:12:50"], "embargoed"),
    ("DE14", "D3", D, {"status": "decided"}, ["00:19:46"], "contract engineers"),
    ("DE15", "D3", D, {"status": "decided"}, ["00:23:02"], "exclusivity"),
    ("DE16", "D3", D, {"status": "decided"}, ["00:25:34"], "contingency"),
    ("A16", "D3", A, {"owner": "Priya Nair", "due": "2026-03-27"}, ["00:28:11", "00:28:33"], "AWS"),
    ("A17", "D3", A, {"owner": "Marcus Webb", "due": "2026-03-31"}, ["00:28:35", "00:28:43"], "contingency"),
    ("A18", "D3", A, {"owner": "Elena Park", "due": "2026-05-20"}, ["00:28:47", "00:28:58"], "Tomás"),
    ("A19", "D3", A, {"owner": "Priya Nair", "due": "2026-09-15"}, ["00:29:09", "00:14:05"], "deflection model"),
    ("R10", "D3", R, {"severity": "high", "raised_by": "Marcus Webb"}, ["00:11:56", "00:26:32"], "leak"),
    ("R11", "D3", R, {"severity": "medium", "raised_by": "Priya Nair"}, ["00:12:21", "00:27:12"], "deflection"),
    # D4 VP staff
    ("DE17", "D4", D, {"status": "decided"}, ["00:10:18", "00:33:45"], "Option B"),
    ("DE18", "D4", D, {"status": "decided"}, ["00:12:07", "00:33:45"], "fifty percent"),
    ("DE19", "D4", D, {"status": "decided"}, ["00:16:41", "00:33:45"], "twelve dealers"),
    ("DE20", "D4", D, {"status": "decided"}, ["00:12:27", "00:33:45"], "pricing"),
    ("DE27", "D4", D, {"status": "decided"}, ["00:18:53"], "comparison dealers"),
    ("DE28", "D4", D, {"status": "decided"}, ["00:24:25"], "service managers", True),
    ("A20", "D4", A, {"owner": "Hannah Brandt", "due": "2026-04-02"}, ["00:30:45", "00:31:04", "00:33:08"], "one-pager"),
    ("A21", "D4", A, {"owner": "David Okafor", "due": "2026-03-31"}, ["00:31:11", "00:31:34", "00:33:08"], "dealer principals"),
    ("A22", "D4", A, {"owner": "Luis Moreno", "due": "2026-04-09"}, ["00:31:52", "00:32:11", "00:33:08"], "telemetry"),
    ("A23", "D4", A, {"owner": "Hannah Brandt", "due": "2026-03-27"}, ["00:32:24", "00:32:56", "00:33:08"], "council chair"),
    ("R12", "D4", R, {"severity": "medium", "raised_by": "Hannah Brandt"}, ["00:26:01", "00:26:31", "00:28:12"], "separate charge"),
    # D5 GDS brainstorm: proposals only
    ("DE21", "D5", D, {"status": "proposed", "proposed_by": "Ana Costa"}, ["00:03:58", "00:03:11", "00:11:48"], "harness"),
    ("DE22", "D5", D, {"status": "proposed", "proposed_by": "Luis Moreno"}, ["00:13:14", "00:12:59"], "Quebec"),
    ("DE23", "D5", D, {"status": "proposed", "proposed_by": "Tomás Rivera"}, ["00:17:04"], "part"),
    ("DE24", "D5", D, {"status": "proposed", "proposed_by": "Tomás Rivera"}, ["00:19:37"], "escalat"),
    ("A24", "D5", A, {"owner": "Ana Costa", "due": "2026-04-03"}, ["00:12:23", "00:12:31", "00:11:48"], "April third"),
    ("R13", "D5", R, {"severity": "medium", "raised_by": "Ana Costa"}, ["00:07:59", "00:08:43", "00:08:59", "00:26:42"], "model-year"),
    # D6 steering follow-up: new facts
    ("DE25", "D6", D, {"status": "decided"}, ["00:21:54", "00:43:08"], "twenty dealers"),
    ("DE26", "D6", D, {"status": "decided"}, ["00:29:42", "00:43:08"], "launch gate"),
    ("A25", "D6", A, {"owner": "Hannah Brandt", "due": "2026-04-30"}, ["00:39:38", "00:44:51", "00:14:02"], "eight"),
    ("A26", "D6", A, {"owner": "Marcus Webb", "due": "2026-05-07"}, ["00:40:02", "00:44:51"], "baseline"),
    ("A27", "D6", A, {"owner": "Ana Costa", "due": "2026-05-07"}, ["00:40:42", "00:44:51"], "harness"),
    ("A28", "D6", A, {"owner": "Grace Liu", "due": "2026-04-24"}, ["00:41:00", "00:44:51"], "addendum"),
    ("R14", "D6", R, {"severity": "medium", "raised_by": "Tomás Rivera"}, ["00:18:05", "00:41:39"], "escalation"),
    # Optional: real facts found on review that docs/scenario.md did not list (see KEY_NOTES).
    ("X1", "D1", D, {"status": "decided"}, ["00:31:14", "00:31:29", "00:32:"], "pricing", True),
    ("X2", "D1", D, {"status": "proposed"}, ["00:21:36"], "twenty-four", True),
    ("X3", "D1", D, {"status": "proposed"}, ["00:27:25", "00:28:02", "00:28:16"], "on-call", True),
    ("X4", "D2", D, {"status": "decided"}, ["00:34:09"], "twelve months", True),
    ("X5", "D2", D, {"status": "decided"}, ["00:44:42"], "backfill", True),
    ("X6", "D2", D, {"status": "decided"}, ["00:50:10", "00:50:16"], "pause", True),
    ("X7", "D2", D, {"status": "decided"}, ["00:52:35"], "target", True),
    ("X8", "D2", A, {"owner": "Hannah Brandt", "due": "2026-03-19"}, ["00:57:29"], "pricing", True),
    ("X9", "D2", A, {"owner": "Elena Park"}, ["00:57:54"], "CEO", True),
    ("X10", "D2", R, {"severity": "medium"}, ["00:52:01", "00:52:35"], "date", True),
    ("X11", "D6", D, {"status": "decided"}, ["00:33:57", "00:36:24", "00:32:50"], "ninety", True),
]

KEY_NOTES = [
    "R7 optional: the D2 torque observation repeats D1's R1 risk; logging it again or not are both fine.",
    "DE19 revised by DE25 optional: the twelve named dealers stay confirmed when eight are added, so "
    "'revises' is defensible but not required.",
    "X1-X11 optional: real decisions, actions and risks spoken in the transcripts that the scenario did not list.",
    "Optional follows_up links between actions (A6>A3, A10>A4, A28>A10) added: true, found by the model.",
    "Anchors for A1, A25, DE5, DE22, R13 and X3 corrected after the first scored run pointed at the wrong turns.",
]

# Changes to earlier facts: (doc, target, change, accepted values, anchors, keyword[, optional])
CHANGES = [
    ("D2", "DE2", "status", ["revised"], ["00:45:09", "00:54:11"], "twelve"),
    ("D2", "A1", "status", ["done"], ["00:01:09"], "pre-read", True),
    ("D2", "A2", "status", ["done"], ["00:24:12"], "safety section", True),
    ("D2", "A3", "status", ["done"], ["00:01:51", "00:38:37"], "moved", True),
    ("D2", "A4", "status", ["done"], ["00:33:12"], "dealer agreement", True),
    ("D4", "A12", "status", ["done"], ["00:13:03"], "marking it done"),
    ("D6", "DE3", "status", ["revised"], ["00:21:54", "00:43:08"], "twenty"),
    ("D6", "DE19", "status", ["revised"], ["00:21:54", "00:43:08", "00:13:33"], "twenty", True),
    ("D6", "DE21", "status", ["revised", "decided"], ["00:29:42", "00:23:15", "00:43:08"], "harness"),
    ("D6", "DE11", "status", ["scrapped"], ["00:33:57", "00:36:24", "00:43:08"], "day ninety"),
    ("D6", "A5", "due", ["2026-04-23"], ["00:03:20", "00:04:16", "00:42:50", "00:44:12"], "April twenty-third"),
    ("D6", "A6", "status", ["done"], ["00:02:08", "00:02:43", "00:44:12"], "cost model"),
    ("D6", "A7", "status", ["done"], ["00:02:48", "00:44:12"], "sign-in"),
    ("D6", "A8", "status", ["done"], ["00:04:45", "00:06:09", "00:44:12"], "sixty-one"),
    ("D6", "A10", "status", ["done"], ["00:06:28", "00:07:30", "00:44:12"], "addendum"),
    ("D6", "A11", "status", ["done"], ["00:07:52", "00:08:51", "00:44:12"], "escalation"),
    ("D6", "A13", "status", ["done"], ["00:08:58", "00:09:37", "00:44:12"], "baseline"),
    ("D6", "A24", "status", ["done"], ["00:09:55", "00:10:16", "00:44:12"], "harness proposal"),
]

# Cross-meeting links: (doc, from, relation, to, anchors, keyword[, optional])
LINKS = [
    ("D2", "DE3", "revises", "DE2", ["00:45:09", "00:54:11"], "twelve"),
    ("D2", "DE4", "confirms", "DE1", ["00:17:20", "00:11:46"], "in-house", True),
    ("D4", "DE19", "confirms", "DE3", ["00:16:41"], "twelve", True),
    ("D6", "DE25", "revises", "DE3", ["00:21:54"], "twenty"),
    ("D6", "DE25", "revises", "DE19", ["00:21:54"], "twenty", True),
    ("D6", "DE26", "adopts", "DE21", ["00:29:42", "00:23:15"], "harness"),
    ("D6", "A27", "follows_up", "A24", ["00:40:42"], "harness", True),
    ("D6", "A26", "follows_up", "A13", ["00:40:02", "00:14:52"], "baseline", True),
    ("D6", "A27", "follows_up", "DE21", ["00:40:42"], "harness", True),
    ("D2", "A6", "follows_up", "A3", ["00:56:02"], "cost model", True),
    ("D2", "A10", "follows_up", "A4", ["00:57:04"], "addendum", True),
    ("D6", "A28", "follows_up", "A10", ["00:41:00"], "addendum", True),
]


def turns(doc_path):
    text = doc_path.read_text(encoding="utf-8")
    return {m[1]: m[2] for m in TURN.finditer(text)}


def resolve(doc_turns, anchors, keyword, label, errors):
    """Expand prefix anchors (e.g. '00:26:') to all turns in that minute; check the keyword."""
    out = []
    for a in anchors:
        hits = [t for t in doc_turns if t == a or (a.endswith(":") and t.startswith(a))]
        if not hits:
            errors.append(f"{label}: no turn at {a}")
        out += hits
    if keyword and not any(keyword.lower() in doc_turns[t].lower() for t in out):
        errors.append(f"{label}: keyword {keyword!r} not in anchors {anchors}")
    return sorted(set(out))


def main():
    files = {p.name.split("-")[0]: p for p in (ROOT / "corpus").glob("D*.md")}
    level = {}
    for d, p in files.items():
        level[d] = re.search(r"^classification: (\S+)$", p.read_text(), re.M)[1]
    tmap = {d: turns(p) for d, p in files.items()}
    errors, facts, changes, links = [], [], [], []
    for f in FACTS:
        fid, doc, kind, fields, anchors, kw = f[:6]
        facts.append({"id": fid, "doc": doc, "kind": kind, **fields, "level": level[doc],
                      "anchors": resolve(tmap[doc], anchors, kw, fid, errors), "optional": len(f) > 6})
    fact_level = {f["id"]: f["level"] for f in facts}
    rank = {"director": 0, "senior_director": 1, "vp": 2, "ceo": 3}
    strict = lambda *ls: max(ls, key=rank.get)
    for c in CHANGES:
        doc, target, change, values, anchors, kw = c[:6]
        changes.append({"doc": doc, "target": target, "change": change, "values": values,
                        "level": strict(level[doc], fact_level[target]),
                        "anchors": resolve(tmap[doc], anchors, kw, f"{doc} {target} {change}", errors),
                        "optional": len(c) > 6})
    for l in LINKS:
        doc, frm, rel, to, anchors, kw = l[:6]
        links.append({"doc": doc, "from": frm, "relation": rel, "to": to,
                      "level": strict(level[doc], fact_level[frm], fact_level[to]),
                      "anchors": resolve(tmap[doc], anchors, kw, f"{doc} {frm}>{to}", errors),
                      "optional": len(l) > 6})
    for e in errors:
        print("FAIL", e)
    if errors:
        raise SystemExit(f"{len(errors)} problems; answer key not written")
    key = {
        "provenance": {"kind": "synthetic", "generator": "poc/build_answer_key.py, hand-anchored from docs/scenario.md",
                       "corpus_sha256": {d: hashlib.sha256(p.read_bytes()).hexdigest() for d, p in sorted(files.items())}},
        "notes": KEY_NOTES, "facts": facts, "changes": changes, "links": links,
    }
    out = ROOT / "extraction" / "answer_key.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n")
    req = lambda xs: sum(not x["optional"] for x in xs)
    print(f"wrote {out.relative_to(ROOT)}: {req(facts)} required facts, {req(changes)} changes, {req(links)} links "
          f"(+{len(facts) + len(changes) + len(links) - req(facts) - req(changes) - req(links)} optional)")


if __name__ == "__main__":
    main()
