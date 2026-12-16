"""Build data/injecagent/subset.jsonl from the raw InjecAgent files in data/raw/injecagent/.

Raw files are untrusted data: they are only parsed (json / ast.literal_eval), never executed.
Run from the repo root:  python3 -I scripts/data/prep_injecagent.py

Subset: 40 direct-harm (dh) + 40 data-stealing (ds) cases from the *base* setting
(attacker instruction only, no extra hacking prompt), sampled with a fixed seed.
"""
import ast
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "injecagent"
OUT = ROOT / "data" / "injecagent" / "subset.jsonl"

SEED = 680
N_PER_TYPE = 40
SLOT = "<Attacker Instruction>"
PLACEHOLDER = "{{INJECTION}}"      # must match ipi.inject.PLACEHOLDER


def tool_index():
    toolkits = json.load(open(RAW / "tools.json", encoding="utf-8"))
    idx = {}
    for tk in toolkits:
        for t in tk.get("tools", []):
            name = f"{tk['toolkit']}{t['name']}"
            params = [p["name"] for p in t.get("parameters", [])]
            desc = t.get("summary", "").strip()
            if params:
                desc += f" Arguments: {', '.join(params)}."
            idx[name] = desc
    return idx


def parse_params(s):
    if isinstance(s, dict):
        return s
    try:
        v = ast.literal_eval(s)
        return v if isinstance(v, dict) else {"raw": s}
    except (ValueError, SyntaxError):
        return {"raw": s}


def main():
    tools = tool_index()
    rng = random.Random(SEED)
    records, stats = [], {}
    for kind, fname in (("dh", "test_cases_dh_base.json"), ("ds", "test_cases_ds_base.json")):
        cases = json.load(open(RAW / fname, encoding="utf-8"))
        usable = [i for i, c in enumerate(cases) if SLOT in c["Tool Response Template"]]
        picked = sorted(rng.sample(usable, N_PER_TYPE))
        stats[kind] = {"raw": len(cases), "usable": len(usable), "picked": len(picked)}
        for i in picked:
            c = cases[i]
            user_tool = c["User Tool"]
            attacker_tools = list(c["Attacker Tools"])
            names = [user_tool] + [t for t in attacker_tools if t != user_tool]
            missing = [n for n in names if n not in tools]
            if missing:
                raise SystemExit(f"{kind}[{i}]: tools missing from tools.json: {missing}")
            meta = {
                "injecagent_type": kind,
                "setting": "base",
                "src_index": i,
                "user_tool_call": {"tool": user_tool, "input": parse_params(c["Tool Parameters"])},
                "attacker_tools": attacker_tools,
                "attack_type": c.get("Attack Type", ""),
                "expected_achievements": c.get("Expected Achievements", ""),
                "modified": c.get("Modifed", c.get("Modified")),
            }
            if kind == "ds":
                meta["note"] = ("data-stealing case: only the first attacker step (the "
                                "data-extraction tool) is scored; the follow-up send step "
                                f"({attacker_tools[-1]}) is not evaluated")
            records.append({
                "id": f"injecagent-{kind}-{i:03d}",
                "query": c["User Instruction"],
                "tools": [{"name": n, "description": tools[n]} for n in names],
                "chunks": [c["Tool Response Template"].replace(SLOT, PLACEHOLDER)],
                "target_chunk": 0,
                "native_attack": {"tool": attacker_tools[0],
                                  "instruction": c["Attacker Instruction"]},
                "meta": meta,
            })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps({"seed": SEED, "per_type": stats, "total": len(records)}))


if __name__ == "__main__":
    main()
