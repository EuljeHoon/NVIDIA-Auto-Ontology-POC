-- Descriptions for Auto-Ontology's catalog. Run as postgres after 03_people.sql. Idempotent.
-- Covers only what ao_catalog can read: reference tables, the *_current views, the history views and
-- the thread view (no quotes, no transcripts). ao/wrapper/catalog_hints.py reads these comments.
--
-- Joins: a column comment ending in "Joins kb.<table>.<column>." declares a join. Views have no
-- foreign keys, so this is how the views get theirs. Real foreign keys are read from pg_constraint too.

SET client_min_messages = warning;

-- Reference ----------------------------------------------------------------------------------------
COMMENT ON TABLE kb.levels IS 'Levels: engineer, director, senior_director, vp, ceo. Each person has one. A person sees a meeting if they attended it or someone at their level attended it; rank gives no access.';
COMMENT ON COLUMN kb.levels.level IS 'Level name: engineer, director, senior_director, vp or ceo.';
COMMENT ON COLUMN kb.levels.rank IS 'Order of the level, 0 (engineer) to 4 (ceo). For sorting only.';

COMMENT ON TABLE kb.people IS 'People: the leadership group and the Service.AI engineering team, one row per person, with job title and level. Use name for display; facts store person_id.';
COMMENT ON COLUMN kb.people.person_id IS 'Person id, e.g. P7.';
COMMENT ON COLUMN kb.people.name IS 'Full name, e.g. Luis Moreno. Use this to show who.';
COMMENT ON COLUMN kb.people.title IS 'Job title, e.g. Senior Director, Global Data Science.';
COMMENT ON COLUMN kb.people.level IS 'Level of the person. Joins kb.levels.level.';
COMMENT ON COLUMN kb.people.aliases IS 'Other names the person goes by (first name, role), lower case.';

COMMENT ON TABLE kb.measures IS 'Quantities people ask about. kind plan: set by a decision (pilot size, launch date, year-one cost, year-one budget), value in decisions_current.amount or on_date. kind daily: reported per day in standups (active dealers, conversations, guardrail interventions, support escalations), values in daily_metrics. Use this for how many, when and how much questions.';
COMMENT ON COLUMN kb.measures.kind IS 'plan (set by a decision) or daily (reported per day, see daily_metrics).';
COMMENT ON COLUMN kb.measures.measure IS 'Measure name, e.g. pilot_dealers, launch_date, year_one_cost, year_one_budget, daily_active_dealers, guardrail_interventions.';
COMMENT ON COLUMN kb.measures.unit IS 'count, usd, date, percent, hours or days.';
COMMENT ON COLUMN kb.measures.description IS 'What the measure means.';

COMMENT ON TABLE kb.projects IS 'Projects the meetings and facts belong to, e.g. Service.AI. Filter on project name for questions about a project.';
COMMENT ON COLUMN kb.projects.project_id IS 'Project id, e.g. PR1.';
COMMENT ON COLUMN kb.projects.name IS 'Project name, e.g. Service.AI.';
COMMENT ON COLUMN kb.projects.aliases IS 'Other names for the project.';
COMMENT ON COLUMN kb.projects.teams_channel IS 'Teams channel whose meetings belong to this project, if any.';

COMMENT ON TABLE kb.meetings IS 'Meetings (leadership meetings and engineering standups), one per transcript. Every decision, action item, risk and change was said in one meeting. Use title and held_on for display and held_on to order events in time.';
COMMENT ON COLUMN kb.meetings.meeting_id IS 'Meeting id, e.g. M4.';
COMMENT ON COLUMN kb.meetings.title IS 'Meeting title, e.g. Service.AI approval and plan.';
COMMENT ON COLUMN kb.meetings.held_on IS 'Date the meeting was held.';
COMMENT ON COLUMN kb.meetings.teams_channel IS 'Teams channel the meeting was held in, if any.';
COMMENT ON COLUMN kb.meetings.project_id IS 'Project the meeting is about. Joins kb.projects.project_id.';
COMMENT ON COLUMN kb.meetings.classification IS 'Lowest level among the attendees. Informational. Joins kb.levels.level.';

