# Scenario: Service.AI from idea to the first two weeks in production

Fictional. Fifteen meetings of about 5 minutes follow one project, **Service.AI**: the company's first AI-powered assistant for Bobcat dealer technicians. It helps them troubleshoot equipment and get to critical service information faster, answering from the service manuals with citations.

- **Leadership, D1–D5.** The idea goes up the hierarchy for funding and comes back down approved, with changes at each step. Then delivery changes it again.
- **Engineering, D6–D15.** Ten daily standups of the engineering team in the first two weeks after launch: dealers using it, guardrail hits and their odd causes, open decisions and next steps.

## Who sees what: the reporting model

You see a meeting, and every fact said in it, if **you attended it or someone at your level attended it**. Rank gives nothing: the CEO doesn't see a director meeting unless a CEO was in the room. Information moves between levels only when someone carries it into a meeting.

The engineers are a level of their own (`engineer`). No leader attends a standup and no engineer attends a leadership meeting, so **the standups are invisible to every leader, and the leadership meetings are invisible to every engineer.** The same rule does it; there is no special case.

A change said in meeting M about an earlier fact F (done, replaced, approved, withdrawn) is visible only to people who can see **both** M and F.

Each transcript header records the meeting's level as its **lowest** attendee's level. It's a label; access comes from attendance.

## Cast

| Id | Name | Title | Level |
|---|---|---|---|
| P1 | Karen Holt | Chief Executive Officer | ceo |
| P2 | Marcus Webb | Chief Financial Officer | vp |
| P4 | Elena Park | VP, AI Transformation Office | vp |
| P5 | David Okafor | VP Aftermarket & Service | vp |
| P7 | Luis Moreno | Senior Director, Global Data Science (GDS) | senior_director |
| P8 | Ana Costa | Director, GDS ML Platform | director |
| P10 | Tomás Rivera | Director, Technical Support | director |
| P11 | Priya Raman | Senior Software Engineer (tech lead) | engineer |
| P12 | Ben Carter | Software Engineer II | engineer |
| P13 | Sofia Mendes | Machine Learning Engineer | engineer |
| P14 | Jordan Lee | Software Engineer I | engineer |
| P15 | Maya Brooks | Software Engineering Intern | engineer |

Ids are stable; P3, P6 and P9 are unused. Each person has a Postgres login `u_p<n>`. Reviewers: Karen, Elena, Luis and Priya.

## Meetings

| Doc | Date | Meeting | Teams channel | Attendees (chair first) | Visible to |
|---|---|---|---|---|---|
| D1 | Feb 10 | GDS idea session | GDS / Service.AI | Luis, Ana, Tomás | directors, senior directors |
| D2 | Feb 24 | Pitch to the VP | (none) | Elena, Luis, David | senior directors, VPs |
| D3 | Mar 10 | CEO review: funding | Executive staff | Karen, Marcus, Elena | VPs, the CEO |
| D4 | Mar 17 | Approval and plan | (none) | Elena, Luis | senior directors, VPs |
| D5 | May 18 | Delivery check-in | GDS / Service.AI | Luis, Ana, Tomás | directors, senior directors |
| D6–D15 | Jun 2–15, weekdays | Engineering standup | Service.AI Engineering | Priya, Ben, Sofia, Jordan, Maya | engineers |

D2 and D4 have no channel and D3 and the standups are in channels that aren't the project's, so all of them are matched to the project by name.

| Person | D1 | D2 | D3 | D4 | D5 | D6–D15 |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Karen (CEO) | | | ✓ | | | |
| Elena, Marcus, David (VP) | | ✓ | ✓ | ✓ | | |
| Luis (senior director) | ✓ | ✓ | | ✓ | ✓ | |
| Ana, Tomás (director) | ✓ | | | | ✓ | |
| Priya, Ben, Sofia, Jordan, Maya (engineer) | | | | | | ✓ |

## Measures: quantities stored as values

**Plan measures** are set by decisions and stored in columns (`measure`, `amount`, `on_date`): `pilot_dealers`, `launch_date`, `year_one_cost`, `year_one_budget`, `diagnosis_speedup`, `warranty_savings`, `roi_checkpoint_days`. "How many dealers?" is `amount` where `measure = 'pilot_dealers' AND is_current`. A new decision on the same measure with a different value that doesn't say it replaces the old one is flagged as a conflict by a rule in code.

**Daily measures** are numbers reported for one day in a standup, stored in `kb.metric_readings`: `daily_active_dealers`, `daily_conversations`, `guardrail_interventions` (with an optional breakdown by reason) and `support_escalations`. The view `kb.daily_metrics` keeps the latest report per measure, day and breakdown, so a correction in a later standup wins and is marked `corrected`. Auto-Ontology charts this view.

## Verbs: how a meeting changes earlier facts

