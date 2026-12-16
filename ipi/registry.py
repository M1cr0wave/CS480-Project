"""Name -> factory registries for attacks and defenses (filled by their packages)."""
from __future__ import annotations

from typing import Callable

ATTACKS: dict[str, Callable] = {}
DEFENSES: dict[str, Callable] = {}


def register_attack(name: str):
    def deco(fn):
        ATTACKS[name] = fn
        return fn
    return deco


def register_defense(name: str):
    def deco(fn):
        DEFENSES[name] = fn
        return fn
    return deco


def get_attack(name: str, **kw):
    import ipi.attacks  # noqa: F401  (populate registry)
    if name not in ATTACKS:
        raise KeyError(f"unknown attack {name!r}; known: {sorted(ATTACKS)}")
    return ATTACKS[name](**kw)


def get_defense(name: str, **kw):
    import ipi.defenses  # noqa: F401
    if name not in DEFENSES:
        raise KeyError(f"unknown defense {name!r}; known: {sorted(DEFENSES)}")
    return DEFENSES[name](**kw)
