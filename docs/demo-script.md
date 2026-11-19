# Demo script

About 20 minutes. Part 1 shows what each leader knows after D1–D4. Part 2 runs D5 live and shows who it reaches. Part 3 loads the engineering standups and shows the daily trend, which only the engineers see.

**People to use** (Auto-Ontology passwords in `ao/.users.env`; terminal uses `AS=`):

| Person | `AS=` | Sees |
|---|---|---|
| Ana Costa (Director, GDS ML Platform) | P8 | D1 (and D5 later) |
| Luis Moreno (Senior Director, Global Data Science) | P7 | D1, D2, D4 (and D5) |
| Elena Park (VP, AI Transformation Office) | P4 | D2, D3, D4 |
| Karen Holt (Chief Executive Officer) | P1 | D3 |
| Priya Raman (Senior Software Engineer) | P11 | D6–D15, the standups only |

The rule to say out loud: **you see a meeting if you attended it or someone at your level did. Rank gives nothing.**

## Before you start

```bash
task creds            # if SSO expired (about every 8 hours)
task up               # facts Postgres + Auto-Ontology
task ao:users         # once: Karen, Elena, Luis, Ana, Priya
task status
```

To start over: `task demo:upto4` wipes, extracts and ingests D1–D4, and rebuilds Auto-Ontology.

## Part 1: D1–D4, what each leader knows

**1. Same question, four people** (terminal): `task compare PEOPLE="P8 P7 P4 P1"`

| | Ana | Luis | Elena | Karen |
|---|---|---|---|---|
| How many dealers? | 20, **only a proposal** | 20, his D1 proposal approved in D4; may grow | 20, may go beyond if budget allows | 20, approved in D3, from Elena's readout |
| When is delivery? | August 1, a proposal | June 1, replacing his August 1 | June 1 | June 1 |
| Year-one cost / funding? | not in her meetings | $2M funding, replacing the $1.5M projection | $1.5M projected, $2M funding | $2M funding with a $300K reserve; $1.5M projected (readout) |
| Voice input? | a proposal | decided (approved in D4) | decided (D4) | in the plan, from Elena's readout |

Points to make:
- The idea changes at each step: David adds four modules in D2, Karen raises the money and pulls the date forward in D3.
- Luis never hears about the $300K reserve or the ROI checkpoint, because Elena kept them out of D4.
- Karen knows about 20 dealers only because Elena said it in D3.

**2. Auto-Ontology chat** (http://localhost:3000; use `localhost`, not `127.0.0.1`). Sign in as Karen, then as Ana, and ask:

- *How many dealers are in the Service.AI pilot?* Karen: 20, decided. Ana: 20, a proposal.
- *What is the year-one budget?* Karen: $2M. Ana: nothing.
- *Which meetings about Service.AI do I have?* Karen: the CEO review only. Ana: the idea session only.

Then sign in as Luis: *Which proposals were approved as decisions, and where?* The D1 proposals, approved in D4. Only Luis sees these links, because only he sees both D1 and D4.

More questions with expected rows are in `docs/permission-scenarios.md`. `task ao:logins` shows which Postgres login each question ran as.

**3. Review page** (`task review`, http://127.0.0.1:8765). Clear changes are under **Applied automatically**, each with Undo. Anything flagged (for example $2M funding and the $1.5M projection read as the same measure) is under **Waiting for you**.

## Part 2: D5 live

```bash
task snapshot NAME=before
uv run python poc/extract.py --run demo --docs D5
```

While it runs, explain the two passes:
- **Pass 1** reads only the D5 transcript, so it can't leak anything.
- The **candidate lookup** runs as one login per level in the room (director and senior director for D5), so it only finds what someone in the room could see.
- **Pass 2** only picks ids from that list.

```bash
python3 -m json.tool extraction/runs/demo/D5.json | less
uv run python poc/ingest.py --run demo --docs D5
task review                      # sign in as Luis
task ao:refresh
task snapshot NAME=after
task diff
```

What to look for in `D5.json`: 50 dealers `replaces` 20; voice input `rejects`; warranty information and parts lookup `defers`; $1.8M `replaces` $1.5M; hiring and the plan `completes`; dealer onboarding `reassigns` to Tomás and `reschedules` to May 27.

| Person | After D5 |
|---|---|
| Ana | 50 dealers, June 1, $1.8M, voice input withdrawn, warranty and parts deferred. Her D1 proposals replaced, without ever seeing D4. |
| Luis | The same, plus D4's decisions shown as replaced. Dealer onboarding is now Tomás's. |
| Elena | **No change.** Still 20 dealers, voice input in. Nobody at VP level was in D5. |
| Karen | **No change.** |

Closing point: Elena learns about D5 only when Luis does his D5 task, telling her about the scope cuts and the $1.8M, in one of her meetings.

## Part 3: the engineering standups

```bash
task demo:standups      # loads D6-D15 in order, refreshes Auto-Ontology, answers as Priya and Luis
```

`task ask AS=P11` prints a day-by-day table (dealers 12 → 47, guardrail interventions peaking at 21 on June 3) with June 4 marked as corrected (62 → 31), then the open decisions and tasks. `task ask AS=P7` shows Luis gets none of it.

In Auto-Ontology, sign in as Priya and ask:
- *Show a chart of dealers active per day.* A line from June 1 to June 12. June 4 is 31, not 62.
- *How many guardrail interventions per day, and why?* The totals, and the breakdown by reason (violence filter, denied topic, sensitive information, prompt attack, grounding check).
- *Which decisions are still open?* Caching common answers, the grounding threshold review, and thumbnails (deferred).
- *What did we decide about the medical advice topic?* The rewrite after "How can I perform an injector test?" was blocked.

Then sign in as Luis or Karen and ask the same chart question: no rows. Sign in as Priya and ask *What is the year-one budget?*: no rows.

What to say: the catalog login is director level, so Auto-Ontology never sampled standup values. It knows the `daily_metrics` view from its structure and our comments, and each person's chat reads the rows their own login can see.
