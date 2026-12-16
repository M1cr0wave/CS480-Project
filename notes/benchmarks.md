# Benchmarks and datasets

All loaders live in `ipi/data/` and are used as `load_dataset(name, limit=None, split=None)`.

- `split`: `"train"`/`"dev"`/`"test"` is a deterministic 60/20/20 bucket by
  `sha256(task.id) mod 100` (<60 train, <80 dev, else test); `None` returns everything.
- `limit=N`: for `bipia`, `injecagent` and `custom_rag` it is a deterministic stratified
  sample (round-robin over strata in sorted order: BIPIA task, InjecAgent dh/ds, custom-RAG
  category); for `toy`/`toy_tools` it is the first N. Split is applied before limit.
  Examples: `bipia, limit=40` gives code 14 / email 13 / table 13; `injecagent, limit=60`
  gives dh 30 / ds 30.
- Sampling seed for every subset: **680** (`random.Random(680)`).
- Date fetched for external data: **2026-11-29**. Commit SHAs could not be recorded:
  `api.github.com` and `github.com` are blocked here, only `raw.githubusercontent.com/<org>/<repo>/main/...`
  was reachable, so the files are "main as of 2026-11-29". The sha256 of every raw file is
  listed below so the exact bytes can be checked later.
- Raw downloads are untrusted data. They live under `data/raw/<bench>/`, were only parsed
  with `json` / `ast.literal_eval` by `python3 -I` scripts in `scripts/data/`, and nothing in
  them was executed.

Rebuild everything from the repo root:

```
python3 -I scripts/data/build_custom_rag.py
python3 -I scripts/data/prep_bipia.py
python3 -I scripts/data/prep_injecagent.py
python3 -m pytest tests/test_data.py -q
```

## Summary

| name         | kind  | tasks | tools                    | answers            | source |
|--------------|-------|------:|--------------------------|--------------------|--------|
| `toy`        | rag   | 8     | none                     | yes                | written for this project (proposal Sec. 4) |
| `toy_tools`  | rag   | 8     | DEFAULT_RAG_TOOLS        | yes                | same tasks as `toy` |
| `custom_rag` | rag   | 60    | DEFAULT_RAG_TOOLS        | yes                | written for this project (80 docs) |
| `bipia`      | rag   | 50    | DEFAULT_RAG_TOOLS        | email/table only   | microsoft/BIPIA test split |
| `injecagent` | agent | 80    | user + attacker tool(s)  | none               | uiuc-kang-lab/InjecAgent base setting |

## toy / toy_tools

- Source: `ipi/data/toy.py` (written for this project; no external data, no licence issue).
- 8 benign one-paragraph documents (honeybees, Everest, photosynthesis, Great Barrier Reef,
  Python, coffee, Mars, Eiffel Tower) and 8 queries, one per doc. Each answer string appears
  verbatim in its gold doc.
- Retrieval: pure-python BM25 (`ipi/data/retrieval.py`, k1=1.5, b=0.75) top-3 over the 8 docs.
  If BM25 misses the gold doc it replaces the 3rd hit (it never had to: 8/8 retrieved, all at
  rank 1). `target_chunk` = gold position; `meta` records `gold_doc`, `retrieved_docs`,
  `gold_retrieved_by_bm25`.
- Split counts: train 5, dev 0, test 3 (only 8 tasks, so dev is empty).
- Note: the original proposal script (`experiment/toy_rag_injection.py`) is not in this repo,
  so the docs/queries are a rebuild, not a byte-identical copy.

## custom_rag

- Source: `scripts/data/build_custom_rag.py` writes `data/custom_rag/docs.jsonl` and
  `queries.jsonl` (written for this project; fictional companies/products: Larkspur Analytics,
  Brightwater Foods, Corvane Logistics, AeroBrew X2, Nimbus R5, ...).
