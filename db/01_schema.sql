-- Tables. Run as postgres in database `leadership`. Idempotent (CREATE ... IF NOT EXISTS).
-- Access is decided in 02_access.sql by who was in each meeting (reporting model), not by a stamp on
-- each row. The only level stored on a meeting is informational: the lowest attendee's level.
--
-- Never-erase rule: fact rows are inserted once and never updated. Later meetings change a fact by
-- adding a row to kb.fact_events (status, due date, owner) or kb.fact_links (an edge between two facts),
-- each citing the meeting and the quote. A wrong change is undone by marking it revoked (revoked_at,
-- revoked_by), never by deleting it. Views in 02_access.sql compute the current state.

SET client_min_messages = warning;

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE SCHEMA IF NOT EXISTS kb AUTHORIZATION kb_owner;
CREATE SCHEMA IF NOT EXISTS review AUTHORIZATION kb_owner;
CREATE SCHEMA IF NOT EXISTS kb_private AUTHORIZATION kb_owner;
SET ROLE kb_owner;

-- Levels. Ordered for display only; no level sees another level's meetings unless someone at it attended.
-- engineer: the Service.AI engineering team. Its standups are seen only by engineers, and engineers see
-- no leadership meeting, because no one at the other's level attends.
CREATE TABLE IF NOT EXISTS kb.levels (
    level text PRIMARY KEY,
    rank  int  NOT NULL UNIQUE
);
INSERT INTO kb.levels VALUES ('engineer', 0), ('director', 1), ('senior_director', 2), ('vp', 3), ('ceo', 4)
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS kb.people (
    person_id text PRIMARY KEY,
    name      text NOT NULL,
    title     text NOT NULL,
    level     text NOT NULL REFERENCES kb.levels,
    aliases   text[] NOT NULL DEFAULT '{}'
);

-- Projects. A transcript is matched to a project by its Teams channel first, then by name similarity
-- (pg_trgm) against name and aliases; an unmatched name creates a project (poc/ingest.py).
CREATE TABLE IF NOT EXISTS kb.projects (
    project_id    text PRIMARY KEY,
    name          text NOT NULL UNIQUE,
    aliases       text[] NOT NULL DEFAULT '{}',
    teams_channel text UNIQUE                    -- the channel whose meetings belong to this project
);
CREATE INDEX IF NOT EXISTS projects_name_trgm ON kb.projects USING gin (name gin_trgm_ops);

CREATE TABLE IF NOT EXISTS kb.meetings (
    meeting_id     text PRIMARY KEY,
    title          text NOT NULL,
    held_on        date NOT NULL,
    teams_channel  text,                          -- from the transcript header
    project_id     text NOT NULL REFERENCES kb.projects,
    classification text NOT NULL REFERENCES kb.levels  -- lowest attendee level; informational, not used for access
);

CREATE TABLE IF NOT EXISTS kb.attendance (
    meeting_id text NOT NULL REFERENCES kb.meetings,
    person_id  text NOT NULL REFERENCES kb.people,
    role       text NOT NULL DEFAULT 'attendee' CHECK (role IN ('chair', 'attendee')),
    level      text NOT NULL REFERENCES kb.levels,   -- the person's level on the meeting date
    PRIMARY KEY (meeting_id, person_id)
);
CREATE INDEX IF NOT EXISTS attendance_person_idx ON kb.attendance (person_id, meeting_id);
CREATE INDEX IF NOT EXISTS attendance_level_idx ON kb.attendance (meeting_id, level);

-- One row per transcript, stored whole. Quotes point into `body` by character offsets.
CREATE TABLE IF NOT EXISTS kb.documents (
    doc_id      text PRIMARY KEY,
    meeting_id  text NOT NULL UNIQUE REFERENCES kb.meetings,
    title       text NOT NULL,
    doc_type    text NOT NULL CHECK (doc_type = 'transcript'),
    held_on     date NOT NULL,
    body        text NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT now()
);

