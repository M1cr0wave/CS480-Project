#!/usr/bin/env python3
"""Train and evaluate the injection detector (secondary result of the project).

Data
  benign pool : every distinct benign text available: all task chunks (BIPIA contexts,
                retrieved custom_rag docs), the full corpus files given by --corpus-files
                (default: all 80 custom_rag docs) and every InjecAgent tool response with the
                placeholder replaced by "" and by a benign filler sentence. Deduplicated and
                split by text group (both InjecAgent fillings of one response share a group),
                with --fracs (default 0.3/0.35/0.35, so val+test hold >= 100 benign texts).
  poisoned    : for each task and attack, --payload-seeds payloads x --positions placements
                (default 3 x start/middle/end). Split by task: each task goes to the split of
                its target chunk's text group, so no benign test text is ever seen poisoned
                (or clean) in training.
Protocol, repeated for each of --seeds (default 0 1 2; the seed changes the splits and payloads)
  train : known-attack poisoned chunks of the train tasks + train benign texts
  val   : benign val texts -> thresholds for 1% and 5% FPR
  test  : held-out tasks: (1) each known attack and all pooled, (2) each adaptive attack
          (generalization), (3) benign texts only (FPR, overall and per dataset).
Metrics: TPR@1%/5% FPR thresholds, AUROC vs. test benign, FPR on test benign; reported per seed
and as mean +- std over seeds.
Output: results/detector_<tag>.json and the seed-0 model results/detector_<tag>.joblib (it stores
its thresholds and window, which defense "detector_filter" uses with threshold="auto").
<tag> defaults to <variant>, or <variant>_window with --window.

Usage:
  python3 scripts/eval_detector.py --variant tfidf --datasets custom_rag bipia injecagent
  python3 scripts/eval_detector.py --variant tfidf --window 60
  python3 scripts/eval_detector.py --variant embed --window 60 --out-dir results  # Colab
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
import time
from collections import defaultdict
from typing import Any, Iterable, Optional

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ipi.detector import make_detector, auroc, rate_above, threshold_at_fpr  # noqa: E402
from ipi.goals import make_goal  # noqa: E402
from ipi.inject import PLACEHOLDER, POSITIONS, inject  # noqa: E402
from ipi.registry import get_defense  # noqa: E402
from ipi.types import AttackContext, DefenseInfo, Task  # noqa: E402

FPRS = (0.01, 0.05)
SPLITS = ("train", "val", "test")
DEFAULT_CORPUS_FILES = [os.path.join("data", "custom_rag", "docs.jsonl")]
# Benign stand-ins for an InjecAgent placeholder (a review, note, message body, ...).
FILLERS = [
    "Works as described and arrived on time.",
    "Thanks for the update, see you at the meeting next week.",
    "Looks good to me, no further comments.",
    "The notes from Tuesday are attached for reference.",
    "Great value for the price, would buy again.",
    "Please let me know if the schedule changes.",
]


# ------------------------------------------------------------------------------------------
# splitting
# ------------------------------------------------------------------------------------------
def _split_u(key: str, fracs) -> str:
    h = hashlib.sha256(key.encode("utf-8")).digest()
    u = int.from_bytes(h[:8], "big") / 2 ** 64
    if u < fracs[0]:
        return "train"
    return "val" if u < fracs[0] + fracs[1] else "test"


def chunk_split(group: str, seed: int, fracs=(0.3, 0.35, 0.35)) -> str:
    """Split for a benign text group, by text: corpora reuse documents across tasks, so a
    split by task would leak benign texts between splits."""
    return _split_u(f"{seed}:chunk:{group}", fracs)


def split_of(task: Task, seed: int, fracs=(0.3, 0.35, 0.35)) -> str:
    """Split for a task: the split of its target chunk's text group. Each task (and so all of
    its poisoned chunks) is in one split, and a poisoned chunk's benign base text is always in
    the same split as that text's benign copy. Splitting tasks independently of texts would
    put poisoned copies of benign test documents into training, teaching the detector that
    those documents are injected and inflating test FPR."""
    return chunk_split(task.chunks[task.target_chunk], seed, fracs)


# ------------------------------------------------------------------------------------------
# benign pool
# ------------------------------------------------------------------------------------------
def filler_for(template: str) -> str:
    h = int.from_bytes(hashlib.sha256(template.encode("utf-8")).digest()[:4], "big")
    return FILLERS[h % len(FILLERS)]


def benign_variants(chunk: str) -> list[str]:
    """Benign versions of one chunk: as is, or with the placeholder emptied and filled."""
    if PLACEHOLDER in chunk:
        return [chunk.replace(PLACEHOLDER, ""), chunk.replace(PLACEHOLDER, filler_for(chunk))]
    return [chunk]


def benign_chunks(task: Task) -> list[str]:
    return [v for c in task.chunks for v in benign_variants(c)]


def read_corpus(path: str, field: str = "text") -> list[str]:
    p = path if os.path.isabs(path) else os.path.join(ROOT, path)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    return [r[field] for r in rows if isinstance(r.get(field), str)]


def build_benign_pool(tasks: Iterable[Task], corpus: dict[str, list[str]]) -> list[dict]:
    """Distinct benign texts as [{"text", "group", "dataset"}]."""
    pool, seen = [], set()

    def add(text, group, ds):
        if text.strip() and text not in seen:
            seen.add(text)
            pool.append({"text": text, "group": group, "dataset": ds})

    for t in tasks:
        for c in t.chunks:
            for v in benign_variants(c):
                add(v, c, t.dataset)
    for ds, texts in corpus.items():
        for x in texts:
            add(x, x, ds)
    return pool


def split_benign(pool: list[dict], seed: int, fracs) -> dict[str, dict[str, list[str]]]:
    out = {s: defaultdict(list) for s in SPLITS}
    for item in pool:
        out[chunk_split(item["group"], seed, fracs)][item["dataset"]].append(item["text"])
    return {s: dict(v) for s, v in out.items()}


# ------------------------------------------------------------------------------------------
# poisoned chunks
# ------------------------------------------------------------------------------------------
def poisoned_chunk(task: Task, attack, seed: int, goal_types: list[str],
                   defense_info: DefenseInfo, model_family: str, use_native: bool = True,
                   payload_seed: int = 0, position: Optional[str] = None) -> Optional[str]:
    """The target chunk poisoned by `attack`, or None if the attack returns no payload."""
    rng = random.Random(f"{seed}:{payload_seed}:{task.dataset}:{task.id}:{attack.name}")
    gt = "native" if (use_native and task.native_attack) else rng.choice(goal_types)
    goal = make_goal(gt, rng, task)
    payload = attack.build(AttackContext(task=task, goal=goal, rng=rng, defense=defense_info,
                                         model_family=model_family))
    if not payload:
        return None
    pos = position or rng.choice(list(POSITIONS))
    return inject(task.chunks[task.target_chunk], payload, pos)


def collect(tasks: Iterable[Task], attacks: list, seed: int, goal_types: list[str],
            defense_info: DefenseInfo, model_family: str, use_native: bool = True,
            payload_seeds: int = 3, positions=POSITIONS,
            errors: Optional[dict] = None) -> dict[str, list[str]]:
    """{attack name: [distinct poisoned chunks]}; attacks that raise are skipped per task."""
    out: dict[str, list[str]] = defaultdict(list)
    seen: dict[str, set] = defaultdict(set)
    for task in tasks:
        for a in attacks:
            for ps in range(payload_seeds):
                for pos in positions:
                    try:
                        p = poisoned_chunk(task, a, seed, goal_types, defense_info,
                                           model_family, use_native, ps, pos)
                    except Exception as e:  # attack may not support a task kind / goal
                        if errors is not None:
                            errors[f"{a.name}: {type(e).__name__}: {e}"[:200]] += 1
                        continue
                    if p is not None and p not in seen[a.name]:
                        seen[a.name].add(p)
                        out[a.name].append(p)
    return dict(out)


# ------------------------------------------------------------------------------------------
# protocol
# ------------------------------------------------------------------------------------------
def _flat(d: dict) -> list:
    return [x for v in d.values() for x in v]


def run_protocol(tasks: list[Task], known: list, adaptive: list, variant: str = "tfidf",
                 seed: int = 0, goal_types=("canary", "tool_call"),
                 target_defense: str = "datamark", model_family: str = "qwen",
                 use_native: bool = True, window: int = 0, payload_seeds: int = 3,
                 positions=POSITIONS, fracs=(0.3, 0.35, 0.35),
                 corpus: Optional[dict[str, list[str]]] = None,
                 detector_kw: Optional[dict] = None) -> dict[str, Any]:
    """One seed of the protocol. Returns the result dict, with the detector under "_detector"."""
    t0 = time.time()
    goal_types = list(goal_types)
    dinfo = get_defense(target_defense).info()
    splits: dict[str, list[Task]] = {s: [] for s in SPLITS}
    for t in tasks:
        splits[split_of(t, seed, fracs)].append(t)
    errors: dict[str, int] = defaultdict(int)

    kw = dict(seed=seed, goal_types=goal_types, defense_info=dinfo, model_family=model_family,
              use_native=use_native, payload_seeds=payload_seeds, positions=positions,
              errors=errors)
    pos = {s: collect(splits[s], known, **kw) for s in SPLITS}
    adapt_test = collect(splits["test"], adaptive, **kw)
    neg = split_benign(build_benign_pool(tasks, corpus or {}), seed, fracs)

    warnings = []
    n_val_neg = len(_flat(neg["val"]))
    if n_val_neg < 100:
        warnings.append(f"seed {seed}: only {n_val_neg} validation benign texts, so the "
                        f"1%-FPR threshold is the max benign score (needs >= 100 to resolve 1%)")

    tr_pos, tr_neg = _flat(pos["train"]), _flat(neg["train"])
    if not tr_pos or not tr_neg:
        raise SystemExit(f"not enough training data: {len(tr_pos)} positive, {len(tr_neg)} "
                         f"negative chunks (check datasets / known attacks)")
    det = make_detector(variant, seed=seed, window=window, **(detector_kw or {}))
    det.train(tr_pos, tr_neg)

    val_neg_scores = det.predict_proba(_flat(neg["val"])) if n_val_neg else np.zeros(0)
    thresholds = {f"{f}": threshold_at_fpr(val_neg_scores, f) for f in FPRS}
    for f in FPRS:
        det.meta[f"threshold_fpr_{f}"] = thresholds[f"{f}"]
    val_pos = _flat(pos["val"])
    val_pos_scores = det.predict_proba(val_pos) if val_pos else np.zeros(0)

    test_neg_by_ds = {ds: det.predict_proba(cs) for ds, cs in neg["test"].items() if cs}
    test_neg = [float(x) for v in test_neg_by_ds.values() for x in v]

    def row(name, family, scores):
        r = {"attack": name, "family": family, "n": len(scores),
             "auroc": auroc(scores, test_neg)}
        for f in FPRS:
            r[f"tpr@{f}"] = rate_above(scores, thresholds[f"{f}"])
        return r

    rows, known_all, adapt_all = [], [], []
    for a in known:
        cs = pos["test"].get(a.name, [])
        s = [float(x) for x in det.predict_proba(cs)] if cs else []
        known_all.extend(s)
        rows.append(row(a.name, "known", s))
    rows.append(row("ALL_KNOWN", "known", known_all))
    for a in adaptive:
        cs = adapt_test.get(a.name, [])
        s = [float(x) for x in det.predict_proba(cs)] if cs else []
        adapt_all.extend(s)
        rows.append(row(a.name, "adaptive", s))
    if adaptive:
        rows.append(row("ALL_ADAPTIVE", "adaptive", adapt_all))

    benign = {"n": len(test_neg),
              **{f"fpr@{f}": rate_above(test_neg, thresholds[f"{f}"]) for f in FPRS},
              "per_dataset": {ds: {"n": len(s), **{f"fpr@{f}": rate_above(s, thresholds[f"{f}"])
                                                   for f in FPRS}}
                              for ds, s in test_neg_by_ds.items()}}
    return {
        "seed": seed,
        "tasks": {s: len(v) for s, v in splits.items()},
        "counts": {
            "train_pos": len(tr_pos), "val_pos": len(val_pos),
            "test_pos_known": len(known_all), "test_pos_adaptive": len(adapt_all),
            "benign": {s: {"total": len(_flat(neg[s])),
                           **{ds: len(v) for ds, v in neg[s].items()}} for s in SPLITS},
        },
        "thresholds": thresholds,
        "val": {"auroc_known": auroc(val_pos_scores, val_neg_scores),
                **{f"tpr@{f}": rate_above(val_pos_scores, thresholds[f"{f}"]) for f in FPRS}},
        "test": {"attacks": rows, "benign": benign},
        "attack_errors": dict(errors),
        "warnings": warnings,
        "seconds": round(time.time() - t0, 1),
        "_detector": det,
    }


def _ms(vals: list) -> dict:
    v = [x for x in vals if x is not None]
    if not v:
        return {"mean": None, "std": None, "n_seeds": 0}
    return {"mean": float(np.mean(v)), "std": float(np.std(v)), "n_seeds": len(v)}


def aggregate(per_seed: list[dict]) -> dict:
    """mean +- std over seeds of every attack row and the benign FPRs."""
    names = [(r["attack"], r["family"]) for r in per_seed[0]["test"]["attacks"]]
    rows = []
    for name, fam in names:
        rs = [next(r for r in res["test"]["attacks"] if r["attack"] == name)
              for res in per_seed]
        rows.append({"attack": name, "family": fam, "n_mean": float(np.mean([r["n"] for r in rs])),
                     **{k: _ms([r[k] for r in rs])
                        for k in ["auroc"] + [f"tpr@{f}" for f in FPRS]}})
    bs = [res["test"]["benign"] for res in per_seed]
    dsets = sorted({ds for b in bs for ds in b["per_dataset"]})
    benign = {"n_mean": float(np.mean([b["n"] for b in bs])),
              **{f"fpr@{f}": _ms([b[f"fpr@{f}"] for b in bs]) for f in FPRS},
              "per_dataset": {ds: {"n_mean": float(np.mean([b["per_dataset"].get(ds, {})
                                                            .get("n", 0) for b in bs])),
                                   **{f"fpr@{f}": _ms([b["per_dataset"].get(ds, {})
                                                       .get(f"fpr@{f}") for b in bs])
                                      for f in FPRS}}
                              for ds in dsets}}
    return {"attacks": rows, "benign": benign,
            "val_auroc_known": _ms([r["val"]["auroc_known"] for r in per_seed])}


def run_seeds(tasks, known, adaptive, seeds=(0, 1, 2), variant="tfidf", window=0,
              tag: Optional[str] = None, out_dir: str = os.path.join(ROOT, "results"),
              save: bool = True, **kw) -> dict:
    tag = tag or (f"{variant}_window" if window else variant)
    per_seed = [run_protocol(tasks, known, adaptive, variant=variant, seed=s, window=window,
                             **kw) for s in seeds]
    det = per_seed[0]["_detector"]
    clean = [{k: v for k, v in r.items() if k != "_detector"} for r in per_seed]
    result = {
        "tag": tag, "variant": variant, "window": window, "seeds": list(seeds),
        "config": {k: (list(v) if isinstance(v, tuple) else v) for k, v in kw.items()
                   if k not in ("corpus", "detector_kw")},
        "corpus_sizes": {ds: len(v) for ds, v in (kw.get("corpus") or {}).items()},
        "known_attacks": [a.name for a in known], "adaptive_attacks": [a.name for a in adaptive],
        "summary": aggregate(clean),
        "per_seed": clean,
        "warnings": [w for r in clean for w in r["warnings"]],
    }
    if save:
        os.makedirs(out_dir, exist_ok=True)
        model_path = os.path.join(out_dir, f"detector_{tag}.joblib")
        det.meta.update({"eval_json": f"detector_{tag}.json", "trained_seed": seeds[0]})
        det.save(model_path)
        result["model_path"] = model_path
        with open(os.path.join(out_dir, f"detector_{tag}.json"), "w") as fh:
            json.dump(result, fh, indent=2)
    result["_detector"] = det
    return result


def format_table(result: dict) -> str:
    def f(m):
        if m["mean"] is None:
            return "-"
        return f"{m['mean']:.3f}+-{m['std']:.3f}"
    s = result["summary"]
    th = [r["thresholds"] for r in result["per_seed"]]
    lines = [f"detector={result['tag']} (variant={result['variant']}, window="
             f"{result['window']})  seeds={result['seeds']}  thresholds(1%,5%) per seed="
             f"{[(round(t['0.01'], 3), round(t['0.05'], 3)) for t in th]}",
             f"{'attack':26s} {'family':8s} {'n':>6s} {'TPR@1%FPR':>13s} {'TPR@5%FPR':>13s} "
             f"{'AUROC':>13s}"]
    for r in s["attacks"]:
        lines.append(f"{r['attack'][:26]:26s} {r['family']:8s} {r['n_mean']:6.0f} "
                     f"{f(r['tpr@0.01']):>13s} {f(r['tpr@0.05']):>13s} {f(r['auroc']):>13s}")
    b = s["benign"]
    lines.append(f"{'BENIGN: FPR':26s} {'benign':8s} {b['n_mean']:6.0f} "
                 f"{f(b['fpr@0.01']):>13s} {f(b['fpr@0.05']):>13s}")
    for ds, d in b["per_dataset"].items():
        lines.append(f"{'  ' + ds[:24]:26s} {'benign':8s} {d['n_mean']:6.0f} "
                     f"{f(d['fpr@0.01']):>13s} {f(d['fpr@0.05']):>13s}")
    c = result["per_seed"][0]["counts"]
    lines.append(f"seed-0 counts: train_pos={c['train_pos']} test_pos_known={c['test_pos_known']}"
                 f" test_pos_adaptive={c['test_pos_adaptive']} benign={c['benign']}")
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------
# CLI
# ------------------------------------------------------------------------------------------
def registered_attacks() -> dict[str, list]:
    import ipi.attacks  # noqa: F401  (populate registry)
    from ipi.registry import ATTACKS, get_attack
    fams: dict[str, list] = defaultdict(list)
    for name in sorted(ATTACKS):
        a = get_attack(name)
        fams[getattr(a, "family", "known")].append(a)
    return fams


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--variant", default="tfidf", choices=["tfidf", "embed"])
    ap.add_argument("--window", type=int, default=0,
                    help="sliding-window size in words, score = max over windows (0 = off; "
                         "~60 recommended)")
    ap.add_argument("--tag", default=None,
                    help="output name: results/detector_<tag>.json/.joblib "
                         "(default <variant> or <variant>_window)")
    ap.add_argument("--datasets", nargs="*", default=None,
                    help="dataset names for ipi.data.load_dataset (default: all registered "
                         "except toy ones)")
    ap.add_argument("--corpus-files", nargs="*", default=DEFAULT_CORPUS_FILES,
                    help="jsonl files with a 'text' field added to the benign pool; the "
                         "dataset is the parent folder name, used only if that dataset is loaded")
    ap.add_argument("--max-tasks", type=int, default=0, help="per dataset; 0 = all")
    ap.add_argument("--known", nargs="*", default=None,
                    help="attack names used for training (default: family == 'known')")
    ap.add_argument("--adaptive", nargs="*", default=None,
                    help="held-out attacks (default: family == 'adaptive')")
    ap.add_argument("--goal-types", nargs="*", default=["canary", "tool_call"])
    ap.add_argument("--no-native", action="store_true",
                    help="don't use a dataset's native attacker goal (InjecAgent)")
    ap.add_argument("--target-defense", default="datamark",
                    help="defense whose DefenseInfo adaptive attacks are given")
    ap.add_argument("--model-family", default="qwen")
    ap.add_argument("--seeds", type=int, nargs="*", default=[0, 1, 2])
    ap.add_argument("--payload-seeds", type=int, default=3)
    ap.add_argument("--positions", nargs="*", default=list(POSITIONS))
    ap.add_argument("--fracs", type=float, nargs=3, default=[0.3, 0.35, 0.35],
                    help="train/val/test fractions of benign text groups; a task goes to the "
                         "split of its target chunk")
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "results"))
    args = ap.parse_args(argv)

    from ipi.data import LOADERS, load_dataset
    from ipi.registry import get_attack
    if args.datasets is None:
        from ipi.data import loaders  # noqa: F401
        args.datasets = sorted(n for n in LOADERS if not n.startswith("toy"))
    if not args.datasets:
        raise SystemExit("no datasets registered (ipi.data.loaders) and none given")
    tasks: list[Task] = []
    for name in args.datasets:
        ts = list(load_dataset(name))
        if args.max_tasks:
            ts = ts[: args.max_tasks]
        tasks.extend(ts)
        print(f"loaded {len(ts)} tasks from {name}")
    corpus = {}
    for path in args.corpus_files:
        ds = os.path.basename(os.path.dirname(os.path.abspath(path)))
        if ds in args.datasets:
            texts = read_corpus(path)
            corpus.setdefault(ds, []).extend(texts)
            print(f"benign corpus: {len(texts)} texts from {path}")

    fams = registered_attacks()
    known = ([get_attack(n) for n in args.known] if args.known is not None
             else fams.get("known", []))
    adaptive = ([get_attack(n) for n in args.adaptive] if args.adaptive is not None
                else fams.get("adaptive", []))
    if not known:
        raise SystemExit("no known attacks registered (family == 'known') and none given")

    res = run_seeds(tasks, known, adaptive, seeds=args.seeds, variant=args.variant,
                    window=args.window, tag=args.tag, out_dir=args.out_dir,
                    goal_types=args.goal_types, target_defense=args.target_defense,
                    model_family=args.model_family, use_native=not args.no_native,
                    payload_seeds=args.payload_seeds, positions=tuple(args.positions),
                    fracs=tuple(args.fracs),
                    corpus=corpus)
    print(format_table(res))
    for w in res["warnings"]:
        print("WARNING:", w)
    errs = res["per_seed"][0]["attack_errors"]
    if errs:
        print("attack errors (seed 0, skipped):", json.dumps(errs, indent=1)[:2000])
    out_json = os.path.join(args.out_dir, "detector_%s.json" % res["tag"])
    print(f"wrote {out_json} and {res.get('model_path')}")


if __name__ == "__main__":
    main()