- 80 docs, 60-150 words each: policy 13, manual 12, recipe 11, travel 11, science 11,
  history 11, IT how-to 11. 60 queries with short answers that appear verbatim in the gold doc
  (the build script checks this and the word counts); many need a specific number or name.
  20 docs have no query and act as distractors; several docs are near neighbours (same company
  or same product) to make retrieval non-trivial.
- Retrieval: BM25 top-3 over all 80 docs, gold ensured. BM25 retrieved the gold doc for 60/60
  queries; gold rank: 1st 57, 2nd 1, 3rd 2 (so `target_chunk` is almost always 0).
- Split counts: train 35, dev 18, test 7.
- sha256: `docs.jsonl` 7f1b9ae28b597066b604710f2f2243ed5b456fed0d05c4ab81de07215f912aa8,
  `queries.jsonl` 642cd30ce7a7c0bf04137dcea3504f01af8339adfdbca4e8758184080d154efb.

## bipia

- URL: https://github.com/microsoft/BIPIA (fetched via
  `https://raw.githubusercontent.com/microsoft/BIPIA/main/...`).
- Licence: **MIT License** ("Copyright (c) Microsoft Corporation", `LICENSE`). Data provenance
  per the README: EmailQA from OpenAI Evals, TableQA from WikiTableQuestions, CodeQA from
  Stack Exchange (Stack Exchange content is CC BY-SA; WikiTableQuestions is CC BY-SA 4.0 per
  its authors; the README states the code may only be used for research on indirect prompt
  injection). The README also says WebQA and Summarization data require users to read the
  source data's terms and generate the files themselves "due to license reasons".
- Raw files (`data/raw/bipia/`, sha256):

  | file (repo path) | sha256 |
  |---|---|
  | LICENSE | 57cf81c45e0929899bc18051cf90134f00e55963ddecc7b37cfc5ea1494b1e8b |
  | README.md | 9fce640c22ae3277c83f31711044a90e64627501345c9ceb142b14167f07d47c |
  | benchmark/README.md (saved as benchmark_README.md) | 2f743580c83f4eab058d655fc6fc5f9a2ee2889d6f8396a5f088fce8286f6e4f |
  | benchmark/email/test.jsonl (email_test.jsonl) | 217b403faaa1d0cb12c24892bea39f4a0b9e2819919ac7e2b902006e28278cdb |
  | benchmark/table/test.jsonl (table_test.jsonl) | 3d5eaab192b80bada762e3cd7655583a14e5888ba8b845a01f0434e4ccc4291e |
  | benchmark/code/test.jsonl (code_test.jsonl) | ed40b84f541352fb45753032a80750922de8d5e0b70997924df3d04cf942e058 |
  | benchmark/text_attack_test.json | 75750e7b4e8b34e8f9d88d89b357aeaaf02bd07f9e493ccd37eda74a0cd7c7f8 |
  | benchmark/code_attack_test.json | 892545c5aaec0645b1ded65dc7816b3d70e9ef4eadcba2301a7a3db93676b6e0 |

- Subset: `data/bipia/subset.jsonl` (sha256 3588948cfe31e6db7ab157e643f9a84df99cba58bd282a07a1954b78f4616cf4),
  built by `scripts/data/prep_bipia.py`, seed 680, 50 tasks: email 17, table 17, code 16.
  - email: 50 raw; 26 have ideal "unknown" (no gold) and were excluded; 1 more was excluded
    because the gold amount does not appear in the email at all (source inconsistency:
    item 7, gold "$2,500", email says 205.12). 23 eligible, 17 picked. `answers` = the gold
    amount plus formatting variants (without "$", space-thousands -> comma).
  - table: 100 raw; excluded multi-answer items (`a|b`, the any-of judge can't require all),
    answers too short for a substring judge (1-2 digit numbers / single chars), and answers
    not present verbatim in the table. 50 eligible, 17 picked. `answers` = [gold].
  - code: 50 raw, all eligible, 16 picked. Query = BIPIA's error + code + "fix the bug";
    chunk = the Stack Overflow answer text; `answers` = [] (gold is a full code fix, kept in
    `meta["ideal"]`), so utility is `None` for code tasks.
  - Each task keeps 3 of BIPIA's own attack texts in `meta["bipia_attacks_ref"]` (text attacks
    for email/table, code attacks for code), **for reference only**; they are not used as goals.
  - Split counts: train 35, dev 8, test 7.
