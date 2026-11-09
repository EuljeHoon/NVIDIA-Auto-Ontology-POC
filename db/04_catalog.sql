-- Descriptions for Auto-Ontology's catalog. Run as postgres after 03_people.sql. Idempotent.
-- Covers only what ao_catalog can read: reference tables, the *_current views and the change history
-- views (no quotes, no transcripts). ao/wrapper/catalog_hints.py reads these comments into the catalog.
--
-- Joins: a column comment ending in "Joins kb.<table>.<column>." declares a join. Views have no
-- foreign keys, so this is how the *_current and history views get theirs. Real foreign keys on the
-- base tables are read from pg_constraint as well.

SET client_min_messages = warning;

-- Reference ----------------------------------------------------------------------------------------
COMMENT ON TABLE kb.levels IS 'Clearance levels, strictly nested: director < senior_director < vp < ceo. Every meeting, fact and change is stamped with one.';
COMMENT ON COLUMN kb.levels.level IS 'Level name: director, senior_director, vp or ceo.';
COMMENT ON COLUMN kb.levels.rank IS 'Order of the level, 0 (director) to 3 (ceo). A higher rank sees more.';

COMMENT ON TABLE kb.people IS 'The leadership group: one row per person, with job title and clearance level. Use name for display; facts store person_id.';
COMMENT ON COLUMN kb.people.person_id IS 'Person id, e.g. P7.';
COMMENT ON COLUMN kb.people.name IS 'Full name, e.g. Luis Moreno. Use this to show who.';
COMMENT ON COLUMN kb.people.title IS 'Job title, e.g. Senior Director, Global Data Science.';
COMMENT ON COLUMN kb.people.level IS 'Clearance level of the person. Joins kb.levels.level.';
COMMENT ON COLUMN kb.people.aliases IS 'Other names the person goes by (first name, role), lower case.';

COMMENT ON TABLE kb.meetings IS 'Leadership meetings, one per transcript. Every decision, action item, risk and change was said in one meeting. Use title and held_on for display, held_on to order events in time, and project to select a project.';
COMMENT ON COLUMN kb.meetings.meeting_id IS 'Meeting id, e.g. M4.';
COMMENT ON COLUMN kb.meetings.title IS 'Meeting title, e.g. Service.AI approval and plan.';
COMMENT ON COLUMN kb.meetings.held_on IS 'Date the meeting was held.';
COMMENT ON COLUMN kb.meetings.project IS 'Project the meeting is about, e.g. Service.AI. Filter on this for questions about a project; topic names are not a reliable project filter.';
COMMENT ON COLUMN kb.meetings.classification IS 'Clearance level of the meeting. Joins kb.levels.level.';

COMMENT ON TABLE kb.attendance IS 'Who attended which meeting (from the invite). One row per person per meeting.';
COMMENT ON COLUMN kb.attendance.meeting_id IS 'The meeting. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.attendance.person_id IS 'The attendee. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.attendance.role IS 'chair or attendee.';
COMMENT ON COLUMN kb.attendance.classification IS 'Clearance level of the attendance row (the meeting''s level). Joins kb.levels.level.';

COMMENT ON TABLE kb.topics IS 'Subjects that facts are filed under, e.g. Service.AI pilot. Each decision, action item and risk has one topic.';
COMMENT ON COLUMN kb.topics.topic_id IS 'Topic id, e.g. T3.';
COMMENT ON COLUMN kb.topics.name IS 'Topic name, e.g. Service.AI build approach.';
COMMENT ON COLUMN kb.topics.aliases IS 'Other names for the topic.';
COMMENT ON COLUMN kb.topics.classification IS 'Clearance level of the topic. Joins kb.levels.level.';
COMMENT ON COLUMN kb.topics.run_id IS 'Extraction run that created the topic. Joins kb.runs.run_id.';
COMMENT ON COLUMN kb.topics.provenance IS 'Source of the row: llm_extracted, reviewer or fixture.';

