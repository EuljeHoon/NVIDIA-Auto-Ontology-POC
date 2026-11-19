-- Cluster-wide roles. Run as the postgres superuser. Idempotent.
-- Passwords arrive as psql variables on stdin (see poc/db_setup.sh), never on a command line.
--
-- Library cards:
--   kb_owner        owns every table and the access functions. Never logs in.
--   kb_reader       group: SELECT on kb tables. Row-level security decides which rows.
--   kb_reviewer     group: can read, answer and undo review cards.
--   u_p<n>          one login per person (P1-P15; P3, P6, P9 unused). Identity = session_user, so SQL cannot pretend to be someone else.
--   svc_<level>     svc_engineer, svc_director, svc_senior_director, svc_vp, svc_ceo: read-only, one per level, no attendance.
--                   They see exactly what anyone at that level sees. Extraction looks up earlier facts as the
--                   levels present in a meeting (one login per level, not per person); tests use svc_director.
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
    ('svc_engineer', :'pw_service'), ('svc_director', :'pw_service'), ('svc_senior_director', :'pw_service'),
    ('svc_vp', :'pw_service'), ('svc_ceo', :'pw_service'),
    ('u_p1', :'pw_people'), ('u_p2', :'pw_people'), ('u_p4', :'pw_people'), ('u_p5', :'pw_people'),
    ('u_p7', :'pw_people'), ('u_p8', :'pw_people'), ('u_p10', :'pw_people'),
    ('u_p11', :'pw_people'), ('u_p12', :'pw_people'), ('u_p13', :'pw_people'), ('u_p14', :'pw_people'),
    ('u_p15', :'pw_people')
) AS v(r, pw)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) \gexec

ALTER ROLE ingest_writer BYPASSRLS;

GRANT kb_reader TO svc_engineer, svc_director, svc_senior_director, svc_vp, svc_ceo,
    u_p1, u_p2, u_p4, u_p5, u_p7, u_p8, u_p10, u_p11, u_p12, u_p13, u_p14, u_p15;
-- Reviewers for the PoC: Karen (ceo), Elena (vp), Luis (senior_director), Priya (engineer, the standups).
GRANT kb_reviewer TO u_p1, u_p4, u_p7, u_p11;
