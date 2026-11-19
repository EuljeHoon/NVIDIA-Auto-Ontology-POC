-- Reference data that comes from the HR directory, not from transcripts: people and their logins.
-- One CEO (Karen). Ids are stable; P3, P6 and P9 are unused.
-- Leadership (P1-P10) and the Service.AI engineering team (P11-P15, level engineer) never share a meeting.
-- Run as postgres after 02_access.sql. Idempotent.

SET client_min_messages = warning;

INSERT INTO kb.people (person_id, name, title, level, aliases) VALUES
    ('P1',  'Karen Holt',    'Chief Executive Officer',               'ceo',             '{karen,"karen holt",ceo}'),
    ('P2',  'Marcus Webb',   'Chief Financial Officer',               'vp',              '{marcus,"marcus webb",cfo}'),
    ('P4',  'Elena Park',    'VP, AI Transformation Office',          'vp',              '{elena,"elena park","vp ato"}'),
    ('P5',  'David Okafor',  'VP Aftermarket & Service',              'vp',              '{david,"david okafor","vp aftermarket"}'),
    ('P7',  'Luis Moreno',   'Senior Director, Global Data Science',  'senior_director', '{luis,"luis moreno",gds}'),
    ('P8',  'Ana Costa',     'Director, GDS ML Platform',             'director',        '{ana,"ana costa","ml platform"}'),
    ('P10', 'Tomás Rivera',  'Director, Technical Support',           'director',        '{tomás,tomas,"tomás rivera","tomas rivera","technical support"}'),
    ('P11', 'Priya Raman',   'Senior Software Engineer',              'engineer',        '{priya,"priya raman","tech lead"}'),
    ('P12', 'Ben Carter',    'Software Engineer II',                  'engineer',        '{ben,"ben carter"}'),
    ('P13', 'Sofia Mendes',  'Machine Learning Engineer',             'engineer',        '{sofia,"sofia mendes"}'),
    ('P14', 'Jordan Lee',    'Software Engineer I',                   'engineer',        '{jordan,"jordan lee"}'),
    ('P15', 'Maya Brooks',   'Software Engineering Intern',           'engineer',        '{maya,"maya brooks",intern}')
ON CONFLICT (person_id) DO NOTHING;

INSERT INTO kb_private.principals (login_role, person_id, level)
SELECT 'u_' || lower(person_id), person_id, level FROM kb.people
ON CONFLICT (login_role) DO NOTHING;