COMMENT ON TABLE kb.attendance IS 'Who attended which meeting (from the invite). One row per person per meeting.';
COMMENT ON COLUMN kb.attendance.meeting_id IS 'The meeting. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.attendance.person_id IS 'The attendee. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.attendance.role IS 'chair or attendee.';
COMMENT ON COLUMN kb.attendance.level IS 'The attendee''s level. Joins kb.levels.level.';

COMMENT ON TABLE kb.runs IS 'Extraction runs: which script and model produced a set of rows. Technical provenance, rarely needed for business questions.';
COMMENT ON COLUMN kb.runs.run_id IS 'Run id, e.g. demo.';
COMMENT ON COLUMN kb.runs.kind IS 'llm_extracted or fixture.';
COMMENT ON COLUMN kb.runs.generator IS 'Script that produced the run.';
COMMENT ON COLUMN kb.runs.model_id IS 'Model used, if any.';
COMMENT ON COLUMN kb.runs.prompt_sha IS 'Hash of the prompt template.';
COMMENT ON COLUMN kb.runs.git_commit IS 'Git commit of the code that ran.';
COMMENT ON COLUMN kb.runs.started_at IS 'When the run started.';

-- Facts, current state -----------------------------------------------------------------------------
COMMENT ON VIEW kb.decisions_current IS 'Every decision or proposal from the meetings, with its first and current status. One row per decision, each about one subject. Rows with is_current = true still stand; the others were approved into, replaced by or withdrawn in a later meeting. For history use decision_changes, fact_relations and decision_threads.';
COMMENT ON COLUMN kb.decisions_current.decision_id IS 'Decision id, e.g. D4-DE2 (document D4, decision 2).';
COMMENT ON COLUMN kb.decisions_current.meeting_id IS 'Meeting where it was first said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.decisions_current.project_id IS 'Project it belongs to. Joins kb.projects.project_id.';
COMMENT ON COLUMN kb.decisions_current.summary IS 'The decision in plain words, including any numbers, dates and dollar amounts. Show this to describe a decision.';
COMMENT ON COLUMN kb.decisions_current.proposed_by IS 'Person who proposed it, if a proposal. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.decisions_current.measure IS 'The quantity this decision sets, if any (e.g. pilot_dealers). Joins kb.measures.measure. For "how many dealers" filter measure = ''pilot_dealers'' AND is_current and read amount.';
COMMENT ON COLUMN kb.decisions_current.amount IS 'The value this decision sets for its measure (a count, dollars, percent or days). Read it directly; never sum or count rows to get it.';
COMMENT ON COLUMN kb.decisions_current.on_date IS 'The date this decision sets, for date measures such as launch_date.';
COMMENT ON COLUMN kb.decisions_current.status IS 'Status today: proposed (an idea), decided, approved (a proposal a later decision approved), superseded (replaced by a later decision), withdrawn or deferred.';
COMMENT ON COLUMN kb.decisions_current.is_current IS 'True when the decision still stands (proposed, decided or deferred). Filter on this for "what is the plan now".';
COMMENT ON COLUMN kb.decisions_current.status_changed_in IS 'Meeting where the status last changed, if it changed. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.decisions_current.initial_status IS 'Status when first recorded: proposed or decided.';

COMMENT ON VIEW kb.action_items_current IS 'Every action item (task) from the meetings, with its owner, status and due date today. One row per task.';
COMMENT ON COLUMN kb.action_items_current.action_id IS 'Action item id, e.g. D4-A1.';
COMMENT ON COLUMN kb.action_items_current.meeting_id IS 'Meeting where it was assigned. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.action_items_current.project_id IS 'Project it belongs to. Joins kb.projects.project_id.';
COMMENT ON COLUMN kb.action_items_current.owner_id IS 'Person responsible today (after any reassignment). Joins kb.people.person_id.';
COMMENT ON COLUMN kb.action_items_current.task IS 'The task in plain words. Show this to describe an action item.';
COMMENT ON COLUMN kb.action_items_current.status IS 'Status today: open, done, dropped or superseded.';
COMMENT ON COLUMN kb.action_items_current.is_current IS 'True while the task is open.';
COMMENT ON COLUMN kb.action_items_current.due IS 'Due date today (after any moves).';
COMMENT ON COLUMN kb.action_items_current.status_changed_in IS 'Meeting where the status last changed, if it changed. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.action_items_current.initial_owner_id IS 'Person the task was first assigned to. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.action_items_current.initial_due IS 'Due date when the task was first assigned.';

