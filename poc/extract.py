"""Extract facts from meeting transcripts with Claude Sonnet 5.5 on Bedrock, gated on verbatim quotes.

Run:  uv run python poc/extract.py                      # all transcripts, in date order, new run
      uv run python poc/extract.py --run RUN --docs D6  # add one meeting to an existing run (live ingest)

How it works, per transcript (processed in date order so earlier meetings are context for later ones):
1. Base pass. The model reads the whole transcript plus the open state of earlier meetings, limited to
   facts at or below this transcript's level. It returns new facts, changes to earlier facts, links,
   and topic segments, each with a verbatim quote.
2. Up-level passes. For each higher level that has earlier facts, a second call sees only those facts and
   may return only changes and links that touch them. Results are stamped at that higher level, so
   restricted context never flows into a lower-level row.
3. Gate. Every quote must be an exact substring of the transcript, people must be in the directory,
   dates must be ISO, targets must exist. Failures go back to the model once; anything still failing
   is dropped and listed under `rejected`.
Output: extraction/runs/<run>/<doc>.json (with a provenance block) and raw.jsonl (every model call).
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import boto3
from botocore.config import Config

ROOT = Path(__file__).resolve().parent.parent
MODEL_ID = "us.anthropic.claude-sonnet-5-5"
PROFILE, REGION = "gdsdev", "us-east-1"
RANK = {"director": 0, "senior_director": 1, "vp": 2, "ceo": 3}
TS = re.compile(r"^\[(\d\d:\d\d:\d\d)\] ", re.M)

SYSTEM = """You extract the record of a leadership meeting from its transcript.

Record only what THIS meeting establishes:
- decisions: something the meeting decided (status "decided"), or an idea someone proposed that was NOT
  decided (status "proposed", with proposed_by). A meeting where nothing is decided has only proposals.
  A recommendation the meeting agrees to send upward is a decision of this meeting. A rule or default the
  chair states as settled ("the default is ...") is a decision.
- action_items: a task with a named owner and a due date. Resolve spoken dates to YYYY-MM-DD using the
  meeting date. Owner is one person from the directory.
- risks: a risk someone raised and the meeting logged, with severity (low|medium|high), who raised it and
  the mitigation if stated.
- changes: a change THIS meeting makes to an earlier fact listed under EARLIER FACTS: an action reported
  done (status done), an action dropped (status dropped), a due date moved (due YYYY-MM-DD), a decision
  replaced by a new one or a proposal adopted (status revised), a decision withdrawn with no replacement
  (status scrapped), a risk closed (status closed).
- links: how a new decision relates to an earlier fact: revises (changes any part of it: a number, range,
  scope or date, including narrowing a range to one value),
  adopts (turns an earlier proposal into a decision), confirms (makes final what an earlier meeting only
  recommended, unchanged), follows_up (a new action continues earlier work). When you link revises or
  adopts, also record the matching change (status revised) on the earlier fact.
- segments: split the meeting into its agenda topics; give the timestamp of the first turn of each and a
  short title.

