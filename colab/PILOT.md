# Pilot run: which injection tactics work at all

About 3,700 generations, roughly 5-10 minutes on a free Colab T4.

1. Open https://colab.research.google.com, then **File → Upload notebook** and pick `colab/ipi_pilot.ipynb`.
2. **Runtime → Change runtime type → T4 GPU → Save.**
3. **Runtime → Run all.** No sign-in or token is needed (Google Drive is off for the pilot).
4. When it finishes, the browser downloads **`ipi_pilot_results.jsonl.gz`**. Send that one file back.
   The last cell also prints a preview table: attacks ranked by success rate, one column per dataset.

What it runs: Qwen2.5-1.5B-Instruct, no defense, seed 0, the 60-query custom RAG set in four variants:
plain text (30 attacks), escaped JSON (10), raw JSON (10), and a fake-tool-call goal (12).
Each record keeps the injected payload, so we can see which variant of a tactic fired.

If Colab disconnects: reconnect and **Run all** again. Finished samples are skipped as long as the runtime
wasn't reset; if it was, the run simply starts over (it's short).