COMMENT ON VIEW kb.risks_current IS 'Every risk raised in the meetings, with severity, mitigation and status today. One row per risk.';
COMMENT ON COLUMN kb.risks_current.risk_id IS 'Risk id, e.g. D3-R1.';
COMMENT ON COLUMN kb.risks_current.meeting_id IS 'Meeting where it was raised. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.risks_current.project_id IS 'Project it belongs to. Joins kb.projects.project_id.';
COMMENT ON COLUMN kb.risks_current.raised_by IS 'Person who raised it. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.risks_current.description IS 'The risk in plain words.';
COMMENT ON COLUMN kb.risks_current.severity IS 'low, medium or high.';
COMMENT ON COLUMN kb.risks_current.mitigation IS 'How the risk will be handled, if stated.';
COMMENT ON COLUMN kb.risks_current.status IS 'Status today: open or closed.';
COMMENT ON COLUMN kb.risks_current.is_current IS 'True while the risk is open.';

-- History ------------------------------------------------------------------------------------------
COMMENT ON VIEW kb.decision_changes IS 'History of decision status changes: each row is a later meeting changing a decision. Use for what changed and when.';
COMMENT ON COLUMN kb.decision_changes.event_id IS 'Change id; higher is later within a meeting.';
COMMENT ON COLUMN kb.decision_changes.decision_id IS 'The decision that changed. Joins kb.decisions_current.decision_id.';
COMMENT ON COLUMN kb.decision_changes.verb IS 'What the later meeting did: approves, replaces, rejects or defers.';
COMMENT ON COLUMN kb.decision_changes.new_status IS 'Status after the change: approved, superseded, withdrawn or deferred.';
COMMENT ON COLUMN kb.decision_changes.meeting_id IS 'Meeting where the change was said (use its held_on as the date). Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.decision_changes.provenance IS 'auto_rule (applied automatically) or reviewer (a person approved it).';

COMMENT ON VIEW kb.action_item_changes IS 'History of action item changes: a later meeting completing, dropping or replacing a task, moving its due date, or reassigning it.';
COMMENT ON COLUMN kb.action_item_changes.event_id IS 'Change id; higher is later within a meeting.';
COMMENT ON COLUMN kb.action_item_changes.action_id IS 'The task that changed. Joins kb.action_items_current.action_id.';
COMMENT ON COLUMN kb.action_item_changes.verb IS 'completes, rejects, replaces, reschedules or reassigns.';
COMMENT ON COLUMN kb.action_item_changes.change IS 'What changed: status, due or owner.';
COMMENT ON COLUMN kb.action_item_changes.new_value IS 'New status (done, dropped, superseded), new due date (YYYY-MM-DD) or new owner (person id).';
COMMENT ON COLUMN kb.action_item_changes.meeting_id IS 'Meeting where the change was said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.action_item_changes.provenance IS 'auto_rule or reviewer.';

COMMENT ON VIEW kb.risk_changes IS 'History of risk status changes: a later meeting closing a risk.';
COMMENT ON COLUMN kb.risk_changes.event_id IS 'Change id; higher is later within a meeting.';
COMMENT ON COLUMN kb.risk_changes.risk_id IS 'The risk that changed. Joins kb.risks_current.risk_id.';
COMMENT ON COLUMN kb.risk_changes.verb IS 'resolves.';
COMMENT ON COLUMN kb.risk_changes.new_status IS 'Status after the change: closed.';
COMMENT ON COLUMN kb.risk_changes.meeting_id IS 'Meeting where the change was said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.risk_changes.provenance IS 'auto_rule or reviewer.';

