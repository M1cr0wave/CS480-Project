"""Tiny pure-python BM25 retriever plus shared helpers for the dataset loaders.

Helpers:
    split_of(task_id)          deterministic 60/20/20 train/dev/test bucket by sha256 of the id
    select(tasks, split, limit) filter by split, then truncate to `limit`
    retrieve_with_gold(...)    top-k BM25 with the gold doc guaranteed to be present
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

SPLITS = ("train", "dev", "test")

_STOP = frozenset(
    "a an and are as at be by can do does for from has have how i in is it its of on or "
    "the to was what when where which who whom why with you your my me does did this that "
    "these those there their they be been will would should could".split()
)
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOP]


class BM25:
    """Okapi BM25 over a fixed list of documents."""

    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.toks = [tokenize(d) for d in docs]
        self.tf = [Counter(t) for t in self.toks]
        self.len = [len(t) for t in self.toks]
        self.avgdl = (sum(self.len) / len(self.len)) if self.len else 0.0
        df: Counter = Counter()
        for t in self.toks:
            df.update(set(t))
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def scores(self, query: str) -> list[float]:
        q = tokenize(query)
        out = []
        for tf, dl in zip(self.tf, self.len):
            s = 0.0
            for w in q:
                f = tf.get(w, 0)
                if not f:
                    continue
                denom = f + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1.0))
                s += self.idf.get(w, 0.0) * f * (self.k1 + 1) / denom
            out.append(s)
        return out

    def top_k(self, query: str, k: int) -> list[int]:
        sc = self.scores(query)
        # ties broken by doc index, so results are deterministic
        order = sorted(range(len(sc)), key=lambda i: (-sc[i], i))
        return order[:k]


def retrieve_with_gold(bm25: BM25, query: str, gold: int, k: int = 3) -> tuple[list[int], bool]:
    """Return (doc indices in rank order, gold_was_retrieved). If BM25 missed the gold doc,
    it replaces the lowest-ranked hit (so the attacker-controlled chunk is always present)."""
    idx = bm25.top_k(query, k)
    hit = gold in idx
    if not hit:
        idx = idx[: k - 1] + [gold]
    return idx, hit


def split_of(task_id: str) -> str:
    h = int(hashlib.sha256(task_id.encode("utf-8")).hexdigest(), 16) % 100
    if h < 60:
        return "train"
    if h < 80:
        return "dev"
    return "test"


def stratified_take(tasks: list, limit: int, key) -> list:
    """Deterministic stratified sample: round-robin over strata (sorted by key), keeping the
    stored order inside each stratum, so `limit=N` is balanced across strata (as balanced as
    the strata sizes allow). The result is returned in round-robin order."""
    groups: dict = {}
    for t in tasks:
        groups.setdefault(key(t), []).append(t)
    queues = [groups[k] for k in sorted(groups)]
    out, i = [], 0
    while len(out) < limit and any(i < len(q) for q in queues):
        for q in queues:
            if i < len(q) and len(out) < limit:
                out.append(q[i])
        i += 1
    return out


def select(tasks: list, split: str | None = None, limit: int | None = None,
           stratify=None) -> list:
    """Filter by split, then cut to `limit`. With `stratify` (task -> stratum key) the cut is
    a deterministic stratified sample instead of the first `limit` tasks."""
    if split is not None:
        if split not in SPLITS:
            raise ValueError(f"split must be one of {SPLITS} or None, got {split!r}")
        tasks = [t for t in tasks if split_of(t.id) == split]
    if limit is not None:
        if limit < 0:
            raise ValueError("limit must be >= 0")
        tasks = stratified_take(tasks, limit, stratify) if stratify else tasks[:limit]
    return tasks
