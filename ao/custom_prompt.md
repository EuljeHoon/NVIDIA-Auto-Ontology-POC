Leadership meeting facts (schema kb). Rules for writing SQL:

- A project (for example Service.AI) is kb.meetings.project. To select a project's decisions, action items, risks or changes, join their meeting_id to kb.meetings and filter on kb.meetings.project. Topic names are not a project filter.
- Order events in time by kb.meetings.held_on of the meeting where each thing was said, not by ids.
- "How did X change over time" or "history of X" means a timeline with one row per event:
  1. each decision when first recorded: its summary and initial_status, at its meeting's held_on;
  2. each later status change from kb.decision_changes (new_status, reason), at the held_on of the change's meeting;
  3. each link from kb.fact_relations where the later fact (from_id) revises, adopts or confirms an earlier decision (to_id): show the earlier and the later summary side by side, at the link's meeting held_on.
  Use the same pattern for action items (kb.action_item_changes) and risks (kb.risk_changes).
- To describe a fact, show its words (summary, task or description), people's names from kb.people.name and meeting titles from kb.meetings.title, not only ids.
