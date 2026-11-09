-- Tables. Run as postgres in database `leadership`. Idempotent (CREATE ... IF NOT EXISTS).
-- Library-card picture: a table is a binder, a row is a page, a foreign key is a "see page X" note.
-- Every page carries a `classification` stamp; 02_access.sql decides who can read which stamp.
--
-- Never-erase rule: fact rows are inserted once and never updated. Later meetings change a fact
-- (decided, revised, scrapped, done, due date moved) by adding a row to kb.fact_events, which cites
-- the meeting and quote where the change was said. Views in 02_access.sql compute current state.

SET client_min_messages = warning;

CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS kb AUTHORIZATION kb_owner;
CREATE SCHEMA IF NOT EXISTS review AUTHORIZATION kb_owner;
CREATE SCHEMA IF NOT EXISTS kb_private AUTHORIZATION kb_owner;
SET ROLE kb_owner;

-- Clearance levels, strictly nested.
CREATE TABLE IF NOT EXISTS kb.levels (
    level text PRIMARY KEY,
    rank  int  NOT NULL UNIQUE
);
INSERT INTO kb.levels VALUES ('director', 0), ('senior_director', 1), ('vp', 2), ('ceo', 3)
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS kb.people (
    person_id text PRIMARY KEY,
    name      text NOT NULL,
    title     text NOT NULL,
    level     text NOT NULL REFERENCES kb.levels,
    aliases   text[] NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS kb.meetings (
    meeting_id     text PRIMARY KEY,
    title          text NOT NULL,
    held_on        date NOT NULL,
    project        text NOT NULL,             -- from the transcript header, e.g. Service.AI
    classification text NOT NULL REFERENCES kb.levels
);

CREATE TABLE IF NOT EXISTS kb.attendance (
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    person_id      text NOT NULL REFERENCES kb.people,
    role           text NOT NULL DEFAULT 'attendee' CHECK (role IN ('chair', 'attendee')),
    classification text NOT NULL REFERENCES kb.levels,
    PRIMARY KEY (meeting_id, person_id)
);

-- One row per transcript, stored whole. Quotes point into `body` by character offsets.
CREATE TABLE IF NOT EXISTS kb.documents (
    doc_id         text PRIMARY KEY,
    meeting_id     text NOT NULL UNIQUE REFERENCES kb.meetings,
    title          text NOT NULL,
    doc_type       text NOT NULL CHECK (doc_type = 'transcript'),
    held_on        date NOT NULL,
    classification text NOT NULL REFERENCES kb.levels,
    body           text NOT NULL,
    ingested_at    timestamptz NOT NULL DEFAULT now()
);

-- Search units only. Cut at speaker-turn boundaries, one turn of overlap, so a cited passage can
-- always be widened back to the full exchange via (char_start, char_end) on the document.
CREATE TABLE IF NOT EXISTS kb.chunks (
    chunk_id       text PRIMARY KEY,
    doc_id         text NOT NULL REFERENCES kb.documents,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    ordinal        int  NOT NULL,
    char_start     int  NOT NULL,
    char_end       int  NOT NULL CHECK (char_end > char_start),
    segment_title  text,                       -- LLM-proposed topic segment title
    body           text NOT NULL,
    classification text NOT NULL REFERENCES kb.levels,
    tsv            tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(segment_title, '') || ' ' || body)) STORED,
    embedding      vector(1024),               -- Bedrock embedding, filled by the indexer
    UNIQUE (doc_id, ordinal)
);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON kb.chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON kb.chunks USING hnsw (embedding vector_cosine_ops);

