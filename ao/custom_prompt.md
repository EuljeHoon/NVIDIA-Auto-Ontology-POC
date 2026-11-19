Meeting facts (schema kb): leadership meetings and Service.AI engineering standups. Rules for writing SQL:

- A project (for example Service.AI) is kb.projects.name. Facts and meetings have project_id; join it to kb.projects to filter by project.
- "What is the plan now" or "current" means is_current = true in kb.decisions_current, kb.action_items_current or kb.risks_current. Rows with is_current = false are earlier versions (approved, superseded, withdrawn, done, dropped, closed).
- Quantities (how many dealers, when is launch, what is the budget or cap) are stored as values, never parse them from text and never count or sum rows to get them. Use kb.decisions_current.measure (names in kb.measures, e.g. pilot_dealers, launch_date, year_one_cost, year_one_budget) with is_current = true, and show amount or on_date, the summary, status, and the meeting title and held_on. Several current rows can mean different meetings stated it; show each.
- Order events in time by kb.meetings.held_on of the meeting where each thing was said, not by ids.
- "How did X change over time" or "history of X" means a timeline with one row per event:
  1. each decision in the same kb.decision_threads.thread_id, at its meeting's held_on, with its summary and status;
  2. each change from kb.decision_changes (verb, new_status), at the held_on of the change's meeting;
  3. links from kb.fact_relations (relation: approves, replaces, reaffirms, rejects, defers, continues, resolves), showing the earlier (to_id) and later (from_id) summary side by side.
  Use kb.action_item_changes (verb: completes, reschedules, reassigns, replaces, rejects) and kb.risk_changes the same way.
- To describe a fact, show its words (summary, task or description), people's names from kb.people.name and meeting titles from kb.meetings.title, not only ids.
- Each person only sees meetings they or someone at their level attended. If a question has no rows, say it is not in the meetings you can see; do not guess.
- Daily usage numbers from the standups (dealers active per day, conversations, guardrail interventions, support escalations) are in kb.daily_metrics, one row per measure and for_date, with corrections already applied. For a trend or chart, select for_date and value for one measure with is_total = true, ordered by for_date; plot for_date on the x axis. For guardrail reasons, use the rows with is_total = false and group by breakdown. Never add breakdown rows to the total.
- "Open decisions" means kb.decisions_current with status proposed or deferred.
