"""Shared helpers: transcripts, .env, Postgres logins, Bedrock embeddings, plain-English formatting."""
import datetime as dt
import json
import os
import re
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
RANK = {"engineer": 0, "director": 1, "senior_director": 2, "vp": 3, "ceo": 4}
LEVEL_WORDS = {"engineer": "engineers", "director": "directors", "senior_director": "senior directors", "vp": "VPs", "ceo": "the CEO"}
TURN = re.compile(r"^\[(\d\d:\d\d:\d\d)\] ([^:\]]+): ", re.M)


def who_sees(levels):
    """Plain words for the reporting model: attendees, plus everyone at their levels."""
    lv = sorted(set(levels), key=RANK.get)
    return "the attendees and all " + " and ".join(LEVEL_WORDS[x] for x in lv)


def load_doc(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n\n", text, re.S)
    meta = dict(line.split(":", 1) for line in m[1].splitlines())
    meta = {k: v.strip() for k, v in meta.items()}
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
    return psycopg.connect(host="127.0.0.1", port=55432, dbname=os.environ.get("LEADERSHIP_DB", "leadership"),
                           user=login, password=password)


PROFILE, REGION = "gdsdev", "us-east-1"
EMBED_MODEL, EMBED_DIM = "cohere.embed-v4:0", 1024
_bedrock = None


def bedrock():
    global _bedrock
    if _bedrock is None:
        import boto3
        from botocore.config import Config
        _bedrock = boto3.Session(profile_name=PROFILE, region_name=REGION).client(
            "bedrock-runtime", config=Config(read_timeout=900, retries={"max_attempts": 4}))
    return _bedrock


def embed(texts, input_type):
    """Cohere embed v4 on Bedrock. input_type: search_document (stored facts) or search_query (lookups)."""
    out = []
    for i in range(0, len(texts), 96):
        r = bedrock().invoke_model(modelId=EMBED_MODEL, body=json.dumps({
            "texts": texts[i:i + 96], "input_type": input_type, "embedding_types": ["float"],
            "output_dimension": EMBED_DIM}))
        out += json.loads(r["body"].read())["embeddings"]["float"]
    return out


def vec(v):
    return "[" + ",".join(f"{x:.6f}" for x in v) + "]"


def nice_date(d):
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    return f"{d:%B} {d.day}, {d.year}"
