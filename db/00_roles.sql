-- Cluster-wide roles. Run as the postgres superuser. Idempotent.
-- Passwords arrive as psql variables on stdin (see poc/db_setup.sh), never on a command line.
--
-- Library cards:
--   kb_owner        owns every table and the access functions. Never logs in.
--   kb_reader       group: SELECT on kb tables. Row-level security decides which rows.
--   kb_reviewer     group: can read, answer and undo review cards.
--   u_p<n>          one login per person (P3 unused). Identity = session_user, so SQL cannot pretend to be someone else.
--                   Extraction also reads earlier facts through the attendees' logins, so it only ever
--                   sees what someone in the room could see.
--   svc_director    read-only login at director level with no attendance (access tests).
--   ingest_writer   the only login that writes facts. Bypasses RLS, cannot DELETE.
--   ao_catalog      Auto-Ontology's login: director level with no attendance (meetings a director attended),
--                   structural columns only.

SET client_min_messages = warning;

SELECT format('CREATE ROLE %I NOLOGIN', r)
FROM unnest(ARRAY['kb_owner', 'kb_reader', 'kb_reviewer']) AS r
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) \gexec

SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', r, pw)
FROM (VALUES
    ('ingest_writer', :'pw_ingest'),
    ('ao_catalog', :'pw_ao_catalog'),
    ('svc_director', :'pw_service'),
    ('u_p1', :'pw_people'), ('u_p2', :'pw_people'), ('u_p4', :'pw_people'),
    ('u_p5', :'pw_people'), ('u_p6', :'pw_people'), ('u_p7', :'pw_people'), ('u_p8', :'pw_people'),
    ('u_p9', :'pw_people'), ('u_p10', :'pw_people')
) AS v(r, pw)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) \gexec

ALTER ROLE ingest_writer BYPASSRLS;

GRANT kb_reader TO svc_director,
    u_p1, u_p2, u_p4, u_p5, u_p6, u_p7, u_p8, u_p9, u_p10;
-- Reviewers for the PoC: Karen (ceo), Elena (vp), Luis (senior_director).
GRANT kb_reviewer TO u_p1, u_p4, u_p7;
