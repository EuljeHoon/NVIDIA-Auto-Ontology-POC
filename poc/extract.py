"""Extract facts from one meeting transcript with Claude Sonnet 5.5 on Bedrock, gated on verbatim quotes.

Run:  uv run python poc/extract.py --run demo --docs D5      (earlier meetings must already be ingested)

Two passes, so the model that writes summaries never sees an earlier fact:
1. Read. The model sees only this transcript (plus the people directory and project names). It returns
   the meeting's new facts, one subject each, and REFERENCES: statements that act on something from an
   earlier meeting ("Ana's cost estimate is done", "we expand from ten to twenty dealers"), each with a
   verb (approves, replaces, completes, ...) and a short description of the earlier thing.
2. Match. For each reference, Postgres finds candidate earlier facts: current facts in the same project,
   ranked by embedding similarity, read through one service login PER LEVEL IN THE ROOM (svc_<level>),
   so row-level security limits the candidates to what someone in the room could see. At most 5 logins,
   however many people attended; each keeps one connection for the whole document. One small call picks candidate ids (ids only,
   no new text), says whether it is confident, and names current decisions a new decision contradicts.
Gate (code, not the model): quotes must be exact substrings of the transcript, people must be in the
directory, dates must be real, matched ids must come from that reference's candidate list.
Output: extraction/runs/<run>/<doc>.json and raw.jsonl (every model call). The run files hold earlier
facts' wording from pass 2; they are local working files, not shown to anyone.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time

from common import RANK, ROOT, TURN, bedrock, connect, embed, load_doc, vec

MODEL_ID = "us.anthropic.claude-sonnet-5-5"
KINDS = ("decision", "action_item", "risk")

# verb -> (kinds of earlier fact it may act on, whether it needs a new fact of this meeting as "from")
VERBS = {
    "approves": ({"decision"}, True), "replaces": (set(KINDS), True), "reaffirms": (set(KINDS), True),
    "rejects": ({"decision", "action_item"}, False), "defers": ({"decision"}, False),
    "continues": ({"action_item"}, True), "resolves": ({"risk"}, False), "completes": ({"action_item"}, False),
    "reschedules": ({"action_item"}, False), "reassigns": ({"action_item"}, False),
}

READ = """You extract the record of a meeting (a leadership meeting or an engineering standup) from its transcript.
You see only this transcript.

