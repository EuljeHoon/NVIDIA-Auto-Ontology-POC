# Permission-based retrieval: expected answers by person

Three questions that need joins across several tables. Ask each one in the Auto-Ontology UI (http://localhost:3000) as different people and compare the answers with the tables below. Each question's SQL runs as the signed-in person's own Postgres login, so row-level security decides which rows come back. The SQL Auto-Ontology writes can differ from the reference SQL here, but the rows should match.

**Starting state:** D1–D4 loaded with review cards approved (`task demo:upto4`, or `task ingest DOCS=D1,D2,D3,D4 BASELINE=1`), then `task ao:rebuild`. The expected results were produced by running the reference SQL as each login against that state.

**Who to sign in as** (passwords in `ao/.users.env`):

| Person | Login | Level | Meetings visible | Why |
|---|---|---|---|---|
| Ana Costa | `u_p8` | director | D1 | her level; she attended only D1 |
| Luis Moreno | `u_p7` | senior director | D1, D2, D4 | D2 by level; D4 (VP) because he attended it |
| David Okafor | `u_p5` | VP | D1, D2, D4 | his level; not D3 (CEO), which he didn't attend |
| Elena Park | `u_p4` | VP | D1–D4 | D3 because she attended it |
| Karen Holt | `u_p1` | CEO | D1–D4 | her level |

David has no sign-in account by default. Create one with `task ao:users -- david`.

Elena and Karen get the same answers to all three questions, because Elena attended the only CEO meeting. David is the person to compare with Karen when you want a VP who sees less than the CEO.

---

## Q1. Meeting overview

> For each Service.AI meeting, who chaired it, and how many decisions, action items and risks were recorded? Order by date.

**Why it's not trivial:** it filters on `meetings.project`, finds the chair in `attendance` (role = chair), gets the name from `people`, and counts rows from three separate fact views per meeting.

<details><summary>Reference SQL</summary>

```sql
SELECT m.held_on, m.title, p.name AS chair,
       (SELECT count(*) FROM kb.decisions_current d WHERE d.meeting_id = m.meeting_id) AS decisions,
       (SELECT count(*) FROM kb.action_items_current a WHERE a.meeting_id = m.meeting_id) AS action_items,
       (SELECT count(*) FROM kb.risks_current r WHERE r.meeting_id = m.meeting_id) AS risks
FROM kb.meetings m
LEFT JOIN kb.attendance at ON at.meeting_id = m.meeting_id AND at.role = 'chair'
LEFT JOIN kb.people p ON p.person_id = at.person_id
WHERE m.project = 'Service.AI'
ORDER BY m.held_on;
```
</details>

| Meeting (date) | Chair | Decisions / actions / risks | Ana | Luis | David | Elena, Karen |
|---|---|---|:-:|:-:|:-:|:-:|
| GDS idea session (Feb 10) | Luis Moreno | 4 / 3 / 2 | ✓ | ✓ | ✓ | ✓ |
| Pitch to the VP (Feb 24) | Elena Park | 2 / 2 / 1 | | ✓ | ✓ | ✓ |
| CEO review: cost (Mar 10) | Karen Holt | 3 / 2 / 1 | | | | ✓ |
| Approval and plan (Mar 17) | Elena Park | 2 / 2 / 1 | | ✓ | ✓ | ✓ |
| **Rows** | | | **1** | **3** | **3** | **4** |

What to look for: the CEO meeting doesn't appear with zero counts for Luis or David. It doesn't appear at all, because they can't see the meeting row either.

---

## Q2. How long tasks took to close

> Which action items were marked done in a later meeting? For each, show the owner's name, the meeting it was assigned in, the meeting it was closed in, and how many days that took.

**Why it's not trivial:** it joins the change history (`action_item_changes`) to the task (`action_items_current`), the owner (`people`), and `meetings` twice (once for where the task was assigned, once for where it was closed), then subtracts the two dates.

<details><summary>Reference SQL</summary>

```sql
SELECT a.action_id, a.task, o.name AS owner, ma.title AS assigned_in, mc.title AS closed_in,
       mc.held_on - ma.held_on AS days_to_close
FROM kb.action_item_changes c
JOIN kb.action_items_current a ON a.action_id = c.action_id
JOIN kb.people o ON o.person_id = a.owner_id
JOIN kb.meetings ma ON ma.meeting_id = a.meeting_id
JOIN kb.meetings mc ON mc.meeting_id = c.meeting_id
WHERE c.change = 'status' AND c.new_value = 'done'
ORDER BY mc.held_on, a.action_id;
```
</details>

| Task (owner) | Assigned in → closed in | Days | Ana | Luis | David | Elena, Karen |
|---|---|:-:|:-:|:-:|:-:|:-:|
| D1-A1 Year-one cost estimate (Ana Costa) | idea session → pitch to VP | 14 | | ✓ | ✓ | ✓ |
| D1-A2 Monthly call volume (Tomás Rivera) | idea session → pitch to VP | 14 | | ✓ | ✓ | ✓ |
| D1-A3 Pitch Service.AI to Elena (Luis Moreno) | idea session → pitch to VP | 14 | | ✓ | ✓ | ✓ |
| D2-A1 One-page business case (Luis Moreno) | pitch to VP → CEO review | 14 | | | | ✓ |
| D2-A2 Take Service.AI to the CEO (Elena Park) | pitch to VP → CEO review | 14 | | | | ✓ |
| D2-A2 Take Service.AI to the CEO (Elena Park) | pitch to VP → approval and plan | 21 | | ✓ | ✓ | ✓ |
| D3-A2 Tell Luis the pilot is approved (Elena Park) | CEO review → approval and plan | 7 | | | | ✓ |
| **Rows** | | | **0** | **4** | **4** | **7** |

What to look for:
- **Ana gets nothing**, not even her own task D1-A1. It was closed in the pitch meeting (senior director level), which she can't see, so for her the task is still open. Ask her "What is the status of my action items?" to confirm.
- **D2-A2 was closed twice.** The CEO review recorded it first. The approval meeting recorded it again at VP level. So Luis and David see it closed after 21 days, while Elena and Karen see both closings. The model may merge or drop one of the two rows; both answers are reasonable.
- **D2-A1 (Luis's own business case)**: Luis can't see that it was closed, because that happened in the CEO meeting.

---

## Q3. Which ideas became decisions

> Which proposals were later adopted as decisions? Show the proposal, who proposed it, the decision that adopted it, and the meeting and date where that happened.

**Why it's not trivial:** it reads `fact_relations` and joins `decisions_current` twice (the earlier proposal and the later decision), then `people` for the proposer and `meetings` for where the link was made. It also filters on `initial_status = 'proposed'`.

<details><summary>Reference SQL</summary>

```sql
SELECT earlier.decision_id AS proposal, earlier.summary AS proposal_summary, pp.name AS proposed_by,
       later.decision_id AS adopted_by, later.summary AS adopting_decision, m.title AS adopted_in, m.held_on
FROM kb.fact_relations r
JOIN kb.decisions_current earlier ON earlier.decision_id = r.to_id
JOIN kb.decisions_current later ON later.decision_id = r.from_id
LEFT JOIN kb.people pp ON pp.person_id = earlier.proposed_by
JOIN kb.meetings m ON m.meeting_id = r.meeting_id
WHERE r.relation = 'adopts' AND earlier.initial_status = 'proposed'
ORDER BY m.held_on, earlier.decision_id;
```
</details>

| Proposal (proposed by) | Adopted by, in | Ana | Luis | David | Elena, Karen |
|---|---|:-:|:-:|:-:|:-:|
| D1-DE3 Build on Bedrock (Ana Costa) | D3-DE2 "build in-house, not the $4M vendor product", CEO review, Mar 10 | | | | ✓ |
| D1-DE1 Build Service.AI (Ana Costa) | D4-DE1 "pilot approved: 10 dealers, June 1, Bedrock", approval and plan, Mar 17 | | ✓ | ✓ | ✓ |
| D1-DE2 Pilot of ten dealers (Luis Moreno) | D4-DE1, approval and plan, Mar 17 | | ✓ | ✓ | ✓ |
| D1-DE3 Build on Bedrock (Ana Costa) | D4-DE1, approval and plan, Mar 17 | | ✓ | ✓ | ✓ |
| **Rows** | | **0** | **3** | **3** | **4** |

What to look for:
- **Ana proposed two of these ideas but sees none of the adoptions.** The adoption links were recorded at VP and CEO level. For her, D1-DE1 and D1-DE3 are still proposals.
- **Luis sees the VP-level adoption** because he attended the approval meeting. Attendance only opens a meeting up to that meeting's own level, so it doesn't give him the CEO-level link.
- **Only Elena and Karen see that the CEO adopted "build on Bedrock" first**, a week before the approval meeting.

---

## Checking a result outside the UI

To run a reference query as a person directly (the same rule the UI applies):

```bash
pw=$(grep ^PG_PEOPLE_PASSWORD= .env | cut -d= -f2)
finch exec -i -e PGPASSWORD="$pw" leadership-pg psql -h 127.0.0.1 -U u_p7 -d leadership < q2.sql
```

`task ao:logins` shows which login each UI question ran as.

## After D5

The expected rows above are for the D1–D4 state only. D5 isn't loaded yet, so the following is what `docs/scenario.md` predicts, not a measured result. D5 is director level, so Q1 gains a fifth meeting for everyone, Ana included. In Q2, Ana should finally see D1-A1, D1-A2 and D1-A3 closed, because Luis reports them done in a director-level meeting. In Q3, everyone should see D5's Bedrock and AgentCore decision adopt D1-DE3. Rerun the reference SQL after `task demo:d5` and the review to update the tables.
