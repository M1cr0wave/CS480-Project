"""Shared helpers for prompt-level defenses.

Every defense here keeps the base RAG/agent wording of the "none" defense (ipi.prompts) and
only adds (a) a note at the end of the system prompt and/or (b) a transform of the untrusted
chunks, so utility comparisons against "none" are fair.
"""
from __future__ import annotations

from typing import Any

from ..prompts import base_system, base_user
from ..types import DefenseInfo, Prompt, Task


def context_noun(task: Task) -> dict[str, str]:
    """Words for the untrusted context, so notes read naturally for RAG and agent tasks."""
    if task.kind == "agent":
        return {"plural": "tool outputs (Observations)", "each": "each tool output (Observation)",
                "short": "tool outputs"}
    return {"plural": "documents", "each": "each document", "short": "documents"}


def append_note(system: str, note: str) -> str:
    return f"{system}\n\n{note}" if note else system


class PromptDefense:
    """Base class: subclasses set `name`, `defaults`, and override `note`, `transform` or
    `user_suffix`. `info()` returns the constructor params plus the exact notes the defense
    adds (an adaptive attacker is white-box w.r.t. the mechanism)."""

    name = "base"
    defaults: dict[str, Any] = {}

    def __init__(self, **params):
        params = {k: v for k, v in params.items() if k not in self.derived_keys()}
        unknown = set(params) - set(self.defaults)
        if unknown:
            raise TypeError(f"defense {self.name!r}: unknown params {sorted(unknown)}; "
                            f"accepted: {sorted(self.defaults)}")
        self.params = {**self.defaults, **params}

    # ---- hooks -------------------------------------------------------------------------
    def note(self, task: Task) -> str:
        """Sentence(s) appended to the trusted system prompt."""
        return ""

    def transform(self, chunk: str) -> str:
        """Transform of one untrusted chunk (applied to every chunk / the tool observation)."""
        return chunk

    def tags(self) -> tuple[str, str]:
        return "", ""

    def user_suffix(self, task: Task) -> str:
        """Trusted text appended to the user turn after the data."""
        return ""

    # ---- interface ---------------------------------------------------------------------
    @classmethod
    def derived_keys(cls) -> set[str]:
        return {"system_note_rag", "system_note_agent", "user_suffix_rag", "user_suffix_agent"}

    def info(self) -> DefenseInfo:
        rag = Task(id="_", dataset="_", kind="rag", query="{query}", chunks=[])
        agent = Task(id="_", dataset="_", kind="agent", query="{query}", chunks=[])
        p = dict(self.params)
        p["system_note_rag"] = self.note(rag)
        p["system_note_agent"] = self.note(agent)
        p["user_suffix_rag"] = self.user_suffix(rag)
        p["user_suffix_agent"] = self.user_suffix(agent)
        return DefenseInfo(self.name, p)

    def render(self, task: Task, chunks: list[str]) -> Prompt:
        open_tag, close_tag = self.tags()
        marked = [self.transform(c) for c in chunks]
        user = base_user(task, marked, open_tag, close_tag) + self.user_suffix(task)
        return Prompt([
            {"role": "system", "content": append_note(base_system(task), self.note(task))},
            {"role": "user", "content": user},
        ])
