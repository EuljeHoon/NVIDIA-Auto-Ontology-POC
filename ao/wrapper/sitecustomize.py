"""Startup hook for the Auto-Ontology backend (leadership-poc). Loaded by Python because ao/wrapper is on
PYTHONPATH in the ao-backend container only. Also runs in the chat worker subprocess (spawned with the
same environment), which is where chat SQL executes.

Replaces two functions after their modules are imported; see per_user_postgres.py for why.
Does nothing unless PER_USER_PG_LOGINS is set. Stops the process if a target is missing, so an
upstream rename can't silently fall back to the shared login.
"""
import importlib.abc
import importlib.util
import os
import sys

if os.environ.get("PER_USER_PG_LOGINS", "").strip():
    import per_user_postgres as _pup

    _TARGETS = {
        "auto_ontology.server.chat.router": ("_subject_token", _pup.subject_from_request),
        "auto_ontology.connectors.registry": ("get_connectors_for_subject_token", _pup.connectors_for_user),
    }

    def _patch(module):
        name, replacement = _TARGETS[module.__name__]
        if not callable(getattr(module, name, None)):
            sys.stderr.write(f"leadership-poc wrapper: {module.__name__}.{name} not found; refusing to start\n")
            os._exit(78)
        setattr(module, name, replacement)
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

    sys.meta_path.insert(0, _Finder())
