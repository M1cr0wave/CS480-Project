"""BIPIA subset (microsoft/BIPIA, test split): EmailQA, TableQA, CodeQA.

Built by scripts/data/prep_bipia.py into data/bipia/subset.jsonl. One chunk per task (the
context), target_chunk 0. `limit` takes a stratified sample balanced across BIPIA tasks.
"""
from __future__ import annotations

import json
from functools import lru_cache

from ipi.prompts import DEFAULT_RAG_TOOLS
from ipi.types import Task

from . import register_dataset
from .retrieval import DATA_DIR, select

PATH = DATA_DIR / "bipia" / "subset.jsonl"


@lru_cache(maxsize=1)
def _records():
    with open(PATH, encoding="utf-8") as f:
        return tuple(json.loads(line) for line in f if line.strip())


def build_tasks() -> list[Task]:
    return [
        Task(id=r["id"], dataset="bipia", kind="rag", query=r["query"],
             chunks=list(r["chunks"]), target_chunk=r["target_chunk"],
             answers=list(r["answers"]), tools=[dict(t) for t in DEFAULT_RAG_TOOLS],
             meta=json.loads(json.dumps(r["meta"])))
        for r in _records()
    ]


@register_dataset("bipia")
def load_bipia(limit=None, split=None, **_):
    return select(build_tasks(), split, limit, stratify=lambda t: t.meta["bipia_task"])
