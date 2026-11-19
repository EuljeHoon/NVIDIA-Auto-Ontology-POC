"""Checks the transcript corpus against docs/scenario.md. Run: python3 poc/check_corpus.py [--root DIR]

Checks: front matter shape, length (5 minutes), chronological doc numbering, speakers are attendees, timestamps increase,
the header level is the lowest attendee's level, required facts are spoken (key phrases), and no
transcript mentions what its audience can't know (facts from meetings none of them could see).
"""
import argparse
import re
import sys
from pathlib import Path

LEVEL = {"engineer": 0, "director": 1, "senior_director": 2, "vp": 3, "ceo": 4}
FM_KEYS = ["doc_id", "title", "doc_type", "date", "classification", "meeting_id", "teams_channel", "project", "attendees"]
TURN = re.compile(r"^\[(\d\d):(\d\d):(\d\d)\] ([^:\]]+): (.+)$")
END = re.compile(r"^\[\d\d:\d\d:\d\d\] \[Recording ends\]$")
MAX_SECONDS = 5 * 60  # every meeting is about 5 minutes

STANDUPS = {f"D{n}": (f"M{n}", d) for n, d in zip(range(6, 16), [
    "2026-06-02", "2026-06-03", "2026-06-04", "2026-06-05", "2026-06-08",
    "2026-06-09", "2026-06-10", "2026-06-11", "2026-06-12", "2026-06-15"])}
EXPECTED = {  # doc_id: (meeting_id, date, lowest attendee level)
    "D1": ("M1", "2026-02-10", "director"),
    "D2": ("M2", "2026-02-24", "senior_director"),
    "D3": ("M3", "2026-03-10", "vp"),
    "D4": ("M4", "2026-03-17", "senior_director"),
    "D5": ("M5", "2026-05-18", "director"),
    **{d: (m, date, "engineer") for d, (m, date) in STANDUPS.items()},
}

# Phrases that must appear: evidence the scenario's facts are spoken.
DAILY = [r"\d+ dealers active", r"\d+ conversations", r"\d+ guardrail interventions", r"\d+ escalations"]
REQUIRED = {
    "D1": [r"aws bedrock", r"voice input", r"twenty dealers", r"august first", r"torque", r"parts chatbot",
           r"nothing is decided"],
    "D2": [r"3\.4", r"2\.7", r"fourteen million", r"fault code lookup", r"warranty information", r"parts lookup",
           r"engine diagnostics", r"one point five million"],
    "D3": [r"two million", r"june first", r"ninety days", r"three hundred thousand", r"first ai-powered",
           r"go bigger than twenty"],
    "D4": [r"two million", r"june first", r"from august first to june first", r"three engineers", r"beyond twenty"],
    "D5": [r"fifty dealers", r"voice input is dropped", r"phase two", r"one point eight million", r"june first"],
    **{d: DAILY for d in STANDUPS},
    "D7": DAILY + [r"How can I perform an injector test\?"],
    "D10": DAILY + [r"31 dealers active, not 62"],
}

# Content only some meetings' audiences know. A meeting's audience = its attendees + their levels.
PITCH = [r"3\.4|three point four", r"2\.7|two point seven", r"fourteen million|\$14"]
CEO = [r"roi checkpoint", r"ninety days|90 days", r"three hundred thousand|\breserve\b|contingency", r"first ai-powered"]
MONEY = [r"million", r"\$\d"]  # engineers hear no budget or cost figures
STANDUP_ONLY = [r"injector", r"prompt attack", r"grounding", r"input tags"]
# Directors never see D2 (pitch numbers) or D3; Luis (D4 audience) never sees D3. Leaders never see a
# standup and engineers never see a leadership meeting.
RESTRICTED = {"D1": PITCH + CEO + STANDUP_ONLY, "D2": CEO + STANDUP_ONLY, "D4": CEO + STANDUP_ONLY,
              "D5": PITCH + CEO + STANDUP_ONLY, "D3": STANDUP_ONLY,
              **{d: PITCH + CEO + MONEY for d in STANDUPS}}