-- Provenance. Every generated row points at the run that produced it, and says what kind of source it is:
--   llm_extracted   written by poc/extract.py (Claude on Bedrock) after the quote gate
--   reviewer        a change approved by a person in the review queue
--   fixture         hand-entered test data (tests only, never in the demo database)
-- Auto-Ontology output never lands in kb.*; it lives in Auto-Ontology's own database and in
-- ontology/generated/ with its own provenance header (see PROVENANCE.md).
CREATE TABLE IF NOT EXISTS kb.runs (
    run_id       text PRIMARY KEY,               -- e.g. ext-20261106T1230-D2
    kind         text NOT NULL CHECK (kind IN ('llm_extracted', 'reviewer', 'fixture')),
    generator    text NOT NULL,                  -- script name
    model_id     text,                           -- Bedrock inference profile, if any
    prompt_sha   text,                           -- hash of the prompt template
    git_commit   text,
    started_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS kb.topics (
    topic_id       text PRIMARY KEY,
    name           text NOT NULL,
    aliases        text[] NOT NULL DEFAULT '{}',
    classification text NOT NULL REFERENCES kb.levels,
    run_id         text NOT NULL REFERENCES kb.runs,
    provenance     text NOT NULL CHECK (provenance IN ('llm_extracted', 'reviewer', 'fixture'))
);

-- Columns shared by every fact: where it was said and how it is stamped.
-- quote = substring(documents.body from quote_start+1 for quote_end-quote_start); checked at ingest.

CREATE TABLE IF NOT EXISTS kb.decisions (
    decision_id    text PRIMARY KEY,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    topic_id       text NOT NULL REFERENCES kb.topics,
    summary        text NOT NULL,
    initial_status text NOT NULL CHECK (initial_status IN ('proposed', 'decided')),
    proposed_by    text REFERENCES kb.people,
    doc_id         text NOT NULL REFERENCES kb.documents,
    quote_start    int  NOT NULL,
    quote_end      int  NOT NULL,
    quote          text NOT NULL,
    classification text NOT NULL REFERENCES kb.levels,
    run_id         text NOT NULL REFERENCES kb.runs,
    provenance     text NOT NULL CHECK (provenance IN ('llm_extracted', 'reviewer', 'fixture'))
);

CREATE TABLE IF NOT EXISTS kb.action_items (
    action_id      text PRIMARY KEY,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    topic_id       text NOT NULL REFERENCES kb.topics,
    owner_id       text NOT NULL REFERENCES kb.people,
    task           text NOT NULL,
    initial_due    date NOT NULL,
    doc_id         text NOT NULL REFERENCES kb.documents,
    quote_start    int  NOT NULL,
    quote_end      int  NOT NULL,
    quote          text NOT NULL,
    classification text NOT NULL REFERENCES kb.levels,
    run_id         text NOT NULL REFERENCES kb.runs,
    provenance     text NOT NULL CHECK (provenance IN ('llm_extracted', 'reviewer', 'fixture'))
);

CREATE TABLE IF NOT EXISTS kb.risks (
    risk_id        text PRIMARY KEY,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    topic_id       text NOT NULL REFERENCES kb.topics,
    raised_by      text REFERENCES kb.people,
    description    text NOT NULL,
    severity       text NOT NULL CHECK (severity IN ('low', 'medium', 'high')),
    mitigation     text,
    doc_id         text NOT NULL REFERENCES kb.documents,
    quote_start    int  NOT NULL,
    quote_end      int  NOT NULL,
    quote          text NOT NULL,
    classification text NOT NULL REFERENCES kb.levels,
    run_id         text NOT NULL REFERENCES kb.runs,
    provenance     text NOT NULL CHECK (provenance IN ('llm_extracted', 'reviewer', 'fixture'))
);

-- A change to an existing fact, said in a later meeting. The only way facts change.
--   change          applies to       new_value
--   status          decisions        proposed | decided | revised | scrapped
--   status          action_items     open | done | dropped
--   status          risks            open | closed
--   due             action_items     YYYY-MM-DD
-- `classification` = strictest of (source document, the fact itself, any related fact).
CREATE TABLE IF NOT EXISTS kb.fact_events (
    event_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fact_kind      text NOT NULL CHECK (fact_kind IN ('decision', 'action_item', 'risk')),
    fact_id        text NOT NULL,
    change         text NOT NULL CHECK (change IN ('status', 'due')),
    new_value      text NOT NULL,
    reason         text,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    doc_id         text NOT NULL REFERENCES kb.documents,
    quote_start    int  NOT NULL,
    quote_end      int  NOT NULL,
    quote          text NOT NULL,
    classification text NOT NULL REFERENCES kb.levels,
    run_id         text NOT NULL REFERENCES kb.runs,
    provenance     text NOT NULL CHECK (provenance IN ('llm_extracted', 'reviewer', 'fixture')),
    review_id      bigint,                     -- the approved review card, if one was needed
    recorded_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS fact_events_fact_idx ON kb.fact_events (fact_kind, fact_id, recorded_at);

-- Cross-meeting edges between facts: the graph that tables alone do not record.
--   relation: revises (new decision replaces old), adopts (decision adopts a proposal),
--             confirms (restates an earlier decision), closes (meeting closes an action item),
--             follows_up (action continues earlier work)
CREATE TABLE IF NOT EXISTS kb.fact_links (
    link_id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    from_kind      text NOT NULL CHECK (from_kind IN ('decision', 'action_item', 'risk')),
    from_id        text NOT NULL,
    relation       text NOT NULL CHECK (relation IN ('revises', 'adopts', 'confirms', 'closes', 'follows_up')),
    to_kind        text NOT NULL CHECK (to_kind IN ('decision', 'action_item', 'risk')),
    to_id          text NOT NULL,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    doc_id         text NOT NULL REFERENCES kb.documents,
    quote_start    int  NOT NULL,
    quote_end      int  NOT NULL,
    quote          text NOT NULL,
    classification text NOT NULL REFERENCES kb.levels,
    run_id         text NOT NULL REFERENCES kb.runs,
    provenance     text NOT NULL CHECK (provenance IN ('llm_extracted', 'reviewer', 'fixture')),
    review_id      bigint,
    UNIQUE (from_kind, from_id, relation, to_kind, to_id)
);

-- Human review queue. One card per proposed change to an existing fact.
CREATE TABLE IF NOT EXISTS review.runs (
    run_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    doc_id      text NOT NULL,
    started_at  timestamptz NOT NULL DEFAULT now(),
    model_id    text NOT NULL,
    state       text NOT NULL DEFAULT 'awaiting_review' CHECK (state IN ('awaiting_review', 'applied', 'failed'))
);

CREATE TABLE IF NOT EXISTS review.cards (
    review_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id         bigint NOT NULL REFERENCES review.runs,
    meeting_id     text NOT NULL REFERENCES kb.meetings,
    headline       text NOT NULL,              -- plain sentence for the reviewer, no ids
    new_quote      text NOT NULL,
    old_quote      text,                       -- the earlier statement it changes, if any
    old_meeting_id text REFERENCES kb.meetings,
    operation      jsonb NOT NULL,             -- what will be written if approved
    classification text NOT NULL REFERENCES kb.levels,
    state          text NOT NULL DEFAULT 'pending'
                   CHECK (state IN ('pending', 'approved', 'kept_separate', 'rejected')),
    reviewer       text,
    note           text,
    decided_at     timestamptz,
    applied_at     timestamptz                 -- set by ingest_writer once the approved change is written
);

-- Who each login is. Not readable by any login; only the access functions read it.
CREATE TABLE IF NOT EXISTS kb_private.principals (
    login_role text PRIMARY KEY,
    person_id  text REFERENCES kb.people,
    level      text NOT NULL REFERENCES kb.levels
);

RESET ROLE;
