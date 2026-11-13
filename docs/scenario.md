# Scenario: Service.AI from idea to implementation

Fictional. Five meetings follow one project, **Service.AI**: an assistant that answers Bobcat dealer technicians' repair questions from service manuals, with citations. The idea starts with two directors and their senior director, goes up to a VP and the CEO for money, comes back down approved, and is revisited months later when reality changes the plan.

## Who sees what: the reporting model

You see a meeting, and every fact said in it, if **you attended it or someone at your level attended it**. Seniority alone gives nothing: the CEO doesn't see a director meeting unless a CEO was in the room. Information moves between levels only when someone carries it into a meeting.

A change said in meeting M about an earlier fact F (done, replaced, approved, withdrawn) is visible only to people who can see **both** M and F. So a person's picture of the project moves only when they can see the meeting that changed it.

Each transcript header records the meeting's level as its **lowest** attendee's level. It's a label; access comes from attendance.

## Cast

| Id | Name | Title | Level |
|---|---|---|---|
| P1 | Karen Holt | Chief Executive Officer | ceo |
| P2 | Marcus Webb | Chief Financial Officer | vp |
| P4 | Elena Park | VP, AI Transformation Office | vp |
| P5 | David Okafor | VP Aftermarket & Service | vp |
| P6 | Hannah Brandt | VP Dealer Network | vp (never attends; sees by level) |
| P7 | Luis Moreno | Senior Director, Global Data Science | senior_director |
| P8 | Ana Costa | Director, GDS ML Platform | director |
| P9 | Grace Liu | Director, Legal & Compliance | director (never attends; sees by level) |
| P10 | Tomás Rivera | Director, Technical Support | director |

## Meetings (project Service.AI)

| Doc | Meeting | Date | Teams channel | Attendees (chair first) | Visible to |
|---|---|---|---|---|---|
| D1 | M1 GDS idea session | Feb 10 | GDS / Service.AI | Luis, Ana, Tomás | directors, senior directors |
| D2 | M2 Pitch to the VP | Feb 24 | (none) | Elena, Luis, David | senior directors, VPs |
| D3 | M3 CEO review: cost | Mar 10 | Executive staff | Karen, Marcus, Elena | VPs, CEO |
| D4 | M4 Approval and plan | Mar 17 | (none) | Elena, Luis | senior directors, VPs |
| D5 | M5 Implementation check-in | Jun 16 | GDS / Service.AI | Luis, Ana, Tomás | directors, senior directors |

D2 and D4 have no channel, so they're matched to the project by name. D3 is in the executive channel, which isn't a project channel, so it's matched by name too.

| Person | D1 | D2 | D3 | D4 | D5 |
|---|:-:|:-:|:-:|:-:|:-:|
| Karen (CEO) | | | ✓ | | |
| Elena, Marcus, David, Hannah (VP) | | ✓ | ✓ | ✓ | |
| Luis (senior director) | ✓ | ✓ | | ✓ | ✓ |
| Ana, Tomás, Grace (director) | ✓ | | | | ✓ |

## Measures: quantities stored as values

Decisions that fix a quantity store it in columns (`measure`, `amount`, `on_date`), from the list in `kb.measures`: `pilot_dealers`, `launch_date`, `year_one_cost`, `year_one_budget_cap`, `diagnosis_speedup`, `warranty_savings`, `roi_checkpoint_days`. "How many dealers?" is `amount` where `measure = 'pilot_dealers' AND is_current`, so the answer never depends on wording. A new decision on the same measure with a different value, which doesn't say it replaces the old one, is flagged as a conflict by a rule in code.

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

Each decision covers one subject. Ids are assigned in extraction order, so the numbers below are illustrative.

### D1 (Luis, Ana, Tomás): proposals only

- Proposed: build Service.AI (Ana); start with a pilot of 10 dealers (Luis); build on AWS Bedrock in our own account instead of a vendor tool (Ana); voice input (Tomás).
- Tasks: Luis pitches Service.AI to Elena (Feb 24); Ana's rough year-one cost estimate (Feb 20); Tomás pulls monthly call volume (Feb 20).
- Risks: wrong torque or pressure value (high, Ana); technicians don't trust it after the old parts chatbot (medium, Tomás).

### D2 (Elena, Luis, David)