Record what THIS meeting establishes for the people in it:
- decisions: something the meeting decided (status "decided"), or an idea someone proposed that was NOT
  decided (status "proposed", with proposed_by). ONE SUBJECT PER DECISION: if one statement settles several
  things (for example pilot size, launch date and platform), record one decision for each thing. Targets or
  expected gains the meeting accepts as the basis for what it funds or approves (for example "about 20%
  faster diagnosis") are decisions too.
- READOUTS: when someone tells this audience what another meeting decided, proposed, assigned or raised
  ("my team brought me...", "the CEO approved...", "David flagged a risk..."), record each item as a fact of
  THIS meeting (decision, action item or risk), and also a reference to it with verb reaffirms. This is how
  information reaches people who were not in that meeting, so do not skip it as background.
- measure: if a decision fixes one of the PLAN MEASURES listed in the input (pilot size, launch date,
  year-one cost, year-one budget, ...), give the measure name and its value: amount as a plain number (10, 1200000, 20)
  for count/usd/percent/days measures, or on_date (YYYY-MM-DD) for date measures. A proposal that names a
  value has a measure too. Leave measure out if the decision fixes none of them.
- action_items: a task with a named owner and a due date. Resolve spoken dates to YYYY-MM-DD using the
  meeting date. Owner is one person from the directory.
- risks: a risk someone raised and the meeting logged, with severity (low|medium|high), who raised it and
  the mitigation if stated.
- metrics: each number reported for one day that is one of the DAILY MEASURES listed in the input (dealers
  active, conversations, guardrail interventions, support escalations). Give measure, for_date (the day
  the number is about, YYYY-MM-DD; resolve "yesterday" or "Friday" using the meeting date), value (a plain
  number), reported_by, and breakdown: leave it out for the day's total, or give a short lower-case label
  when the number is one part of the total (for a guardrail reason use one of "violence filter",
  "denied topic", "sensitive information", "prompt attack", "grounding check"). If someone corrects a number reported in an earlier meeting,
  record the corrected number as a metric for that day; no reference is needed. Do not record daily
  numbers as decisions.
- references: each time this meeting acts on something from an EARLIER meeting. Give:
    earlier_kind  decision, action_item or risk
    about         the earlier thing in plain words with its key numbers, e.g. "proposal to start with a
                  pilot of ten dealers", "Ana's rough year-one cost estimate"
    verb          one of:
      approves    an earlier proposal becomes a decision (from = the new decision here)
      replaces    a new decision or task here changes an earlier one's content: a number, date or scope
                  (from = the new fact here)
      reaffirms   an earlier fact is restated unchanged, including a readout (from = the new fact here)
      rejects     an earlier proposal or decision is turned down or dropped, or an earlier task is dropped
      defers      an earlier decision is postponed with no new decision
      continues   a new task here carries earlier work forward (from = the new task here)
      resolves    an earlier risk is closed
      completes   an earlier task is reported done
      reschedules an earlier task's due date moves (new_due, YYYY-MM-DD)
      reassigns   an earlier task gets a new owner (new_owner, from the directory)
    from          the ref of the new fact in this meeting, when the verb needs one
    vague         true if the statement is hedged ("probably", "let's see") or states no clear outcome
    quote         the statement
  Do not create a reference for something first said in this meeting.
- segments: split the meeting into its agenda topics; give the timestamp of the first turn of each and a
  short title.

Do not record small talk or restatements. One fact per thing, even if it is said several times; quote the
clearest statement (usually the chair's).

Quotes: copy 1 to 3 consecutive sentences EXACTLY as written in a single speaker turn, character for
character, without the timestamp or speaker name. No paraphrase, no ellipsis, no joined fragments.

Write summaries, tasks and descriptions in plain English, one sentence, with numbers written as digits
("10 dealers", "$1.2 million", "June 1"), using only
what is said in this transcript. Give each new fact a short ref (d1, a1, r1, ...). If a fact belongs to a
different project from the list than the meeting's own, give that project's name. Call the tool once."""

MATCH = """You match statements from a new meeting to facts recorded in earlier meetings.

For each REFERENCE, pick the CANDIDATES it acts on, by id. Several candidates can be versions of the same
thing (for example an earlier proposal and the later decision that approved it); pick every version the
statement acts on. Pick none if no candidate fits. Set confident=false if you are unsure which candidate is
meant, or the match is a guess.

For each NEW DECISION, list candidate decisions it contradicts (same subject, different content) that it
does not explicitly replace, or none.

Return ids only. Call the tool once."""

QUOTE = {"type": "string", "description": "verbatim from one speaker turn"}
STR = {"type": "string"}
READ_SCHEMA = {"type": "object", "required": ["segments", "decisions", "action_items", "risks", "metrics", "references"],
               "properties": {
    "segments": {"type": "array", "items": {"type": "object", "required": ["start", "title"],
                 "properties": {"start": {"type": "string", "description": "HH:MM:SS"}, "title": STR}}},
    "decisions": {"type": "array", "items": {"type": "object", "required": ["ref", "summary", "status", "quote"],
                  "properties": {"ref": STR, "summary": STR, "status": {"enum": ["decided", "proposed"]},
                                 "proposed_by": STR, "project": STR, "measure": STR, "amount": {"type": "number"},
                                 "on_date": STR, "quote": QUOTE}}},
    "action_items": {"type": "array", "items": {"type": "object", "required": ["ref", "owner", "task", "due", "quote"],
                     "properties": {"ref": STR, "owner": STR, "task": STR, "due": STR, "project": STR, "quote": QUOTE}}},
    "risks": {"type": "array", "items": {"type": "object", "required": ["ref", "description", "severity", "quote"],
              "properties": {"ref": STR, "description": STR, "severity": {"enum": ["low", "medium", "high"]},
                             "raised_by": STR, "mitigation": STR, "project": STR, "quote": QUOTE}}},
    "metrics": {"type": "array", "items": {"type": "object", "required": ["measure", "for_date", "value", "quote"],
                "properties": {"measure": STR, "for_date": STR, "value": {"type": "number"}, "breakdown": STR,
                               "reported_by": STR, "project": STR, "quote": QUOTE}}},
    "references": {"type": "array", "items": {"type": "object",
                   "required": ["earlier_kind", "about", "verb", "vague", "quote"],
                   "properties": {"earlier_kind": {"enum": list(KINDS)}, "about": STR, "verb": {"enum": list(VERBS)},
                                  "from": STR, "new_due": STR, "new_owner": STR, "vague": {"type": "boolean"},
                                  "quote": QUOTE}}}}}
MATCH_SCHEMA = {"type": "object", "required": ["matches", "conflicts"], "properties": {
    "matches": {"type": "array", "items": {"type": "object", "required": ["reference", "targets", "confident"],
                "properties": {"reference": {"type": "integer"}, "targets": {"type": "array", "items": STR},
                               "confident": {"type": "boolean"}}}},
    "conflicts": {"type": "array", "items": {"type": "object", "required": ["decision", "conflict_with"],
                  "properties": {"decision": STR, "conflict_with": {"type": "array", "items": STR}}}}}}
PROMPT_SHA = hashlib.sha256((READ + MATCH + json.dumps([READ_SCHEMA, MATCH_SCHEMA], sort_keys=True)).encode()).hexdigest()[:12]
TOP_K = 5


def load_people():
    sql = (ROOT / "db" / "03_people.sql").read_text(encoding="utf-8")
    return {m[2]: {"id": m[1], "title": m[3], "level": m[4]}
            for m in re.finditer(r"\('(P\d+)',\s*'([^']+)',\s*'([^']+)',\s*'(\w+)'", sql)}


# ---------- model calls ----------

class Model:
    def __init__(self, raw_path):
        self.raw = raw_path.open("a", encoding="utf-8")

    def call(self, system, messages, schema, label):
        tool = {"toolSpec": {"name": "record", "description": "Record the result.", "inputSchema": {"json": schema}}}
        t0 = time.time()
        for _ in range(2):
            r = bedrock().converse(modelId=MODEL_ID, system=[{"text": system}], messages=messages,
                                   toolConfig={"tools": [tool]},  # Sonnet 5.5 rejects a forced toolChoice
                                   inferenceConfig={"maxTokens": 32000})  # and rejects temperature
            msg = r["output"]["message"]
            use = next((c["toolUse"] for c in msg["content"] if "toolUse" in c), None)
            if use:
                break
            messages = messages + [msg, {"role": "user", "content": [{"text": "Call the record tool now."}]}]
        else:
            raise RuntimeError(f"{label}: model did not call the tool ({r['stopReason']})")
        self.raw.write(json.dumps({"label": label, "at": dt.datetime.now().isoformat(timespec="seconds"),
                                   "seconds": round(time.time() - t0, 1), "usage": r["usage"],
                                   "stop": r["stopReason"], "output": use["input"]}, ensure_ascii=False) + "\n")
        self.raw.flush()
        print(f"  {label}: {r['usage']['inputTokens']} in / {r['usage']['outputTokens']} out, {time.time() - t0:.0f}s")
        return msg, use


def ask(model, system, user_text, schema, label, check):
    """One call, gate it, send failures back once, return (accepted output, rejected items)."""
    messages = [{"role": "user", "content": [{"text": user_text}]}]
    msg, use = model.call(system, messages, schema, label)
    out, errors = check(use["input"])
    if errors:
        messages += [msg, {"role": "user", "content": [{"toolResult": {
            "toolUseId": use["toolUseId"], "status": "error",
            "content": [{"text": "These items failed validation. Call the tool again with the COMPLETE result, "
                                 "fixing them or leaving them out:\n- " + "\n- ".join(e for _, e in errors)}]}}]}]
        msg, use = model.call(system, messages, schema, label + " retry")
        out, errors = check(use["input"])
    return out, [{"item": item, "error": e} for item, e in errors]


# ---------- gates ----------

def iso_date(s):
    try:
        return bool(dt.date.fromisoformat(s))
    except (TypeError, ValueError):
        return False


def read_gate(body, people, measures=None, daily=None):
    """Pass 1: quotes verbatim, people in the directory, real dates, measures from the list, references well formed.

    measures: plan measures {name: unit} for decisions; daily: daily measures {name: unit} for metrics."""
    def locate(q):
        q = (q or "").strip()
        i = body.find(q) if len(q) >= 12 else -1
        return (i, i + len(q)) if i >= 0 else None

    def person(name, required):
        if not name:
            return "missing person" if required else None
        return None if name in people else f"unknown person {name!r}"

    def check(data):
        out, errors = {"segments": [], "decisions": [], "action_items": [], "risks": [], "metrics": [], "references": []}, []
        refs = {}
        for key, kind in (("decisions", "decision"), ("action_items", "action_item"), ("risks", "risk")):
            for it in data.get(key, []):
                span, err = locate(it.get("quote")), None
                if not span:
                    err = f"quote not found verbatim: {it.get('quote', '')[:80]!r}"
                elif key == "action_items":
                    err = person(it.get("owner"), True) or (None if iso_date(it.get("due")) else
                                                            f"due {it.get('due')!r} is not a real YYYY-MM-DD date")
                elif key == "risks":
                    err = person(it.get("raised_by"), False)
                else:
                    err = person(it.get("proposed_by"), it.get("status") == "proposed") or measure_error(it, measures or {})
                if err:
                    errors.append((it, f"{key} {it.get('ref')}: {err}"))
                else:
                    out[key].append({**it, "quote_start": span[0], "quote_end": span[1]})
                    refs[it["ref"]] = kind
        for n, it in enumerate(data.get("metrics", [])):
            span = locate(it.get("quote"))
            err = ("quote not found verbatim" if not span else
                   f"unknown daily measure {it.get('measure')!r}; use one of {sorted(daily or {})}"
                   if it.get("measure") not in (daily or {}) else
                   f"for_date {it.get('for_date')!r} is not a real YYYY-MM-DD date" if not iso_date(it.get("for_date")) else
                   "value must be a number" if not isinstance(it.get("value"), (int, float)) or isinstance(it.get("value"), bool)
                   else person(it.get("reported_by"), False))
            if err:
                errors.append((it, f"metric {n} ({it.get('measure')}): {err}"))
            else:
                out["metrics"].append({**it, "quote_start": span[0], "quote_end": span[1]})
        for n, it in enumerate(data.get("references", [])):
            span, verb = locate(it.get("quote")), it.get("verb")
            kinds, needs_from = VERBS.get(verb, (set(), False))
            frm = it.get("from")
            err = ("quote not found verbatim" if not span else
                   f"verb {verb!r} cannot act on a {it.get('earlier_kind')}" if it.get("earlier_kind") not in kinds else
                   f"verb {verb} needs from = a new fact ref of this meeting" if needs_from and frm not in refs else
                   f"from {frm!r} is not a new fact ref of this meeting" if frm and frm not in refs else
                   f"new_due {it.get('new_due')!r} is not a real YYYY-MM-DD date"
                   if verb == "reschedules" and not iso_date(it.get("new_due")) else
                   person(it.get("new_owner"), True) if verb == "reassigns" else None)
            if err:
                errors.append((it, f"reference {n} ({verb}): {err}"))
            else:
                out["references"].append({**it, "quote_start": span[0], "quote_end": span[1]})
        starts = {m[1] for m in TURN.finditer(body)}
        out["segments"] = [s for s in data.get("segments", []) if s.get("start") in starts]
        return out, errors
    return check


def measure_error(it, measures):
    """A decision's measure must be from kb.measures, with exactly one value of the right type."""
    m = it.get("measure")
    if not m:
        return None if it.get("amount") is None and not it.get("on_date") else "amount/on_date given without a measure"
    if m not in measures:
        return f"unknown measure {m!r}; use one of {sorted(measures)} or leave it out"
    if measures[m] == "date":
        return None if iso_date(it.get("on_date")) and it.get("amount") is None else f"{m} needs on_date YYYY-MM-DD only"
    return None if isinstance(it.get("amount"), (int, float)) and not it.get("on_date") else f"{m} needs a numeric amount only"


def match_gate(ref_candidates, decision_candidates):
    """Pass 2: every id must come from the candidate list shown for that item."""
    def check(data):
        out, errors = {"matches": {}, "conflicts": {}}, []
        for m in data.get("matches", []):
            allowed = ref_candidates.get(m.get("reference"), {})
            bad = [t for t in m.get("targets", []) if t not in allowed]
            if bad:
                errors.append((m, f"reference {m.get('reference')}: {bad} not in its candidates"))
            else:
                out["matches"][m["reference"]] = {"targets": m["targets"], "confident": m["confident"]}
        for c in data.get("conflicts", []):
            allowed = decision_candidates.get(c.get("decision"), {})
            bad = [t for t in c.get("conflict_with", []) if t not in allowed]
            if bad:
                errors.append((c, f"decision {c.get('decision')}: {bad} not in its candidates"))
            elif c.get("conflict_with"):
                out["conflicts"][c["decision"]] = c["conflict_with"]
        return out, errors
    return check


# ---------- database lookups ----------

def resolve_project(cur, channel, name):
    """Teams channel first, then name/alias similarity (pg_trgm). Returns (project_id or None, name)."""
    if channel:
        cur.execute("SELECT project_id, name FROM kb.projects WHERE teams_channel = %s", (channel,))
        row = cur.fetchone()
        if row:
            return row
    cur.execute("""SELECT project_id, name FROM kb.projects
                   WHERE greatest(similarity(name, %(n)s),
                                  coalesce((SELECT max(similarity(a, %(n)s)) FROM unnest(aliases) a), 0)) >= 0.5
                   ORDER BY similarity(name, %(n)s) DESC LIMIT 1""", {"n": name})
    row = cur.fetchone()
    return row if row else (None, name)


CANDIDATES = """
SELECT f.kind, f.id, f.text, m.title, m.held_on, f.status, p.name, f.due, f.measure, coalesce(f.amount::text, f.on_date::text),
       f.embedding <=> %(v)s::vector AS dist
FROM (
    SELECT 'decision' AS kind, d.decision_id AS id, d.summary AS text, d.meeting_id, d.project_id, c.status,
           NULL::text AS owner, NULL::date AS due, d.measure, d.amount, d.on_date, d.embedding
      FROM kb.decisions d JOIN kb.decisions_current c USING (decision_id) WHERE c.is_current
    UNION ALL
    SELECT 'action_item', a.action_id, a.task, a.meeting_id, a.project_id, c.status, c.owner_id, c.due, NULL, NULL, NULL, a.embedding
      FROM kb.action_items a JOIN kb.action_items_current c USING (action_id) WHERE c.is_current
    UNION ALL
    SELECT 'risk', r.risk_id, r.description, r.meeting_id, r.project_id, c.status, NULL, NULL, NULL, NULL, NULL, r.embedding
      FROM kb.risks r JOIN kb.risks_current c USING (risk_id) WHERE c.is_current
) f
JOIN kb.meetings m ON m.meeting_id = f.meeting_id
LEFT JOIN kb.people p ON p.person_id = f.owner
WHERE f.kind = ANY(%(kinds)s) AND f.project_id = ANY(%(projects)s) AND f.embedding IS NOT NULL
  AND (%(statuses)s::text[] IS NULL OR f.status = ANY(%(statuses)s::text[]))
ORDER BY dist LIMIT %(k)s"""

# A verb that only makes sense on facts in one state: approves turns a proposal into a decision.
VERB_STATUSES = {"approves": ["proposed"]}


def lookup_logins(cur, attendees, people):
    """Logins to read earlier facts as: one per distinct level in the room, not one per person.

    The access rule is "you attended, or someone at your level attended". An attendee's own attendance rows
    carry their level, so a level's service login (svc_<level>, no attendance of its own) sees exactly what
    that attendee sees. Exception: someone whose level changed since an earlier meeting sees those meetings
    through their own attendance at the old level, which their current level's login doesn't; for them the
    person's own login is used as well.
    """
    logins = set()
    for name in attendees:
        pid, level = people[name]["id"], people[name]["level"]
        logins.add(f"svc_{level}")
        cur.execute("SELECT DISTINCT level FROM kb.attendance WHERE person_id = %s", (pid,))
        if {r[0] for r in cur.fetchall()} - {level}:
            logins.add("u_" + pid.lower())
    return sorted(logins)


_conns = {}


def _conn(login):
    """One connection per login for the whole document (reads only)."""
    if login not in _conns:
        _conns[login] = connect(login)
        _conns[login].autocommit = True
    return _conns[login]


def close_lookups():
    while _conns:
        _conns.popitem()[1].close()


def lookup(logins, kinds, projects, vector, statuses=None):
    """Top candidates visible to ANY of the logins (row-level security applies to each)."""
    best = {}
    for login in logins:
        cur = _conn(login).cursor()
        cur.execute(CANDIDATES, {"v": vec(vector), "kinds": list(kinds), "projects": list(projects), "k": TOP_K,
                                 "statuses": statuses})
        for kind, fid, text, title, held, status, owner, due, measure, value, dist in cur.fetchall():
            if fid not in best or dist < best[fid]["dist"]:
                best[fid] = {"kind": kind, "text": text, "meeting": f"{title} ({held})", "status": status,
                             "owner": owner, "due": str(due) if due else None, "measure": measure,
                             "value": value, "dist": dist}
    return dict(sorted(best.items(), key=lambda kv: kv[1]["dist"])[:TOP_K])


def lookup_measure(logins, projects, measure):
    """Every current decision on the same measure that any of the logins can see (exact match)."""
    out = {}
    for login in logins:
        for fid, text, title, held, status, value in _conn(login).execute("""
                SELECT c.decision_id, c.summary, m.title, m.held_on, c.status, coalesce(c.amount::text, c.on_date::text)
                FROM kb.decisions_current c JOIN kb.meetings m USING (meeting_id)
                WHERE c.is_current AND c.measure = %s AND c.project_id = ANY(%s)""", (measure, list(projects))):
            out[fid] = {"kind": "decision", "text": text, "meeting": f"{title} ({held})", "status": status,
                        "owner": None, "due": None, "measure": measure, "value": value, "dist": 0.0}
    return out


def describe(fid, c):
    extra = (f", owner {c['owner']}, due {c['due']}" if c["owner"] else "") + \
            (f", {c['measure']} = {c['value']}" if c.get("measure") else "")
    return f"{fid} [{c['kind']}, {c['meeting']}, status {c['status']}{extra}] {c['text']}"


# ---------- per document ----------

def extract_doc(model, run_dir, path, people):
    meta, body = load_doc(path)
    doc = meta["doc_id"]
    print(f"{doc} {meta['title']} ({meta['date']}, {len(body.split())} words)")
    attendees = meta["attendees"]

    with connect("ingest_writer") as conn:  # project names only
        cur = conn.cursor()
        project_id, project_name = resolve_project(cur, meta.get("teams_channel"), meta["project"])
        cur.execute("SELECT project_id, name FROM kb.projects")
        all_projects = dict(cur.fetchall())
        logins = lookup_logins(cur, attendees, people)
        cur.execute("SELECT measure, kind, unit, description FROM kb.measures ORDER BY kind, measure")
        measure_rows = cur.fetchall()
    measures = {m: u for m, k, u, _ in measure_rows if k == "plan"}
    daily = {m: u for m, k, u, _ in measure_rows if k == "daily"}
    directory = "\n".join(f"- {n}, {p['title']}" for n, p in people.items())
    header = (f"MEETING: {meta['title']}\nDATE: {meta['date']}\nPROJECT: {project_name}\n"
              f"ATTENDEES (from the invite): {'; '.join(attendees)}\n\nDIRECTORY (valid person names):\n{directory}\n\n"
              f"PROJECTS: {', '.join(sorted(set(all_projects.values()) | {project_name}))}\n\n"
              "PLAN MEASURES, for decisions (name, unit: meaning):\n" +
              "\n".join(f"- {m}, {u}: {d}" for m, k, u, d in measure_rows if k == "plan") +
              "\n\nDAILY MEASURES, for metrics (name, unit: meaning):\n" +
              "\n".join(f"- {m}, {u}: {d}" for m, k, u, d in measure_rows if k == "daily") + "\n\n")

    # 1. Read: transcript only.
    read, rejected = ask(model, READ, header + f"TRANSCRIPT:\n{body}", READ_SCHEMA, f"{doc} read",
                         read_gate(body, people, measures, daily))

    facts, ref_to_id = [], {}
    for key, kind, prefix in (("decisions", "decision", "DE"), ("action_items", "action_item", "A"), ("risks", "risk", "R")):
        for n, it in enumerate(read[key], 1):
            fid = f"{doc}-{prefix}{n}"
            ref_to_id[it["ref"]] = fid
            facts.append({"id": fid, "kind": kind, "doc": doc, **{k: v for k, v in it.items() if k != "ref"},
                          "project": it.get("project") or project_name})
    by_id = {f["id"]: f for f in facts}
    metrics = [{"id": f"{doc}-M{n}", "doc": doc, **it, "project": it.get("project") or project_name}
               for n, it in enumerate(read["metrics"], 1)]

    # 2. Match: candidates from Postgres as the levels in the room (one login per level), then ids only.
    print(f"  lookups as: {', '.join(logins)}")
    name_to_id = {v: k for k, v in all_projects.items()}
    projects = {name_to_id[f["project"]] for f in facts if f["project"] in name_to_id} | ({project_id} if project_id else set())
    refs, changes, unmatched = read["references"], [], []
    new_decisions = [f for f in facts if f["kind"] == "decision"]
    ref_cands, dec_cands = {}, {}
    if projects and (refs or new_decisions):
        texts = [f"{r['about']}. {r['quote']}" for r in refs] + [d["summary"] for d in new_decisions]
        vectors = embed(texts, "search_query")
        for n, r in enumerate(refs):
            ref_cands[n] = lookup(logins, VERBS[r["verb"]][0] & {r["earlier_kind"]}, projects, vectors[n],
                                  VERB_STATUSES.get(r["verb"]))
        for d, v in zip(new_decisions, vectors[len(refs):]):
            dec_cands[d["id"]] = lookup(logins, {"decision"}, projects, v)
            if d.get("measure"):
                dec_cands[d["id"]].update(lookup_measure(logins, projects, d["measure"]))
    if any(ref_cands.values()) or any(dec_cands.values()):
        lines = []
        for n, r in enumerate(refs):
            lines.append(f"REFERENCE {n}: {r['verb']} — {r['about']}\n  said: “{r['quote']}”\n  CANDIDATES:\n" +
                         ("\n".join("  - " + describe(i, c) for i, c in ref_cands[n].items()) or "  (none)"))
        for d in new_decisions:
            lines.append(f"NEW DECISION {d['id']}: {d['summary']}\n  CANDIDATES:\n" +
                         ("\n".join("  - " + describe(i, c) for i, c in dec_cands[d["id"]].items()) or "  (none)"))
        match, rej = ask(model, MATCH, f"MEETING: {meta['title']} ({meta['date']})\n\n" + "\n\n".join(lines),
                         MATCH_SCHEMA, f"{doc} match", match_gate(ref_cands, dec_cands))
        rejected += rej
    else:
        match = {"matches": {}, "conflicts": {}}
    close_lookups()

    covered = set()
    for n, r in enumerate(refs):
        m = match["matches"].get(n, {"targets": [], "confident": True})
        if not m["targets"]:
            unmatched.append({k: r[k] for k in ("verb", "about", "quote")})
            continue
        frm = ref_to_id.get(r.get("from"))
        for t in m["targets"]:
            flags = (["vague"] if r["vague"] else []) + ([] if m["confident"] else ["unsure_match"])
            changes.append({"verb": r["verb"], "target": t, "target_kind": ref_cands[n][t]["kind"], "from": frm,
                            "from_kind": by_id[frm]["kind"] if frm else None,
                            "new_value": r.get("new_due") if r["verb"] == "reschedules" else
                                         people[r["new_owner"]]["id"] if r["verb"] == "reassigns" else None,
                            "about": r["about"], "quote": r["quote"], "quote_start": r["quote_start"],
                            "quote_end": r["quote_end"], "flags": flags})
            covered.add((frm, t))
    for d in new_decisions:  # rule in code: same measure, different value, still current for an attendee
        if not d.get("measure"):
            continue
        mine = str(d.get("amount") if d.get("amount") is not None else d.get("on_date"))
        for t, c in dec_cands.get(d["id"], {}).items():
            same = c["measure"] == d["measure"]
            if same and t not in match["conflicts"].get(d["id"], []) and (d["id"], t) not in covered:
                try:
                    equal = float(c["value"]) == float(mine)
                except (TypeError, ValueError):
                    equal = c["value"] == mine
                if not equal:
                    match["conflicts"].setdefault(d["id"], []).append(t)
                else:
                    covered.add((d["id"], t))  # same value: a restatement, not a conflict
    for did, targets in match["conflicts"].items():
        d = by_id[did]
        for t in targets:
            if (did, t) not in covered:
                changes.append({"verb": "replaces", "target": t, "target_kind": "decision", "from": did,
                                "from_kind": "decision", "new_value": None,
                                "about": "a current decision this one contradicts without saying so",
                                "quote": d["quote"], "quote_start": d["quote_start"], "quote_end": d["quote_end"],
                                "flags": ["conflict"]})

    return {
        "provenance": {"kind": "llm_extracted", "generator": "poc/extract.py", "run_id": run_dir.name,
                       "model_id": MODEL_ID, "prompt_sha": PROMPT_SHA, "git_commit": git_commit(),
                       "created_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                       "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
        "doc_id": doc,
        "meeting": {"meeting_id": meta["meeting_id"], "title": meta["title"], "date": meta["date"],
                    "teams_channel": meta.get("teams_channel") or None, "project": project_name,
                    "level": min((people[a]["level"] for a in attendees), key=RANK.get), "attendees": attendees},
        "segments": read["segments"], "facts": facts, "metrics": metrics, "changes": changes,
        "unmatched_references": unmatched, "rejected": rejected,
    }


def git_commit():
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
    return r.stdout.strip() + ("-dirty" if dirty.strip() else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="run id, e.g. demo")
    ap.add_argument("--docs", required=True, help="comma-separated doc ids, in order; ingest each before the next")
    args = ap.parse_args()
    run_dir = ROOT / "extraction" / "runs" / args.run
    run_dir.mkdir(parents=True, exist_ok=True)
    people = load_people()
    want = args.docs.split(",")
    paths = [next((ROOT / "corpus").glob(f"{d}-*.md")) for d in want]
    model = Model(run_dir / "raw.jsonl")
    print(f"run {args.run}, model {MODEL_ID}, prompt {PROMPT_SHA}")
    for p in paths:
        out = extract_doc(model, run_dir, p, people)
        (run_dir / f"{out['doc_id']}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
        flagged = sum(1 for c in out["changes"] if c["flags"])
        print(f"  -> {len(out['facts'])} facts, {len(out['metrics'])} daily numbers, {len(out['changes'])} changes ({flagged} flagged for review), "
              f"{len(out['unmatched_references'])} unmatched references, {len(out['segments'])} segments, "
              f"{len(out['rejected'])} rejected")


if __name__ == "__main__":
    sys.exit(main())
