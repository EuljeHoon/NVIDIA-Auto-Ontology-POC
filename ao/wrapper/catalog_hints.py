"""Catalog hints for Auto-Ontology's Postgres connector (leadership-poc wrapper, no upstream edits).

Upstream's PostgresDatabase misses two things our schema provides:
  - descriptions: it ignores COMMENT ON. We add them as the 'description' column, which its
    catalog already accepts (Databricks and Snowflake connectors fill it the same way).
  - joins: it reads foreign keys from information_schema, which hides constraints from a login
    with only SELECT (ao_catalog sees 0 of 38). We read pg_constraint instead, and add joins
    declared in column comments ("... Joins kb.<table>.<column>."), because views have no
    foreign keys and chat mostly uses views.

Only relations the login can SELECT are returned, so nothing the catalog can't see leaks in.
Comments come from db/04_catalog.sql. Enabled by LEADERSHIP_CATALOG_HINTS=1 (ao/compose.yaml).
"""
from __future__ import annotations

import re

import pandas as pd

_JOIN_RE = re.compile(r"Joins\s+(\w+)\.(\w+)\.(\w+)\.?\s*$")

_TABLE_COMMENTS = """
    SELECT n.nspname AS table_schema, c.relname AS table_name,
           obj_description(c.oid, 'pg_class') AS description
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE has_table_privilege(c.oid, 'SELECT') AND n.nspname NOT IN ('pg_catalog', 'information_schema')
"""
_COLUMN_COMMENTS = """
    SELECT n.nspname AS table_schema, c.relname AS table_name, a.attname AS column_name,
           col_description(c.oid, a.attnum) AS description
    FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE a.attnum > 0 AND NOT a.attisdropped AND has_table_privilege(c.oid, 'SELECT')
      AND n.nspname NOT IN ('pg_catalog', 'information_schema')
"""
_DECLARED_FKS = """
    SELECT sn.nspname AS table_schema, s.relname AS table_name, sa.attname AS column_name,
           tn.nspname AS referenced_schema, t.relname AS referenced_table, ta.attname AS referenced_column
    FROM pg_constraint k
    JOIN pg_class s ON s.oid = k.conrelid JOIN pg_namespace sn ON sn.oid = s.relnamespace
    JOIN pg_class t ON t.oid = k.confrelid JOIN pg_namespace tn ON tn.oid = t.relnamespace
    JOIN LATERAL unnest(k.conkey, k.confkey) AS u(sk, tk) ON true
    JOIN pg_attribute sa ON sa.attrelid = s.oid AND sa.attnum = u.sk
    JOIN pg_attribute ta ON ta.attrelid = t.oid AND ta.attnum = u.tk
    WHERE k.contype = 'f' AND has_table_privilege(s.oid, 'SELECT') AND has_table_privilege(t.oid, 'SELECT')
"""
_FK_COLUMNS = ["table_schema", "table_name", "column_name", "referenced_schema", "referenced_table", "referenced_column"]


def _with_descriptions(frame: pd.DataFrame, comments: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    if frame is None or frame.empty:
        return frame
    out = frame.drop(columns=["description"], errors="ignore").merge(comments, on=keys, how="left")
    return out[list(frame.columns.drop("description", errors="ignore")) + ["description"]]


def patch(cls) -> None:
    get_tables, get_columns = cls.get_tables, cls.get_columns

    def get_tables_with_comments(self):
        return _with_descriptions(get_tables(self), self.execute(_TABLE_COMMENTS), ["table_schema", "table_name"])

    def get_columns_with_comments(self):
        return _with_descriptions(get_columns(self), self.execute(_COLUMN_COMMENTS),
                                  ["table_schema", "table_name", "column_name"])

    def get_fks_all(self):
        declared = self.execute(_DECLARED_FKS)
        cols = self.execute(_COLUMN_COMMENTS)
        visible = {(r.table_schema, r.table_name, r.column_name) for r in cols.itertuples()}
        rows = []
        for r in cols.dropna(subset=["description"]).itertuples():
            m = _JOIN_RE.search(r.description)
            if m and m.groups() in visible and m.groups()[:2] != (r.table_schema, r.table_name):
                rows.append((r.table_schema, r.table_name, r.column_name, *m.groups()))
        commented = pd.DataFrame(rows, columns=_FK_COLUMNS)
        fks = pd.concat([declared[_FK_COLUMNS], commented], ignore_index=True).drop_duplicates()
        return fks.sort_values(_FK_COLUMNS[:3]).reset_index(drop=True)

    cls.get_tables = get_tables_with_comments
    cls.get_columns = get_columns_with_comments
    cls.get_fks = get_fks_all


def keep_declared_joins(module) -> None:
    """Exempt declared joins from upstream's "no shared values" pruning in semantic_fk.

    That check drops a join whose column looks empty to the catalog login. ao_catalog sees only
    director rows, so the history views (whose changes are mostly above director level) look empty
    and lose every join, though they are real for the people who can see the rows. Joins we
    declared (pg_constraint or "Joins ..." comments) are facts, not guesses; inferred ones are
    still checked.
    """
    from sqlalchemy import select

    from auto_ontology.dal import schema as s
    from auto_ontology.dal.session import store

    prune, fetch = module.prune_disjoint_semantic_fks, module.fetch_semantic_fk_join_groups

    def prune_inferred_only(database_name: str) -> int:
        declared = {r["source_column_id"] for r in store().query_read(select(s.column__foreign_key.c.source_column_id))}
        module.fetch_semantic_fk_join_groups = lambda db: [r for r in fetch(db) if r["source_column_id"] not in declared]
        try:
            return prune(database_name)
        finally:
            module.fetch_semantic_fk_join_groups = fetch

    module.prune_disjoint_semantic_fks = prune_inferred_only
