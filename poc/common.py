"""Shared helpers: transcripts, .env, Postgres logins, plain-English formatting."""
import datetime as dt
import re
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
RANK = {"director": 0, "senior_director": 1, "vp": 2, "ceo": 3}
TURN = re.compile(r"^\[(\d\d:\d\d:\d\d)\] ([^:\]]+): ", re.M)


def strictest(*levels):
    return max(levels, key=RANK.get)


def who_sees(level, meeting_level):
    """Plain words for the access rule. Attendance only helps up to the meeting's own level."""
    base = {"director": "everyone in the leadership group (director level and up)",
            "senior_director": "senior directors and up", "vp": "VPs and up", "ceo": "the CEO level only"}[level]
    if level != "director" and RANK[level] <= RANK[meeting_level]:
        base += ", plus people who were in the meeting"
    return base


def load_doc(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n\n", text, re.S)
    meta = dict(line.split(": ", 1) for line in m[1].splitlines())
    meta["attendees"] = [a.strip() for a in meta["attendees"].split(";")]
    return meta, text[m.end():]


def doc_path(doc_id):
    return next((ROOT / "corpus").glob(f"{doc_id}-*.md"))


def speaker_at(body, offset):
    """Name and timestamp of the speaker turn containing `offset`."""
    last = None
    for m in TURN.finditer(body):
        if m.start() > offset:
            break
        last = m
    return (last[2], last[1]) if last else (None, None)


def env():
    out = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            out[k] = v
    return out


def connect(login):
    """Connect as a real Postgres login, so row-level security applies to that login."""
    e = env()
    password = {"ingest_writer": e["PG_INGEST_PASSWORD"], "ao_catalog": e["PG_AO_CATALOG_PASSWORD"]}.get(login)
    if password is None:
        password = e["PG_SERVICE_PASSWORD"] if login.startswith("svc_") else e["PG_PEOPLE_PASSWORD"]
    return psycopg.connect(host="127.0.0.1", port=55432, dbname="leadership", user=login, password=password)


def nice_date(d):
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    return f"{d:%B} {d.day}, {d.year}"