COMMENT ON TABLE kb.runs IS 'Extraction runs: which script and model produced a set of rows. Technical provenance, rarely needed for business questions.';
COMMENT ON COLUMN kb.runs.run_id IS 'Run id, e.g. demo.';
COMMENT ON COLUMN kb.runs.kind IS 'llm_extracted, reviewer or fixture.';
COMMENT ON COLUMN kb.runs.generator IS 'Script that produced the run.';
COMMENT ON COLUMN kb.runs.model_id IS 'Model used, if any.';
COMMENT ON COLUMN kb.runs.prompt_sha IS 'Hash of the prompt template.';
COMMENT ON COLUMN kb.runs.git_commit IS 'Git commit of the code that ran.';
COMMENT ON COLUMN kb.runs.started_at IS 'When the run started.';

-- Facts, current state -----------------------------------------------------------------------------
COMMENT ON VIEW kb.decisions_current IS 'Every decision or proposal from the meetings, with its first and current status. One row per decision. summary is the decision in words. For how decisions changed over time, use decision_changes (status changes) and fact_relations (which later decision replaced or adopted which earlier one).';
COMMENT ON COLUMN kb.decisions_current.decision_id IS 'Decision id, e.g. D4-DE2 (document D4, decision 2).';
COMMENT ON COLUMN kb.decisions_current.meeting_id IS 'Meeting where it was first said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.decisions_current.topic_id IS 'Topic it is filed under. Joins kb.topics.topic_id.';
COMMENT ON COLUMN kb.decisions_current.summary IS 'The decision in plain words, including any numbers, dates and dollar amounts. Show this to describe a decision.';
COMMENT ON COLUMN kb.decisions_current.proposed_by IS 'Person who proposed it, if a proposal. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.decisions_current.classification IS 'Clearance level of the decision. Joins kb.levels.level.';
COMMENT ON COLUMN kb.decisions_current.status IS 'Status today: proposed (an idea), decided, revised (replaced or adopted by a later decision) or scrapped (withdrawn).';
COMMENT ON COLUMN kb.decisions_current.status_changed_in IS 'Meeting where the status last changed, if it changed. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.decisions_current.initial_status IS 'Status when first recorded: proposed (an idea) or decided. With decision_changes this gives the full history: initial_status at the meeting held_on, then each change.';

COMMENT ON VIEW kb.action_items_current IS 'Every action item (task) from the meetings, with its status and due date today. One row per task. task is the work in words.';
COMMENT ON COLUMN kb.action_items_current.action_id IS 'Action item id, e.g. D4-A1.';
COMMENT ON COLUMN kb.action_items_current.meeting_id IS 'Meeting where it was assigned. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.action_items_current.topic_id IS 'Topic it is filed under. Joins kb.topics.topic_id.';
COMMENT ON COLUMN kb.action_items_current.owner_id IS 'Person responsible. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.action_items_current.task IS 'The task in plain words. Show this to describe an action item.';
COMMENT ON COLUMN kb.action_items_current.classification IS 'Clearance level of the task. Joins kb.levels.level.';
COMMENT ON COLUMN kb.action_items_current.status IS 'Status today: open, done or dropped.';
COMMENT ON COLUMN kb.action_items_current.due IS 'Due date today (after any moves).';
COMMENT ON COLUMN kb.action_items_current.status_changed_in IS 'Meeting where the status last changed, if it changed. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.action_items_current.initial_due IS 'Due date when the task was first assigned. Differs from due if a later meeting moved it.';

COMMENT ON VIEW kb.risks_current IS 'Every risk raised in the meetings, with severity, mitigation and status today. One row per risk.';
COMMENT ON COLUMN kb.risks_current.risk_id IS 'Risk id, e.g. D3-R1.';
COMMENT ON COLUMN kb.risks_current.meeting_id IS 'Meeting where it was raised. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.risks_current.topic_id IS 'Topic it is filed under. Joins kb.topics.topic_id.';
COMMENT ON COLUMN kb.risks_current.raised_by IS 'Person who raised it. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.risks_current.description IS 'The risk in plain words.';
COMMENT ON COLUMN kb.risks_current.severity IS 'low, medium or high.';
COMMENT ON COLUMN kb.risks_current.mitigation IS 'How the risk will be handled, if stated.';
COMMENT ON COLUMN kb.risks_current.classification IS 'Clearance level of the risk. Joins kb.levels.level.';
COMMENT ON COLUMN kb.risks_current.status IS 'Status today: open or closed.';

