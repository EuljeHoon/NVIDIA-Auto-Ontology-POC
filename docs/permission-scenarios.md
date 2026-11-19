# Permission-based retrieval: expected answers by person

Three questions that need joins across several tables. Ask each in the Auto-Ontology UI (http://localhost:3000) as different people and compare with the tables below. Each question's SQL runs as the signed-in person's own Postgres login, so row-level security decides which rows come back. The SQL Auto-Ontology writes can differ from the reference SQL, but the rows should match.

**Starting state:** D1–D4 loaded (`task demo:upto4`), then D6–D15 for Q5. The tables are the expected rows for the scenario in `docs/scenario.md`; they have not yet been checked against a load of the rewritten transcripts.

**Rule:** you see a meeting if you attended it or someone at your level did. Changes need both the changing meeting and the changed fact to be visible.

| Person | Login | Meetings visible (D1–D4) |
|---|---|---|
| Ana Costa (Director, GDS ML Platform) | `u_p8` | D1 |
| Luis Moreno (Senior Director, Global Data Science) | `u_p7` | D1, D2, D4 |
| Elena Park (VP, AI Transformation Office) | `u_p4` | D2, D3, D4 |
| Karen Holt (Chief Executive Officer) | `u_p1` | D3 |
| Priya Raman (Senior Software Engineer) | `u_p11` | none (D6–D15 once loaded) |

Sign-in accounts: `task ao:users` creates Karen, Elena, Luis, Ana and Priya (passwords in `ao/.users.env`).

---

## Q1. Meeting overview

> For each Service.AI meeting, who chaired it, and how many decisions, action items and risks were recorded? Order by date.

<details><summary>Reference SQL</summary>

```sql
SELECT m.held_on, m.title, p.name AS chair,
       (SELECT count(*) FROM kb.decisions_current d WHERE d.meeting_id = m.meeting_id) AS decisions,
       (SELECT count(*) FROM kb.action_items_current a WHERE a.meeting_id = m.meeting_id) AS action_items,
       (SELECT count(*) FROM kb.risks_current r WHERE r.meeting_id = m.meeting_id) AS risks
FROM kb.meetings m
JOIN kb.projects pr ON pr.project_id = m.project_id
LEFT JOIN kb.attendance at ON at.meeting_id = m.meeting_id AND at.role = 'chair'
LEFT JOIN kb.people p ON p.person_id = at.person_id
WHERE pr.name = 'Service.AI'
ORDER BY m.held_on;
```
</details>

| Meeting | Chair | Ana | Luis | Elena | Karen |
|---|---|:-:|:-:|:-:|:-:|
| GDS idea session (Feb 10) | Luis Moreno | ✓ | ✓ | | |
| Pitch to the VP (Feb 24) | Elena Park | | ✓ | ✓ | |
| CEO review: funding (Mar 10) | Karen Holt | | | ✓ | ✓ |
| Approval and plan (Mar 17) | Elena Park | | ✓ | ✓ | |
| **Rows** | | **1** | **3** | **3** | **1** |

What to look for: Karen gets one row. Being CEO doesn't open the director or VP meetings. Elena doesn't see the idea session either. Priya gets no rows (and only standups after D6–D15).

---

## Q2. Which tasks were closed, and where

> Which action items were marked done in a later meeting? Show the owner, the meeting it was assigned in, the meeting it was closed in, and the days between.

<details><summary>Reference SQL</summary>

```sql
SELECT a.action_id, a.task, o.name AS owner, ma.title AS assigned_in, mc.title AS closed_in,
       mc.held_on - ma.held_on AS days_to_close
FROM kb.action_item_changes c
JOIN kb.action_items_current a ON a.action_id = c.action_id
JOIN kb.people o ON o.person_id = a.owner_id
JOIN kb.meetings ma ON ma.meeting_id = a.meeting_id
JOIN kb.meetings mc ON mc.meeting_id = c.meeting_id
WHERE c.verb = 'completes'
ORDER BY mc.held_on, a.action_id;
```
</details>

| Task (owner) | Assigned in → closed in | Ana | Luis | Elena | Karen |
|---|---|:-:|:-:|:-:|:-:|
| Cost estimate (Ana), pitch to Elena (Luis) | D1 → D2 | | ✓ | | |
| Take it to the CEO (Elena), business case (Luis) | D2 → D3 | | | ✓ | |
| Tell Luis it's approved (Elena) | D3 → D4 | | | ✓ | |

What to look for:
- **Ana gets nothing.** Her estimate was closed in D2, which she can't see, so for her it's still open.
- **Elena doesn't see the D1 tasks closed.** She can see D2, where they were closed, but not D1, where they were assigned.
- **Luis doesn't see his own business case closed**, because that happened in the CEO meeting.
- **Karen gets nothing.** The D2 tasks and D4 aren't visible to her.

---

## Q3. Which ideas became decisions

> Which proposals were later approved as decisions? Show the proposal, who proposed it, the decision that approved it, and where that happened.

<details><summary>Reference SQL</summary>

```sql
SELECT earlier.summary AS proposal, pp.name AS proposed_by, later.summary AS approved_as,
       m.title AS approved_in, m.held_on
FROM kb.fact_relations r
JOIN kb.decisions_current earlier ON earlier.decision_id = r.to_id
JOIN kb.decisions_current later ON later.decision_id = r.from_id
LEFT JOIN kb.people pp ON pp.person_id = earlier.proposed_by
JOIN kb.meetings m ON m.meeting_id = r.meeting_id
WHERE r.relation = 'approves'
ORDER BY m.held_on;
```
</details>

| Proposal (proposed by) | Approved in | Ana | Luis | Elena | Karen |
|---|---|:-:|:-:|:-:|:-:|
| Build Service.AI (Ana), build on AWS Bedrock (Ana), voice input (Tomás), 20-dealer pilot (Luis) | D4 approval and plan | | ✓ | | |

What to look for: **only Luis sees these links.** He's the only one who can see both D1 (the proposals) and D4 (the approval). Ana proposed two of the ideas but can't see D4. Elena made the approval but can't see D1, so for her the D4 decisions are simply decisions.

---

## Q4. Open risks and who raised them

> What risks are open for Service.AI, who raised each one, and in which meeting?

<details><summary>Reference SQL</summary>

```sql
SELECT r.description, r.severity, p.name AS raised_by, m.title AS meeting, m.held_on
FROM kb.risks_current r
JOIN kb.people p ON p.person_id = r.raised_by
JOIN kb.meetings m ON m.meeting_id = r.meeting_id
JOIN kb.projects pr ON pr.project_id = r.project_id
WHERE pr.name = 'Service.AI' AND r.is_current
ORDER BY m.held_on;
```
</details>

| Risk (raised by, meeting) | Ana | Luis | Elena | Karen |
|---|:-:|:-:|:-:|:-:|
| Wrong torque or pressure value (Ana, D1); techs distrust it after the parts chatbot (Tomás, D1) | ✓ | ✓ | | |
| Warranty system integration is slow (David, D2) | | ✓ | ✓ | |
| Same risk, as Elena reported it to the CEO (David, D3) | | | ✓ | ✓ |
| Usage cost grows faster than plan (Marcus, D3) | | | ✓ | ✓ |
| Hiring delays put June 1 at risk (Luis, D4) | | ✓ | ✓ | |

What to look for: **Karen knows David's risk only because Elena carried it into D3.** Elena sees both versions, linked by `reaffirms`. Karen sees only the D3 one.

---

## After D5

Run `task demo:d5`, then ask again:
- Q1: Ana and Luis gain the delivery check-in. Elena and Karen don't.
- Q2: Ana and Luis see Luis's hiring and plan tasks closed in D5. Only Luis sees them assigned (D4) and closed (D5).
- Q3 (replaced instead of approved): change `'approves'` to `'replaces'`. Luis sees the 50-dealer decision replace both the D4 decision and the D1 proposal of 20. Ana sees only the D1 proposal replaced.

---

## Q5. Daily usage from the standups (after `task demo:standups`)

> Show dealers active, conversations and guardrail interventions per day for Service.AI.

<details><summary>Reference SQL</summary>

```sql
SELECT for_date,
       max(value) FILTER (WHERE measure = 'daily_active_dealers')    AS dealers,
       max(value) FILTER (WHERE measure = 'daily_conversations')     AS conversations,
       max(value) FILTER (WHERE measure = 'guardrail_interventions') AS guardrails,
       bool_or(corrected) AS corrected
FROM kb.daily_metrics
WHERE is_total
GROUP BY for_date
ORDER BY for_date;
```
</details>

| Person | Rows |
|---|---|
| Priya (and any engineer) | 10 days, June 1–12 (weekdays). Dealers 12 → 47; June 4 is 31, `corrected` (first reported as 62). Guardrails peak at 21 on June 3. |
| Ana, Luis, Elena, Karen | **none**: no one at their level attended a standup |

The reverse holds too: as Priya, Q1–Q4 return only standup rows or nothing, never a leadership meeting, decision or budget.

## Checking a result outside the UI

```bash
pw=$(grep ^PG_PEOPLE_PASSWORD= .env | cut -d= -f2)
finch exec -i -e PGPASSWORD="$pw" leadership-pg psql -h 127.0.0.1 -U u_p7 -d leadership < q2.sql
```

`task ao:logins` shows which login each UI question ran as.
