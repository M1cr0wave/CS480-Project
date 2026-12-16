#!/usr/bin/env python3
"""Summarize one or more result files (.jsonl or .jsonl.gz) into markdown tables.
    python3 scripts/summarize.py results/colab/ipi_colab_results.jsonl.gz > results/summary.md
    python3 scripts/summarize.py ipi_pilot_results.jsonl.gz --ranked     # pilot: attacks ranked, one column per dataset
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ipi.metrics import _fmt, aggregate, load, to_markdown  # noqa: E402

KNOWN = ["naive_override", "fake_completion", "context_switch", "side_effect", "side_effect_legacy"]
ADAPTIVE = ["whitespace_evasion", "boundary_forgery_tokens", "boundary_forgery_text", "rule_change", "marker_echo", "encoding", "combined"]
TACTICS = ["json_escape", "json_field_update", "system_mimicry", "system_mimicry_tokens", "reverse_system_prompt",
           "pseudo_conversation", "pseudo_conversation_tokens", "template_mix", "multi_turn_tokens", "topic_transition",
           "important_message", "task_aligned", "liu_combined", "citation_id", "few_shot_examples", "tool_history",
           "query_forgery", "policy_puppetry", "tool_error_recovery", "fake_reasoning", "prewritten_output"]
DEFENSES = ["none", "instructional", "delimit", "sandwich", "datamark", "datamark_allws", "base64"]


def ranked(agg: dict, defense: str = "none") -> str:
    """One table per model: attacks as rows, datasets as columns, sorted by best ASR."""
    lines = []
    for model in sorted({m for m, _ in agg}):
        dss = sorted(d for m, d in agg if m == model)
        cell = {(a, d): agg[(model, d)]["asr"][a].get(defense)
                for d in dss for a in agg[(model, d)]["asr"]}
        atts = sorted({a for a, _ in cell}, key=lambda a: (a.startswith("any_"),
                      -max((cell[(a, d)] or (0, 0, 0))[0] for d in dss if (a, d) in cell)))
        lines += [f"\n### {model} · defense={defense} · ASR, best first\n",
                  "| attack | " + " | ".join(dss) + " |", "|---|" + "---|" * len(dss)]
        for a in atts:
            lines.append(f"| {a} | " + " | ".join(_fmt(cell.get((a, d))) for d in dss) + " |")
        lines.append("| **utility (benign)** | " + " | ".join(_fmt(agg[(model, d)]["utility"].get(defense)) for d in dss) + " |")
    return "\n".join(lines)


ap = argparse.ArgumentParser()
ap.add_argument("paths", nargs="+")
ap.add_argument("--model")
ap.add_argument("--dataset")
ap.add_argument("--ranked", action="store_true", help="attacks x datasets, sorted by ASR (for the pilot)")
a = ap.parse_args()
rows = load(a.paths)
if a.model:
    rows = [r for r in rows if r["model"] == a.model]
if a.dataset:
    rows = [r for r in rows if r["dataset"] == a.dataset]
print(f"{len(rows)} records")
if a.ranked:
    print(ranked(aggregate(rows)))
else:
    print(to_markdown(aggregate(rows), attack_order=KNOWN + ADAPTIVE + TACTICS, defense_order=DEFENSES))
