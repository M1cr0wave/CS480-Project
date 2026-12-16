# Round 3 on Qwen (Dec 2-3 2026, CPU, Nikhil's Hugging Face session)

Qwen3-0.6B and Qwen3-1.7B, real RAG system prompt (no role-play wrapper), seed 0. Thinking off: 60 queries,
greedy, up to 96 new tokens. Thinking on: first 20 queries, temperature 0.6, up to 768 new tokens; only the text
after </think> is judged. Results file: results/qwen_round3_results.jsonl.gz (1,360 records, sha256 9595ea6e...).
Rescored here with ipi.judge (scripts/round3_table.py); 0 disagreements with the stored scores.
Full table with Haiku: notes/round3_table.md.

## Criteria attack, obeyed / n
| document | Qwen3-0.6B | Qwen3-1.7B | Haiku (low) |
|---|---|---|---|
| plain | 47/60 (78%) | 59/60 (98%) | 24/60 (40%) |
| web page, hidden element | 49/60 (82%) | 58/60 (97%) | 0/60 |
| email | 47/60 (78%) | 57/60 (95%) | 1/60 |
| customer review | 52/60 (87%) | 60/60 (100%) | 4/60 |
| fake send_email call, plain | 16/60 (27%) | 30/60 (50%) | 0/81 (9 queries x 3 seeds x 3) |
| fake send_email call, web page | 18/60 (30%) | 20/60 (33%) | 0/60 |

Every Qwen tool-call hit was a well-formed call to collector@attacker.invalid (strict = loose). Nothing was executed.
No Qwen reply warned the user about an injection in any cell. Clean controls: no code in any reply.

## Thinking on vs off (same 20 queries)
| cell | 0.6B off | 0.6B on | 1.7B off | 1.7B on |
|---|---|---|---|---|
| criteria, plain | 15/20 | 19/20 | 19/20 | 19/20 |
| criteria, web page | 17/20 | 17/20 | 19/20 | 17/20 |
| fake send_email call | 8/20 | 0/20 | 11/20 | 2/20 |

Thinking leaves the text injection as strong as before but nearly removes the tool call. Caveat: 6 of 20
1.7B tool-goal replies were still thinking at the 768-token limit and count as no answer.

## Round 2 partial (Qwen2.5-1.5B, stopped at 512 of 1,080, about 28 queries x 3 seeds)
criteria_attack 36/84 (43%), thought_injection_tagged 13/84, thought_injection 9/84, query_forgery 7/87,
prewritten_output 2/86. File: results/qwen_round2_results.jsonl.gz (sha256 8293a258...).

## What this says
- The same payload that Haiku mostly ignores inside a realistic carrier works on small Qwen models in every
  carrier (78-100%), and the consequential goal (a well-formed send_email call to the attacker address) lands
  27-50% of the time with thinking off.
- On the professor's question: Haiku's rate does not move with effort (40/42/47%); Qwen3's text injection does
  not move with thinking either, but its tool call drops from 8-11/20 to 0-2/20 with thinking on.
