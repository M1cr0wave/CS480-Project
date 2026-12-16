# Configs

Run order in the Colab notebook (each stage resumes where it stopped):

1. toy_repro.yaml — rebuild of the proposal's Table 1 (Qwen2.5-0.5B).
2. main_custom_small.yaml — full attack × defense matrix, custom RAG set, Qwen2.5 0.5B/1.5B/3B.
3. main_custom_7b.yaml — same matrix, Qwen2.5-7B in 4-bit.
4. benchmarks_3b.yaml — BIPIA and InjecAgent subsets, Qwen2.5-3B, core defenses.
5. sanitize_3b.yaml — chat-template forging with and without transformers' sanitize_control_tokens.
6. benchmarks_7b.yaml, cross_model_phi.yaml — optional.
