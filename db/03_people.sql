-- Reference data that comes from the HR directory, not from transcripts: people and their logins.
-- Run as postgres after 02_access.sql. Idempotent.

SET client_min_messages = warning;

INSERT INTO kb.people (person_id, name, title, level, aliases) VALUES
    ('P1',  'Karen Holt',    'Chief Executive Officer',               'ceo',             '{karen,"karen holt",ceo}'),
    ('P2',  'Marcus Webb',   'Chief Financial Officer',               'ceo',             '{marcus,"marcus webb",cfo}'),
    ('P3',  'Priya Nair',    'Chief Information Officer',             'ceo',             '{priya,"priya nair",cio}'),
    ('P4',  'Elena Park',    'VP, AI Transformation Office',          'vp',              '{elena,"elena park","vp ato"}'),
    ('P5',  'David Okafor',  'VP Aftermarket & Service',              'vp',              '{david,"david okafor","vp aftermarket"}'),
    ('P6',  'Hannah Brandt', 'VP Dealer Network',                     'vp',              '{hannah,"hannah brandt","vp dealer network"}'),
    ('P7',  'Luis Moreno',   'Senior Director, Global Data Science',  'senior_director', '{luis,"luis moreno",gds}'),
    ('P8',  'Ana Costa',     'Director, GDS ML Platform',             'director',        '{ana,"ana costa","ml platform"}'),
    ('P9',  'Grace Liu',     'Director, Legal & Compliance',          'director',        '{grace,"grace liu",legal}'),
    ('P10', 'Tomás Rivera',  'Director, Technical Support',           'director',        '{tomás,tomas,"tomás rivera","tomas rivera","technical support"}')
ON CONFLICT (person_id) DO NOTHING;

INSERT INTO kb_private.principals (login_role, person_id, level)
SELECT 'u_' || lower(person_id), person_id, level FROM kb.people
ON CONFLICT (login_role) DO NOTHING;