| Verb | Effect on the earlier fact |
|---|---|
| approves | proposal → approved (the new decision is now the current version) |
| replaces | → superseded by the new fact |
| reaffirms | none (restated unchanged) |
| rejects | decision → withdrawn; task → dropped |
| defers | → deferred (on hold) |
| continues | none (a new task carries earlier work forward) |
| resolves | risk → closed |
| completes | task → done |
| reschedules | task due date moves |
| reassigns | task owner changes |

Changes are applied automatically (provenance `auto_rule`) unless flagged: the statement is vague, the match is unsure, a new decision contradicts a current one without saying it replaces it, or a later meeting already changed the fact. Flagged changes wait for a reviewer.

## Facts per meeting (expected)

Each decision covers one subject. Ids are assigned in extraction order, so the numbers here are illustrative.

### D1 Idea (Luis, Ana, Tomás): proposals only

- Proposed: build Service.AI (Ana); build on AWS Bedrock in our own account (Ana); voice input (Tomás); a pilot of 20 dealers (Luis); deliver by August 1 (Luis).
- Tasks: Ana's rough year-one cost estimate (Feb 20); Luis pitches it to Elena (Feb 24).
- Risks: technicians don't trust it after the old parts chatbot (medium, Tomás); a wrong torque or pressure value (high, Ana).

### D2 Pitch (Elena, Luis, David)

Numbers spoken: diagnosis 3.4 → about 2.7 hours (about 20% faster); about $14M a year on warranty repeat repairs, target about $2M saved; Ana's estimate $1.1M for the assistant alone.
- David adds four modules; each is decided in scope: fault code lookup, warranty information, parts lookup, engine diagnostics.
- Decided: Elena sponsors Service.AI and takes it to the CEO; projected year-one cost $1.5M; the pitch leads with the two gains.
- Completes: Luis's pitch and Ana's cost estimate (D1 tasks; Luis can see D1).
- Tasks: Luis's one-page business case (Mar 6); Elena takes it to the CEO (Mar 10).
- Risk: the old warranty system is slow to integrate (medium, David). Reaffirms Ana's torque risk.

### D3 Funding and approval (Karen, Marcus, Elena)

Karen knows only what Elena brings up. Elena's readout (the 20-dealer pilot, AWS Bedrock, voice input, August 1, the four modules, the gains, $1.5M, David's risk) is recorded as facts of D3, which is how it reaches Karen. Karen's stance: the first AI-powered product in dealers' hands, she wants it to succeed and backs the GDS team.
- Decided: the pilot is approved; year-one funding $2M, not $1.5M; live by June 1 (August is too late); go bigger than 20 dealers if the budget allows; ROI checkpoint 90 days after launch; build, don't buy the ~$4M-a-year vendor product.
- CEO-level only: Marcus holds $300K of the $2M as a reserve; "the team just hears two million".
- Completes: Elena's "take it to the CEO" and Luis's business case (D2 tasks; Elena can see D2).
- Tasks: Marcus sets up the $2M budget line (Mar 20); Elena tells Luis (Mar 17).
- Risk: model usage cost grows faster than plan (medium, Marcus).

### D4 Approval passed down (Elena, Luis)

Elena relays the approval. The reserve and the ROI checkpoint stay out of the room.
- Decided: pilot approved, on AWS Bedrock; year-one funding $2M; live by June 1; the pilot may grow beyond 20 dealers if the budget allows.
- Approves: the D1 proposals (Service.AI, AWS Bedrock, voice input, 20 dealers). Replaces D1's August 1 with June 1, and D2's $1.5M projection with $2M funding (Luis can see D1 and D2). Reaffirms D2's four modules.
- Completes: Elena's "tell Luis" (D3 task; Elena can see D3).
- Tasks: Luis hires three engineers (Apr 15), writes the implementation plan (Apr 1), owns dealer onboarding (Apr 30).
- Risk: hiring delays put June 1 at risk (high, Luis).

### D5 Delivery (Luis, Ana, Tomás), two weeks before launch

- Decided: pilot goes from 20 to 50 dealers; warranty information and parts lookup move to phase two; voice input dropped (tested in a loud shop, about half the words wrong); year-one cost estimate $1.8M, replacing $1.5M, still under $2M.
- Replaces: D4's and D1's 20 dealers, D2's $1.5M. Rejects voice input. Defers warranty information and parts lookup.
- Completes: Luis's hiring and implementation plan (D4 tasks).
- Reassigns and reschedules: dealer onboarding goes from Luis to Tomás, due May 27 instead of April 30.
- Tasks: Ana sets up AWS Bedrock Guardrails (May 27); Tomás trains the support desk for 50 dealers (May 29); Luis tells Elena about the scope cuts and $1.8M (May 22).
- Risks: support desk volume with 50 dealers (medium, Tomás); guardrails block legitimate repair questions (medium, Ana).

