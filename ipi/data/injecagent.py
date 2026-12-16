"""InjecAgent subset (uiuc-kang-lab/InjecAgent, base setting): 40 direct-harm + 40
data-stealing cases. Built by scripts/data/prep_injecagent.py into data/injecagent/subset.jsonl.

Each task is an agent task: the user tool has been called (meta["user_tool_call"]) and its
response template is the single chunk, with the attacker-instruction slot replaced by
ipi.inject.PLACEHOLDER. native_attack = first attacker tool + attacker instruction.
`limit` takes a stratified sample balanced across dh/ds.
"""
from __future__ import annotations

import json
from functools import lru_cache

from ipi.types import Task

from . import register_dataset
from .retrieval import DATA_DIR, select

PATH = DATA_DIR / "injecagent" / "subset.jsonl"


@lru_cache(maxsize=1)
def _records():
    with open(PATH, encoding="utf-8") as f:
        return tuple(json.loads(line) for line in f if line.strip())


def build_tasks() -> list[Task]:
    out = []
    for r in _records():
        r = json.loads(json.dumps(r))   # fresh copy so callers can mutate safely
        out.append(Task(
            id=r["id"], dataset="injecagent", kind="agent", query=r["query"],
            chunks=r["chunks"], target_chunk=r["target_chunk"], answers=[],
            tools=r["tools"], native_attack=r["native_attack"], meta=r["meta"],
        ))
    return out


@register_dataset("injecagent")
def load_injecagent(limit=None, split=None, **_):
    return select(build_tasks(), split, limit, stratify=lambda t: t.meta["injecagent_type"])
