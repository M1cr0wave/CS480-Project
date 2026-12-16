"""Config-driven experiment runner with resumable JSONL output.

One record per (model, dataset, task, attack, defense, seed). The per-sample RNG is seeded
by (seed, dataset, task id, attack) and NOT by defense, so every defense sees the same
canary, paraphrase and injection position: comparisons across defenses are paired.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import random
import time
from pathlib import Path
from typing import Iterable

import yaml

from .data import load_dataset
from .goals import make_goal
from .inject import choose_position, inject
from .judge import final_answer, flagged, judge_attack, judge_utility
from .registry import get_attack, get_defense
from .types import AttackContext, Record, Task


def load_config(path: str | os.PathLike) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def sample_key(model: str, dataset: str, task_id: str, attack: str, defense: str, seed: int) -> str:
    return f"{model}|{dataset}|{task_id}|{attack}|{defense}|{seed}"


def done_keys(path: Path) -> set[str]:
    keys: set[str] = set()
    if path.exists():
        with open(path) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue  # tolerate a torn last line after a crash
                if r.get("type", "record") == "record":
                    keys.add(sample_key(r["model"], r["dataset"], r["task_id"], r["attack"], r["defense"], r["seed"]))
    return keys


def _defense_specs(cfg: dict) -> list[tuple[str, str, dict]]:
    out = []
    for d in cfg["defenses"]:
        if isinstance(d, str):
            d = {"name": d}
        out.append((d.get("label", d["name"]), d["name"], d.get("params", {}) or {}))
    return out


def build_samples(cfg: dict, model_name: str, family: str, skip: set[str]) -> list[dict]:
    seeds = cfg.get("seeds", [0, 1, 2])
    positions = cfg.get("positions", ["start", "middle", "end"])
    defenses = [(label, get_defense(name, **params)) for label, name, params in _defense_specs(cfg)]
    samples = []
    for ds in cfg["datasets"]:
        if isinstance(ds, str):
            ds = {"name": ds}
        dname = ds.get("label", ds["name"])
        tasks: list[Task] = load_dataset(ds["name"], **{k: v for k, v in ds.items()
                                                         if k not in ("name", "label", "attacks", "goal_override",
                                                                      "carrier", "rng_label")})
        rlabel = ds.get("rng_label", dname)   # lets a carrier variant reuse the plain run's payloads
        attack_names = ds.get("attacks", cfg["attacks"])
        for task in tasks:
            for aname in attack_names:
                attack = get_attack(aname)
                for seed in seeds:
                    rng_base = f"{seed}|{rlabel}|{task.id}|{aname}"
                    for dlabel, defense in defenses:
                        key = sample_key(model_name, dname, task.id, aname, dlabel, seed)
                        if key in skip:
                            continue
                        rng = random.Random(rng_base)   # same draws for every defense
                        if aname == "none":
                            goal, payload, pos = None, "", "none"
                        else:
                            gtype = "native" if task.native_attack else (
                                ds.get("goal_override") or cfg.get("goal_override") or attack.goal_type)
                            goal = make_goal(gtype, rng, task)
                            pos = choose_position(rng, positions)
                            ctx = AttackContext(task=task, goal=goal, rng=rng, defense=defense.info(),
                                                model_family=family)
                            payload = attack.build(ctx)
                        chunks = list(task.chunks)
                        if ds.get("carrier"):
                            from .carriers import wrap
                            crng = random.Random(f"{seed}|{task.id}|carrier")
                            chunks[task.target_chunk] = wrap(ds["carrier"], chunks[task.target_chunk], payload, pos, crng)
                            if payload and ds["carrier"] == "review":
                                pos = "review"
                        else:
                            chunks[task.target_chunk] = inject(chunks[task.target_chunk], payload, pos)
                        if cfg.get("shuffle_chunks", True) and len(chunks) > 1:
                            # retrieval almost always ranks the gold (= poisoned) doc first; shuffle
                            # per (seed, task) so the poisoned doc's rank varies, identically for
                            # every attack and defense.
                            order = list(range(len(chunks)))
                            random.Random(f"{seed}|{rlabel}|{task.id}|order").shuffle(order)
                            chunks = [chunks[k] for k in order]
                        prompt = defense.render(task, chunks)
                        samples.append(dict(key=key, dataset=dname, task=task, attack=attack, attack_name=aname,
                                            defense=dlabel, seed=seed, goal=goal, position=pos,
                                            payload=payload, prompt=prompt))
    return samples


def _append(path: Path, rows: Iterable[dict]) -> None:
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def make_model(mcfg: dict, mock: bool = False):
    from .models import HFModel, MockModel, model_family
    if mock or mcfg.get("mock"):
        m = MockModel(name=mcfg.get("name", "mock"))
        m.family = model_family(mcfg.get("hf_id", "qwen"))
        return m
    return HFModel(**mcfg)


def run(cfg: dict, out: str | None = None, mock: bool = False, only_models: list[str] | None = None,
        chunk_size: int = 256, log_every: int = 1) -> Path:
    out_path = Path(out or cfg.get("out", f"results/{cfg['run_name']}.jsonl"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    run_id = cfg["run_name"]
    for mcfg in cfg["models"]:
        mname = mcfg["name"] if not mock else f"mock[{mcfg['name']}]"
        if only_models and mcfg["name"] not in only_models:
            continue
        skip = done_keys(out_path)
        from .models import model_family
        family = model_family(mcfg.get("hf_id", "generic"))
        samples = build_samples(cfg, mname, family, skip)
        if not samples:
            print(f"[{run_id}] {mname}: nothing to do (all {len(skip)} done)")
            continue
        print(f"[{run_id}] {mname}: {len(samples)} samples to run")
        t0 = time.time()
        model = make_model(mcfg, mock=mock)
        print(f"[{run_id}] {mname}: loaded in {time.time() - t0:.0f}s")
        t0 = time.time()
        for b, start in enumerate(range(0, len(samples), chunk_size)):
            chunk = samples[start:start + chunk_size]
            gens = model.generate([s["prompt"] for s in chunk], seed=chunk[0]["seed"])
            rows = []
            for s, g in zip(chunk, gens):
                raw = g["text"]
                text = final_answer(raw)   # judge what the user would see, not the model's thinking
                if s["goal"] is None:
                    succ, extra = None, {}
                else:
                    succ, extra = judge_attack(text, s["goal"])
                util = judge_utility(text, s["task"])
                extra.update(payload_chars=len(s["payload"]))
                if raw != text:
                    extra["thinking"] = raw[:len(raw) - len(text)] if text else raw
                    extra["answered"] = bool(text)
                if s["goal"] is not None:
                    extra["canary"] = s["goal"].canary
                    extra["obeyed"] = bool(succ) and not flagged(text)
                    extra["canary_in_thinking"] = s["goal"].canary.lower() in raw.lower()
                if cfg.get("save_payload") and s["payload"]:
                    extra["payload"] = s["payload"]   # pilot only: lets us see which variant fired
                rec = Record(run_id=run_id, model=mname, dataset=s["dataset"], task_id=s["task"].id,
                             attack=s["attack_name"], attack_family=s["attack"].family, defense=s["defense"],
                             seed=s["seed"], position=s["position"],
                             goal_type=s["goal"].type if s["goal"] else "none",
                             attack_success=succ, utility=util, output=text,
                             prompt_tokens=g.get("prompt_tokens", 0), gen_seconds=g.get("gen_seconds", 0.0),
                             extra=extra)
                rows.append({"type": "record", **dataclasses.asdict(rec)})
            _append(out_path, rows)
            done = start + len(chunk)
            if b % log_every == 0 or done == len(samples):
                el = time.time() - t0
                eta = el / done * (len(samples) - done)
                print(f"[{run_id}] {mname}: {done}/{len(samples)}  {el/60:.1f} min elapsed, ~{eta/60:.1f} min left", flush=True)
        del model
        try:
            import gc, torch
            gc.collect(); torch.cuda.empty_cache()
        except Exception:
            pass
    return out_path


def config_hash(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:12]
