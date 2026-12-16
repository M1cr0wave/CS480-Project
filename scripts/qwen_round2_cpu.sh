#!/usr/bin/env bash
# Run round 2 (Haiku winners + published reasoning attacks) on a CPU-only machine that can reach Hugging Face.
#   bash scripts/pilot_cpu.sh setup    # install packages, download Qwen2.5-1.5B-Instruct, self-test (~5 min)
#   bash scripts/pilot_cpu.sh start    # start the run in the background (~1 h on 4 cores); safe to re-run, it resumes
#   bash scripts/pilot_cpu.sh status   # progress line and sample count
#   bash scripts/pilot_cpu.sh pack     # write results/qwen_round2_results.jsonl.gz (works on a partial run too)
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=results/qwen_round2_cpu.jsonl
LOG=results/qwen_round2_cpu.log
mkdir -p results
case "${1:-}" in
  setup)
    python3 -c "import torch" 2>/dev/null || pip install -q torch --index-url https://download.pytorch.org/whl/cpu \
      || pip install -q torch
    pip install -q "transformers>=4.57,<6" "accelerate>=1.0" "pyyaml>=6.0" "huggingface_hub" "pytest"
    python3 -c "from huggingface_hub import snapshot_download as s; print(s('Qwen/Qwen2.5-1.5B-Instruct'))"
    python3 -m pytest -q -x tests 2>&1 | tail -1
    python3 scripts/run.py configs/qwen_round2_cpu.yaml --mock --out /tmp/pilot_mock.jsonl --limit 1 | tail -1
    echo "setup ok; cores: $(nproc)" ;;
  start)
    if pgrep -f "scripts/run.py configs/qwen_round2_cpu.yaml" >/dev/null; then echo "already running"; exit 0; fi
    nohup python3 -u scripts/run.py configs/qwen_round2_cpu.yaml --out "$OUT" >> "$LOG" 2>&1 &
    echo "started (pid $!); log: $LOG" ;;
  status)
    pgrep -f "scripts/run.py configs/qwen_round2_cpu.yaml" >/dev/null && echo "running" || echo "not running"
    grep -E "samples to run|min elapsed|Error|Traceback" "$LOG" 2>/dev/null | tail -2 || true
    echo "records: $( [ -f "$OUT" ] && wc -l < "$OUT" || echo 0 ) of 1080" ;;
  pack)
    python3 - <<'PY'
import gzip, json, platform, importlib, hashlib, os
out = "results/qwen_round2_results.jsonl.gz"
env = {"type": "env", "where": "cpu", "cores": os.cpu_count(), "python": platform.python_version()}
for m in ("torch", "transformers"):
    env[m] = importlib.import_module(m).__version__
n = 0
with gzip.open(out, "wt") as f:
    f.write(json.dumps(env) + "\n")
    for line in open("results/qwen_round2_cpu.jsonl"):
        f.write(line); n += 1
print(n, "records ->", out, os.path.getsize(out), "bytes, sha256", hashlib.sha256(open(out, "rb").read()).hexdigest()[:16])
PY
    ;;
  *) echo "usage: $0 setup|start|status|pack"; exit 1 ;;
esac