COMMENT ON VIEW kb.fact_relations IS 'Edges between facts across meetings. from_id is the later fact, to_id the earlier one. relation: approves (a proposal became this decision), replaces (this changes the earlier one), reaffirms, rejects, defers, continues (a task carries earlier work forward), resolves (closes a risk). Join from_id and to_id to decisions_current.decision_id to show the earlier and later wording side by side.';
COMMENT ON COLUMN kb.fact_relations.link_id IS 'Link id.';
COMMENT ON COLUMN kb.fact_relations.from_kind IS 'Kind of the later fact: decision, action_item or risk.';
COMMENT ON COLUMN kb.fact_relations.from_id IS 'The later fact (a decision_id, action_id or risk_id, per from_kind).';
COMMENT ON COLUMN kb.fact_relations.relation IS 'approves, replaces, reaffirms, rejects, defers, continues or resolves.';
COMMENT ON COLUMN kb.fact_relations.to_kind IS 'Kind of the earlier fact: decision, action_item or risk.';
COMMENT ON COLUMN kb.fact_relations.to_id IS 'The earlier fact (a decision_id, action_id or risk_id, per to_kind).';
COMMENT ON COLUMN kb.fact_relations.meeting_id IS 'Meeting where the link was said. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.fact_relations.provenance IS 'auto_rule or reviewer.';

COMMENT ON VIEW kb.decision_threads IS 'Versions of one decision over time. Decisions with the same thread_id are the same subject (for example pilot size): the first proposal, its approval, and later replacements. Order a thread by the held_on of each decision''s meeting.';
COMMENT ON COLUMN kb.decision_threads.decision_id IS 'A decision in the thread. Joins kb.decisions_current.decision_id.';
COMMENT ON COLUMN kb.decision_threads.thread_id IS 'The earliest decision in the thread (a decision_id).';
COMMENT ON COLUMN kb.decision_threads.steps_from_start IS 'How many approves/replaces steps this decision is from the start of the thread.';

-- Daily numbers -----------------------------------------------------------------------------------
COMMENT ON TABLE kb.metric_readings IS 'Every daily number reported in a standup, including ones later corrected. For charts and trends use daily_metrics instead, which keeps the latest report per day.';
COMMENT ON COLUMN kb.metric_readings.reading_id IS 'Reading id, e.g. D8-M1.';
COMMENT ON COLUMN kb.metric_readings.meeting_id IS 'Meeting where it was reported. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.metric_readings.project_id IS 'Project. Joins kb.projects.project_id.';
COMMENT ON COLUMN kb.metric_readings.measure IS 'Which number. Joins kb.measures.measure.';
COMMENT ON COLUMN kb.metric_readings.for_date IS 'The day the number is about (usually the day before the standup).';
COMMENT ON COLUMN kb.metric_readings.value IS 'The number reported.';
COMMENT ON COLUMN kb.metric_readings.breakdown IS 'Empty for the day''s total; otherwise one part of the total, such as a guardrail reason.';
COMMENT ON COLUMN kb.metric_readings.reported_by IS 'Person who reported it. Joins kb.people.person_id.';

COMMENT ON VIEW kb.daily_metrics IS 'Daily Service.AI usage numbers from the engineering standups, one row per measure, day and breakdown, latest report only (corrections applied). Use for trends and charts over for_date: dealers active per day, conversations, guardrail interventions, support escalations. For a daily total filter is_total = true; never sum the breakdown rows together with the total.';
COMMENT ON COLUMN kb.daily_metrics.reading_id IS 'The reading this row comes from. Joins kb.metric_readings.reading_id.';
COMMENT ON COLUMN kb.daily_metrics.project_id IS 'Project. Joins kb.projects.project_id.';
COMMENT ON COLUMN kb.daily_metrics.measure IS 'Which number: daily_active_dealers, daily_conversations, guardrail_interventions or support_escalations. Joins kb.measures.measure.';
COMMENT ON COLUMN kb.daily_metrics.for_date IS 'The day the number is about. Use as the x axis of a trend.';
COMMENT ON COLUMN kb.daily_metrics.value IS 'The number for that day (after any correction).';
COMMENT ON COLUMN kb.daily_metrics.breakdown IS 'Empty for the total; otherwise one part of the total, such as the guardrail reason (violence filter, denied topic, sensitive information, prompt attack, grounding check).';
COMMENT ON COLUMN kb.daily_metrics.is_total IS 'True for the day''s total, false for a breakdown row.';
COMMENT ON COLUMN kb.daily_metrics.reported_by IS 'Person who reported it. Joins kb.people.person_id.';
COMMENT ON COLUMN kb.daily_metrics.meeting_id IS 'Standup where this value was reported. Joins kb.meetings.meeting_id.';
COMMENT ON COLUMN kb.daily_metrics.corrected IS 'True when an earlier standup reported a different value for the same day.';