Do not record: facts merely reported from another meeting (a readout or recap of what was decided
elsewhere), small talk, or restatements. One fact per thing, even if it is said several times; quote the
clearest statement (usually the chair's).

Quotes: copy 1 to 3 consecutive sentences EXACTLY as written in a single speaker turn, character for
character, without the timestamp or speaker name. No paraphrase, no ellipsis, no joined fragments.

Write summaries, tasks and descriptions in plain English, one sentence, with the key numbers.
Topics: reuse a name from KNOWN TOPICS when it fits, otherwise name a new one (2 to 5 words).
Refer to earlier facts only by their ids from EARLIER FACTS. Give each new fact a short ref (d1, a1, r1,
...); a link's "from" is either such a ref or an EARLIER FACTS id, never an id you invent. Call the tool exactly once with everything."""

UPLEVEL = """You already extracted this meeting's record. Now you also see HIGHER-CLEARANCE EARLIER FACTS that
were not shown before. Return ONLY changes and links that involve at least one of those facts and that
this meeting's transcript clearly establishes (for example a new decision here that revises or adopts one
of them, or an action among them reported done). Links may point from the new facts listed under THIS
MEETING'S NEW FACTS, using their ids exactly as listed. Same quote rules. If nothing applies, return empty lists."""

QUOTE = {"type": "string", "description": "verbatim from one speaker turn"}
STR = {"type": "string"}
CHANGES = {"type": "array", "items": {"type": "object", "required": ["target", "change", "new_value", "quote"],
           "properties": {"target": STR, "change": {"enum": ["status", "due"]}, "new_value": STR,
                          "reason": STR, "quote": QUOTE}}}
LINKS = {"type": "array", "items": {"type": "object", "required": ["from", "relation", "to", "quote"],
         "properties": {"from": STR, "relation": {"enum": ["revises", "adopts", "confirms", "follows_up"]},
                        "to": STR, "quote": QUOTE}}}
SCHEMA = {"type": "object", "required": ["segments", "decisions", "action_items", "risks", "changes", "links"],
          "properties": {
    "segments": {"type": "array", "items": {"type": "object", "required": ["start", "title"],
                 "properties": {"start": {"type": "string", "description": "HH:MM:SS"}, "title": STR}}},
    "decisions": {"type": "array", "items": {"type": "object", "required": ["ref", "summary", "status", "topic", "quote"],
                  "properties": {"ref": STR, "summary": STR, "status": {"enum": ["decided", "proposed"]},
                                 "proposed_by": STR, "topic": STR, "quote": QUOTE}}},
    "action_items": {"type": "array", "items": {"type": "object",
                     "required": ["ref", "owner", "task", "due", "topic", "quote"],
                     "properties": {"ref": STR, "owner": STR, "task": STR, "due": STR, "topic": STR, "quote": QUOTE}}},
    "risks": {"type": "array", "items": {"type": "object",
              "required": ["ref", "description", "severity", "raised_by", "topic", "quote"],
              "properties": {"ref": STR, "description": STR, "severity": {"enum": ["low", "medium", "high"]},
                             "raised_by": STR, "mitigation": STR, "topic": STR, "quote": QUOTE}}},
    "changes": CHANGES, "links": LINKS}}
UPLEVEL_SCHEMA = {"type": "object", "required": ["changes", "links"], "properties": {"changes": CHANGES, "links": LINKS}}
STATUS_VALUES = {"decision": {"revised", "scrapped", "decided"}, "action_item": {"done", "dropped", "open"},
                 "risk": {"closed", "open"}}
PROMPT_SHA = hashlib.sha256((SYSTEM + UPLEVEL + json.dumps(SCHEMA, sort_keys=True)).encode()).hexdigest()[:12]


def load_people():
    sql = (ROOT / "db" / "03_people.sql").read_text(encoding="utf-8")
    return {m[2]: {"id": m[1], "title": m[3], "level": m[4]}
            for m in re.finditer(r"\('(P\d+)',\s*'([^']+)',\s*'([^']+)',\s*'(\w+)'", sql)}


def load_doc(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n\n", text, re.S)
    meta = dict(line.split(": ", 1) for line in m[1].splitlines())
    meta["attendees"] = [a.strip() for a in meta["attendees"].split(";")]
    return meta, text[m.end():]


# ---------- state from earlier docs in the run ----------

def run_state(run_dir, doc):
    """All facts from earlier docs in this run (doc numbers are chronological), with their changes."""
    facts, events = {}, []
    for p in sorted(run_dir.glob("D*.json"), key=lambda p: int(p.stem[1:])):
        o = json.loads(p.read_text())
        if int(o["doc_id"][1:]) >= int(doc[1:]):
            continue
        for f in o["facts"]:
            facts[f["id"]] = {**f, "meeting_title": o["meeting"]["title"], "meeting_date": o["meeting"]["date"]}
        events += o["changes"]
    return facts, events


def current(fact, events, max_rank):
    """Status and due after visible changes (a change stamped above max_rank is not visible)."""
    status = fact.get("status") or "open"
    due = fact.get("due")
    for e in events:
        if e["target"] == fact["id"] and RANK[e["level"]] <= max_rank:
            if e["change"] == "status":
                status = e["new_value"]
            else:
                due = e["new_value"]
    return status, due


def describe(f, status, due):
    head = f"{f['id']} [{f['kind']}, {f['meeting_title']} {f['meeting_date']}, status {status}]"
    if f["kind"] == "decision":
        return f"{head} {f['summary']}" + (f" (proposed by {f['proposed_by']})" if f.get("proposed_by") else "")
    if f["kind"] == "action_item":
        return f"{head} {f['owner']}: {f['task']} (due {due})"
    return f"{head} {f['severity']} risk raised by {f.get('raised_by')}: {f['description']}"


def context_block(facts, events, lo, hi):
    """Open earlier facts whose level rank is in (lo, hi]. Closed ones are omitted (open state only)."""
    lines, topics = [], set()
    for f in facts.values():
        if lo < RANK[f["level"]] <= hi:
            status, due = current(f, events, hi)
            if status in ("revised", "scrapped", "done", "dropped", "closed"):
                continue
            lines.append(describe(f, status, due))
            topics.add(f["topic"])
    return lines, sorted(topics)


# ---------- model calls ----------

class Model:
    def __init__(self, raw_path):
        session = boto3.Session(profile_name=PROFILE, region_name=REGION)
        self.client = session.client("bedrock-runtime", config=Config(read_timeout=900, retries={"max_attempts": 4}))
        self.raw = raw_path.open("a", encoding="utf-8")

    def call(self, system, messages, schema, label):
        tool = {"toolSpec": {"name": "record_meeting", "description": "Record the extracted meeting facts.",
                             "inputSchema": {"json": schema}}}
        t0 = time.time()
        for attempt in range(2):
            r = self.client.converse(modelId=MODEL_ID, system=[{"text": system}], messages=messages,
                                     toolConfig={"tools": [tool]},  # Sonnet 5.5 rejects a forced toolChoice
                                     inferenceConfig={"maxTokens": 32000})  # temperature is rejected by Sonnet 5.5
            msg = r["output"]["message"]
            use = next((c["toolUse"] for c in msg["content"] if "toolUse" in c), None)
            if use:
                break
            messages = messages + [msg, {"role": "user", "content": [{"text": "Call the record_meeting tool now."}]}]
        else:
            raise RuntimeError(f"{label}: model did not call the tool ({r['stopReason']})")
        self.raw.write(json.dumps({"label": label, "at": dt.datetime.now().isoformat(timespec="seconds"),
                                   "seconds": round(time.time() - t0, 1), "usage": r["usage"],
                                   "stop": r["stopReason"], "output": use["input"]}, ensure_ascii=False) + "\n")
        self.raw.flush()
        print(f"  {label}: {r['usage']['inputTokens']} in / {r['usage']['outputTokens']} out, "
              f"{time.time() - t0:.0f}s, stop={r['stopReason']}")
        return msg, use


def ask(model, system, user_text, schema, label, check):
    """One call, gate it, send failures back once, return (accepted output, rejected items)."""
    messages = [{"role": "user", "content": [{"text": user_text}]}]
    msg, use = model.call(system, messages, schema, label)
    out, errors = check(use["input"])
    if errors:
        messages += [msg, {"role": "user", "content": [{"toolResult": {
            "toolUseId": use["toolUseId"], "status": "error",
            "content": [{"text": "These items failed validation. Call the tool again with the COMPLETE record, "
                                 "fixing them (copy quotes exactly from one turn) or leaving them out:\n- "
                                 + "\n- ".join(e for _, e in errors)}]}}]}]
        msg, use = model.call(system, messages, schema, label + " retry")
        out, errors = check(use["input"])
    return out, [{"item": item, "error": e} for item, e in errors]


# ---------- gate ----------

def make_gate(body, people, known_ids, new_refs_ok, segments_ok=True):
    def locate(q):
        q = (q or "").strip()
        i = body.find(q) if len(q) >= 12 else -1
        return (i, i + len(q)) if i >= 0 else None

    def person(name, required):
        if not name:
            return None if not required else "missing person"
        return None if name in people else f"unknown person {name!r}"

    def check(data):
        out, errors = {k: [] for k in ("segments", "decisions", "action_items", "risks", "changes", "links")}, []
        refs = set()
        for kind in ("decisions", "action_items", "risks"):
            for it in data.get(kind, []):
                span, err = locate(it.get("quote")), None
                if not span:
                    err = f"{kind} {it.get('ref')}: quote not found verbatim: {it.get('quote', '')[:80]!r}"
                elif kind == "action_items":
                    err = person(it.get("owner"), True)
                    if not err and not re.fullmatch(r"2\d{3}-\d\d-\d\d", it.get("due", "")):
                        err = f"due {it.get('due')!r} is not YYYY-MM-DD"
                elif kind == "risks":
                    err = person(it.get("raised_by"), False)
                elif kind == "decisions":
                    err = person(it.get("proposed_by"), it.get("status") == "proposed")
                if err:
                    errors.append((it, err if err.startswith(kind) else f"{kind} {it.get('ref')}: {err}"))
                else:
                    out[kind].append({**it, "quote_start": span[0], "quote_end": span[1]})
                    refs.add(it["ref"])
        for it in data.get("changes", []):
            span, tgt = locate(it.get("quote")), known_ids.get(it.get("target"))
            err = None
            if not span:
                err = "quote not found verbatim"
            elif not tgt:
                err = f"unknown target {it.get('target')!r}"
            elif it["change"] == "status" and it["new_value"] not in STATUS_VALUES[tgt]:
                err = f"status {it['new_value']!r} not valid for a {tgt}"
            elif it["change"] == "due" and (tgt != "action_item" or not re.fullmatch(r"2\d{3}-\d\d-\d\d", it["new_value"])):
                err = "due change needs an action item and YYYY-MM-DD"
            if err:
                errors.append((it, f"change on {it.get('target')}: {err}"))
            else:
                out["changes"].append({**it, "quote_start": span[0], "quote_end": span[1]})
        for it in data.get("links", []):
            span = locate(it.get("quote"))
            frm_ok = it.get("from") in known_ids or it.get("from") in (refs | new_refs_ok)
            err = ("quote not found verbatim" if not span else
                   f"unknown from {it.get('from')!r}" if not frm_ok else
                   f"unknown to {it.get('to')!r}" if it.get("to") not in known_ids else None)
            if err:
                errors.append((it, f"link {it.get('from')}>{it.get('to')}: {err}"))
            else:
                out["links"].append({**it, "quote_start": span[0], "quote_end": span[1]})
        if segments_ok:
            starts = set(TS.findall(body))
            out["segments"] = [s for s in data.get("segments", []) if s.get("start") in starts]
        return out, errors
    return check


# ---------- per document ----------

def extract_doc(model, run_dir, path, people):
    meta, body = load_doc(path)
    doc, level, rank = meta["doc_id"], meta["classification"], RANK[meta["classification"]]
    print(f"{doc} {meta['title']} ({level}, {meta['date']}, {len(body.split())} words)")
    facts, events = run_state(run_dir, doc)
    directory = "\n".join(f"- {n}, {p['title']}" for n, p in people.items())
    header = (f"MEETING: {meta['title']}\nDATE: {meta['date']}\nATTENDEES (from the invite): "
              f"{'; '.join(meta['attendees'])}\n\nDIRECTORY (valid person names):\n{directory}\n\n")

    # 1. base pass, context at or below this doc's level
    lines, topics = context_block(facts, events, -1, rank)
    known = {f["id"]: f["kind"] for f in facts.values() if RANK[f["level"]] <= rank}
    user = (header + "KNOWN TOPICS:\n" + ("\n".join(f"- {t}" for t in topics) or "(none yet)") +
            "\n\nEARLIER FACTS (still open):\n" + ("\n".join(lines) or "(none, this is the first meeting)") +
            f"\n\nTRANSCRIPT:\n{body}")
    base, rejected = ask(model, SYSTEM, user, SCHEMA, f"{doc} base", make_gate(body, people, known, set()))

    new_facts, ref_to_id = [], {}
    kinds = {"decisions": ("decision", "DE"), "action_items": ("action_item", "A"), "risks": ("risk", "R")}
    for key, (kind, prefix) in kinds.items():
        for n, it in enumerate(base[key], 1):
            fid = f"{doc}-{prefix}{n}"
            ref_to_id[it["ref"]] = fid
            f = {"id": fid, "kind": kind, "doc": doc, "level": level, **{k: v for k, v in it.items() if k != "ref"}}
            if kind == "decision":
                f["status"] = it["status"]
            new_facts.append(f)
    all_kinds = {**{f["id"]: f["kind"] for f in facts.values()}, **{f["id"]: f["kind"] for f in new_facts}}
    lvl_of = {**{f["id"]: f["level"] for f in facts.values()}, **{f["id"]: level for f in new_facts}}

    def stamp_changes(items, floor):
        return [{**c, "doc": doc, "level": max([floor, lvl_of[c["target"]]], key=RANK.get), "pass": floor}
                for c in items]

    def stamp_links(items, floor):
        res = []
        for l in items:
            frm = ref_to_id.get(l["from"], l["from"])
            res.append({**l, "from": frm, "from_kind": all_kinds[frm], "to_kind": all_kinds[l["to"]], "doc": doc,
                        "level": max([floor, lvl_of[frm], lvl_of[l["to"]]], key=RANK.get), "pass": floor})
        return res

    changes, links = stamp_changes(base["changes"], level), stamp_links(base["links"], level)

    # 2. up-level passes: one per higher level with earlier open facts at exactly that level
    new_lines = "\n".join(f"{f['id']} [{f['kind']}] " + (f.get("summary") or f.get("task") or f.get("description"))
                          for f in new_facts)
    ref_ok = set(ref_to_id.values())
    for hi_level, hi in sorted(RANK.items(), key=lambda kv: kv[1]):
        if hi <= rank:
            continue
        hi_lines, _ = context_block(facts, events, hi - 1, hi)
        if not hi_lines:
            continue
        hi_known = {f["id"]: f["kind"] for f in facts.values() if RANK[f["level"]] == hi}
        user = (header + f"THIS MEETING'S NEW FACTS:\n{new_lines or '(none)'}\n\n"
                f"HIGHER-CLEARANCE EARLIER FACTS ({hi_level}):\n" + "\n".join(hi_lines) +
                f"\n\nTRANSCRIPT:\n{body}")
        gate = make_gate(body, people, {**hi_known, **{i: all_kinds[i] for i in ref_ok}}, ref_ok, segments_ok=False)

        def only_hi(data, gate=gate, hi_known=hi_known):
            out, errs = gate(data)
            out["changes"] = [c for c in out["changes"] if c["target"] in hi_known]
            out["links"] = [l for l in out["links"] if l["to"] in hi_known or l["from"] in hi_known]
            return out, errs
        up, rej = ask(model, UPLEVEL, user, UPLEVEL_SCHEMA, f"{doc} up-level {hi_level}", only_hi)
        changes += stamp_changes(up["changes"], hi_level)
        links += stamp_links(up["links"], hi_level)
        rejected += rej

    # Rule, not model judgement: a fact that is revised or adopted gets status "revised" in the same meeting.
    have = {(c["target"], c["change"]) for c in changes}
    for l in links:
        if l["relation"] in ("revises", "adopts") and (l["to"], "status") not in have:
            changes.append({"target": l["to"], "change": "status", "new_value": "revised",
                            "reason": f"derived: {l['from']} {l['relation']} it", "quote": l["quote"],
                            "quote_start": l["quote_start"], "quote_end": l["quote_end"], "doc": doc,
                            "level": l["level"], "pass": l["pass"], "derived": True})
            have.add((l["to"], "status"))

    return {
        "provenance": {"kind": "llm_extracted", "generator": "poc/extract.py", "run_id": run_dir.name,
                       "model_id": MODEL_ID, "prompt_sha": PROMPT_SHA, "git_commit": git_commit(),
                       "created_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                       "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
        "doc_id": doc,
        "meeting": {"meeting_id": meta["meeting_id"], "title": meta["title"], "date": meta["date"],
                    "project": meta["project"], "level": level, "attendees": meta["attendees"]},
        "segments": base["segments"],
        "facts": new_facts, "changes": changes, "links": links, "rejected": rejected,
    }


def git_commit():
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
    return r.stdout.strip() + ("-dirty" if dirty.strip() else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", help="existing run id to add to (default: new run)")
    ap.add_argument("--docs", help="comma-separated doc ids (default: all)")
    args = ap.parse_args()
    run_id = args.run or "ext-" + dt.datetime.now().strftime("%Y%m%dT%H%M%S")
    run_dir = ROOT / "extraction" / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    people = load_people()
    paths = sorted((ROOT / "corpus").glob("D*.md"), key=lambda p: int(p.name.split("-")[0][1:]))
    if args.docs:
        want = set(args.docs.split(","))
        paths = [p for p in paths if p.name.split("-")[0] in want]
    model = Model(run_dir / "raw.jsonl")
    print(f"run {run_id}, model {MODEL_ID}, prompt {PROMPT_SHA}")
    for p in paths:
        out = extract_doc(model, run_dir, p, people)
        (run_dir / f"{out['doc_id']}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
        print(f"  -> {len(out['facts'])} facts, {len(out['changes'])} changes, {len(out['links'])} links, "
              f"{len(out['segments'])} segments, {len(out['rejected'])} rejected")
    print(f"done: extraction/runs/{run_id}")


if __name__ == "__main__":
    sys.exit(main())
