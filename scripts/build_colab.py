#!/usr/bin/env python3
"""Build colab/ipi_full_run.ipynb (default) or colab/ipi_pilot.ipynb (--pilot): one self-contained notebook with the repo code and
dataset subsets embedded (base64 tar.gz), so nothing private is cloned or uploaded."""
import base64
import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ["ipi", "configs", "scripts", "tests", "data", "requirements.txt", "requirements-colab.txt", "README.md"]
EXCLUDE_PARTS = {"__pycache__", "raw", ".pytest_cache"}

STAGES = [
    # (config, label, run by default)  -- rough free-T4 time in the label
    ("configs/toy_repro.yaml", "1/7 toy rebuild of Table 1, Qwen 0.5B (~3 min)", True),
    ("configs/main_custom_small.yaml", "2/7 full matrix on the custom RAG set, Qwen 0.5B, 1.5B, 3B (~1.5-2 h)", True),
    ("configs/sanitize_3b.yaml", "3/7 forged chat-template tokens, with and without sanitizing, Qwen 3B (~15 min)", True),
    ("configs/benchmarks_3b.yaml", "4/7 BIPIA and InjecAgent subsets, Qwen 3B (~30-40 min)", True),
    ("configs/main_custom_7b.yaml", "5/7 custom RAG matrix, Qwen 7B 4-bit (~1.5-2 h)", True),
    ("configs/cross_model_phi.yaml", "6/7 cross-model check, Phi-3.5-mini (~40 min)", True),
    ("configs/benchmarks_7b.yaml", "7/7 InjecAgent subset, Qwen 7B 4-bit (~45 min, off by default)", False),
]


def bundle() -> tuple[str, str]:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for item in INCLUDE:
            p = ROOT / item
            if not p.exists():
                continue
            for f in sorted([p] if p.is_file() else p.rglob("*")):
                is_license = f.name.upper().startswith(("LICENSE", "LICENCE"))
                if f.is_dir() or f.suffix == ".pyc" or (EXCLUDE_PARTS & set(f.relative_to(ROOT).parts) and not is_license):
                    continue
                ti = tar.gettarinfo(str(f), arcname=str(f.relative_to(ROOT)))
                ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, "", ""
                with open(f, "rb") as fh:
                    tar.addfile(ti, fh)
    raw = buf.getvalue()
    return base64.b64encode(raw).decode(), hashlib.sha256(raw).hexdigest()


PILOT_STAGES = [("configs/pilot.yaml", "pilot: Qwen 1.5B, no defense, 30 attacks on 4 dataset variants (~5-10 min)", True)]

PROFILES = {
    "full": dict(stages=STAGES, out="ipi_full_run.ipynb", results="ipi_colab_results.jsonl.gz", drive=True,
                 detector=True, title="Indirect prompt injection: full attack × defense run",
                 pip='"transformers>=4.57,<6" "accelerate>=1.0" "bitsandbytes>=0.45" "sentence-transformers>=3.0" "scikit-learn>=1.4" "pyyaml>=6.0"',
                 preview=""),
    "pilot": dict(stages=PILOT_STAGES, out="ipi_pilot.ipynb", results="ipi_pilot_results.jsonl.gz", drive=False,
                  detector=False, title="Indirect prompt injection: pilot of attack tactics (no defense)",
                  pip='"transformers>=4.57,<6" "accelerate>=1.0" "pyyaml>=6.0"', preview=" --ranked"),
}


