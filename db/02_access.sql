-- Who can read what. Run as postgres in database `leadership` after 01_schema.sql. Idempotent.
--
-- Reporting model: you see a meeting, and every fact said in it, when
--   you attended it, OR someone at your level attended it.
-- No level sees another's meetings by rank: the CEO does not see a director meeting unless a CEO attended,
-- and engineers' standups (only engineers attend) are invisible to every leader, and the reverse.
-- A change or link said in meeting M about fact F is visible when you can see M AND F (both ends),
-- so "current" moves for a person only when they can see the meeting that changed it.
--
-- Identity is session_user (the login), looked up in kb_private.principals, which no login can read.

SET client_min_messages = warning;
SET ROLE kb_owner;

CREATE OR REPLACE FUNCTION kb.can_see_meeting(p_meeting_id text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM kb_private.principals pr
        JOIN kb.attendance a ON a.meeting_id = p_meeting_id
                            AND (a.person_id = pr.person_id OR a.level = pr.level)
        WHERE pr.login_role = session_user)
$$;

CREATE OR REPLACE FUNCTION kb.can_see_fact(p_kind text, p_id text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog
AS $$
    SELECT coalesce((
        SELECT kb.can_see_meeting(f.meeting_id) FROM (
            SELECT meeting_id FROM kb.decisions    WHERE p_kind = 'decision'    AND decision_id = p_id
            UNION ALL
            SELECT meeting_id FROM kb.action_items WHERE p_kind = 'action_item' AND action_id = p_id
            UNION ALL
            SELECT meeting_id FROM kb.risks        WHERE p_kind = 'risk'        AND risk_id = p_id
        ) f), false)
$$;

-- A project is visible when any of its meetings is.
CREATE OR REPLACE FUNCTION kb.can_see_project(p_project_id text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog
AS $$
    SELECT EXISTS (SELECT 1 FROM kb.meetings m WHERE m.project_id = p_project_id AND kb.can_see_meeting(m.meeting_id))
$$;

CREATE OR REPLACE FUNCTION kb.whoami()
RETURNS TABLE (login_role text, person_id text, level text)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog
AS $$
    SELECT login_role, person_id, level FROM kb_private.principals WHERE login_role = session_user
$$;

REVOKE ALL ON FUNCTION kb.can_see_meeting(text), kb.can_see_fact(text, text), kb.can_see_project(text), kb.whoami()
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION kb.can_see_meeting(text), kb.can_see_fact(text, text), kb.can_see_project(text), kb.whoami()
    TO kb_reader, kb_reviewer, ao_catalog;

-- Row-level security. Tables are owned by kb_owner, so no login (except ingest_writer, BYPASSRLS) skips it.
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['meetings', 'attendance', 'documents', 'chunks', 'decisions', 'action_items', 'risks', 'metric_readings'] LOOP
        EXECUTE format('ALTER TABLE kb.%I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('DROP POLICY IF EXISTS attended_or_level ON kb.%I', t);
        EXECUTE format('CREATE POLICY attended_or_level ON kb.%I FOR SELECT USING (kb.can_see_meeting(meeting_id))', t);
    END LOOP;
END $$;

ALTER TABLE kb.projects ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS any_meeting ON kb.projects;
CREATE POLICY any_meeting ON kb.projects FOR SELECT USING (kb.can_see_project(project_id));

ALTER TABLE kb.fact_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS both_ends ON kb.fact_events;
CREATE POLICY both_ends ON kb.fact_events FOR SELECT
    USING (kb.can_see_meeting(meeting_id) AND kb.can_see_fact(fact_kind, fact_id));

ALTER TABLE kb.fact_links ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS both_ends ON kb.fact_links;
CREATE POLICY both_ends ON kb.fact_links FOR SELECT
    USING (kb.can_see_meeting(meeting_id) AND kb.can_see_fact(from_kind, from_id) AND kb.can_see_fact(to_kind, to_id));

ALTER TABLE review.cards ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS reviewer_reads ON review.cards;
CREATE POLICY reviewer_reads ON review.cards FOR SELECT
    USING (kb.can_see_meeting(meeting_id) AND kb.can_see_fact(target_kind, target_id));
DROP POLICY IF EXISTS reviewer_answers ON review.cards;
CREATE POLICY reviewer_answers ON review.cards FOR UPDATE
    USING (kb.can_see_meeting(meeting_id) AND kb.can_see_fact(target_kind, target_id) AND state = 'pending')
    WITH CHECK (state IN ('approved', 'kept_separate', 'rejected') AND reviewer = session_user);

-- Undo an applied card (auto-approved or approved): marks its rows revoked. Nothing is deleted.
-- Runs as the table owner, after checking that the caller can see the card.
CREATE OR REPLACE FUNCTION review.undo_card(p_review_id bigint, p_note text)
RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM review.cards c
                   WHERE c.review_id = p_review_id AND c.state IN ('auto_approved', 'approved')
                     AND c.applied_at IS NOT NULL AND c.undone_at IS NULL
                     AND kb.can_see_meeting(c.meeting_id) AND kb.can_see_fact(c.target_kind, c.target_id)) THEN
        RETURN false;
    END IF;
    UPDATE kb.fact_events SET revoked_at = now(), revoked_by = session_user
     WHERE review_id = p_review_id AND revoked_at IS NULL;
    UPDATE kb.fact_links SET revoked_at = now(), revoked_by = session_user
     WHERE review_id = p_review_id AND revoked_at IS NULL;
    UPDATE review.cards SET undone_at = now(), undone_by = session_user, note = coalesce(p_note, note)
     WHERE review_id = p_review_id;
    RETURN true;
END $$;
REVOKE ALL ON FUNCTION review.undo_card(bigint, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION review.undo_card(bigint, text) TO kb_reviewer;

-- Current state, computed from the never-erased facts plus their visible, unrevoked change events.
-- security_invoker: the caller's RLS applies to every table inside.
-- is_current: the fact still stands (not approved into, replaced by, or closed by something later you can see).
CREATE OR REPLACE VIEW kb.decisions_current WITH (security_invoker = true) AS
SELECT d.decision_id, d.meeting_id, d.project_id, d.summary, d.proposed_by,
       d.measure, d.amount, d.on_date,
       coalesce(e.new_value, d.initial_status) AS status,
       coalesce(e.new_value, d.initial_status) IN ('proposed', 'decided', 'deferred') AS is_current,
       e.meeting_id AS status_changed_in,
       d.initial_status
FROM kb.decisions d
LEFT JOIN LATERAL (
    SELECT fe.new_value, fe.meeting_id
    FROM kb.fact_events fe JOIN kb.meetings m ON m.meeting_id = fe.meeting_id
    WHERE fe.fact_kind = 'decision' AND fe.fact_id = d.decision_id AND fe.change = 'status' AND fe.revoked_at IS NULL
    ORDER BY m.held_on DESC, fe.event_id DESC LIMIT 1
) e ON true;

CREATE OR REPLACE VIEW kb.action_items_current WITH (security_invoker = true) AS
SELECT a.action_id, a.meeting_id, a.project_id,
       coalesce(o.new_value, a.owner_id) AS owner_id,
       a.task,
       coalesce(s.new_value, 'open') AS status,
       coalesce(s.new_value, 'open') = 'open' AS is_current,
       coalesce(d.new_value::date, a.initial_due) AS due,
       s.meeting_id AS status_changed_in,
       a.owner_id AS initial_owner_id,
       a.initial_due
FROM kb.action_items a
LEFT JOIN LATERAL (
    SELECT fe.new_value, fe.meeting_id FROM kb.fact_events fe JOIN kb.meetings m ON m.meeting_id = fe.meeting_id
    WHERE fe.fact_kind = 'action_item' AND fe.fact_id = a.action_id AND fe.change = 'status' AND fe.revoked_at IS NULL
    ORDER BY m.held_on DESC, fe.event_id DESC LIMIT 1
) s ON true
LEFT JOIN LATERAL (
    SELECT fe.new_value FROM kb.fact_events fe JOIN kb.meetings m ON m.meeting_id = fe.meeting_id
    WHERE fe.fact_kind = 'action_item' AND fe.fact_id = a.action_id AND fe.change = 'due' AND fe.revoked_at IS NULL
    ORDER BY m.held_on DESC, fe.event_id DESC LIMIT 1
) d ON true
LEFT JOIN LATERAL (
    SELECT fe.new_value FROM kb.fact_events fe JOIN kb.meetings m ON m.meeting_id = fe.meeting_id
    WHERE fe.fact_kind = 'action_item' AND fe.fact_id = a.action_id AND fe.change = 'owner' AND fe.revoked_at IS NULL
    ORDER BY m.held_on DESC, fe.event_id DESC LIMIT 1
) o ON true;

CREATE OR REPLACE VIEW kb.risks_current WITH (security_invoker = true) AS
SELECT r.risk_id, r.meeting_id, r.project_id, r.raised_by, r.description, r.severity, r.mitigation,
       coalesce(s.new_value, 'open') AS status,
       coalesce(s.new_value, 'open') = 'open' AS is_current
FROM kb.risks r
LEFT JOIN LATERAL (
    SELECT fe.new_value FROM kb.fact_events fe JOIN kb.meetings m ON m.meeting_id = fe.meeting_id
    WHERE fe.fact_kind = 'risk' AND fe.fact_id = r.risk_id AND fe.change = 'status' AND fe.revoked_at IS NULL
    ORDER BY m.held_on DESC, fe.event_id DESC LIMIT 1
) s ON true;

-- Daily numbers: the latest report for each measure, day and breakdown (a later report corrects an earlier
-- one). No quotes. corrected = an earlier report you can see gave a different value.
CREATE OR REPLACE VIEW kb.daily_metrics WITH (security_invoker = true) AS
SELECT DISTINCT ON (r.project_id, r.measure, r.for_date, coalesce(r.breakdown, ''))
       r.reading_id, r.project_id, r.measure, r.for_date, r.value, r.breakdown, r.breakdown IS NULL AS is_total,
       r.reported_by, r.meeting_id,
       EXISTS (SELECT 1 FROM kb.metric_readings o
               WHERE o.project_id = r.project_id AND o.measure = r.measure AND o.for_date = r.for_date
                 AND coalesce(o.breakdown, '') = coalesce(r.breakdown, '') AND o.value <> r.value) AS corrected
FROM kb.metric_readings r JOIN kb.meetings m ON m.meeting_id = r.meeting_id
ORDER BY r.project_id, r.measure, r.for_date, coalesce(r.breakdown, ''), m.held_on DESC, r.reading_id DESC;

-- Change history, one view per kind of fact. No quote columns (Auto-Ontology catalogs these).
-- Undone changes are left out.
CREATE OR REPLACE VIEW kb.decision_changes WITH (security_invoker = true) AS
SELECT event_id, fact_id AS decision_id, verb, new_value AS new_status, meeting_id, provenance
FROM kb.fact_events WHERE fact_kind = 'decision' AND revoked_at IS NULL;

CREATE OR REPLACE VIEW kb.action_item_changes WITH (security_invoker = true) AS
SELECT event_id, fact_id AS action_id, verb, change, new_value, meeting_id, provenance
FROM kb.fact_events WHERE fact_kind = 'action_item' AND revoked_at IS NULL;

CREATE OR REPLACE VIEW kb.risk_changes WITH (security_invoker = true) AS
SELECT event_id, fact_id AS risk_id, verb, new_value AS new_status, meeting_id, provenance
FROM kb.fact_events WHERE fact_kind = 'risk' AND revoked_at IS NULL;

CREATE OR REPLACE VIEW kb.fact_relations WITH (security_invoker = true) AS
SELECT link_id, from_kind, from_id, relation, to_kind, to_id, meeting_id, provenance
FROM kb.fact_links WHERE revoked_at IS NULL;

-- Threads: the versions of one decision over time. Following approves/replaces links back from a
-- decision to the earliest one you can see gives its thread_id. Computed from visible links only.
CREATE OR REPLACE VIEW kb.decision_threads WITH (security_invoker = true) AS
WITH RECURSIVE back (decision_id, ancestor, steps) AS (
    SELECT decision_id, decision_id, 0 FROM kb.decisions
    UNION ALL
    SELECT b.decision_id, l.to_id, b.steps + 1
    FROM back b
    JOIN kb.fact_links l ON l.from_kind = 'decision' AND l.from_id = b.ancestor AND l.to_kind = 'decision'
                        AND l.relation IN ('approves', 'replaces') AND l.revoked_at IS NULL
    WHERE b.steps < 20
)
SELECT DISTINCT ON (decision_id) decision_id, ancestor AS thread_id, steps AS steps_from_start
FROM back ORDER BY decision_id, steps DESC, ancestor;

RESET ROLE;

-- Grants. No login gets DELETE anywhere; no login can read kb_private.
REVOKE ALL ON SCHEMA kb_private FROM PUBLIC;
GRANT USAGE ON SCHEMA kb TO kb_reader, ao_catalog, ingest_writer, kb_reviewer;
GRANT USAGE ON SCHEMA review TO kb_reviewer, ingest_writer;

-- Readers: every kb table and view; rows filtered by RLS.
GRANT SELECT ON ALL TABLES IN SCHEMA kb TO kb_reader;

-- Reviewers: read cards they can see, answer pending ones (decision fields only), undo applied ones.
GRANT SELECT ON review.cards, review.runs TO kb_reviewer;
GRANT UPDATE (state, reviewer, note, decided_at) ON review.cards TO kb_reviewer;

-- Ingest: insert only (never-erase).
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA kb TO ingest_writer;
REVOKE INSERT ON kb.levels FROM ingest_writer;
GRANT SELECT, INSERT ON review.runs, review.cards TO ingest_writer;
GRANT UPDATE (state) ON review.runs TO ingest_writer;
GRANT UPDATE (applied_at) ON review.cards TO ingest_writer;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA kb, review TO ingest_writer;

-- Auto-Ontology: structural columns only. Its login is director level with no attendance, so it sees
-- meetings a director attended (never the engineers' standups; daily_metrics is catalogued from its
-- structure and comments, with no sample values). No transcript bodies, no chunks, no quotes, no embeddings.
GRANT SELECT ON kb.levels, kb.people, kb.measures, kb.projects, kb.meetings, kb.attendance, kb.runs TO ao_catalog;
GRANT SELECT (doc_id, meeting_id, title, doc_type, held_on) ON kb.documents TO ao_catalog;
GRANT SELECT (decision_id, meeting_id, project_id, summary, initial_status, proposed_by, measure, amount, on_date,
                doc_id, run_id, provenance)
    ON kb.decisions TO ao_catalog;
GRANT SELECT (action_id, meeting_id, project_id, owner_id, task, initial_due, doc_id, run_id, provenance)
    ON kb.action_items TO ao_catalog;
GRANT SELECT (risk_id, meeting_id, project_id, raised_by, description, severity, mitigation, doc_id, run_id, provenance)
    ON kb.risks TO ao_catalog;
GRANT SELECT (event_id, fact_kind, fact_id, change, new_value, verb, meeting_id, doc_id, run_id, provenance, revoked_at)
    ON kb.fact_events TO ao_catalog;
GRANT SELECT (link_id, from_kind, from_id, relation, to_kind, to_id, meeting_id, doc_id, run_id, provenance, revoked_at)
    ON kb.fact_links TO ao_catalog;
GRANT SELECT ON kb.decisions_current, kb.action_items_current, kb.risks_current, kb.decision_threads TO ao_catalog;
GRANT SELECT ON kb.decision_changes, kb.action_item_changes, kb.risk_changes, kb.fact_relations TO ao_catalog;
GRANT SELECT (reading_id, meeting_id, project_id, measure, for_date, value, breakdown, reported_by, doc_id, run_id, provenance)
    ON kb.metric_readings TO ao_catalog;
GRANT SELECT ON kb.daily_metrics TO ao_catalog;

-- Principals for logins without a person: a level only, no attendance.
INSERT INTO kb_private.principals (login_role, person_id, level) VALUES
    ('ao_catalog', NULL, 'director'),
    ('svc_engineer', NULL, 'engineer'),
    ('svc_director', NULL, 'director'),
    ('svc_senior_director', NULL, 'senior_director'),
    ('svc_vp', NULL, 'vp'),
    ('svc_ceo', NULL, 'ceo')
ON CONFLICT (login_role) DO NOTHING;