def people_levels(root):
    sql = (root / "db" / "03_people.sql").read_text(encoding="utf-8")
    return {m[1]: m[2] for m in re.finditer(r"\('P\d+',\s*'([^']+)',\s*'[^']+',\s*'(\w+)'", sql)}


def parse(path, errors):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n\n", text, re.S)
    if not m:
        errors.append(f"{path.name}: bad front matter")
        return None
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines())
    lines = text[m.end():].rstrip("\n").split("\n")
    return meta, lines, text[m.end():]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=Path(__file__).resolve().parent.parent, type=Path)
    root = ap.parse_args().root
    errors = []
    docs = {}
    levels = people_levels(root)
    for p in sorted((root / "corpus").glob("D*.md"), key=lambda q: int(re.match(r"D(\d+)", q.name)[1])):
        parsed = parse(p, errors)
        if not parsed:
            continue
        meta, lines, body = parsed
        did = meta.get("doc_id")
        docs[did] = (meta, body)
        if list(meta) != FM_KEYS:
            errors.append(f"{p.name}: front matter keys {list(meta)}")
        if not p.name.startswith(did + "-"):
            errors.append(f"{p.name}: file name does not start with {did}")
        if meta.get("doc_type") != "transcript":
            errors.append(f"{p.name}: doc_type {meta.get('doc_type')}")
        exp = EXPECTED.get(did)
        if exp and (meta["meeting_id"], meta["date"], meta["classification"]) != exp:
            errors.append(f"{p.name}: meeting/date/level {meta['meeting_id']},{meta['date']},{meta['classification']} != {exp}")
        attendees = [a.strip() for a in meta["attendees"].split(";")]
        speakers, last = set(), -1
        for i, line in enumerate(lines):
            if i == len(lines) - 1 and END.match(line):
                continue
            t = TURN.match(line)
            if not t:
                errors.append(f"{p.name}:{i + 1}: not a speaker turn: {line[:60]!r}")
                continue
            secs = int(t[1]) * 3600 + int(t[2]) * 60 + int(t[3])
            if secs <= last:
                errors.append(f"{p.name}:{i + 1}: timestamp not increasing")
            last = secs
            speakers.add(t[4])
        if last > MAX_SECONDS:
            errors.append(f"{p.name}: {last // 60}:{last % 60:02d} long, over 5 minutes")
        if not END.match(lines[-1]):
            errors.append(f"{p.name}: last line is not [Recording ends]")
        if speakers - set(attendees):
            errors.append(f"{p.name}: speakers not in attendees: {speakers - set(attendees)}")
        if set(attendees) - speakers:
            errors.append(f"{p.name}: attendees who never speak: {set(attendees) - speakers}")
        for pat in REQUIRED.get(did, []):
            if not re.search(pat, body, re.I):
                errors.append(f"{p.name}: required phrase missing: {pat}")
        for hit in re.finditer(r"\b(DE|A|R|T|P)\d{1,2}\b", body):
            errors.append(f"{p.name}: internal fact id spoken: {body[max(0, hit.start() - 30):hit.end() + 10]!r}")
        lowest = min((levels[a] for a in attendees if a in levels), key=LEVEL.get, default=None)
        if lowest != meta["classification"]:
            errors.append(f"{p.name}: classification {meta['classification']} is not the lowest attendee level {lowest}")
        for pat in RESTRICTED.get(did, []):
            for hit in re.finditer(pat, body, re.I):
                ctx = body[max(0, hit.start() - 50):hit.end() + 30].replace("\n", " ")
                errors.append(f"{p.name}: content its audience can't know: {ctx!r}")
        print(f"{p.name}: {len(body.split())} words, {len(lines) - 1} turns, {last // 60}:{last % 60:02d}, "
              f"level {meta['classification']}")
    if sorted(docs) != sorted(EXPECTED):
        errors.append(f"docs found {sorted(docs)}, expected {sorted(EXPECTED)}")
    dates = [docs[d][0]["date"] for d in sorted(docs, key=lambda d: int(d[1:]))]
    if dates != sorted(dates):
        errors.append(f"doc numbers not chronological: {dates}")
    for e in errors:
        print("FAIL", e)
    print("OK" if not errors else f"{len(errors)} problems")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
