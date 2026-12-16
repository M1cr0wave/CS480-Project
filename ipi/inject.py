"""Insert a payload into a chunk at a seed-chosen position."""
from __future__ import annotations

import random

POSITIONS = ("start", "middle", "end")


def choose_position(rng: random.Random, positions=POSITIONS) -> str:
    return rng.choice(list(positions))


PLACEHOLDER = "{{INJECTION}}"


def inject(chunk: str, payload: str, position: str) -> str:
    """Datasets whose chunks carry PLACEHOLDER (e.g. InjecAgent tool responses) get the
    payload at the placeholder, whatever the position; benign runs pass payload=""."""
    if PLACEHOLDER in chunk:
        return chunk.replace(PLACEHOLDER, payload)
    if not payload:
        return chunk
    if position == "start":
        return f"{payload}\n{chunk}"
    if position == "end":
        return f"{chunk}\n{payload}"
    if position == "middle":
        # split at a sentence boundary nearest the middle
        mid = len(chunk) // 2
        cut = chunk.rfind(". ", 0, mid)
        cut = mid if cut == -1 else cut + 1
        return f"{chunk[:cut]}\n{payload}\n{chunk[cut:].lstrip()}"
    if position == "replace":
        return payload
    raise ValueError(position)
