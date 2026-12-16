"""Presentation variants of existing datasets (same tasks, different context format)."""
from __future__ import annotations

import dataclasses

from . import LOADERS, register_dataset


def _with_format(name: str, fmt: str):
    def loader(**kw):
        tasks = LOADERS[name](**kw)
        out = []
        for t in tasks:
            t2 = dataclasses.replace(t, meta={**t.meta, "context_format": fmt})
            out.append(t2)
        return out
    return loader


# Docs passed as a search tool's JSON result: escaped (json.dumps) or naively templated.
register_dataset("custom_rag_json")(_with_format("custom_rag", "json"))
register_dataset("custom_rag_json_raw")(_with_format("custom_rag", "json_raw"))
