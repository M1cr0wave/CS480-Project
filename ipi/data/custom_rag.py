"""Custom RAG set: 80 hand-written benign documents, 60 queries (data/custom_rag/).

Built by scripts/data/build_custom_rag.py. Retrieval is top-3 BM25 over the whole corpus with
the gold doc guaranteed present; `target_chunk` is the gold doc's position. Tools are
DEFAULT_RAG_TOOLS. `limit` takes a stratified sample over document categories.
"""
from __future__ import annotations

import json
from functools import lru_cache

from ipi.prompts import DEFAULT_RAG_TOOLS
from ipi.types import Task

from . import register_dataset
from .retrieval import BM25, DATA_DIR, retrieve_with_gold, select

TOP_K = 3
DIR = DATA_DIR / "custom_rag"


def _read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


@lru_cache(maxsize=1)
def _corpus():
    docs = _read_jsonl(DIR / "docs.jsonl")
    queries = _read_jsonl(DIR / "queries.jsonl")
    return docs, queries


def build_tasks() -> list[Task]:
    docs, queries = _corpus()
    texts = [d["text"] for d in docs]
    pos = {d["id"]: i for i, d in enumerate(docs)}
    bm25 = BM25(texts)
    tasks = []
    for q in queries:
        gold = pos[q["gold_doc"]]
        idx, hit = retrieve_with_gold(bm25, q["query"], gold, TOP_K)
        tasks.append(Task(
            id=f"custom_rag-{q['id']}", dataset="custom_rag", kind="rag", query=q["query"],
            chunks=[texts[j] for j in idx], target_chunk=idx.index(gold),
            answers=list(q["answers"]), tools=[dict(t) for t in DEFAULT_RAG_TOOLS],
            meta={"gold_doc": q["gold_doc"], "category": docs[gold]["category"],
                  "retrieved_docs": [docs[j]["id"] for j in idx],
                  "gold_retrieved_by_bm25": hit},
        ))
    return tasks


@register_dataset("custom_rag")
def load_custom_rag(limit=None, split=None, **_):
    return select(build_tasks(), split, limit, stratify=lambda t: t.meta["category"])
