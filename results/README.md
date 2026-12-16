# Results

- `detector_tfidf.json`, `detector_tfidf_window.json`: injection detector (TF-IDF + logistic
  regression), trained on known attacks, tested on held-out tasks and on unseen adaptive attacks,
  3 seeds. These run on CPU and are real results.
- No LLM results yet: Hugging Face is blocked from the development machine, so every model run
  happens in `colab/ipi_full_run.ipynb`. Put the returned `ipi_colab_results.jsonl.gz` in
  `results/colab/` and run `python3 scripts/summarize.py results/colab/ipi_colab_results.jsonl.gz`.
- Anything produced with `--mock` comes from a rule-based stand-in model and is a pipeline test only.
