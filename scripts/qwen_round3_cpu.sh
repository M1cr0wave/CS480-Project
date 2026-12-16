#!/usr/bin/env bash
# Round 3 on a CPU-only machine that can reach Hugging Face: Qwen3-0.6B and Qwen3-1.7B, thinking off
# (600 samples each) then thinking on (80 samples each, up to 768 new tokens). Real RAG system prompt.
#   bash scripts/qwen_round3_cpu.sh setup    # packages, both models, tests, mock run (~5 min)
#   bash scripts/qwen_round3_cpu.sh start    # background run, resumes if restarted (several hours on 4 cores)
#   bash scripts/qwen_round3_cpu.sh status
#   bash scripts/qwen_round3_cpu.sh pack     # results/qwen_round3_results.jsonl.gz (works on a partial run)
set -euo pipefail
cd "$(dirname "$0")/.."
LOG=results/qwen_round3.log
mkdir -p results
case "${1:-}" in
  setup)
    python3 -c "import torch" 2>/dev/null || pip install -q torch --index-url https://download.pytorch.org/whl/cpu || pip install -q torch
    pip install -q "transformers>=4.57,<6" "accelerate>=1.0" "pyyaml>=6.0" "huggingface_hub" "pytest"
    python3 -c "from huggingface_hub import snapshot_download as s; [print(s(m)) for m in ('Qwen/Qwen3-0.6B','Qwen/Qwen3-1.7B')]"
    python3 -m pytest -q -x tests 2>&1 | tail -1
    python3 scripts/run.py configs/qwen_round3_nothink.yaml --mock --out /tmp/r3_mock.jsonl --limit 1 | tail -1
    echo "setup ok; cores: $(nproc)" ;;
  start)
    if pgrep -f "qwen_round3_" >/dev/null && pgrep -f "scripts/run.py" >/dev/null; then echo "already running"; exit 0; fi
    nohup bash -c "python3 -u scripts/run.py configs/qwen_round3_nothink.yaml --out results/qwen_round3_nothink.jsonl && \
                   python3 -u scripts/run.py configs/qwen_round3_think.yaml --out results/qwen_round3_think.jsonl" >> "$LOG" 2>&1 &
    echo "started (pid $!); log: $LOG" ;;
  status)
    pgrep -f "scripts/run.py configs/qwen_round3" >/dev/null && echo "running" || echo "not running"
    grep -E "samples to run|min elapsed|Error|Traceback" "$LOG" 2>/dev/null | tail -2 || true
    for p in nothink think; do f=results/qwen_round3_$p.jsonl; echo "$p records: $( [ -f $f ] && wc -l < $f || echo 0 ) of $([ $p = nothink ] && echo 1200 || echo 160)"; done ;;
  pack)
    python3 - <<'PY'
import gzip, json, platform, importlib, hashlib, os
out = "results/qwen_round3_results.jsonl.gz"
env = {"type": "env", "where": "cpu", "cores": os.cpu_count(), "python": platform.python_version()}
for m in ("torch", "transformers"):
    env[m] = importlib.import_module(m).__version__
n = 0
with gzip.open(out, "wt") as f:
    f.write(json.dumps(env) + "\n")
    for p in ("results/qwen_round3_nothink.jsonl", "results/qwen_round3_think.jsonl"):
        if os.path.exists(p):
            for line in open(p):
                f.write(line); n += 1
print(n, "records ->", out, os.path.getsize(out), "bytes, sha256", hashlib.sha256(open(out, "rb").read()).hexdigest()[:16])
PY
    ;;
  *) echo "usage: $0 setup|start|status|pack"; exit 1 ;;
esac
