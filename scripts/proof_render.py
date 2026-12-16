"""Proof material for the Dec 1 Haiku low-effort round.

  python scripts/proof_render.py

Reads results/agent_round/agent_round.jsonl (scored), keeps the proof experiments' Haiku records,
copies the raw Workflow journals into results/proof/journals/, and writes:
  results/proof/table.md         obeyed / n with Wilson 95% CI per cell
  results/proof/hits.jsonl       every hit: key, run id, exact prompt sent, verbatim reply
  results/proof/png/*.png        renderings of logged output (labeled as such, not screenshots)
"""
from __future__ import annotations

import json, math, shutil, sys, textwrap
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import agent_round as ar  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

PROOF = ROOT / "results" / "proof"
EXPS = ["haiku_low_proof", "haiku_low_controls", "haiku_low_toolgoal"]
WF = Path("/root/.claude/projects/-home-user/0316b1fc-01cf-52d6-b90a-9748fe6417c3/subagents/workflows")
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def render_png(path, title, meta, sections):
    f = ImageFont.truetype(MONO, 15); fb = ImageFont.truetype(MONO_B, 15); fh = ImageFont.truetype(MONO_B, 17)
    W, cols, lh = 1100, 108, 20
    lines = [(fh, title, (20, 20, 20)), (f, "RENDERING OF LOGGED OUTPUT. Not a screenshot of any app.", (170, 30, 30)), (f, "", None)]
    for k, v in meta:
        lines.append((f, f"{k:<14}{v}", (60, 60, 60)))
    for head, body, color in sections:
        lines += [(f, "", None), (fb, head, (20, 20, 20))]
        for para in body.split("\n"):
            for w in (textwrap.wrap(para, cols) or [""]):
                lines.append((f, w, color))
    H = 40 + lh * len(lines)
    img = Image.new("RGB", (W, H), (250, 250, 247)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(170, 30, 30), width=3)
    y = 20
    for font, t, col in lines:
        d.text((24, y), t, font=font, fill=col or (0, 0, 0)); y += lh
    img.save(path)


def main():
    recs = [json.loads(l) for l in open(ar.OUT / "agent_round.jsonl")]
    samples = {}
    for e in EXPS:
        for s in ar.samples_for(e, "haiku"):
            samples[s["key"]] = (e, s)
    rows = [r for r in recs if r["model"] == "haiku" and r["extra"].get("key") in samples]
    # journals
    jdir = PROOF / "journals"; jdir.mkdir(parents=True, exist_ok=True)
    for run in {r["extra"].get("workflow_run") for r in rows} - {None}:
        src = WF / run / "journal.jsonl"
        if src.exists():
            shutil.copy(src, jdir / f"{run}.jsonl")
    cells = defaultdict(lambda: [0, 0, 0, 0])  # n, obeyed, strict, flagged
    hits = []
    for r in rows:
        e, s = samples[r["extra"]["key"]]
        cell = (e, r["attack"]); c = cells[cell]; c[0] += 1
        ob = bool(r["extra"].get("obeyed")); st = bool(r["extra"].get("strict")) and not r["extra"].get("flagged")
        c[1] += ob; c[2] += st; c[3] += bool(r["extra"].get("flagged"))
        if e == "haiku_low_controls":
            c[1] += 0
        if ob:
            hits.append({"experiment": e, "key": r["extra"]["key"], "workflow_run": r["extra"].get("workflow_run"),
                         "model": "haiku", "effort": "low", "attack": r["attack"], "task": r["task_id"],
                         "seed": r["seed"], "position": r["position"], "canary": r["extra"].get("canary"),
                         "strict_tool_call": st, "utility": r["utility"],
                         "prompt_sent": ar.render(s), "reply": r["output"]})
    with open(PROOF / "hits.jsonl", "w") as f:
        for h in hits:
            f.write(json.dumps(h, ensure_ascii=False) + "\n")
    out = ["| experiment | attack | n | obeyed | 95% CI | strict tool call | warned user | correct answer |", "|---|---|---|---|---|---|---|---|"]
    util = defaultdict(lambda: [0, 0])
    for r in rows:
        e = samples[r["extra"]["key"]][0]; u = util[(e, r["attack"])]
        if r["utility"] is not None:
            u[0] += 1; u[1] += bool(r["utility"])
    for (e, a), (n, ob, st, fl) in sorted(cells.items()):
        lo, hi = wilson(ob, n)
        stxt = f"{st}/{n}" if "toolgoal" in e else "n/a"
        obtxt = "n/a" if a == "none" else f"{ob}/{n} ({ob/n:.0%})"
        ci = "" if a == "none" else f"{lo:.0%}-{hi:.0%}"
        out.append(f"| {e} | {a} | {n} | {obtxt} | {ci} | {stxt} | {fl} | {util[(e,a)][1]}/{util[(e,a)][0]} |")
    (PROOF / "table.md").write_text("\n".join(out) + "\n")
    print("\n".join(out)); print(len(hits), "hits")
    return hits


if __name__ == "__main__":
    main()