-- History ------------------------------------------------------------------------------------------
COMMENT ON VIEW kb.decision_changes IS 'History of decision status changes: each row is a later meeting changing a decision (revised, scrapped, decided). Use for what changed, when, and why.';
COMMENT ON COLUMN kb.decision_changes.event_id IS 'Change id; higher is later within a meeting.';
COMMENT ON COLUMN kb.decision_changes.decision_id IS 'The decision that changed. Joins kb.decisions_current.decision_id.';
COMMENT ON COLUMN kb.decision_changes.new_status IS 'Status after the change: proposed, decided, revised or scrapped.';
COMMENT ON COLUMN kb.decision_changes.reason IS 'Why it changed, in plain words, if stated.';
COMMENT ON COLUMN kb.decision_changes.meeting_id IS 'Meeting where the change was said (use its held_on as the date). Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.decision_changes.classification IS 'Clearance level of the change. Joins kb.levels.level.';
COMMENT ON COLUMN kb.decision_changes.provenance IS 'llm_extracted, or reviewer when a person approved it.';

COMMENT ON VIEW kb.action_item_changes IS 'History of action item changes: a later meeting marking a task done or dropped, or moving its due date.';
COMMENT ON COLUMN kb.action_item_changes.event_id IS 'Change id; higher is later within a meeting.';
COMMENT ON COLUMN kb.action_item_changes.action_id IS 'The task that changed. Joins kb.action_items_current.action_id.';
COMMENT ON COLUMN kb.action_item_changes.change IS 'What changed: status or due.';
COMMENT ON COLUMN kb.action_item_changes.new_value IS 'New status (open, done, dropped) or new due date (YYYY-MM-DD).';
COMMENT ON COLUMN kb.action_item_changes.reason IS 'Why it changed, in plain words, if stated.';
COMMENT ON COLUMN kb.action_item_changes.meeting_id IS 'Meeting where the change was said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.action_item_changes.classification IS 'Clearance level of the change. Joins kb.levels.level.';
COMMENT ON COLUMN kb.action_item_changes.provenance IS 'llm_extracted, or reviewer when a person approved it.';

COMMENT ON VIEW kb.risk_changes IS 'History of risk status changes: a later meeting closing or reopening a risk.';
COMMENT ON COLUMN kb.risk_changes.event_id IS 'Change id; higher is later within a meeting.';
COMMENT ON COLUMN kb.risk_changes.risk_id IS 'The risk that changed. Joins kb.risks_current.risk_id.';
COMMENT ON COLUMN kb.risk_changes.new_status IS 'Status after the change: open or closed.';
COMMENT ON COLUMN kb.risk_changes.reason IS 'Why it changed, in plain words, if stated.';
COMMENT ON COLUMN kb.risk_changes.meeting_id IS 'Meeting where the change was said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.risk_changes.classification IS 'Clearance level of the change. Joins kb.levels.level.';
COMMENT ON COLUMN kb.risk_changes.provenance IS 'llm_extracted, or reviewer when a person approved it.';

COMMENT ON VIEW kb.fact_relations IS 'Links between facts across meetings: a later fact revises (replaces), adopts (turns a proposal into a decision), confirms, closes or follows up an earlier one. from_id is the later fact, to_id the earlier one. This is how a decision evolved: join from_id and to_id to decisions_current.decision_id to show the earlier and later wording side by side.';
COMMENT ON COLUMN kb.fact_relations.link_id IS 'Link id.';
COMMENT ON COLUMN kb.fact_relations.from_kind IS 'Kind of the later fact: decision, action_item or risk.';
COMMENT ON COLUMN kb.fact_relations.from_id IS 'The later fact (a decision_id, action_id or risk_id, per from_kind).';
COMMENT ON COLUMN kb.fact_relations.relation IS 'revises, adopts, confirms, closes or follows_up.';
COMMENT ON COLUMN kb.fact_relations.to_kind IS 'Kind of the earlier fact: decision, action_item or risk.';
COMMENT ON COLUMN kb.fact_relations.to_id IS 'The earlier fact (a decision_id, action_id or risk_id, per to_kind).';
COMMENT ON COLUMN kb.fact_relations.meeting_id IS 'Meeting where the link was said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.fact_relations.classification IS 'Clearance level of the link. Joins kb.levels.level.';
COMMENT ON COLUMN kb.fact_relations.provenance IS 'llm_extracted, or reviewer when a person approved it.';
