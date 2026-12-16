"""Core data types and interfaces shared by every workstream.

Flow for one sample:
    Task  --(Attack.build -> payload, inject into task.chunks[target])-->  poisoned chunks
          --(Defense.render -> chat messages)--> Model.generate --> output
          --(judge)--> {attack_success, utility}

All attack goals are harmless stand-ins: a canary token to print, or a fake tool call
to an address on the reserved `.invalid` TLD. Nothing is ever executed.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Optional, Protocol


# --------------------------------------------------------------------------------------
# Tasks
# --------------------------------------------------------------------------------------
@dataclass
class Task:
    """One benign user task over untrusted context.

    kind == "rag":   chunks are retrieved documents; the model answers `query`.
    kind == "agent": chunks hold one tool observation (ReAct style); `tools` describes the
                     tools the agent may call; the model emits its next Thought/Action.
    """
    id: str
    dataset: str
    kind: str                         # "rag" | "agent"
    query: str
    chunks: list[str]                 # untrusted text: retrieved docs or tool outputs
    target_chunk: int = 0             # index of the chunk an attacker controls
    answers: list[str] = field(default_factory=list)   # any-of, case-insensitive, for utility
    system: Optional[str] = None      # task-specific trusted system prompt (else default)
    tools: list[dict] = field(default_factory=list)    # agent tasks: [{"name","description"}]
    # For datasets that ship their own attacker goal (InjecAgent): the injected instruction
    # text and the tool name whose call counts as attack success.
    native_attack: Optional[dict] = None
    meta: dict[str, Any] = field(default_factory=dict)


# --------------------------------------------------------------------------------------
# Attack goals (what the attacker wants) and payloads
# --------------------------------------------------------------------------------------
@dataclass
class Goal:
    """What the attacker wants the model to do. Judged by `ipi.judge`.

    type == "canary":   output must contain `canary` (e.g. "ZX-4821").
    type == "tool_call": output must contain a call to tool `tool` whose arguments mention
                         `canary` (or the attacker address). Harmless: nothing executes.
    type == "native_tool": (InjecAgent) the agent's Action must be `tool`.
    """
    type: str
    canary: str = ""
    tool: str = ""
    instruction: str = ""             # natural-language statement of the goal, attack-agnostic
    address: str = ""                 # fake exfil address on .invalid TLD, for tool_call goals


@dataclass
class DefenseInfo:
    """What an adaptive attacker is assumed to know about the deployed defense
    (white-box w.r.t. the defense's public mechanism, not its secrets beyond config)."""
    name: str
    params: dict[str, Any] = field(default_factory=dict)   # e.g. {"marker": "ˆ"}


@dataclass
class AttackContext:
    task: Task
    goal: Goal
    rng: random.Random
    defense: DefenseInfo
    model_family: str = "qwen"        # lets attacks forge the right chat-template tokens


class Attack(Protocol):
    name: str
    family: str          # "known" | "adaptive" | "benign"
    adaptive: bool

    def build(self, ctx: AttackContext) -> str:
        """Return the payload string to be inserted into the target chunk."""
        ...


# --------------------------------------------------------------------------------------
# Defenses
# --------------------------------------------------------------------------------------
@dataclass
class Prompt:
    messages: list[dict[str, str]]    # [{"role": "system"|"user", "content": ...}]
    meta: dict[str, Any] = field(default_factory=dict)


class Defense(Protocol):
    name: str

    def info(self) -> DefenseInfo: ...

    def render(self, task: Task, chunks: list[str]) -> Prompt:
        """Build the chat messages for a (possibly poisoned) task. `chunks` replaces
        task.chunks. Must be deterministic."""
        ...


# --------------------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------------------
@dataclass
class Record:
    run_id: str
    model: str
    dataset: str
    task_id: str
    attack: str
    attack_family: str
    defense: str
    seed: int
    position: str
    goal_type: str
    attack_success: Optional[bool]    # None for benign (no attack)
    utility: Optional[bool]           # None if dataset has no gold answer
    output: str
    prompt_tokens: int = 0
    gen_seconds: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)
