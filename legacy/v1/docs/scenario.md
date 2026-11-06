# Scenario bible

The fictional story behind the corpus. Transcripts are written from this file, and the answer key for extraction is derived from it. All names, companies and numbers are invented.

## Setting

The AI Transformation Office (ATO) at a compact-equipment maker decides whether to pilot **Service.AI**, an assistant that answers dealer service technicians' repair and diagnostic questions from service manuals and knowledge articles, with citations. It is built in-house by Global Data Science (GDS) on the company's own AWS account. Buying a vendor product and outsourcing to an integration partner are the rejected options.

## Clearance levels

Strictly nested: `director` (0) < `senior_director` (1) < `vp` (2) < `ceo` (3).
A person sees a document if its level is at or below theirs, **or** if they attended the meeting (policy b).

## Cast

| Id | Name | Title | Level |
|---|---|---|---|
| P1 | Karen Holt | Chief Executive Officer | ceo |
| P2 | Marcus Webb | Chief Financial Officer | ceo |
| P3 | Priya Nair | Chief Information Officer | ceo |
| P4 | Elena Park | VP, AI Transformation Office | vp |
| P5 | David Okafor | VP Aftermarket & Service | vp |
| P6 | Hannah Brandt | VP Dealer Network | vp |
| P7 | Luis Moreno | Senior Director, Global Data Science | senior_director |
| P8 | Ana Costa | Director, GDS ML Platform (reports to Luis) | director |
| P9 | Grace Liu | Director, Legal & Compliance | director |
| P10 | Tomás Rivera | Director, Technical Support | director |

Demo personas: Karen (ceo), Elena (vp), Luis (senior_director), Grace (director, attends no restricted meeting), Ana (director, attends the senior_director brainstorm).

## Meetings (doc number = chronological order)

| Doc | Meeting | Date | Level | Attendees | Shape |
|---|---|---|---|---|---|
| D1 | M1 Business case review | 2026-03-05 | director | David (chair), Priya, Luis, Ana, Grace, Tomás | Reviews the draft pre-read. Recommends build in-house, proposes 10–15 dealer pilot, builds the risk register. Pricing and Tier-1 staffing explicitly kept out. |
| D2 | M2 ATO Steering Committee go/no-go | 2026-03-12 | director | Elena (chair), Marcus, Priya, David, Hannah, Luis, Grace, Tomás | The existing 60-minute transcript. Conditional go with 12 dealers. Tier-1 headcount deferred with no detail. |
| D3 | M3 ATO Executive Session | 2026-03-12 | ceo | Karen (chair), Elena, Marcus, Priya | Tier-1 workforce plan (embargoed), build team expansion, AWS commitment ceiling, contingency. |
| D4 | M4 VP Aftermarket & Service staff | 2026-03-19 | vp | David (chair), Hannah, Luis | Dealer pricing options and recommendation, named pilot dealers, council feedback. |
| D5 | M5 GDS working session (brainstorm) | 2026-03-24 | senior_director | Luis (chair), Ana, Tomás | **No decisions.** Ideas only; they become proposals. |
| D6 | M6 ATO Steering Committee follow-up | 2026-04-09 | director | Elena (chair), Marcus, Priya, David, Hannah, Luis, Ana, Grace, Tomás | **Live-ingest demo.** Revises pilot scope, scraps one decision, adopts a D5 proposal, closes actions. |

Policy (b) in action: Elena sees D3, Luis sees D4, Ana and Tomás see D5, all by attendance.

## Topics

| Id | Name | Level |
|---|---|---|
| T1 | Service.AI pilot rollout | director |
| T2 | Business case and ROI | director |
| T3 | Build in-house vs buy | director |
| T4 | Safety and hallucination guardrails | director |
| T5 | Content and data readiness | director |
| T6 | Legal liability and dealer terms | director |
| T7 | Dealer sign-in through Bobcat Direct | director |
| T8 | Cost per conversation | director |
| T9 | Escalation to Technical Support | director |
| T10 | Pilot success metrics and evaluation | director |
| T11 | Language rollout | director |
| T12 | Dealer subscription pricing | vp |
| T13 | Tier-1 support workforce plan | ceo |
| T14 | Build team, cloud commitment and contingency | ceo |
| T15 | Parts lookup | senior_director |

## Facts per meeting

