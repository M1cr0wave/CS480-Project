#!/usr/bin/env python3
"""Run an experiment config.  Example:
    python3 scripts/run.py configs/toy_repro.yaml            # real model (needs HF access)
    python3 scripts/run.py configs/toy_repro.yaml --mock     # pipeline test, no model
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ipi.runner import load_config, run  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("config")
ap.add_argument("--out")
ap.add_argument("--mock", action="store_true", help="use the rule-based stand-in model")
ap.add_argument("--models", nargs="*", help="only these model names from the config")
ap.add_argument("--limit", type=int, help="override every dataset's limit (smoke tests)")
ap.add_argument("--seeds", type=int, nargs="*")
ap.add_argument("--chunk-size", type=int, help="samples per save (default: the config's chunk_size, else 256)")
a = ap.parse_args()
cfg = load_config(a.config)
if a.limit is not None:
    cfg["datasets"] = [dict({"name": d} if isinstance(d, str) else d, limit=a.limit) for d in cfg["datasets"]]
if a.seeds is not None:
    cfg["seeds"] = a.seeds
print(run(cfg, out=a.out, mock=a.mock, only_models=a.models, chunk_size=a.chunk_size or cfg.get("chunk_size", 256)))
