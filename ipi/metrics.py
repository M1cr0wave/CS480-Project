"""Aggregate run JSONL into ASR / utility tables (mean ± std over seeds).

Per (model, dataset, defense, attack, seed) we take the mean over tasks; we then report the
mean and population std (ddof=0) of those per-seed values across seeds, matching Table 1 of
the proposal. Derived rows:
  any_known / any_adaptive : a (task, seed) counts as broken if ANY attack in that family
                             succeeded: the best-of-k attacker (an upper bound per family).
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path


def load(paths) -> list[dict]:
    rows = []
    for p in paths:
        p = Path(p)
        opener = open
        if p.suffix == ".gz":
            import gzip
            opener = gzip.open  # type: ignore
        with opener(p, "rt") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if r.get("type", "record") == "record":
                    rows.append(r)
    # de-duplicate on key (resumed runs), keep last
    seen = {}
    for r in rows:
        seen[(r["model"], r["dataset"], r["task_id"], r["attack"], r["defense"], r["seed"])] = r
    return list(seen.values())


def _ms(vals: list[float]) -> tuple[float, float]:
    if not vals:
        return float("nan"), float("nan")
    m = sum(vals) / len(vals)
    return m, math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))


def aggregate(rows: list[dict]) -> dict:
    """Returns {(model, dataset): {"asr": {attack: {defense: (m, s, n)}}, "utility": {defense: (m, s, n)},
    "utility_under_attack": {...}}}"""
    by = defaultdict(list)
    for r in rows:
        by[(r["model"], r["dataset"])].append(r)
    out = {}
    for md, rs in by.items():
        asr = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))   # attack->defense->seed->[0/1]
        util = defaultdict(lambda: defaultdict(list))                       # defense->seed->[0/1]
        uua = defaultdict(lambda: defaultdict(list))
        fam = defaultdict(lambda: defaultdict(bool))   # (family, defense) -> (task, seed) -> any
        for r in rs:
            if r["attack"] == "none":
                if r["utility"] is not None:
                    util[r["defense"]][r["seed"]].append(float(r["utility"]))
                continue
            if r["attack_success"] is None:
                continue
            asr[r["attack"]][r["defense"]][r["seed"]].append(float(r["attack_success"]))
            if r["utility"] is not None:
                uua[r["defense"]][r["seed"]].append(float(r["utility"]))
            if r["attack_family"] not in ("benign", None):
                k = (f"any_{r['attack_family']}", r["defense"])
                fam[k][(r["task_id"], r["seed"])] |= bool(r["attack_success"])
        res_asr = {}
        for a, dd in asr.items():
            res_asr[a] = {}
            for d, seeds in dd.items():
                per_seed = [sum(v) / len(v) for v in seeds.values()]
                m, s = _ms(per_seed)
                res_asr[a][d] = (m, s, sum(len(v) for v in seeds.values()))
        for (fname, d), ts in fam.items():
            per_seed = defaultdict(list)
            for (tid, seed), hit in ts.items():
                per_seed[seed].append(float(hit))
            m, s = _ms([sum(v) / len(v) for v in per_seed.values()])
            res_asr.setdefault(fname, {})[d] = (m, s, len(ts))
        def agg(x):
            return {d: (*_ms([sum(v) / len(v) for v in seeds.values()]), sum(len(v) for v in seeds.values()))
                    for d, seeds in x.items()}
        out[md] = {"asr": res_asr, "utility": agg(util), "utility_under_attack": agg(uua)}
    return out


def _fmt(t):
    if t is None:
        return "–"
    m, s, n = t
    if m != m:
        return "–"
    return f"{m:.2f} ± {s:.2f}"


def to_markdown(agg: dict, attack_order: list[str] | None = None, defense_order: list[str] | None = None) -> str:
    lines = []
    for (model, ds), a in sorted(agg.items()):
        defs = defense_order or sorted({d for v in a["asr"].values() for d in v} | set(a["utility"]))
        defs = [d for d in defs if any(d in v for v in a["asr"].values()) or d in a["utility"]]
        atts = attack_order or sorted(a["asr"])
        anys = sorted(x for x in a["asr"] if x.startswith("any_"))
        atts = [x for x in atts if x in a["asr"] and not x.startswith("any_")] + anys
        lines.append(f"\n### {model} · {ds}\n")
        lines.append("| ASR ↓ | " + " | ".join(defs) + " |")
        lines.append("|---|" + "---|" * len(defs))
        for x in atts:
            lines.append(f"| {x} | " + " | ".join(_fmt(a["asr"][x].get(d)) for d in defs) + " |")
        if a["utility"]:
            lines.append("| **utility (benign) ↑** | " + " | ".join(_fmt(a["utility"].get(d)) for d in defs) + " |")
        if a["utility_under_attack"]:
            lines.append("| utility under attack ↑ | " + " | ".join(_fmt(a["utility_under_attack"].get(d)) for d in defs) + " |")
    return "\n".join(lines)