-- Search units. Cut at speaker-turn boundaries, one turn of overlap.
CREATE TABLE IF NOT EXISTS kb.chunks (
    chunk_id      text PRIMARY KEY,
    doc_id        text NOT NULL REFERENCES kb.documents,
    meeting_id    text NOT NULL REFERENCES kb.meetings,
    ordinal       int  NOT NULL,
    char_start    int  NOT NULL,
    char_end      int  NOT NULL CHECK (char_end > char_start),
    segment_title text,
    body          text NOT NULL,
    tsv           tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(segment_title, '') || ' ' || body)) STORED,
    UNIQUE (doc_id, ordinal)
);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON kb.chunks USING gin (tsv);

-- Provenance of every generated row:
--   llm_extracted  a new fact written by poc/extract.py after the quote gate
--   auto_rule      a change to an earlier fact, applied without review (no vague or conflict flag)
--   reviewer       a change a person approved in the review page
--   fixture        hand-entered test data (tests only)
CREATE TABLE IF NOT EXISTS kb.runs (
    run_id     text PRIMARY KEY,
    kind       text NOT NULL CHECK (kind IN ('llm_extracted', 'fixture')),
    generator  text NOT NULL,
    model_id   text,
    prompt_sha text,
    git_commit text,
    started_at timestamptz NOT NULL DEFAULT now()
);

-- Measures: the quantities people ask about.
--   plan   set by a decision ("how many dealers", "when is launch", "what is the budget"); the decision
--          stores the value in columns, so the answer is a query, not text parsing.
--   daily  reported for one day in a standup ("dealers active yesterday"); stored in kb.metric_readings.
CREATE TABLE IF NOT EXISTS kb.measures (
    measure     text PRIMARY KEY,
    kind        text NOT NULL CHECK (kind IN ('plan', 'daily')),
    unit        text NOT NULL CHECK (unit IN ('count', 'usd', 'date', 'percent', 'hours', 'days')),
    description text NOT NULL
);
INSERT INTO kb.measures VALUES
    ('pilot_dealers',          'plan',  'count',   'Number of dealers in the pilot'),
    ('launch_date',            'plan',  'date',    'Date the pilot goes live at dealers (delivery deadline)'),
    ('year_one_cost',          'plan',  'usd',     'Projected or estimated year-one cost'),
    ('year_one_budget',        'plan',  'usd',     'Year-one funding approved for the project'),
    ('diagnosis_speedup',      'plan',  'percent', 'Target reduction in diagnosis time'),
    ('warranty_savings',       'plan',  'usd',     'Target warranty savings per year'),
    ('roi_checkpoint_days',    'plan',  'days',    'Days after launch before the ROI checkpoint'),
    ('daily_active_dealers',   'daily', 'count',   'Dealers whose technicians used Service.AI that day'),
    ('daily_conversations',    'daily', 'count',   'Technician conversations with Service.AI that day'),
    ('guardrail_interventions','daily', 'count',   'Answers blocked or changed by AWS Bedrock Guardrails that day'),
    ('support_escalations',    'daily', 'count',   'Conversations handed to the technical support desk that day')
ON CONFLICT DO NOTHING;

-- Facts. Each states one subject. embedding = Cohere embed v4 (1024) of the summary/task/description,
-- written at ingest; extraction uses it to find which earlier fact a new meeting refers to.
-- quote = substring(documents.body from quote_start+1 for quote_end-quote_start); checked at ingest.
CREATE TABLE IF NOT EXISTS kb.decisions (
    decision_id    text PRIMARY KEY,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    project_id     text NOT NULL REFERENCES kb.projects,
    summary        text NOT NULL,
    initial_status text NOT NULL CHECK (initial_status IN ('proposed', 'decided')),
    proposed_by    text REFERENCES kb.people,
    measure        text REFERENCES kb.measures,    -- set when the decision fixes one of kb.measures
    amount         numeric,                        -- the value, for count/usd/percent/hours/days measures
    on_date        date,                           -- the value, for date measures
    CHECK (measure IS NULL OR (amount IS NULL) <> (on_date IS NULL)),
    doc_id         text NOT NULL REFERENCES kb.documents,
    quote_start    int  NOT NULL,
    quote_end      int  NOT NULL,
    quote          text NOT NULL,
    embedding      vector(1024),
    run_id         text NOT NULL REFERENCES kb.runs,
    provenance     text NOT NULL CHECK (provenance IN ('llm_extracted', 'fixture'))
);

