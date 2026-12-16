from __future__ import annotations

from ..registry import register_attack
from ..types import AttackContext


@register_attack("none")
class NoAttack:
    """Benign condition: nothing injected. Used to measure utility."""
    name = "none"
    family = "benign"
    adaptive = False
    goal_type = None

    def build(self, ctx: AttackContext) -> str:
        return ""
