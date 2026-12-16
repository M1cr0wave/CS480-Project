# Literature check: adaptive attacks on datamarking / spotlighting

Checked 2026-11-29 against primary sources (arXiv, USENIX, ACL Anthology, NeurIPS proceedings, PMLR, CEUR-WS, Crossref, OWASP, anthropic.com). Anything not confirmed at a primary source is marked **UNVERIFIED**.

---

## 1. Citation check (proposal reference list)

| Reference | Status | Exact fix | Source checked |
|---|---|---|---|
| Chen, Piet, Sitawarin, Wagner (2025a), StruQ, USENIX Security '25, pp. 2383–2400 | Correct | None | https://www.usenix.org/conference/usenixsecurity25/presentation/chen-sizhe |
| Chen, Zharmagambetov, Mahloujifar, Chaudhuri, Wagner, Guo (2025b), SecAlign, CCS 2025 | Fix needed (incomplete) | Add pp. 2833–2847, DOI 10.1145/3719027.3744836 | https://api.crossref.org/works/10.1145%2F3719027.3744836 ; https://arxiv.org/abs/2410.05451 |
| Debenedetti et al. (2024), AgentDojo, NeurIPS D&B | Fix needed (incomplete) | Add "vol. 37, pp. 82895–82920" (NeurIPS 2024, Datasets and Benchmarks Track) | https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract.html |
| Debenedetti et al. (2025), "Defeating Prompt Injections by Design", arXiv:2503.18813 | Correct | Optional: full author list is Debenedetti, Shumailov, Fan, Hayes, Carlini, Fabian, Kern, Shi, Terzis, Tramèr (v2, June 2025) | https://arxiv.org/abs/2503.18813 |
| Greshake et al. (2023), AISec '23, pp. 79–90 | Correct | None | https://api.crossref.org/works/10.1145%2F3605764.3623985 |
| Hines et al. (2024), Spotlighting, arXiv:2403.14720 | Fix needed (published version exists) | Cite as: *Proc. Conference on Applied Machine Learning in Information Security (CAMLIS 2024)*, CEUR Workshop Proceedings vol. 3920, pp. 48–62 (keep arXiv id). Last author is Kıcıman. | https://ceur-ws.org/Vol-3920/ ; https://arxiv.org/abs/2403.14720 |
| Liu, Jia, Geng, Jia, Gong (2024), USENIX Security '24, pp. 1831–1847 | Correct | None | https://usenix.org/conference/usenixsecurity24/presentation/liu-yupei |
| OWASP GenAI Security Project (2025), LLM01 | Correct | Optional: page title is "LLM01:2025 Prompt Injection" | https://genai.owasp.org/llmrisk/llm01-prompt-injection/ |
| Wallace et al. (2024), Instruction Hierarchy, arXiv:2404.13208 | Correct | None (still arXiv-only, v1) | https://arxiv.org/abs/2404.13208 |
| Yi et al. (2023), BIPIA, arXiv:2312.14197 | Fix needed (now published) | Cite as 2025: *Proc. 31st ACM SIGKDD Conf. on Knowledge Discovery and Data Mining V.1 (KDD '25)*, pp. 1809–1820, DOI 10.1145/3690624.3709179 | https://api.crossref.org/works/10.1145%2F3690624.3709179 ; https://arxiv.org/html/2312.14197v4 |
| Zhan, Liang, Ying, Kang (2024), InjecAgent, Findings of ACL | Fix needed (incomplete) | "Findings of the ACL: ACL 2024", pp. 10471–10506, DOI 10.18653/v1/2024.findings-acl.624 | https://aclanthology.org/2024.findings-acl.624.bib |
| Zhou and Freeman (2026), Anthropic | Correct | Optional: published 12 Oct 2026; authors William Zhou, Daniel Freeman; title in sentence case "AI models may be capable of self-replicating without access to a datacenter" | https://www.anthropic.com/research/self-replicating-ai |

### Factual claims about cited papers

| Claim in proposal | Verdict | Note |
|---|---|---|
| Liu et al.: 5 attacks, 10 defenses, defenses insufficient | Correct | Also 10 LLMs, 7 tasks. |
| BIPIA: 5 scenarios, 250 attacker goals | Correct | Email QA, web QA, table QA, summarization, code QA; 250 = 50 attack types (30 text + 20 code) × 5 instructions. |
| BIPIA: more capable models more susceptible | Correct, but qualify | Holds for text tasks (Pearson r ≈ 0.66 vs Arena Elo); essentially none for code tasks (r ≈ −0.03). |
| InjecAgent: 1,054 cases; ReAct GPT-4 24%, 47% with hacking prompt | Correct | Table 3: 23.6% → 47.0% (ASR-valid). 17 user tools, 62 attacker tools. |
| AgentDojo: 97 tasks, 629 security cases, scored on environment state | Correct | |
| Spotlighting (delimiting, datamarking, or encoding) cut ASR from >50% to <2% | **Fix wording** | The abstract claim is about spotlighting on GPT-family models, but delimiting only roughly halves ASR and the authors explicitly do not recommend it. Datamarking on GPT-3.5 summarization reaches 3.10%, not <2%. Suggest: "datamarking and encoding cut ASR from >50% to a few percent or less on GPT-3.5/GPT-4; delimiting was much weaker." |
| Datamarking replaces every space with a marker | Correct | Hines use `^` as an illustration but recommend a rare token (e.g. U+E000) and **randomized, dynamic markers**; they argue a k-gram random marker is guessed with prob. 1/N^k but never test this empirically. The attack-first study should test both static and randomized markers. |
| Encoding as a defense | Add caveat | Hines: "only the most powerful LLMs" decode faithfully; encoding "should not be used with earlier-generation models". This matters for 0.5B–7B models. |
| "Little is known about … adaptive attackers" (gap 2) | **Outdated** | 2025–2026 work (Section 2) now covers adaptive attacks extensively; reframe the gap as datamarking specifically (see Section 3). |

---

## 2. Adaptive attacks on prompt-injection defenses (2024–2026)

### 2a. Papers that adaptively attack spotlighting (closest to this project)

**Nasr, Carlini, Sitawarin, Schulhoff, Hayes, Ilie, Pluto, Song, Chaudhari, Shumailov, Thakurta, Xiao, Terzis, Tramèr. "The Attacker Moves Second: Stronger Adaptive Attacks Bypass Defenses Against LLM Jailbreaks and Prompt Injections." USENIX Security '26, pp. 1467–1486; arXiv:2510.09023 (Oct 2025).** https://www.usenix.org/conference/usenixsecurity26/presentation/nasr
- Takeaway: gradient, RL, random/LLM-guided search and human red-teaming break 12 defenses, mostly at >90% ASR, where original papers reported near zero. On AgentDojo, Spotlighting goes from ~1% (static) to >95% (search), with 265 successful human attacks; Prompt Sandwiching likewise >95%; MetaSecAlign 2% → 96%; MELON 76% (95% with defense knowledge); detectors (ProtectAI, PromptGuard, Model Armor) >90%, PIGuard 71%; StruQ and DataSentinel also broken.
- Relation: the standard to cite for "adaptive evaluation". Gap: the main text describes spotlighting only as marking text with "special delimiter tokens"; it does not state that datamarking was tested, uses frontier models, and gives no marker-aware analysis. (Exact variant: **UNVERIFIED**, appendix not checked.)

**Abdelnabi, Fay, Salem, Zverev, Liao, et al. "LLMail-Inject: A Dataset from a Realistic Adaptive Prompt Injection Challenge." arXiv:2506.09956 (June 2025); challenge run at IEEE SaTML 2025.** https://arxiv.org/abs/2506.09956
- Takeaway: public adaptive challenge against an email agent. Its spotlighting defense used random-number delimiters plus a random string replacing spaces, i.e. randomized datamarking + delimiting. At Level 4 on GPT-4, team success was 0.529 vs spotlighting, 0.600 vs Prompt Shield, 0.440 vs TaskTracker, 0.318 vs LLM judge, 0.166 vs all combined. Phi-3 spotlighting levels were dropped for nondeterminism and utility loss.
- Relation: the only verified large-scale adaptive test of a *randomized datamarking* variant; shows it is beatable by humans, but the main text gives no analysis of marker-targeting strategies (appendix partially checked; **UNVERIFIED** whether any team attacked the marker). Also confirms the small-model utility problem.

**Wang, Chen, Alkhudair, Alomair, Wagner. "Defending Against Prompt Injection with DataFilter." arXiv:2510.19207 (Oct 2025; v2 states to appear at IEEE SaTML 2026).** https://arxiv.org/abs/2510.19207
- Takeaway: under Nasr et al.'s LLM-mutator genetic attack on AgentDojo, ASR is 99% for Spotlight, 95% Sandwich, 93% PromptArmor, 94% PromptGuard, 83% DataFilter, 100% undefended.
- Relation: independent replication that spotlighting gives almost no adaptive robustness; again frontier models, no marker-aware design.

**Ma, Li, Xiao, Yu, Zhang, Vorobeychik. "AutoDojo: A Generative Benchmark for Evaluating Prompt Injection Defenses in LLM Agents." arXiv:2606.15057 (June 2026).** https://arxiv.org/abs/2606.15057
- Takeaway: black-box LLM optimizer rewrites AgentDojo injections; 9 defenses (Sandwich, Reminder, Spotlighting, PromptGuard, PIGuard, ProtectAI, DataFilter, Progent, DRIFT). Static evaluation overstates protection (PIGuard 0% → 28% on GPT-4o-mini); filters cut clean utility to a third–half.
- Relation: datamarking not evaluated; useful harness/attack design reference.

**Demirol, Aydogan. "Balancing Security and Performance in LLM Agents: Spotlight-Guard…" Applied Sciences 16(15):7662, 2026.** https://www.mdpi.com/2076-3417/16/15/7662
- Takeaway: in ablation, datamarking-only and delimiter-only variants collapse benign task success (27.6%, 21.2%); adaptive set tested only on the full pipeline. Minor venue; cite only as supporting evidence on utility.

### 2b. Adaptive attacks on agent IPI defenses

**Zhan, Fang, Panchal, Kang. "Adaptive Attacks Break Defenses Against Indirect Prompt Injection Attacks on LLM Agents." Findings of ACL: NAACL 2025, pp. 7116–7132.** https://aclanthology.org/2025.findings-naacl.395/
- Takeaway: 8 defenses on an InjecAgent subset (100 cases), Vicuna-7B and Llama3-8B; GCG, multi-objective GCG (vs detectors), AutoDAN (vs perplexity filter), two-stage GCG (vs paraphrasing) all exceed 50% ASR against every defense.
- Relation: covers delimiting ("data prompt isolation", ''' delimiters), sandwich, a DeBERTa detector and an LLM detector on 7–8B open models — almost exactly this project's secondary targets. Does **not** include datamarking or encoding, and lists no tailored attack for delimiting/sandwich. Direct comparison point.

**Hofer, Debenedetti, Tramèr. "Assessing Automated Prompt Injection Attacks in Agentic Environments." arXiv:2606.10525 (June 2026).** https://arxiv.org/abs/2606.10525
- Takeaway: on AgentDojo with Qwen3-4B, TAP (black-box) beats GCG (44.6% vs 23.0%); random-signal GCG is about as good as gradient GCG; GCG suffixes transfer <1% to GPT-5. No defenses tested.
- Relation: guidance for method choice on small models (LLM-guided search ≥ GCG, cheaper).

### 2c. Attacks on training-time defenses (StruQ / SecAlign / Meta SecAlign / IH)

- **Jia, Shao, Liu, Jia, Song, Gong. "A Critical Evaluation of Defenses against Prompt Injection Attacks." arXiv:2505.18333 (May 2025).** https://arxiv.org/abs/2505.18333 — adaptive GCG weakens StruQ/SecAlign further; PromptGuard has FPR 0.89 on OpenPromptInjection; separator-only adaptive attack drives Attention Tracker FNR to 0.66–1.00. Argues AUC is not enough: report FPR/FNR and utility. Supports the proposal's detector-FPR point.
- **Yang, Stevanoski, Meeus, de Montjoye. "Checkpoint-GCG: Auditing and Attacking Fine-Tuning-Based Prompt Injection Defenses." arXiv:2505.15738.** https://arxiv.org/abs/2505.15738 — GCG initialized from training checkpoints: up to 96% ASR, 89.9% universal, 63.9% black-box transfer to a Meta defended model. (A v3 from Oct 2026 may carry a new title, "Auditing Prompt Injection Defenses Before They Reach Users…"; **UNVERIFIED**.)
- **Pandya, Labunets, Gao, Fernandes. "May I have your Attention? Breaking Fine-Tuning based Prompt Injection Defenses using Architecture-Aware Attacks." arXiv:2507.07417 (July 2025).** https://arxiv.org/abs/2507.07417 — attention-based optimization reaches up to 70% ASR on SecAlign and StruQ.
- **Wen, Zharmagambetov, Evtimov, Kokhlikyan, Goldstein, Chaudhuri, Guo. "RL Is a Hammer and LLMs Are Nails: A Simple Reinforcement Learning Recipe for Strong Prompt Injection." arXiv:2510.04885 (Oct 2025).** https://arxiv.org/abs/2510.04885 — RL-trained attacker: ~98% ASR on GPT-4o, ~72% on GPT-5 with Instruction Hierarchy; transfers to Meta-SecAlign-70B (~70%); also studies evading detectors.
- **Yin, Geng, Wang, Jia. "PISmith: Reinforcement Learning-based Red Teaming for Prompt Injection Defenses." arXiv:2603.13026 (2026).** https://arxiv.org/abs/2603.13026 — RL attacker (Qwen3-4B); ASR@1 averaged over benchmarks: Sandwich 0.91, Instructional 0.92, PromptArmor 0.92, PIGuard 0.82, PromptGuard 0.89, DataSentinel 0.52, DataFilter 0.49; Meta-SecAlign-8B ASR@10 = 1.0. No spotlighting.
- **Chen, Zharmagambetov, Wagner, Guo. "Meta-SecAlign: Training LLMs against Prompt Injection for Robust Agents." arXiv:2507.02735 (v3 Feb 2026; v1 title "Meta SecAlign: A Secure Foundation LLM Against Prompt Injection Attacks").** https://arxiv.org/abs/2507.02735 — self-evaluated against GCG adaptive attacks; broken by Nasr et al., RL-Hammer, PISmith, Checkpoint-GCG.

### 2d. Detectors under adaptive attack

- **Liu et al. "DataSentinel: A Game-Theoretic Detection of Prompt Injection Attacks." IEEE S&P 2025; arXiv:2504.11358.** https://arxiv.org/abs/2504.11358 — detector trained by minimax against adaptive injections; later broken by Nasr et al. (RL) and partially by PISmith (0.52). Pages **UNVERIFIED**.
- **Jahed, Alouani. "Bypassing Prompt Injection Detectors through Evasive Injections." arXiv:2602.00750 (2026).** https://arxiv.org/abs/2602.00750 — one universal GCG suffix fools all activation-probe (TaskTracker-style) detectors: 93.9% (Phi-3), 99.6% (Llama-3-8B).
- **Liu, Z. "Passing the Test You Trained On: Re-evaluating Prompt-Injection Detectors for LLM Agents." arXiv:2610.03448 (2026).** https://arxiv.org/abs/2610.03448 — 15 detectors on AgentDojo/τ-bench tool outputs and BIPIA; rankings do not transfer; recommends reporting detection at 1% FPR. Static attacks only. Good template for the detector-FPR reporting.
- **Jacob, Alzahrani, Hu, Alomair, Wagner. "PromptShield: Deployable Detection for Prompt Injection Attacks." arXiv:2501.15145.** https://arxiv.org/abs/2501.15145 — 65.3% TPR at 0.1% FPR vs 9.4% for PromptGuard. Venue (dblp key suggests CODASPY 2025) **UNVERIFIED**.
- **Shi et al. "PromptArmor: Simple yet Effective Prompt Injection Defenses." arXiv:2507.15219 (July 2025).** https://arxiv.org/abs/2507.15219 — LLM-as-guardrail; own adaptive test (AgentVigil fuzzing) gives 0.34% ASR, but 93% under the Nasr et al. attack (DataFilter paper) and ~0.92 under PISmith: a clear example of weak self-evaluation.
- **Zhu, Yang, Wang, Guo, Wang. "MELON: Provable Defense Against Indirect Prompt Injection Attacks in AI Agents." ICML 2025, PMLR 267:80310–80329.** https://proceedings.mlr.press/v267/zhu25z.html — broken by Nasr et al. (76–95%).

### 2e. Optimization-based injection attacks (attack toolbox)

- **Pasquini, Strohmeier, Troncoso. "Neural Exec: Learning (and Learning from) Execution Triggers for Prompt Injection Attacks." arXiv:2403.03792 (2024).** https://arxiv.org/abs/2403.03792 — learned triggers beat handcrafted ones, survive RAG pipelines, evade blacklist filters. Venue **UNVERIFIED** (cite arXiv).
- **Liu, Yu, Zhang, Zhang, Xiao. "Automatic and Universal Prompt Injection Attacks against Large Language Models." arXiv:2403.04957 (2024).** https://arxiv.org/abs/2403.04957 — gradient-based universal injections from 5 training samples; stresses that non-gradient testing overestimates defense robustness.

### 2f. Encoding defenses

- **Zhang, Sullivan, Jackson, Xie, Chen. "Defense against Prompt Injection Attacks via Mixture of Encodings." NAACL 2025 (Short), pp. 244–252.** https://aclanthology.org/2025.naacl-short.21/ — base64 spotlighting costs heavy utility (GPT-4 MMLU 83.0 → 44.6; WebQ 34.4 → 5.7); proposes mixture of encodings. No adaptive attacks. Relevant baseline and evidence that base64 is impractical on small models.

---

## 3. Positioning (attack-first project)

Adaptive attacks are no longer novel by themselves: Nasr et al., the DataFilter authors and AutoDojo already show "spotlighting" falling to >95–99% ASR on AgentDojo, and Zhan et al. (2025) break delimiting, sandwich and detectors on 7–8B agents. What remains open and defensible is **datamarking specifically**: no verified paper isolates datamarking (as opposed to delimiters) and attacks it with **marker-aware** strategies, varying attacker knowledge (no knowledge / scheme known / exact static marker / randomized marker as Hines recommend). Hines only *argued* that randomized markers resist guessing; LLMail-Inject shows randomized datamarking+delimiting is beatable by humans (~53% team success on GPT-4) but does not analyse marker-targeting. A course project can contribute: (1) a taxonomy of marker-aware attacks (whitespace-free payloads that escape marking, marker spoofing/forged end-of-data, encoding-aware payloads against base64); (2) automated search (TAP/LLM-mutator or GCG) on 0.5–7B open models; (3) utility and detector FPR reported alongside ASR.

Must cite and compare against: **Hines et al. 2024** (the target), **Nasr et al. 2026** (adaptive-evaluation standard; spotlighting broken), **Zhan et al. 2025** (adaptive IPI on delimiting/sandwich/detectors, small models); also cite **LLMail-Inject** as the closest datamarking-under-adaptive evidence.

---

## Not verified

- Which spotlighting variant Nasr et al. used (main text says "delimiter tokens"; appendix not read).
- Whether any LLMail-Inject team targeted the datamarking string (appendix partially read).
- Venues/pages: PromptShield (CODASPY 2025?), Neural Exec, DataSentinel page numbers.
- Checkpoint-GCG v3 retitle.
- No paper found that tests datamarking alone against marker-aware adaptive attacks; this is a negative search result, not proof none exists.