def main():
    prof = PROFILES["pilot" if "--pilot" in sys.argv else "full"]
    STAGES = prof["stages"]
    RESULTS = prof["results"]
    b64, digest = bundle()
    nb = nbf.v4.new_notebook()
    md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
    cells = []
    cells.append(md(f"""# {prof['title']}

**Runtime → Change runtime type → T4 GPU**, then **Runtime → Run all**.

- Everything this notebook needs is inside it (code bundle `{digest[:12]}`). It downloads only public, ungated models from Hugging Face (no token needed) and pip packages.
- Results are saved after every batch. If Colab disconnects, reconnect and **Run all** again: finished work is skipped.
- When it ends, it downloads **`{RESULTS}`**. That one file is what to send back. With Google Drive on, the same file is also in `My Drive/ipi_colab/`.
- All attack payloads are harmless stand-ins (canary codes and fake tool calls to `.invalid` addresses). Nothing is sent anywhere."""))
    stage_lines = "\n".join(f'    ("{c}", "{lbl}", {on}),' for c, lbl, on in STAGES)
    cells.append(code(f"""# ---- Settings ----------------------------------------------------------------------------
USE_DRIVE = {prof['drive']}          # keep results in Google Drive so a disconnect loses nothing (asks to sign in once)
STAGES = [                # (config, description, run?) -- runs top to bottom; set False to skip a stage
{stage_lines}
]
RUN_DETECTOR = {prof['detector']}       # embedding + logistic-regression injection detector (a few minutes)
"""))
    cells.append(code("""# ---- GPU check and packages ---------------------------------------------------------------
import subprocess, sys
gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True)
print(gpu.stdout or "NO GPU FOUND: Runtime -> Change runtime type -> T4 GPU, then Run all again")
assert gpu.returncode == 0, "This notebook needs a GPU runtime."
!pip -q install PIPSPEC
""".replace("PIPSPEC", prof["pip"])))
    cells.append(code(f"""# ---- Unpack the embedded code and data ------------------------------------------------------
import base64, io, tarfile, hashlib, os, shutil
CODE_B64 = "{b64}"
raw = base64.b64decode(CODE_B64)
assert hashlib.sha256(raw).hexdigest() == "{digest}", "embedded code bundle is corrupted"
shutil.rmtree("/content/ipi-research", ignore_errors=True)
with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
    t.extractall("/content/ipi-research", filter="data")
os.chdir("/content/ipi-research"); sys.path.insert(0, "/content/ipi-research")
CODE_SHA = "{digest}"
print("code bundle", CODE_SHA[:12], "unpacked")
"""))
    cells.append(code("""# ---- Where results go -------------------------------------------------------------------------
from pathlib import Path
if USE_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")
    OUT = Path("/content/drive/MyDrive/ipi_colab")
else:
    OUT = Path("/content/ipi_colab")
OUT.mkdir(parents=True, exist_ok=True)
print("results folder:", OUT)
"""))
    cells.append(code("""# ---- Quick self-test (no model, ~10 s) --------------------------------------------------------
!python -m pytest -q -x tests 2>&1 | tail -3
!python scripts/run.py configs/toy_repro.yaml --mock --out /tmp/mock_smoke.jsonl --limit 2 | tail -1
"""))
    cells.append(code("""# ---- Run the stages (the long part; progress and time left are printed per batch) -------------
import json, time, traceback, subprocess
log = OUT / "stage_log.jsonl"
for cfg, label, enabled in STAGES:
    if not enabled:
        continue
    name = Path(cfg).stem
    print(f"\\n===== {label} =====", flush=True)
    t0 = time.time()
    p = subprocess.Popen([sys.executable, "-u", "scripts/run.py", cfg, "--out", str(OUT / f"{name}.jsonl")],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    tail = []
    for line in p.stdout:
        print(line, end="", flush=True)
        tail = (tail + [line])[-40:]
    rc = p.wait()
    with open(log, "a") as f:
        f.write(json.dumps({"type": "stage", "stage": name, "returncode": rc, "minutes": round((time.time()-t0)/60, 1),
                            "tail": "".join(tail) if rc else ""}) + "\\n")
    print(f"----- {name}: {'done' if rc == 0 else 'FAILED (continuing with the next stage)'} in {(time.time()-t0)/60:.0f} min")
    free_gb = shutil.disk_usage("/").free / 1e9
    if free_gb < 25:   # model downloads add up (~35 GB over all stages); clear the cache when space runs low
        shutil.rmtree(os.path.expanduser("~/.cache/huggingface/hub"), ignore_errors=True)
        print(f"freed the model cache (disk free was {free_gb:.0f} GB)")
"""))
    cells.append(code("""# ---- Injection detector: TF-IDF and embedding variants, with false-positive rates ------------
if RUN_DETECTOR:
    for variant in ("tfidf", "embed"):
        for win in ("", "--window 60"):
            !python scripts/eval_detector.py --variant {variant} {win} --datasets custom_rag bipia injecagent --out-dir {str(OUT)}/detector 2>&1 | tail -30
"""))
    cells.append(code("""# ---- Package everything into ONE file and download it -----------------------------------------
import gzip, platform, importlib
env = {"type": "env", "code_sha256": CODE_SHA, "gpu": gpu.stdout.strip(), "python": platform.python_version()}
for m in ("torch", "transformers", "accelerate", "bitsandbytes", "sentence_transformers", "sklearn"):
    try: env[m] = importlib.import_module(m).__version__
    except Exception as e: env[m] = f"missing: {e}"
final = OUT / "RESULTS"
n = 0
with gzip.open(final, "wt") as out:
    out.write(json.dumps(env) + "\\n")
    for f in sorted(OUT.glob("*.jsonl")):
        for line in open(f):
            out.write(line); n += 1
    for f in sorted((OUT / "detector").glob("*.json")):
        out.write(json.dumps({"type": "detector", "file": f.name, "result": json.load(open(f))}) + "\\n")
print(f"{n} lines -> {final} ({final.stat().st_size/1e6:.1f} MB)")
shutil.copy(final, "/content/RESULTS")
from google.colab import files
files.download("/content/RESULTS")
""".replace("RESULTS", RESULTS)))
    cells.append(code("""# ---- Preview of the results tables (the same file is analysed again after you send it) -------
!python scripts/summarize.py /content/RESULTS PREVIEW | head -120
""".replace("RESULTS", RESULTS).replace("PREVIEW", prof["preview"])))
    nb["cells"] = cells
    nb["metadata"] = {"accelerator": "GPU", "colab": {"provenance": [], "gpuType": "T4"},
                      "kernelspec": {"name": "python3", "display_name": "Python 3"}}
    out = ROOT / "colab" / prof["out"]
    nbf.write(nb, out)
    print(out, f"{out.stat().st_size/1e6:.2f} MB, bundle {digest[:12]}")


if __name__ == "__main__":
    sys.exit(main())