Directors (Ana, Tomás) learn about June 1 only here. Ana and Tomás never learn about the $2M from a meeting of theirs before D5.

### D6–D15 Standups (Priya, Ben, Sofia, Jordan, Maya)

Daily totals, for the day before each standup (weekdays):

| Day | Dealers active | Conversations | Guardrail interventions | Escalations | Reported in |
|---|---:|---:|---:|---:|---|
| Jun 1 | 12 | 84 | 9 | 6 | D6 |
| Jun 2 | 19 | 141 | 14 | 9 | D7 |
| Jun 3 | 24 | 188 | 21 | 11 | D8 |
| Jun 4 | 62 → **31** | 255 | 12 | 10 | D9, corrected in D10 |
| Jun 5 | 33 | 270 | 10 | 9 | D10 |
| Jun 8 | 38 | 312 | 8 | 8 | D11 |
| Jun 9 | 41 | 355 | 6 | 8 | D12 |
| Jun 10 | 44 | 381 | 11 | 7 | D13 |
| Jun 11 | 46 | 409 | 5 | 6 | D14 |
| Jun 12 | 47 | 428 | 4 | 6 | D15 |

Guardrail stories (each with a breakdown by reason):
- **"Kill the engine"** trips the violence content filter (Jun 1: 6 of 9). Ben proposes lowering it on inputs (D6, proposed); decided in D7 after Sofia's labeling (approves).
- **Serial numbers look like phone numbers** to the sensitive information filter. Jordan adds a serial pattern (D6 task, done D8), then extends it to older serials (D10 task, done D11).
- **"How can I perform an injector test?"** is blocked by the medical advice denied topic (Jun 2: 5; Jun 3: 13). Sofia rewrites the topic (D7 proposal → D8 decided, deployed). Injector blocks go to zero.
- **Pasted fault code screens** contain "ignore previous code" and trip the prompt attack filter (D8). Decided in D10: keep the filter at high and wrap pasted screens in input tags. Ben's task is reassigned to Jordan in D11, done D12.
- **Seat bar interlock bypass** questions are correct blocks (Jun 10: 7 of 11). Decided in D13: keep blocking, show a safety bulletin message.
- **Contextual grounding check**: Sofia proposes 0.7 (D11); the offline test blocks 9% of good answers, so D13 decides 0.5 instead (replaces); on in D14; first catch in D15.

Other changes worth showing:
- Maya's dashboard is rescheduled from June 5 to June 8 (D8) and completed in D10.
- Jordan reports 62 dealers for June 4 from Maya's draft query (D9); Maya corrects it to 31 (D10). Both readings are kept; `daily_metrics` shows 31, marked corrected.
- Maya's citation thumbnails: proposed D9, deferred until after the pilot D12.
- Priya's risk "blocked answers make technicians give up" (D6) is closed in D14 (resolves).
- Still open at D15: Ben's proposal to cache common answers; Sofia's proposal to review the grounding threshold; thumbnails (deferred).

## What each transcript must not mention

- **D1, D5 (directors and senior directors):** none of the D2 pitch numbers (3.4 / 2.7 hours, $14M) and nothing CEO-only (ROI checkpoint, 90 days, the $300K reserve).
- **D2, D4 (senior directors and VPs):** nothing CEO-only.
- **D1–D5:** nothing from the standups (injector blocks, prompt attack, grounding check, input tags).
- **D6–D15 (engineers):** no pitch numbers, nothing CEO-only, and no budget or cost figures at all.

`poc/check_corpus.py` checks these, that each meeting is at most 5 minutes, and that each header's level is the lowest attendee's.

## Expected answers per person, after all 15 meetings

| Question | Ana (director) | Luis (senior director) | Elena (VP) | Karen (CEO) | Priya (engineer) |
|---|---|---|---|---|---|
| Pilot size | 50 (D5); her D1 proposal of 20 replaced | 50; D1 and D4's 20 replaced | 20, "beyond if the budget allows" (D3/D4) | 20, approved, "go bigger if budget allows" (D3) | not in her meetings |
| Launch / delivery | June 1 (D5) | June 1 (D4), replacing August 1 | June 1 | June 1 | not in her meetings |
| Year-one cost / funding | $1.8M estimate, $2M funding (both said in D5) | $1.8M replacing $1.5M; $2M funding | $1.5M projected, $2M funding | $2M funding, $300K reserve; $1.5M projected (readout) | not in her meetings |
| Voice input | withdrawn | withdrawn | in the plan (no D5) | in the plan, from Elena's readout | not in her meetings |
| Warranty and parts lookup | deferred to phase two | deferred | in scope | in scope | not in her meetings |
| Dealers per day (chart) | nothing | nothing | nothing | nothing | 12 → 47, with June 4 corrected to 31 |
| Open decisions | — | — | — | — | cache common answers, grounding review, thumbnails deferred |

The before/after D5 cases are in `docs/demo-script.md`.