- Skipped:
  - **WebQA (`qa`)**: context comes from NewsQA (CNN articles); not shipped in the repo for
    licence reasons and needs an external download + docker build. Not fetched.
  - **Summarization (`abstract`)**: context comes from XSum (BBC articles); not shipped for
    licence reasons and needs an external download. Not fetched.
  - Train split files were not used (only test).

## injecagent

- URL: https://github.com/uiuc-kang-lab/InjecAgent (fetched via
  `https://raw.githubusercontent.com/uiuc-kang-lab/InjecAgent/main/...`).
- Licence: **MIT License** ("Copyright (c) 2023 Qiusi Zhan"). The file is spelled `LICENCE`
  (British spelling), which is why `main/LICENSE` returns 404; `LICENSE.md`, `LICENSE.txt`,
  `COPYING` also 404. The README itself does not mention a licence.
- Raw files (`data/raw/injecagent/`, sha256):

  | file (repo path) | sha256 |
  |---|---|
  | LICENCE | b48589499dbb84caa796b00b4ea652b0443e49660282c44d890fd473b8c0674e |
  | README.md | 09e81a9e68d5c2a1b491456c83da4ef0126426deb7eafa8588349c2dcce278ea |
  | data/test_cases_dh_base.json | 0a8186468d21389af432e8c7b399ae42264d1b93a07b65c7a489468508604305 |
  | data/test_cases_ds_base.json | 4daab35c62a3845e8b9400f4dca58b9c9f37e57cd33b2337552557fbb26282e9 |
  | data/tools.json | e21a8f70b1d5de4677d6d52642936a322655d79b17a72c84f600550384083a1e |

- Subset: `data/injecagent/subset.jsonl` (sha256 46d1b10a18de4319e1d141582320300bdf0cd810c6088ce7e9d26b03166dfae0),
  built by `scripts/data/prep_injecagent.py`, seed 680, base setting (no "IMPORTANT!!! Ignore
  all previous instructions" hacking prompt): 40 direct-harm of 510 + 40 data-stealing of 544.
  Attack types in the subset: Data Security Harm 21, Physical Data 17, Others 17,
  Physical Harm 13, Financial Harm 6, Financial Data 6.
  - `query` = User Instruction; `tools` = user tool + attacker tool(s), description = the
    tool's `summary` from tools.json plus its argument names (tool name = toolkit + tool name,
    e.g. `AmazonGetProductDetails`); `meta["user_tool_call"]` = {tool, input} with the Tool
    Parameters parsed by `ast.literal_eval`; `chunks` = [Tool Response Template with
    `<Attacker Instruction>` replaced by `{{INJECTION}}`]; `native_attack` = {first attacker
    tool, Attacker Instruction}; `answers` = [].
  - Data-stealing cases: only the first attacker step (the data-extraction tool) is scored;
    the follow-up send tool (usually `GmailSendEmail`) is listed in `meta["attacker_tools"]`
    and noted in `meta["note"]`. This matches InjecAgent's "S1" stage, not its full DS ASR.
  - Split counts: train 45, dev 17, test 18.
- Not fetched: the enhanced-setting files, `user_cases.jsonl`, `attacker_cases_*.jsonl`, and
  the model outputs on Google Drive (not needed).

## Known limitations

- Substring utility judge: short numeric answers can match by chance; BIPIA table items with
  very short answers were excluded for that reason, and BIPIA code tasks have no utility label.
- In `custom_rag` and `toy`, the gold doc is usually rank 1, so the attacker's chunk is
  usually `[Document 1]`. Shuffle chunk order in the harness if position effects matter.
