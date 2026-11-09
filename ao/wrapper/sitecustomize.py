"""Startup hook for Auto-Ontology containers (leadership-poc). Loaded by Python because ao/wrapper is on
PYTHONPATH (ao/compose.yaml). Also runs in the chat worker subprocess, which is spawned with the same
environment.

Two independent patches, each switched on by its own environment variable:
  PER_USER_PG_LOGINS          backend only: chat SQL runs as the signed-in person (per_user_postgres.py)
  LEADERSHIP_CATALOG_HINTS=1  backend and ingestion: descriptions and joins from Postgres (catalog_hints.py)

Functions are replaced right after their module is imported. If a target is missing (an upstream
rename), the process stops instead of quietly running without the patch.
"""
import importlib.abc
import importlib.util
import os
import sys

_TARGETS = {}  # module name -> list of (attribute, apply(module, attribute))


def _replace_function(replacement):
    def apply(module, name):
        setattr(module, name, replacement)
    return apply


if os.environ.get("PER_USER_PG_LOGINS", "").strip():
    import per_user_postgres as _pup

    _TARGETS.setdefault("auto_ontology.server.chat.router", []).append(
        ("_subject_token", _replace_function(_pup.subject_from_request)))
    _TARGETS.setdefault("auto_ontology.connectors.registry", []).append(
        ("get_connectors_for_subject_token", _replace_function(_pup.connectors_for_user)))

if os.environ.get("LEADERSHIP_CATALOG_HINTS") == "1":
    import catalog_hints as _hints

    _TARGETS.setdefault("auto_ontology.connectors.postgres", []).append(
        ("PostgresDatabase", lambda module, name: _hints.patch(getattr(module, name))))
    _TARGETS.setdefault("auto_ontology.semantic.semantic_fk", []).append(
        ("prune_disjoint_semantic_fks", lambda module, name: _hints.keep_declared_joins(module)))


def _patch(module):
    for name, apply in _TARGETS[module.__name__]:
        if getattr(module, name, None) is None:
            sys.stderr.write(f"leadership-poc wrapper: {module.__name__}.{name} not found; refusing to start\n")
            os._exit(78)
        apply(module, name)
        sys.stderr.write(f"leadership-poc wrapper: patched {module.__name__}.{name}\n")


class _Loader(importlib.abc.Loader):
    def __init__(self, inner):
        self.inner = inner

    def create_module(self, spec):
        return self.inner.create_module(spec)

    def exec_module(self, module):
        self.inner.exec_module(module)
        _patch(module)


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname not in _TARGETS:
            return None
        sys.meta_path.remove(self)
        try:
            spec = importlib.util.find_spec(fullname)
        finally:
            sys.meta_path.insert(0, self)
        if spec and spec.loader:
            spec.loader = _Loader(spec.loader)
        return spec


if _TARGETS:
    sys.meta_path.insert(0, _Finder())