Numbers spoken: diagnosis 3.4 hours today, target about 2.7; about $14M a year in warranty repeat repairs, target about $2M saved; 18,000 calls a month; Ana's estimate $1.2M.
- Decided: Elena sponsors Service.AI and takes it to the CEO; the CEO pitch leads with 20% faster diagnosis and about $2M a year less warranty spend.
- Completes: Luis's pitch, Ana's cost estimate, Tomás's call volume (all D1 tasks; Luis can see D1).
- Tasks: Elena takes it to the CEO (Mar 10); Luis writes a one-page business case (Mar 6).
- Risk: support calls rise during the pilot before they fall (David).

### D3 (Karen, Marcus, Elena)

Karen knows only what Elena brings up. Elena opens with the readout of the lower meetings: the two gains (3.4 → 2.7 hours, about 20% faster; about $2M a year of the $14M warranty spend), the 18,000 calls a month, a 10-dealer pilot built on Bedrock, Luis's $1.2M estimate, and David's risk that support calls rise first. Extraction records each readout item as a fact of D3, which is how it reaches Karen.
- Decided: approve a 10-dealer pilot; a year-one budget cap of $1.5M; don't buy the vendor product (about $4M a year); ROI checkpoint 90 days after launch; the two gains as the basis for funding.
- Reaffirms: David's D2 risk (Elena can see D2), now also a D3 risk.
- Completes: Elena's "take it to the CEO" and Luis's business case (D2 tasks; Elena can see D2).
- Tasks: Marcus sets up the budget line (Mar 20); Elena tells Luis it's approved (Mar 17).
- Risk: model usage cost grows faster than planned (Marcus).

### D4 (Elena, Luis)

Elena relays the approval and keeps the CEO's cap to herself (no "$1.5M" in the transcript).
- Decided: pilot approved; 10 dealers; launch June 1; built in-house on Bedrock; working budget $1.2M.
- Approves: the D1 proposals for Service.AI, 10 dealers and Bedrock (Luis can see D1). Reaffirms the CEO's approval (Elena can see D3).
- Completes: Elena's "tell Luis it's approved" (D3 task; Elena can see D3).
- Tasks: Luis hires three engineers (Apr 15); Luis writes the implementation plan (Apr 30).
- Risk: hiring delays push the June 1 launch (Luis).

### D5 (Luis, Ana, Tomás)

- Decided: pilot goes from 10 to 20 dealers; launch moves from June 1 to July 15; build on Bedrock with AgentCore, numbers quoted from the manual; year-one cost estimate rises from $1.2M to $1.45M.
- Replaces: D4's 10 dealers, June 1 and $1.2M decisions (Luis can see D4), and D1's 10-dealer proposal.
- Rejects: voice input (D1 proposal) → withdrawn.
- Completes: Luis's hiring and implementation plan (D4 tasks).
- Tasks: Ana sets up Bedrock guardrails and the numeric-quote check (Jul 1); Tomás sizes the escalation desk for 20 dealers (Jul 8); Luis tells Elena about the cost increase (Jun 20).
- Risk: Bedrock cost per conversation is higher than planned (Ana).

## What each transcript must not mention

Each transcript only contains what its audience could know.
- **D1, D5 (directors and senior directors):** none of the D2 pitch numbers (3.4 / 2.7 hours, $14M, 18,000 calls) and nothing from D3 ($1.5M cap, $4M vendor price, ROI checkpoint).
- **D2, D4 (senior directors and VPs):** nothing from D3.

`poc/check_corpus.py` checks both, and that each header's level is the lowest attendee's.

## Before and after D5

| Question | Ana (director) | Luis (senior director) | Elena (VP) | Karen (CEO) |
|---|---|---|---|---|
| Pilot size, D1–D4 | 10, a proposal | 10, decided (D4) | 10, decided (D3 and D4) | 10, decided (D3, from Elena's readout) |
| Pilot size, after D5 | 20, decided | 20; D4's 10 shown as replaced | still 10 (can't see D5) | still 10 |
| Year-one cost, D1–D4 | not in her meetings | $1.2M working budget | $1.2M budget and the $1.5M cap | $1.5M cap |
| Year-one cost, after D5 | $1.45M | $1.45M; $1.2M replaced | unchanged | unchanged |
| Voice input, after D5 | withdrawn | withdrawn | not in her meetings | not in her meetings |
| Luis's open tasks, D1–D4 | pitch to Elena (D2's "done" is invisible to her) | business case (closed in D3, which he can't see), hire engineers, implementation plan | hire engineers, implementation plan | not in her meetings |
| Luis's open tasks, after D5 | tell Elena about cost | business case, tell Elena about cost | unchanged | not in her meetings |