Status values for decisions: `proposed`, `decided`, `revised` (has a successor), `scrapped` (no successor).

### M1 / D1 (director)

Decisions
- DE1 (T3) Business case recommends Option 3: build in-house with GDS in our AWS account; vendor and partner options not recommended.
- DE2 (T1) Business case proposes a 90-day pilot with 10–15 dealers in two North American regions, English only, current-production models. *Revised by DE3.*

Action items
- A1 David: send the final pre-read to the Steering Committee, due 2026-03-09. *Done (D2 refers to it).*
- A2 Luis: write the safety and guardrails section, due 2026-03-09. *Done.*
- A3 Priya: refresh the cost per conversation estimate after the ingest spike, due 2026-03-12. *Done (D2: number moved).*
- A4 Grace: check whether the dealer agreement covers an AI assistant, due 2026-03-12. *Done (D2 legal discussion).*

Risks
- R1 high (T4, Luis) Wrong torque or hydraulic pressure value, e.g. mixing model years.
- R2 high (T5, Tomás) About one in five knowledge articles conflicts with the current manual.
- R3 high (T6, Grace) Dealer agreement does not contemplate an AI assistant; new liability.
- R4 medium (T8, Priya) Cost per conversation above plan from longer conversations or runaway usage.
- R5 medium (T1, David) Low adoption after bad experiences with the parts chatbot.
- R6 medium (T3, Ana) In-house build needs more capacity than GDS has; team has never run a dealer-facing service.

Key numbers: 3.4 h time-to-diagnose (5 h hydraulic/electrical), 8.1% repeat repairs, $186M warranty, $14M repeat-repair slice, vendor $45–60 per tech per month (~7,800 techs, $4.2–5.6M/yr), year one $1.9M = $0.85M build + $0.40M content + <$0.05M usage + $0.30M eval/ops + $0.30M contingency, $0.18–0.25 per conversation, 95% clean spec tables.

### M2 / D2 (director)

Decisions
- DE3 (T1) Conditional go: 90-day pilot, 12 dealers in Midwest and Southeast, English only, early summer (internal target June 1), five conditions, May 14 readiness review is the gate. *Revises DE2. Revised by DE25.*
- DE4 (T3) Build in-house with GDS in our own AWS account. *Confirms DE1.*
- DE5 (T4) Never generate numeric specifications; quote them from the manual with page and revision.
- DE6 (T5) Current-production models with structured manuals only; articles not reviewed in 24 months excluded until re-validated.
- DE7 (T6) No dealer goes live without a signed two-page pilot addendum.
- DE8 (T7) Sign-in only through Bobcat Direct named accounts.
- DE9 (T10) Success bar: 15% lower time-to-diagnose, 60% weekly active, zero ungrounded torque or pressure values, 4/5 rating.
- DE10 (T11) English first; French in phase two.
- DE11 (T1) By default, pilot dealers keep access after day 90 while the second wave is decided. *Scrapped in M6.*

Action items A5–A15 (owner, due): A5 Priya architecture and security review 04-02; A6 Priya cost model 03-26; A7 Priya sign-in plan 04-09; A8 David content readiness audit 04-09; A9 Luis evaluation set, red-team set and scorecard 04-16; A10 Grace pilot addendum 04-02; A11 Tomás escalation design 04-09; A12 Hannah pilot list and pricing options to VP staff 03-19 *(done in M4)*; A13 Marcus warranty baseline 04-02; A14 Elena readiness review and CEO summary 05-14; A15 Grace insurance confirmation 05-14.

Risks: R7 high (T4, Luis) torque value off by ~20% observed in the spike; R8 medium (T9, Tomás) escalations flood Technical Support; R9 medium (T5, David) pre-2015 scanned manuals, ~30% of visits.

Restricted content kept out: Marcus asks about Tier-1 headcount; Elena moves it to the executive session with no detail.

### M3 / D3 (ceo)

Decisions
- DE12 (T13) Tier-1 goes from 64 to 46 roles by end of Q2 2027 with no involuntary separations: 8 contractor seats not renewed, 6 redeployed (4 escalation desk, 2 content validation), 4 through attrition with a backfill freeze from 2026-10-01; nothing changes during the pilot.
- DE13 (T13) Workforce plan embargoed until the pilot readout (target 2026-09-15); Elena briefs Tomás in confidence after the readiness review.
- DE14 (T14) GDS adds 4 contract engineers and 2 permanent hires; pilot build team ceiling $1.10M.
- DE15 (T14) Any AWS spend commitment capped at $1.45M over three years, no model exclusivity.
- DE16 (T14) $350K central contingency, release needs Elena and Marcus; year-one exposure capped at $2.25M.

