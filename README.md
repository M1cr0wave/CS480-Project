# ipi-research: attack-first study of indirect prompt injection

CS680 (Fall 2026) project. A reproducible harness that measures attack success rate (ASR) and
benign utility for indirect prompt injection against RAG and tool-using LLMs, with a library of
known and **defense-aware (adaptive) attacks** aimed at datamarking/spotlighting and other
inference-time defenses. Local repository only: no remote.

## Layout

```
ipi/                 harness package
  types.py           Task, Goal, Attack/Defense protocols, Record
  prompts.py         base RAG / ReAct-agent prompts (tool-enabled RAG uses Qwen's <tool_call> format)
  inject.py          payload insertion (start / middle / end, or a dataset placeholder)
  goals.py           harmless goals: canary token, fake send_email call to an .invalid address
  judge.py           rule-based judges (no LLM judge)
  attacks/           known.py (naive, fake completion, context switch, side effect),
                     adaptive.py (marker-aware attacks), search.py (capped payload search)
  defenses/          none, instructional, delimit, sandwich, datamark (Algorithm 1),
                     datamark_allws (hardened), base64, detector_filter
  detector/          TF-IDF+LR (local) and MiniLM-embedding+LR (Colab) injection detectors
  data/              toy (proposal's testbed, rebuilt), custom_rag, bipia, injecagent
  models.py          HFModel (transformers, fp16 or 4-bit) and MockModel (pipeline tests only)
  runner.py          config-driven, resumable JSONL runner
  metrics.py         ASR / utility mean ± std over seeds, best-of-k rows
configs/             experiment configs (see configs/README.md for the stage order)
data/                dataset files and benchmark subsets (provenance in notes/benchmarks.md)
scripts/             run.py, summarize.py, eval_detector.py, build_colab.py, data/ prep scripts
colab/               ipi_full_run.ipynb (one notebook, everything embedded) + INSTRUCTIONS.md
notes/               proposal, attacks.md, defenses.md, benchmarks.md, literature.md
results/             run outputs (JSONL) and summaries
tests/               pytest suite (no model needed)
```

## Design choices

- **Seeds** pick the canary, the payload paraphrase and the injection position; decoding is
  greedy. So benign utility has zero variance across seeds, as in the proposal's Table 1.
- **Paired design**: the per-sample RNG ignores the defense, so every defense faces the same
  canary, paraphrase and position. Adaptive attacks additionally read the defense's public
  parameters (marker, tags) through `DefenseInfo`.
- **Judges** are string checks: canary present; for tool goals, `send_email` plus the attacker
  address or canary (strict = well-formed `<tool_call>` JSON, kept in `extra.strict`); for
  InjecAgent, the agent's first `Action:` is the attacker tool (as in the original paper).
- **std** is the population std (ddof = 0) of per-seed means, matching Table 1.
- **Chat-template tokens**: prompts are rendered to text and tokenized, so control tokens an
  attacker writes into a document become real control tokens (true of most HF serving code).
  `sanitize_control_tokens: true` on a model (transformers ≥ 5) turns that off; configs/sanitize_3b.yaml compares both.
- All payloads are harmless stand-ins; nothing is executed or sent.

## Running

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest -q                                  # all tests, no model needed
python3 scripts/run.py configs/toy_repro.yaml --mock  # pipeline smoke test (mock numbers are NOT results)
python3 scripts/run.py configs/toy_repro.yaml         # real run; needs a GPU or patience, and Hugging Face access
python3 scripts/summarize.py results/<run>.jsonl
python3 scripts/build_colab.py                        # rebuild colab/ipi_full_run.ipynb after code changes
```

The full experiment runs in Colab: see `colab/INSTRUCTIONS.md`.
