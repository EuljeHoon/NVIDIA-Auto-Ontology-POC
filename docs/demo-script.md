# Demo script

About 20 minutes. Part 1 shows what each person knows after D1–D4. Part 2 runs D5 live and shows who it reaches.

**People to use** (Auto-Ontology passwords in `ao/.users.env`; terminal uses `AS=`):

| Person | `AS=` | Sees |
|---|---|---|
| Ana Costa (Director, GDS ML Platform) | P8 | D1 (and D5 later) |
| Luis Moreno (Senior Director, Global Data Science) | P7 | D1, D2, D4 (and D5) |
| Elena Park (VP, AI Transformation Office) | P4 | D2, D3, D4 |
| Karen Holt (Chief Executive Officer) | P1 | D3 |

The rule to say out loud: **you see a meeting if you attended it or someone at your level did. Seniority alone gives nothing.**

## Before you start

```bash
task creds            # if SSO expired (about every 8 hours)
task up               # facts Postgres + Auto-Ontology
task status           # D1-D4 loaded, 0 cards pending
```

To start over: `task demo:upto4` wipes, extracts and ingests D1–D4 (about 2 minutes), and rebuilds Auto-Ontology.

## Part 1: D1–D4, what each person knows

**1. Same question, four people** (terminal):

```bash
task compare
```

| "How many dealers?" | "Year-one cost?" |
|---|---|
| Ana: 10, **only a proposal** | Ana: not in her meetings |
| Luis: 10, decided in D4, his D1 proposal shown as approved | Luis: $1.2M working budget |
| Elena: 10, decided (D3 and D4) | Elena: $1.2M budget **and** the $1.5M cap |
| Karen: 10, decided in D3, **from Elena's readout** | Karen: $1.5M cap |

Point to make: Luis never learns about the $1.5M cap, because Elena kept it out of D4. Karen knows about 10 dealers only because Elena said it in D3.

**2. Auto-Ontology chat** (http://localhost:3000; use `localhost`, not `127.0.0.1`). The email is the part before `=` in `ao/.users.env`, the password everything after it. Sign in as Karen, then as Ana, and ask:

- *How many dealers are in the Service.AI pilot?* Karen: 10, decided. Ana: 10, a proposal. (Read from the `pilot_dealers` measure, not parsed from text.)
- *What is the year-one budget?* Karen: the $1.5M cap. Ana: nothing.
- *Which meetings about Service.AI do I have, and who chaired them?* Karen: the CEO review only. Ana: the idea session only.
- *What risks are open, and who raised them?* Karen: Marcus's usage cost, and David's support-call risk (relayed by Elena). Ana: her own torque risk and Tomás's trust risk.

Then sign in as Luis and ask:

- *Which proposals were approved as decisions, and where?* The 10-dealer, Bedrock and build-it proposals, approved in D4. Only Luis sees these links, because only he sees both D1 and D4.

More questions with expected rows per person are in `docs/permission-scenarios.md`. If an answer looks off, `task ao:logins` shows which Postgres login the question ran as.

**3. Review page** (`task review`, http://127.0.0.1:8765):

- **Waiting for you:** nothing for anyone. Every D1–D4 change was clear. (The $1.2M cost and the $1.5M cap are different measures, so they don't conflict.)
- **Elena, Applied automatically:** D2 tasks closed in D3, the D3 task closed in D4, and the restated approval. Each one has an Undo button.
- **Luis, Applied automatically:** the D1 tasks closed in D2, and the D1 proposals approved in D4.
- **Karen:** nothing. Every change was said in, or is about, a meeting she wasn't in.

## Part 2: D5 live (you run it)

```bash
task snapshot NAME=before        # save every person's answers

uv run python poc/extract.py --run demo --docs D5
```

While it runs, about 30 seconds, explain the two passes:
- **Pass 1** reads only the D5 transcript, so it can't leak anything.
- The **candidate lookup** runs as one login per level in the room (director and senior director for D5), so it only finds what someone in the room could see.
- **Pass 2** only picks ids from that list.

```bash
python3 -m json.tool extraction/runs/demo/D5.json | less     # facts, changes with flags
uv run python poc/ingest.py --run demo --docs D5             # clear changes applied, flagged ones wait
task status
task review                      # sign in as Luis
task ao:refresh                  # D5 is a director meeting, so the catalog sees it
task snapshot NAME=after
task diff                        # what changed, per person
```

What to look for in `D5.json`:
- New decisions, each about one subject: 20 dealers, July 15, Bedrock with AgentCore, $1.45M.
- Changes: `replaces` on D4's 10 dealers, June 1 and $1.2M, and on D1's 10-dealer proposal. `rejects` on voice input. `completes` on Luis's hiring and plan tasks.
- Flags, if any: which changes wait for a person, and why.

Expected after D5 (predicted; the exact cards depend on the run):

| Person | Change |
|---|---|
| Ana | 20 dealers, July 15, $1.45M, voice input withdrawn. She sees her D1 proposals replaced, but never the D4 decisions in between. |
| Luis | The same, plus D4's 10 dealers, June 1 and $1.2M shown as replaced. His hiring and plan tasks are done. In the review page, all of D5's cards are his. |
| Elena | **No change.** Still 10 dealers, June 1, $1.2M. Nobody at VP level was in D5. |
| Karen | **No change.** Still her D3 picture. |

The closing point: Elena and Karen learn about D5 only when someone brings it into one of their meetings. In D5, Luis takes an action to tell Elena about the cost increase. That next meeting is how it travels up.

**Auto-Ontology after D5**: sign in as Ana, then as Elena, and ask *How many dealers are in the pilot now?* Ana should get 20 and Elena 10. Then, as Ana: *How did the pilot size change over time?* She should get the D1 proposal of 10, then the D5 decision of 20.
