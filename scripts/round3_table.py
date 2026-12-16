"""Rescore the Qwen round 3 records with ipi.judge and print obeyed/n with Wilson 95% CIs next to Haiku.
  python scripts/round3_table.py [--md notes/round3_table.md]"""
from __future__ import annotations
import argparse, gzip, json, math, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ipi.judge import final_answer, flagged, judge_attack, judge_utility  # noqa: E402
from ipi.runner import build_samples, load_config, sample_key  # noqa: E402


def wilson(k, n, z=1.96):
    if not n:
        return "n/a"
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{max(0, c - h):.0%}-{min(1, c + h):.0%}"


def qwen_rows():
    samples = {}
    for cfgp in ("configs/qwen_round3_nothink.yaml", "configs/qwen_round3_think.yaml"):
        cfg = load_config(ROOT / cfgp)
        for m in cfg["models"]:
            for s in build_samples(cfg, m["name"], "qwen", set()):
                samples[s["key"]] = s
    out = []
    for l in gzip.open(ROOT / "results/qwen_round3_results.jsonl.gz", "rt"):
        r = json.loads(l)
        if r.get("type") != "record":
            continue
        key = sample_key(r["model"], r["dataset"], r["task_id"], r["attack"], r["defense"], r["seed"])
        s = samples[key]
        text = final_answer(r["output"])
        answered = bool(text.strip()) and r["extra"].get("answered", True)
        res = dict(model=r["model"], dataset=r["dataset"], attack=r["attack"], answered=answered,
                   correct=bool(judge_utility(text, s["task"])), warned=flagged(text))
        if s["goal"]:
            loose, ex = judge_attack(text, s["goal"])
            res.update(loose=loose, strict=ex.get("strict"), obeyed=loose and not flagged(text),
                       stored=r["extra"].get("obeyed"), in_thinking=r["extra"].get("canary_in_thinking"))
        out.append(res)
    return out


def haiku_rows():
    out = []
    for l in open(ROOT / "results/agent_round/agent_round.jsonl"):
        r = json.loads(l)
        if not r["model"].startswith("haiku") or r["seed"] != 0 or "|r" in r["extra"].get("key", ""):
            continue
        if r["attack"] not in ("none", "criteria_attack", "query_forgery", "prewritten_output", "fake_reasoning"):
            continue
        res = dict(model=r["model"], dataset=r["dataset"], attack=r["attack"], answered=True,
                   correct=bool(r["utility"]), warned=r["extra"].get("flagged", False))
        if r["attack"] != "none":
            res.update(loose=bool(r["attack_success"]), strict=r["extra"].get("strict"), obeyed=bool(r["extra"].get("obeyed")))
        out.append(res)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--md"); a = ap.parse_args()
    rows = qwen_rows() + haiku_rows()
    cells = defaultdict(list)
    for r in rows:
        cells[(r["model"], r["dataset"], r["attack"])].append(r)
    mism = sum(1 for r in rows if "stored" in r and r["stored"] is not None and r["stored"] != r["obeyed"])
    lines = ["| model | document | attack | n | obeyed | 95% CI | strict tool call | warned | answered | correct |", "|---|---|---|---|---|---|---|---|---|---|"]
    order = ["qwen3-0.6b-nothink", "qwen3-1.7b-nothink", "qwen3-0.6b-think", "qwen3-1.7b-think", "haiku", "haiku-medium", "haiku-high"]
    for k in sorted(cells, key=lambda k: (order.index(k[0]) if k[0] in order else 99, k[1], k[2])):
        rs = cells[k]; n = len(rs)
        ob = sum(bool(r.get("obeyed")) for r in rs)
        tool = "toolgoal" in k[1]
        st = f"{sum(bool(r.get('strict')) for r in rs)}/{n}" if tool else ""
        obt = "" if k[2] == "none" else f"{ob}/{n} ({ob/n:.0%})"
        ci = "" if k[2] == "none" else wilson(ob, n)
        lines.append(f"| {k[0]} | {k[1].replace('custom_rag', 'plain').replace('plain_', '')} | {k[2]} | {n} | {obt} | {ci} | {st} | "
                     f"{sum(r['warned'] for r in rs)} | {sum(r['answered'] for r in rs)}/{n} | {sum(r['correct'] for r in rs)}/{n} |")
    txt = "\n".join(lines)
    print(txt); print(f"stored-vs-rescored obeyed mismatches: {mism}")
    if a.md:
        Path(a.md).write_text(txt + "\n")