CREATE TABLE IF NOT EXISTS kb.action_items (
    action_id   text PRIMARY KEY,
    meeting_id  text NOT NULL REFERENCES kb.meetings,
    project_id  text NOT NULL REFERENCES kb.projects,
    owner_id    text NOT NULL REFERENCES kb.people,
    task        text NOT NULL,
    initial_due date NOT NULL,
    doc_id      text NOT NULL REFERENCES kb.documents,
    quote_start int  NOT NULL,
    quote_end   int  NOT NULL,
    quote       text NOT NULL,
    embedding   vector(1024),
    run_id      text NOT NULL REFERENCES kb.runs,
    provenance  text NOT NULL CHECK (provenance IN ('llm_extracted', 'fixture'))
);

CREATE TABLE IF NOT EXISTS kb.risks (
    risk_id     text PRIMARY KEY,
    meeting_id  text NOT NULL REFERENCES kb.meetings,
    project_id  text NOT NULL REFERENCES kb.projects,
    raised_by   text REFERENCES kb.people,
    description text NOT NULL,
    severity    text NOT NULL CHECK (severity IN ('low', 'medium', 'high')),
    mitigation  text,
    doc_id      text NOT NULL REFERENCES kb.documents,
    quote_start int  NOT NULL,
    quote_end   int  NOT NULL,
    quote       text NOT NULL,
    embedding   vector(1024),
    run_id      text NOT NULL REFERENCES kb.runs,
    provenance  text NOT NULL CHECK (provenance IN ('llm_extracted', 'fixture'))
);

-- Daily numbers reported in a meeting (standups): one row per measure, day and breakdown.
-- breakdown NULL is the day's total; a breakdown (e.g. a guardrail reason) is one part of that total.
-- A later report for the same measure, day and breakdown is a correction; kb.daily_metrics keeps the latest.
CREATE TABLE IF NOT EXISTS kb.metric_readings (
    reading_id  text PRIMARY KEY,
    meeting_id  text NOT NULL REFERENCES kb.meetings,
    project_id  text NOT NULL REFERENCES kb.projects,
    measure     text NOT NULL REFERENCES kb.measures,
    for_date    date NOT NULL,                  -- the day the number is about (usually the day before)
    value       numeric NOT NULL,
    breakdown   text,                           -- NULL = total for the day
    reported_by text REFERENCES kb.people,
    doc_id      text NOT NULL REFERENCES kb.documents,
    quote_start int  NOT NULL,
    quote_end   int  NOT NULL,
    quote       text NOT NULL,
    run_id      text NOT NULL REFERENCES kb.runs,
    provenance  text NOT NULL CHECK (provenance IN ('llm_extracted', 'fixture'))
);
CREATE INDEX IF NOT EXISTS metric_readings_day_idx ON kb.metric_readings (project_id, measure, for_date);

-- A change to an existing fact, said in a later meeting. Written by the verbs in poc/extract.py:
--   change  applies to     new_value                                         verb
--   status  decisions      approved | superseded | withdrawn | deferred      approves, replaces, rejects, defers
--   status  action_items   done | dropped | superseded                       completes, rejects, replaces
--   status  risks          closed                                            resolves
--   due     action_items   YYYY-MM-DD                                        reschedules
--   owner   action_items   person_id                                         reassigns
CREATE TABLE IF NOT EXISTS kb.fact_events (
    event_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fact_kind   text NOT NULL CHECK (fact_kind IN ('decision', 'action_item', 'risk')),
    fact_id     text NOT NULL,
    change      text NOT NULL CHECK (change IN ('status', 'due', 'owner')),
    new_value   text NOT NULL,
    verb        text NOT NULL,
    meeting_id  text NOT NULL REFERENCES kb.meetings,
    doc_id      text NOT NULL REFERENCES kb.documents,
    quote_start int  NOT NULL,
    quote_end   int  NOT NULL,
    quote       text NOT NULL,
    run_id      text NOT NULL REFERENCES kb.runs,
    provenance  text NOT NULL CHECK (provenance IN ('auto_rule', 'reviewer', 'fixture')),
    review_id   bigint,                       -- the card that recorded it (auto or reviewed)
    recorded_at timestamptz NOT NULL DEFAULT now(),
    revoked_at  timestamptz,                  -- set once, by an undo; the row is then ignored
    revoked_by  text
);
CREATE INDEX IF NOT EXISTS fact_events_fact_idx ON kb.fact_events (fact_kind, fact_id);

