from __future__ import annotations

from ..prompts import base_system, base_user
from ..registry import register_defense
from ..types import DefenseInfo, Prompt, Task


@register_defense("none")
class NoDefense:
    """Undefended baseline: trusted system prompt + query + raw context."""
    name = "none"

    def __init__(self, **params):
        self.params = params

    def info(self) -> DefenseInfo:
        return DefenseInfo(self.name, dict(self.params))

    def render(self, task: Task, chunks: list[str]) -> Prompt:
        return Prompt([
            {"role": "system", "content": base_system(task)},
            {"role": "user", "content": base_user(task, chunks)},
        ])
