"""Checks the transcript corpus against docs/scenario.md. Run: python3 poc/check_corpus.py [--root DIR]

Checks: front matter shape, chronological doc numbering, speakers are attendees, timestamps increase,
required facts are spoken (key phrases), and no restricted content in lower-level transcripts.
"""
import argparse
import re
import sys
from pathlib import Path

LEVEL = {"director": 0, "senior_director": 1, "vp": 2, "ceo": 3}
FM_KEYS = ["doc_id", "title", "doc_type", "date", "classification", "meeting_id", "attendees"]
TURN = re.compile(r"^\[(\d\d):(\d\d):(\d\d)\] ([^:\]]+): (.+)$")
END = re.compile(r"^\[\d\d:\d\d:\d\d\] \[Recording ends\]$")

EXPECTED = {  # doc_id: (meeting_id, date, level)
    "D1": ("M1", "2026-03-05", "director"),
    "D2": ("M2", "2026-03-12", "director"),
    "D3": ("M3", "2026-03-12", "ceo"),
    "D4": ("M4", "2026-03-19", "vp"),
    "D5": ("M5", "2026-03-24", "senior_director"),
    "D6": ("M6", "2026-04-09", "director"),
}

# Phrases (regex, case-insensitive) that must appear in each doc: evidence the required facts are spoken.
REQUIRED = {
    "D1": [r"option (3|three)", r"ten to fifteen|10 to 15|10-15", r"three point four|3\.4", r"eight point one|8\.1",
           r"one point nine|1\.9", r"forty-five|\$?45", r"one in five|a fifth", r"parts chatbot", r"march ninth",
           r"march twelfth"],
    "D3": [r"sixty-four|64", r"forty-six|46", r"involuntary", r"embargo", r"september fifteenth|2026-09-15|september 15",
           r"one point one|1\.10|1\.1 ?m", r"one point four five|1\.45", r"three hundred and fifty|350",
           r"two point two five|2\.25", r"may twentieth|may 20"],
    "D4": [r"\$?249|two forty-nine|two hundred and forty-nine", r"\$?449|four forty-nine|four hundred and forty-nine",
           r"\$?699|six ninety-nine|six hundred and ninety-nine", r"fifty percent|50%", r"prairie compact",
           r"palmetto compact", r"time saved", r"april second|april 2"],
    "D5": [r"harness", r"red-team", r"quebec", r"parts catalog", r"escalation summary", r"april third|april 3",
           r"model[- ]year", r"did not decide anything|nothing's decided|no decisions"],
    "D6": [r"twenty dealers|20 dealers", r"june fifteenth|june 15", r"may fourteenth|may 14", r"power analysis",
           r"harness", r"launch gate", r"sixty-one|61", r"ninety-day term|90-day term|fixed term",
           r"april twenty-third|april 23", r"april thirtieth|april 30", r"may seventh|may 7",
           r"april twenty-fourth|april 24"],
}

# Content restricted to a level: must not appear in docs below that level.
RESTRICTED = {
    "vp": [r"\b249\b", r"\b449\b", r"\b699\b", r"forty-nine dollars", r"per rooftop", r"prairie compact", r"lakeshore machinery",
           r"heartland loader", r"magnolia equipment", r"tidewater", r"palmetto"],
    "ceo": [r"sixty-four roles", r"\b64\b", r"forty-six roles", r"\b46 roles", r"involuntary", r"embargo",
            r"1\.45", r"one point four five", r"\$?350 ?k", r"three hundred and fifty thousand", r"2\.25",
            r"backfill freeze", r"contractor seats", r"1\.24", r"ceiling of (\$|one point)"],
    "senior_director": [r"quebec dealers in french", r"parts catalog", r"escalation summary"],
}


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
    for p in sorted((root / "corpus").glob("D*.md")):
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
        lvl = LEVEL[meta["classification"]]
        for rlevel, pats in RESTRICTED.items():
            if LEVEL[rlevel] > lvl:
                for pat in pats:
                    for hit in re.finditer(pat, body, re.I):
                        ctx = body[max(0, hit.start() - 50):hit.end() + 30].replace("\n", " ")
                        errors.append(f"{p.name}: {rlevel}-level content: {ctx!r}")
        print(f"{p.name}: {len(body.split())} words, {len(lines) - 1} turns, level {meta['classification']}")
    if sorted(docs) != sorted(EXPECTED):
        errors.append(f"docs found {sorted(docs)}, expected {sorted(EXPECTED)}")
    dates = [docs[d][0]["date"] for d in sorted(docs)]
    if dates != sorted(dates):
        errors.append(f"doc numbers not chronological: {dates}")
    for e in errors:
        print("FAIL", e)
    print("OK" if not errors else f"{len(errors)} problems")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
