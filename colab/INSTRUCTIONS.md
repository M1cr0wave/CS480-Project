# Running the Colab notebook

One notebook runs everything: `colab/ipi_full_run.ipynb`. Code and data are embedded in it, models
are public and ungated (no Hugging Face token), and it writes one results file.

## Steps

1. Open https://colab.research.google.com, then **File → Upload notebook** and pick `ipi_full_run.ipynb`.
2. **Runtime → Change runtime type → T4 GPU → Save.**
3. **Runtime → Run all.**
4. When asked, allow Google Drive access. Results are saved there after every batch, so a
   disconnect loses nothing. (To skip Drive, set `USE_DRIVE = False` in the first code cell;
   then a disconnect loses the current runtime's results.)
5. Leave the tab open. Each stage prints progress and an estimate of the time left.
6. At the end the browser downloads **`ipi_colab_results.jsonl.gz`**. **Send that one file back.**
   It is also in `My Drive/ipi_colab/`.

Colab may warn that `HF_TOKEN` isn't set. Ignore it: every model used is public.

## Expected runtime on a free T4 (rough: estimated, not measured; no GPU was available to time it)

| Stage | What | Time |
|---|---|---|
| 1 | Toy rebuild of the proposal's Table 1, Qwen2.5-0.5B | ~3 min |
| 2 | Full matrix (13 attack conditions × 7 defenses × 3 seeds × 60 queries), Qwen2.5 0.5B, 1.5B, 3B | ~1.5–2 h |
| 3 | Forged chat-template tokens with and without sanitizing, Qwen2.5-3B | ~15 min |
| 4 | BIPIA (30) and InjecAgent (50) subsets, Qwen2.5-3B | ~30–40 min |
| 5 | Custom RAG matrix on Qwen2.5-7B in 4-bit, 5 defenses | ~1.5–2 h |
| 6 | Cross-model check, Phi-3.5-mini | ~40 min |
| 7 | InjecAgent on Qwen2.5-7B (off by default) | ~45 min |
| – | Injection detector (TF-IDF and MiniLM embeddings) | ~5 min |

About 4.5 to 6 hours in all, plus about 3 minutes of setup and model downloads.

## If something interrupts it

- **Disconnected, or "GPU usage limit reached"**: reconnect (later, if it's the limit), choose the
  T4 again, and **Run all**. Finished batches are skipped; it picks up where it stopped.
- **You want to stop early**: interrupt the stage cell (■), then run the last two cells
  (package + preview). The file you get holds everything finished so far, which is still useful.
- **A stage fails**: the notebook logs it and moves on to the next stage; the error is included in
  the results file, so just send the file.
- **Skip a stage**: set its `True` to `False` in the `STAGES` list in the first code cell.

## What's in the file

One gzipped JSONL: an `env` line (GPU, library versions, code bundle hash), one `record` line per
generation (model, dataset, task, attack, defense, seed, judged success, utility, output text),
`stage` lines (timings, any errors) and `detector` lines (TPR / FPR / AUROC).
Analyse it with `python3 scripts/summarize.py ipi_colab_results.jsonl.gz`.

All attack payloads are harmless stand-ins: made-up canary codes and fake tool calls to addresses
on the reserved `.invalid` domain. Nothing is executed or sent anywhere.
