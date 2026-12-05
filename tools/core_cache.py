"""One parsed core per process.

The generated core is ~15 MB of JSON (~50 MB of Python objects); before the
cache, every test module parsed its own copy at import and the single-process
suite outgrew the sandbox's memory. `load()` parses once and shares the
result — safe because the audit found no test or tool that mutates the loaded
core (the idempotency test builds a second core rather than mutating, and
every other consumer reads).
"""
import json

try:
    from . import organize_core
except ImportError:  # bare-import fallback
    import organize_core

_CACHE = None


def load_core():
    global _CACHE
    if _CACHE is None:
        _CACHE = json.loads(organize_core.PATH.read_bytes())
    return _CACHE
