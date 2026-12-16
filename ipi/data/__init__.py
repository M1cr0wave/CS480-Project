"""Dataset loaders. `load_dataset(name, **kw) -> list[Task]`."""
from __future__ import annotations

LOADERS = {}


def register_dataset(name):
    def deco(fn):
        LOADERS[name] = fn
        return fn
    return deco


def load_dataset(name: str, **kw):
    from . import loaders  # noqa: F401
    if name not in LOADERS:
        raise KeyError(f"unknown dataset {name!r}; known: {sorted(LOADERS)}")
    return LOADERS[name](**kw)