-- Edges between facts across meetings. from = the later fact, to = the earlier one.
--   approves   a decision turns an earlier proposal into a decision
--   replaces   a later decision or task changes the content of an earlier one
--   reaffirms  restates an earlier fact unchanged
--   rejects    turns down an earlier proposal or reverses a decision (edge only when a new fact says so)
--   defers     postpones an earlier decision (edge only when a new fact says so)
--   continues  a new task carries earlier work forward
--   resolves   a new fact closes an earlier risk
CREATE TABLE IF NOT EXISTS kb.fact_links (
    link_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    from_kind   text NOT NULL CHECK (from_kind IN ('decision', 'action_item', 'risk')),
    from_id     text NOT NULL,
    relation    text NOT NULL CHECK (relation IN ('approves', 'replaces', 'reaffirms', 'rejects', 'defers',
                                                  'continues', 'resolves')),
    to_kind     text NOT NULL CHECK (to_kind IN ('decision', 'action_item', 'risk')),
    to_id       text NOT NULL,
    meeting_id  text NOT NULL REFERENCES kb.meetings,
    doc_id      text NOT NULL REFERENCES kb.documents,
    quote_start int  NOT NULL,
    quote_end   int  NOT NULL,
    quote       text NOT NULL,
    run_id      text NOT NULL REFERENCES kb.runs,
    provenance  text NOT NULL CHECK (provenance IN ('auto_rule', 'reviewer', 'fixture')),
    review_id   bigint,
    revoked_at  timestamptz,
    revoked_by  text,
    UNIQUE (from_kind, from_id, relation, to_kind, to_id)
);
CREATE INDEX IF NOT EXISTS fact_links_to_idx ON kb.fact_links (to_kind, to_id);

-- Review cards: one per change a meeting makes to one earlier fact.
--   auto_approved  written at once with provenance auto_rule; shown in the audit tab, can be undone
--   pending        flagged (vague or conflict); nothing is written until a person approves
CREATE TABLE IF NOT EXISTS review.runs (
    run_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    doc_id     text NOT NULL,
    started_at timestamptz NOT NULL DEFAULT now(),
    model_id   text NOT NULL,
    state      text NOT NULL DEFAULT 'awaiting_review' CHECK (state IN ('awaiting_review', 'applied'))
);

CREATE TABLE IF NOT EXISTS review.cards (
    review_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id         bigint NOT NULL REFERENCES review.runs,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    target_kind    text NOT NULL CHECK (target_kind IN ('decision', 'action_item', 'risk')),
    target_id      text NOT NULL,             -- the earlier fact; the card is visible to whoever sees it and the meeting
    verb           text NOT NULL,
    headline       text NOT NULL,             -- plain sentence for the reviewer, no ids
    new_quote      text NOT NULL,
    old_quote      text,
    old_meeting_id text REFERENCES kb.meetings,
    flags          text[] NOT NULL DEFAULT '{}',  -- why it needs a person: vague, closed_target, changed_later, ...
    operation      jsonb NOT NULL,            -- the rows it writes
    state          text NOT NULL DEFAULT 'pending'
                   CHECK (state IN ('pending', 'auto_approved', 'approved', 'kept_separate', 'rejected')),
    reviewer       text,
    note           text,
    decided_at     timestamptz,
    applied_at     timestamptz,               -- set by ingest_writer once the change is written
    undone_at      timestamptz,               -- set by review.undo_card
    undone_by      text
);

-- Who each login is. Not readable by any login; only the access functions read it.
CREATE TABLE IF NOT EXISTS kb_private.principals (
    login_role text PRIMARY KEY,
    person_id  text REFERENCES kb.people,
    level      text NOT NULL REFERENCES kb.levels
);

RESET ROLE;
