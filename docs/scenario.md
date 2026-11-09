# Scenario (v2): Service.AI from idea to implementation

Fictional. Five meetings follow one project, **Service.AI**: an assistant that answers Bobcat dealer technicians' repair questions from service manuals, with citations. The idea starts with two data scientists, goes up to a VP and the CEO for money, comes back down approved, and is revisited months later when reality changes the plan.

## Clearance levels

Nested: `director` (0) < `senior_director` (1) < `vp` (2) < `ceo` (3). Karen is the only CEO-level person; Marcus (CFO) is VP level and sees D3 because he attended it. A person sees a meeting's facts if the meeting is at or below their level, **or** they attended it.

## Cast (only these speak)

| Id | Name | Title | Level |
|---|---|---|---|
| P1 | Karen Holt | Chief Executive Officer | ceo |
| P2 | Marcus Webb | Chief Financial Officer | vp |
| P4 | Elena Park | VP, AI Transformation Office | vp |
| P5 | David Okafor | VP Aftermarket & Service | vp |
| P7 | Luis Moreno | Senior Director, Global Data Science | senior_director |
| P8 | Ana Costa | Director, GDS ML Platform | director |
| P10 | Tomás Rivera | Director, Technical Support | director |

## Meetings (all project Service.AI)

| Doc | Meeting | Date | Level | Attendees (chair first) | Story beat |
|---|---|---|---|---|---|
| D1 | M1 GDS idea session: Service.AI | 2026-02-10 | director | Luis, Ana, Tomás | The idea. Only proposals, nothing decided. |
| D2 | M2 Service.AI pitch to the VP | 2026-02-24 | senior_director | Elena, Luis, David | The gains: faster diagnosis, warranty savings. Elena sponsors it. |
| D3 | M3 CEO review: Service.AI cost | 2026-03-10 | ceo | Karen, Marcus, Elena | The money: budget cap, don't buy a vendor tool. |
| D4 | M4 Service.AI approval and plan | 2026-03-17 | vp | Elena, Luis | Back down: approved, 10 dealers, June 1, build on Bedrock. |
| D5 | M5 Service.AI implementation check-in | 2026-06-16 | director | Luis, Ana, Tomás | Three months later: 20 dealers, launch slips, cost goes up, voice input dropped. **The live-ingest demo.** |

## Facts per meeting

Status values for decisions: `proposed`, `decided`, `revised` (replaced or adopted), `scrapped` (withdrawn, nothing replaces it).

### D1, director (proposals only)

- DE1 proposed by Ana: build Service.AI, an assistant that answers dealer technicians' repair questions from service manuals, with citations.
- DE2 proposed by Luis: start with a pilot of 10 dealers.
- DE3 proposed by Ana: build it on AWS Bedrock in our own AWS account instead of buying a vendor tool.
- DE4 proposed by Tomás: voice input, so technicians can ask hands-free.
- A1 Luis: pitch Service.AI to Elena, due 2026-02-24.
- A2 Ana: rough year-one cost estimate, due 2026-02-20.
- A3 Tomás: pull monthly technician call volume, due 2026-02-20.
- R1 high, raised by Ana: the assistant gives a wrong torque or pressure value.
- R2 medium, raised by Tomás: technicians don't trust it after the old parts chatbot.
- Luis says explicitly: nothing is decided today; he takes it to Elena.

### D2, senior_director

Numbers spoken: diagnosis takes 3.4 hours today, target about 2.7 (20% faster); repeat repairs cost about $14M a year in warranty, target about $2M a year saved; 18,000 technician calls a month to Technical Support, target 25% fewer; Ana's year-one estimate is $1.2M.

- DE5 decided: Elena sponsors Service.AI and takes it to the CEO.
- DE6 decided: the CEO pitch leads with two gains, 20% faster diagnosis and about $2M a year less warranty spend.
- Changes: A1 done (this meeting is the pitch); A2 done ($1.2M); A3 done (18,000 calls a month).
- A4 Elena: take Service.AI to the CEO, due 2026-03-10.
- A5 Luis: one-page business case for Elena, due 2026-03-06.
- R3 medium, raised by David: support calls go up during the pilot before they go down.

### D3, ceo

- DE7 decided: approve a Service.AI pilot with a year-one budget cap of $1.5M.
- DE8 decided: don't buy the vendor product (about $4M a year at full scale).
- DE9 decided: an ROI checkpoint 90 days after launch before any wider rollout.
- Changes: A4 done (this is the CEO review); A5 done (Elena brought the business case).
- A6 Marcus: set up the budget line, due 2026-03-20.
- A7 Elena: tell Luis the pilot is approved, due 2026-03-17.
- R4 medium, raised by Marcus: model usage cost grows faster than planned.

### D4, vp

Elena relays the approval. She gives Luis a working build budget of $1.2M and keeps the CEO's cap to herself (no "$1.5M" in this transcript).

- DE10 decided: Service.AI pilot approved: 10 dealers, launch June 1, built in-house on AWS Bedrock. Adopts DE1, DE2, DE3.
- DE11 decided: working build budget of $1.2M for year one.
- Changes: DE1, DE2, DE3 revised (adopted by DE10); A7 done (ceo-level fact, so only a ceo-level pass sees it).
- A8 Luis: hire three engineers, due 2026-04-15.
- A9 Luis: implementation plan, due 2026-04-30.
- R5 medium, raised by Luis: hiring delays push the June 1 launch.

### D5, director (live ingest)

- DE12 decided: the pilot expands from 10 to 20 dealers, because 10 can't show a 20% change reliably. Revises DE2 (director) and DE10 (vp).
- DE13 decided: launch moves from June 1 to July 15. Revises DE10 (vp).
- DE14 decided: build on Bedrock with AgentCore; torque and pressure values are quoted from the manual, never generated. Adopts DE3.
- DE15 decided: year-one cost estimate rises from $1.2M to $1.45M (20 dealers, and usage is $0.30 per conversation instead of $0.18). Revises DE11 (vp).
- DE4 scrapped: voice input is dropped from the pilot.
- Changes: A1, A2 and A3 done (Luis tells the directors he pitched Elena in February and their numbers were used); A8 done (three engineers hired, vp); A9 done (plan delivered, vp); R5 closed (vp).
- A10 Ana: set up Bedrock guardrails and the numeric-quote check, due 2026-07-01.
- A11 Tomás: size the escalation desk for 20 dealers, due 2026-07-08.
- A12 Luis: tell Elena about the cost increase, due 2026-06-20.
- R6 medium, raised by Ana: Bedrock usage cost per conversation is higher than planned.

## What must stay out of lower-level transcripts

- **D1, D5 (director):** no $1.5M cap, no $4M vendor price, no ROI checkpoint, no 3.4 / 2.7 hour or $14M / $2M figures from the pitch.
- **D2 (senior_director):** nothing from D3.
- **D4 (vp):** no $1.5M cap, no $4M vendor price.

## Before/after D5 (the demo questions)

| Question | Ana (director) before → after | Elena (vp) before → after |
|---|---|---|
| How many dealers in the pilot? | 10, only a proposal → 20, decided | 10, decided → 20, decided; 10 shown as replaced |
| When does the pilot launch? | not answerable → July 15 | June 1 → July 15 |
| What is the year-one cost? | not answerable → $1.45M | $1.2M → $1.45M |
| Is voice input in the pilot? | proposed → withdrawn | proposed → withdrawn |
| What are Luis's open tasks? | pitch to Elena → tell Elena about cost | plan, hiring → tell Elena about cost |
