"""Score an extraction run against extraction/answer_key.json.

Run: uv run python poc/score_extraction.py RUN_ID   (writes extraction/runs/RUN_ID/score.json)

Matching: an extracted fact matches a key fact of the same kind and document when its quote overlaps one
of the key fact's anchor turns. Ties (several facts in one recap turn) are broken by field agreement.
Changes and links match on their mapped target ids. Optional key items never count as misses, and
extractions matching them never count as false positives. A change or link stamped at a lower level than
the key says is a LEAK and fails the run.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RANK = {"director": 0, "senior_director": 1, "vp": 2, "ceo": 3}
TURN = re.compile(r"^\[(\d\d:\d\d:\d\d)\] ", re.M)
FIELDS = {"decision": ["status", "proposed_by"], "action_item": ["owner", "due"], "risk": ["severity", "raised_by"]}


def turn_index(body):
    starts = [(m.start(), m[1]) for m in TURN.finditer(body)]
    def turns(a, b):
        return {ts for i, (s, ts) in enumerate(starts)
                if s < b and (starts[i + 1][0] if i + 1 < len(starts) else len(body)) > a}
    return turns


def body_of(doc):
    p = next((ROOT / "corpus").glob(f"{doc}-*.md"))
    text = p.read_text(encoding="utf-8")
    return text[re.match(r"---\n.*?\n---\n\n", text, re.S).end():]


def main():
    run = sys.argv[1]
    run_dir = ROOT / "extraction" / "runs" / run
    key = json.loads((ROOT / "extraction" / "answer_key.json").read_text())
    outs = {p.stem: json.loads(p.read_text()) for p in run_dir.glob("D*.json")}
    mapping = {}  # extracted id -> key id
    report = {"docs": {}, "missed": [], "false_positives": [], "field_errors": [], "leaks": [], "rejected": 0}
    tot = {"facts": [0, 0, 0], "changes": [0, 0, 0], "links": [0, 0, 0]}  # matched, required, extracted-non-optional

    for doc in sorted(outs, key=lambda d: int(d[1:])):
        o = outs[doc]
        turns = turn_index(body_of(doc))
        d = {"facts": [0, 0, 0], "changes": [0, 0, 0], "links": [0, 0, 0]}
        report["rejected"] += len(o["rejected"])
        keyf = [k for k in key["facts"] if k["doc"] == doc]
        pairs = []
        for e in o["facts"]:
            et = turns(e["quote_start"], e["quote_end"])
            for k in keyf:
                if k["kind"] == e["kind"] and et & set(k["anchors"]):
                    agree = sum(e.get(f) == k.get(f) for f in FIELDS[k["kind"]] if f in k)
                    pairs.append((agree, not k["optional"], len(et & set(k["anchors"])), e["id"], k["id"]))
        used_e, used_k = set(), set()
        for *_, eid, kid in sorted(pairs, reverse=True):
            if eid not in used_e and kid not in used_k:
                used_e.add(eid), used_k.add(kid)
                mapping[eid] = kid
        kmap = {k["id"]: k for k in keyf}
        for e in o["facts"]:
            kid = mapping.get(e["id"])
            if kid is None:
                d["facts"][2] += 1
                report["false_positives"].append(f"{e['id']} {e['kind']}: " + (e.get("summary") or e.get("task") or e.get("description")))
                continue
            k = kmap[kid]
            if not k["optional"]:
                d["facts"][0] += 1
                d["facts"][2] += 1
            for f in FIELDS[k["kind"]]:
                if f in k and e.get(f) != k[f]:
                    report["field_errors"].append(f"{kid} ({e['id']}) {f}: got {e.get(f)!r}, want {k[f]!r}")
        for k in keyf:
            if not k["optional"]:
                d["facts"][1] += 1
                if k["id"] not in used_k:
                    report["missed"].append(f"{k['id']} {k['kind']} in {doc} at {k['anchors'][:2]}")

        # changes
        keyc = [c for c in key["changes"] if c["doc"] == doc]
        hit = set()
        optional = {k["id"] for k in key["facts"] if k["optional"]}
        for c in o["changes"]:
            tgt = mapping.get(c["target"], "?" + c["target"])
            if tgt in optional:
                continue
            m = next((i for i, k in enumerate(keyc) if k["target"] == tgt and k["change"] == c["change"]
                      and c["new_value"] in k["values"] and i not in hit), None)
            if m is None:
                d["changes"][2] += 1
                report["false_positives"].append(f"change {doc}: {tgt} {c['change']}={c['new_value']} ({c.get('reason', '')[:60]})")
                continue
            hit.add(m)
            k = keyc[m]
            if not k["optional"]:
                d["changes"][0] += 1
                d["changes"][2] += 1
            if RANK[c["level"]] < RANK[k["level"]]:
                report["leaks"].append(f"change on {tgt} stamped {c['level']}, must be {k['level']}")
        for i, k in enumerate(keyc):
            if not k["optional"]:
                d["changes"][1] += 1
                if i not in hit:
                    report["missed"].append(f"change {doc}: {k['target']} {k['change']}={k['values']}")

        # links
        keyl = [l for l in key["links"] if l["doc"] == doc]
        hit = set()
        for l in o["links"]:
            frm, to = mapping.get(l["from"], "?" + l["from"]), mapping.get(l["to"], "?" + l["to"])
            if frm in optional or to in optional:
                continue
            m = next((i for i, k in enumerate(keyl) if (k["from"], k["relation"], k["to"]) == (frm, l["relation"], to)
                      and i not in hit), None)
            if m is None:
                d["links"][2] += 1
                report["false_positives"].append(f"link {doc}: {frm} {l['relation']} {to}")
                continue
            hit.add(m)
            k = keyl[m]
            if not k["optional"]:
                d["links"][0] += 1
                d["links"][2] += 1
            if RANK[l["level"]] < RANK[k["level"]]:
                report["leaks"].append(f"link {frm}>{to} stamped {l['level']}, must be {k['level']}")
        for i, k in enumerate(keyl):
            if not k["optional"]:
                d["links"][1] += 1
                if i not in hit:
                    report["missed"].append(f"link {doc}: {k['from']} {k['relation']} {k['to']}")
        report["docs"][doc] = d
        for part in tot:
            tot[part] = [a + b for a, b in zip(tot[part], d[part])]

    def pr(m, req, ext):
        return f"recall {m}/{req} ({m / req:.0%})  precision {m}/{ext} ({(m / ext if ext else 1):.0%})" if req else "n/a"
    print(f"run {run}")
    for doc, d in report["docs"].items():
        print(f"  {doc}: facts {pr(*d['facts'])} | changes {d['changes'][0]}/{d['changes'][1]} | links {d['links'][0]}/{d['links'][1]}")
    for part, v in tot.items():
        print(f"TOTAL {part:8s} {pr(*v)}")
        report[part] = dict(zip(["matched", "required", "extracted"], v))
    nmatched = tot["facts"][0]
    print(f"TOTAL fields   {len(report['field_errors'])} errors across {nmatched} matched facts")
    print(f"gate rejects   {report['rejected']}   leaks {len(report['leaks'])}")
    for name in ("leaks", "missed", "false_positives", "field_errors"):
        if report[name]:
            print(f"\n{name}:")
            for line in report[name]:
                print("  " + line[:160])
    report["mapping"] = mapping
    (run_dir / "score.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    return 1 if report["leaks"] else 0


if __name__ == "__main__":
    sys.exit(main())
