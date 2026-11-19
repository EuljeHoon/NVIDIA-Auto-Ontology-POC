"""Gate tests for poc/extract.py. No model or database calls. Run: uv run python poc/test_extract.py"""
from extract import match_gate, read_gate

BODY = ("[00:00:05] Luis Moreno: Ana will send the rough cost estimate by the twentieth.\n"
        "[00:00:40] Ana Costa: The guardrails review is done, we can close that out.\n"
        "[00:01:10] Luis Moreno: We go from ten dealers to twenty dealers, that's decided.\n"
        "[00:01:30] Ana Costa: Yesterday, June first: 12 dealers active, and 6 were the violence filter.\n")
PEOPLE = {"Luis Moreno": {"id": "P7"}, "Ana Costa": {"id": "P8"}}
QUOTE = "Ana will send the rough cost estimate by the twentieth."
DONE = "The guardrails review is done, we can close that out."
TWENTY = "We go from ten dealers to twenty dealers, that's decided."


def action(**kw):
    return {"ref": "a1", "owner": "Ana Costa", "task": "cost estimate", "due": "2026-02-20", "quote": QUOTE, **kw}


def decision(**kw):
    return {"ref": "d1", "summary": "Pilot grows to 20 dealers", "status": "decided", "quote": TWENTY, **kw}


def ref(**kw):
    return {"earlier_kind": "action_item", "about": "guardrails review", "verb": "completes", "vague": False,
            "quote": DONE, **kw}


MEASURES = {"pilot_dealers": "count", "launch_date": "date"}
DAILY = {"daily_active_dealers": "count", "guardrail_interventions": "count"}
DAY = "Yesterday, June first: 12 dealers active, and 6 were the violence filter."


def gate(**data):
    return read_gate(BODY, PEOPLE, MEASURES, DAILY)(data)


def metric(**kw):
    return {"measure": "daily_active_dealers", "for_date": "2026-06-01", "value": 12, "reported_by": "Ana Costa",
            "quote": DAY, **kw}


# Pass 1: facts.
out, errors = gate(action_items=[action()])
assert not errors, errors
start = BODY.index(QUOTE)
assert (out["action_items"][0]["quote_start"], out["action_items"][0]["quote_end"]) == (start, start + len(QUOTE))
for bad in [action(quote="Ana will send a cost estimate by the twentieth."), action(owner="Marcus Webb"),
            action(due="2026-02-29"), action(due="2026-13-01"), action(due="next week")]:
    out, errors = gate(action_items=[bad])
    assert out["action_items"] == [] and len(errors) == 1, (bad, errors)
out, errors = gate(decisions=[decision(status="proposed")])
assert errors and not out["decisions"], "a proposal needs proposed_by"

# Measures: from the list, one value of the right type.
out, errors = gate(decisions=[decision(measure="pilot_dealers", amount=20)])
assert not errors and out["decisions"][0]["amount"] == 20, errors
for bad in [decision(measure="dealer_count", amount=20), decision(measure="pilot_dealers"),
            decision(measure="pilot_dealers", amount=20, on_date="2026-07-15"),
            decision(measure="launch_date", amount=15), decision(amount=20)]:
    out, errors = gate(decisions=[bad])
    assert not out["decisions"] and len(errors) == 1, (bad, errors)

# Daily numbers: a daily measure, a real day, a number, a known reporter, a verbatim quote.
out, errors = gate(metrics=[metric(), metric(measure="guardrail_interventions", value=6, breakdown="violence filter")])
assert not errors and len(out["metrics"]) == 2 and out["metrics"][0]["quote_start"] == BODY.index(DAY), errors
for bad in [metric(measure="pilot_dealers"),             # a plan measure, not a daily one
            metric(for_date="2026-06-31"), metric(value="twelve"), metric(value=True),
            metric(reported_by="Marcus Webb"), metric(quote="12 dealers were active yesterday.")]:
    out, errors = gate(metrics=[bad])
    assert out["metrics"] == [] and len(errors) == 1, (bad, errors)
out, errors = gate(decisions=[decision(measure="daily_active_dealers", amount=12)])
assert errors and not out["decisions"], "a decision cannot set a daily measure"

# Pass 1: references.
out, errors = gate(references=[ref()])
assert not errors and len(out["references"]) == 1, errors
out, errors = gate(decisions=[decision()], references=[ref(earlier_kind="decision", verb="replaces", from_="d1")])
assert errors, "replaces needs from"
out, errors = gate(decisions=[decision()], references=[{**ref(earlier_kind="decision", verb="replaces"), "from": "d1"}])
assert not errors and out["references"][0]["from"] == "d1", errors
for bad in [ref(verb="completes", earlier_kind="decision"),             # wrong kind for the verb
            ref(verb="resolves"),                                       # resolves acts on risks
            {**ref(), "from": "d9"},                                    # from is not a new fact here
            ref(verb="reschedules", new_due="2026-02-30"),               # not a real date
            ref(verb="reassigns", new_owner="Marcus Webb"),              # not in the directory
            ref(quote="The guardrails review is finished.")]:            # not verbatim
    out, errors = gate(references=[bad])
    assert out["references"] == [] and len(errors) == 1, (bad, errors)

# Pass 2: only ids shown as that item's candidates.
check = match_gate({0: {"D1-A2": {}, "D1-A3": {}}}, {"D5-DE1": {"D4-DE1": {}}})
out, errors = check({"matches": [{"reference": 0, "targets": ["D1-A2"], "confident": True}],
                     "conflicts": [{"decision": "D5-DE1", "conflict_with": ["D4-DE1"]}]})
assert not errors and out["matches"][0]["targets"] == ["D1-A2"] and out["conflicts"]["D5-DE1"] == ["D4-DE1"]
for bad in [{"matches": [{"reference": 0, "targets": ["D3-A1"], "confident": True}], "conflicts": []},
            {"matches": [{"reference": 7, "targets": ["D1-A2"], "confident": True}], "conflicts": []},
            {"matches": [], "conflicts": [{"decision": "D5-DE1", "conflict_with": ["D1-DE2"]}]}]:
    out, errors = check(bad)
    assert len(errors) == 1 and not out["matches"] and not out["conflicts"], (bad, errors)

print("OK")