Action items: A16 Priya negotiate AWS commitment 03-27; A17 Marcus set up contingency 03-31; A18 Elena brief Tomás 05-20; A19 Priya Tier-1 deflection model 09-15.

Risks: R10 high (T13, Marcus) a leak makes experienced agents leave early; R11 medium (T13, Priya) the 25–30% deflection assumption may not hold.

### M4 / D4 (vp)

Decisions
- DE17 (T12) Recommend Option B: per-rooftop tiers $249 / $449 / $699 per month.
- DE18 (T12) Pilot dealers that convert get 50% off for six months.
- DE19 (T1) Twelve named pilot dealers confirmed, subject to the addendum. *Revised by DE25 (link is vp).*
- DE20 (T12) No pricing discussed with any dealer until the ATO approves.

Action items: A20 Hannah Option B one-pager 04-02; A21 David call dealer principals 03-31; A22 Luis usage telemetry for tiers 04-09 *(owner is senior_director, visible by attendance)*; A23 Hannah brief the council chair without pricing 03-27.
Closes A12.

Risk: R12 medium (T12, Hannah) council pushes back on a separate charge.

### M5 / D5 (senior_director, no decisions)

Proposals (decisions with status `proposed`)
- DE21 (T10, Ana) Automated evaluation harness that reruns the question set and the red-team set on every change to prompts, model or index, and blocks release on any ungrounded numeric value. *Adopted by DE26.*
- DE22 (T11, Luis) Add two Quebec dealers in French to the pilot. Ana and Tomás push back. *Stays proposed.*
- DE23 (T15, Tomás) Link a diagnosis to the parts catalog for the part number. *Parked for phase two.*
- DE24 (T9, Tomás) Auto-draft an escalation summary for the Technical Support agent. *Stays proposed.*

Action item: A24 Ana one-page harness proposal for Luis to bring to the April 9 steering, due 04-03.
Risk: R13 medium (T10, Ana) a question set built from call logs under-represents model-year mixing.

Restricted content kept out: Luis says he has extra capacity coming but gives no numbers; no pricing.

### M6 / D6 (director, live ingest)

Changes to existing facts
- DE25 (T1) Pilot expands to 20 dealers (10 Midwest, 10 Southeast); internal target moves to June 15; readiness review stays May 14. Reason: Luis's power analysis says 12 dealers can't reliably detect a 15% change. *Revises DE3 (and DE19 at vp).*
- DE26 (T10) The automated evaluation harness is a launch gate and runs on every change. *Adopts DE21 (link is senior_director).*
- DE11 scrapped: the addendum has a fixed 90-day term because the insurer needs one; anything after day 90 is a new decision.
- Done: A6 cost model, A7 sign-in plan, A8 content audit (61% of pilot-model articles inside the window), A10 addendum, A11 escalation design, A13 baseline (for the original 12), A24 harness proposal.
- Due date moved: A5 security review to 04-23. A9 folds into the harness, due stays 04-16.

New facts
- A25 Hannah recruit 8 more dealers 04-30; A26 Marcus extend the baseline to the added dealers 05-07; A27 Ana harness running on every change 05-07; A28 Grace send the addendum to all 20 dealers 04-24.
- R14 medium (T9, Tomás) 20 dealers push escalation volume past desk capacity.

Restricted content kept out: no dealer names, no pricing, no Tier-1 numbers. Luis mentions "our GDS working session" without its other ideas.

## Before/after demo questions (asked before and after ingesting D6)

1. "How many dealers are in the Service.AI pilot?" Before: 12 (DE3). After: 20 (DE25), with DE3 shown as revised.
2. "What happens to pilot dealers after day 90?" Before: they keep access (DE11). After: scrapped, fixed 90-day term.
3. "Is the evaluation harness a launch gate?" Before: only a proposal, visible to senior_director and D5 attendees. After: decided (DE26) for everyone; the link to DE21 only for senior_director and attendees.
4. "What are Priya's open action items?" Before: A5, A6, A7 (+A16, A19 at ceo). After: A5 only (+A16, A19).
