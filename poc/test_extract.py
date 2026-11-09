"""Quote-gate tests. No model or database calls. Run: uv run python poc/test_extract.py"""
from extract import make_gate

BODY = ("[00:00:05] Luis Moreno: Ana will send the rough cost estimate by the twentieth.\n"
        "[00:00:40] Ana Costa: The guardrails review is done, we can close that out.\n")
PEOPLE = {"Luis Moreno": {}, "Ana Costa": {}}
KNOWN = {"D1-A1": "action_item", "D1-DE1": "decision"}
QUOTE = "Ana will send the rough cost estimate by the twentieth."


def action(**kw):
    return {"ref": "a1", "owner": "Ana Costa", "task": "cost estimate", "due": "2026-02-20", "topic": "Cost",
            "quote": QUOTE, **kw}


def change(**kw):
    return {"target": "D1-A1", "change": "status", "new_value": "done",
            "quote": "The guardrails review is done, we can close that out.", **kw}


def gate(**data):
    return make_gate(BODY, PEOPLE, KNOWN, set())(data)


out, errors = gate(action_items=[action()])
assert not errors, errors
start = BODY.index(QUOTE)
assert (out["action_items"][0]["quote_start"], out["action_items"][0]["quote_end"]) == (start, start + len(QUOTE))

for bad in [action(quote="Ana will send a cost estimate by the twentieth."), action(owner="Marcus Webb"),
            action(due="2026-02-29"), action(due="2026-13-01"), action(due="next week")]:
    out, errors = gate(action_items=[bad])
    assert out["action_items"] == [] and len(errors) == 1, (bad, errors)

out, errors = gate(changes=[change()])
assert not errors and len(out["changes"]) == 1, errors

for bad in [change(target="D9-A9"), change(new_value="revised"), change(change="due", new_value="2026-02-30"),
            change(target="D1-DE1", change="due", new_value="2026-03-01")]:
    out, errors = gate(changes=[bad])
    assert out["changes"] == [] and len(errors) == 1, (bad, errors)

print("OK")
