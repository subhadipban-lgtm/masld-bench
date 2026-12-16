# MASLD-Bench major-revision analysis - summary of run `v4-revision-run`

Generated 2026-12-16T14:27:19+00:00 from the outputs of ws1-ws6. Frozen benchmark: `v3-freeze-17`; global seed 20260929; 2,000-resample bootstrap; exact McNemar tests; paired MAE differences against the training-fold median. All new files are under `revisions/v4-revision-run/`; the frozen prompt directories, response archives and release checkout were read only (verified in Section 6). The five reviewer comments were not supplied with the analysis plan, so each section below is keyed to the reviewer requirement as the plan states it.

## 0. Status at a glance

| Workstream | Deliverable | Status |
|---|---|---|
| Phase 0 | Repository inventory, environment audit | Done - `00_repo_inventory.md` |
| WS1 | Lineage / fidelity / parser audit | Done - all 168 samples and 33,600 values, 23 archived MB-2003 runs aligned, 976 failing responses itemised |
| WS2 | Classical ML baselines on liver tissue | Done - 5-fold CV grid on the aligned items, positive controls, figure |
| WS3 | Controlled re-run, adequate budget, provenance | Compact checkpoints done (4 x 672 items at 128 tokens on Colab NVIDIA A100-SXM4-80GB). API models: the cost gate was approved and executed as a prioritised subset (dry run: 17,256 requests, USD 124.27 expected); 6,647 paid requests in 39 complete archives (4 interrupted probes), USD 29.88 spent (Sections 3.1, 5b, 5c) |
| WS4 | Representation and prompting ablation | 32 of 40 runnable cells measured (local arm Qwen3-1.7B v5 complete; API arms under the Q1-tier protocol); 8 cells not run (API balance); 1 model cannot be run (retired route) |
| WS5 | Secondary-omics scope reconciliation | Done - Table 1 reconciles exactly; scoring-contract audit; donor-level analysis; pruning options |
| WS6 | Self-verification | 5/5 checks passed - `ws6_verification_report.json` |

## 1. Reviewer requirement 1 - data lineage, expression fidelity and parser failures (WS1)

### 1.1 Every frozen expression value traces back to the source counts

All 168 GSE135251 samples and all 33,600 frozen values (168 x 200 genes) were rebuilt from the source count matrices. The recipe that reproduces the frozen prompts is **builder_log1p_per_sample_z_ddof1**: log1p of raw counts, then a per-sample z-score across all 64,253 genes (ddof = 1), then the top 200 genes by variance in the training matrix (14,744 shared genes, 135 training samples). Under that recipe 33,600 of 33,600 values are exact after two-decimal rounding (largest absolute difference 0.0049994); per-sample Pearson r 0.9999935-0.9999980, Spearman rho 0.9999779-0.9999996; GSM<redacted> r = 0.9999958, the manuscript's 0.999996.

The recipe documented in the manuscript Methods (counts per million, log1p, top 200 genes by median absolute deviation computed within each corpus) reproduces **0 of 168** samples (largest difference 4.08). The Methods sentence therefore misdescribes the liver-tissue tasks on three points: CPM vs raw counts, MAD vs variance, and per-corpus vs training-matrix selection. It should be corrected; no data change is implied because the frozen values themselves are exact.

* Lineage: the Kamzolas EPoS count matrix and the GEO raw counts are identical over 13,878,648 cells (0 differ; 64,253 genes x 216 samples). GEO htseq files carry five non-gene summary rows that were correctly dropped; the mean unassigned fraction is 0.207.
* Labels: 168/168 fibrosis-stage and NAS labels match the GEO SOFT metadata (`ws1_label_verification.tsv`).
* Panel: the 200-gene panel is reproduced exactly and in the same order from the training matrix; the pairwise prompts use 100 genes per patient from the same panel.

Defects in the frozen prompt text (found here, to be disclosed or fixed in a later freeze):

1. All 22,634 patient lines read "male; no type-2 diabetes." although neither sex nor diabetes status exists in the GEO SOFT records or in the EPoS metadata (a builder artefact of an `NA` field). The sentence carries no information and should be removed.
2. 8,564 frozen values are negative although the values are described as counts or measurements: the gene lines of the 672 single-sample prompts read "Expression (normalised counts)" (240 prompts), "Transcript levels (counts)" (228) or "Gene expression measurements" (204); the values are z-scores.
3. Pairwise prompts (MB-2003) show 100 genes per patient and say "Transcript levels (counts)".

Files: `ws1_gse135251_fidelity_all168.tsv`, `ws1_fidelity_summary.json`, `ws1_label_verification.tsv`, `ws1_prompt_metadata_audit.json`.

### 1.2 MB-2003: one canonical set of 300 pairs for every model

Of 10,981 possible pairs, the canonical evaluation set is the 300-pair manifest `1dd4941288af` that 14 eligible models share (answers A 164 / B 136; stage gaps 1:127, 2:112, 3:46, 4:15). The exact intersection over all 17 eligible models is 10 pairs, so a paired comparison over all 17 eligible models is impossible without backfilling:

| Model | Archived rows | Pairs in the frozen corpus | On the canonical 300 | Backfill needed |
|---|---|---|---|---|
| DeepSeek Chat | 300 | 258 | 10 | 290 |
| Nemotron 120B | 300 | 258 | 10 | 290 |
| Gemini 2.5 Pro | 435 | 414 | 300 | 0 |
| Other 14 eligible models | 300 | 300 | 300 | 0 |

DeepSeek Chat and Nemotron 120B were queried before the freeze-6 test-set correction; 42 of their pairs involve samples outside the 168-sample set. Gemini 2.5 Pro was queried on a superset (435 rows) that contains the canonical set in full with no operational error inside it. 580 backfill requests are queued in `ws1_mb2003_backfill_queue.jsonl` (USD 0.39 expected); the canonical set with hashes is `ws1_mb2003_canonical_300.jsonl`. Pair-level audit: `ws1_mb2003_alignment_audit.tsv`, `ws1_mb2003_alignment_summary.json`.

Label reconciliation: the release names the same three manifests by roster (`pairwise_manifest_1_180b226346f9`, n = 300; `pairwise_manifest_2_58cb23b78806`, n = 258; `pairwise_manifest_3_ece002eb5bb2`, n = 414; `analysis/tissue_eligible.json`, where n counts rows inside the frozen corpus). Each roster is the same membership as one SHA-12 label used here (1dd4941288af, 13c2c71699bd, 8b2af06ed009), which hashes the archived pair set; the strings differ because the hash functions do, not because the pairs do. An independent re-analysis of the released tables (supplied 2026-12-15) reaches the same three manifests and counts, the same single cause for the n = 163 / 162 bottleneck (DeepSeek Chat), and the same rank reordering when regression is scored failure-aware.

**MB-2003 backfill (executed under the Q1 tier).** After the backfill 16 of 17 eligible models cover all 300 canonical pairs (before: 15). DeepSeek Chat: accuracy 0.40 on its 10 frozen items, 0.569 on the 290 backfilled items (290 valid), and 0.563 on the canonical 300 with an invalid answer counted as an error. Its coverage mixes the original budget with the Q1 tier, so it is labelled as a mixed budget and never ranked as a single clean number. Still incomplete: Nemotron 120B (290 canonical pairs; route not listed on the router). A paired MB-2003 comparison on the canonical set is therefore possible for 16 of 17 eligible models (`ws1_mb2003_canonical300_scores.tsv`).

### 1.3 Why responses fail: parser artefacts, truncation, empty responses, refusals

Every out-of-domain or unparsed eligible response on the aligned tissue items was itemised (976 rows).

| Category | Rows | What it is |
|---|---|---|
| Ensembl ID digit captured | 46 | the first number in the response is part of a quoted gene ID (e.g. the 00000141510 of ENSG00000141510) |
| "type-2" read as minus two | 52 | the hyphen of "type-2 diabetes" in echoed prompt text is parsed as -2 |
| Other out-of-range number | 44 | a number outside the task domain |
| Degenerate repeated digit run | 3 | a digit loop that happens to land in range |
| Echoed prompt expression value | 2 | the first number is an expression value copied from the prompt |
| **Out-of-domain subtotal** | **147** |  |
| Truncated text, no number | 323 | the completion budget ran out before the answer (e.g. Gemini: "Based on the provided gene") |
| Empty response | 304 | no completion text (GPT-5.6 Luna returns 163 empty strings on MB-2006) |
| Refusal text, no number | 139 | the model declines (Mercury-2.5) |
| No number in response | 30 |  |
| Operational failure | 1 |  |
| **Unparsed or failed subtotal** | **797** |  |

A repaired extractor that masks Ensembl IDs and letter-hyphen-digit tokens brings 92 of the 147 out-of-domain rows back in range with a first-number rule (100 with a last-number rule): these are scoring artefacts, not model failures, and the manuscript should say so. The unparsed rows are genuine failures of the archived runs; whether a larger budget repairs them is the subject of WS3.

Runaway digit runs: 549 archived numeric-task responses are unbroken digit strings of 15-30 characters (length 24: 388 rows; length 30: 160 rows), mostly from Qwen3-0.6B v3 on MB-8505, MB-8705, MB-2005 and MB-2006. They are the origin of the historical leaderboard MAEs of 5.95e+26 (Qwen3-0.6B v3 and Qwen3-1.7B v5, MB-2006) and 1.98e+12 (Qwen3-0.6B v5, MB-2005): one 30-digit or 15-digit answer divided by 168. Without values of 1e6 or more those MAEs are 2.50, 4.02 and 2.36. File: `ws1_degenerate_digit_outputs_all_numeric_tasks.tsv`.

The abstract's numbers reproduce from the archives: Qwen3-1.7B v5 MB-2005 MAE 1.142 (162/162 valid), Llama 3.3 70B 1.517 (150/162).

Files: `ws1_parser_failure_audit.tsv`, `ws1_parser_impact_by_model.tsv`, `ws1_parser_failure_summary.json`.

## 2. Reviewer requirement 2 - classical machine-learning baselines on liver tissue (WS2)

Design: logistic regression (L2, C = 1) and histogram gradient boosting for the two classification tasks; ridge (alpha = 1) and gradient boosting for the two regression tasks (continuous and rounded-to-integer output); 5-fold stratified cross-validation (shuffle, seed 20260929) on exactly the aligned items the language models are scored on; input is the frozen 200-gene prompt representation; grid of 3 gene panels x 4 scalings x 2 precisions. Statistics: 2,000-resample bootstrap CIs, exact McNemar against the training-fold majority (and against the evaluated-set majority, since the classes are nearly tied: F2 42 vs F3 43; NAS 4: 35 vs 5: 36), paired MAE differences against the training-fold median.

### 2.1 MB-2001, advanced fibrosis (binary), n = 163

| Model | Accuracy [95% CI] | AUROC [95% CI] | Balanced acc. | Sens. / Spec. | McNemar vs majority (b / c, p) |
|---|---|---|---|---|---|
| Majority class (107/163) | 0.656 [0.583, 0.730] | - | 0.500 | 0.000 / 1.000 | - |
| Logistic regression | 0.791 [0.730, 0.853] | [0.783, 0.901] | 0.760 | 0.661 / 0.860 | 37 / 15, 0.0032 |
| Gradient boosting (float64) | 0.810 [0.748, 0.865] | [0.830, 0.933] | 0.774 | 0.661 / 0.888 | 37 / 12, 0.0005 |
| Gradient boosting (2-dp values) | 0.834 [0.773, 0.890] | [0.842, 0.942] | 0.801 | 0.696 / 0.907 | 39 / 10, 3.8e-05 |
| Best eligible LLM (Nemotron 120B) | 0.656 | - | - | - | - |

Across the 48-cell grid, accuracy ranges 0.730-0.834 and AUROC 0.786-0.901; 40 cells are significantly better than the training-fold majority and 0 significantly worse. No eligible language model exceeds the majority rate on this task (best: Nemotron 120B at 0.656, the majority rate itself).

### 2.2 MB-2002, five-class fibrosis stage, n = 163

| Model | Accuracy [95% CI] | Balanced acc. | McNemar vs fold majority (b / c, p) |
|---|---|---|---|
| Training-fold majority (F3) | 0.245 [0.184, 0.313] | 0.200 | - |
| Logistic regression | 0.368 [0.294, 0.442] | 0.359 | 49 / 29, 0.0308 |
| Gradient boosting (float64) | 0.325 [0.258, 0.393] | 0.277 | 40 / 27, 0.1421 |
| Best grid cell (hist gradient boosting, panel mad200_trainfold, per sample z allgenes, float64) | 0.411 [0.337, 0.485] | 0.351 |  |
| Best eligible LLM (Nemotron 120B) | 0.276 | - | - |

Across the grid, accuracy ranges 0.294-0.411; 35 cells are significantly better than the training-fold majority (0.245), 30 better than the evaluated-set majority (class 3, 0.264), and 0 worse. The gain is modest: the best cell reaches 0.411 against an evaluated-set majority rate of 0.264 (balanced accuracy 0.351 vs 0.200 for the majority rule). The 200-gene panel therefore carries stage information that the language models do not recover (best eligible LLM 0.276, invalid answers counted as errors).

### 2.3 MB-2005, fibrosis stage 0-4 (regression), n = 162

| Model | MAE [95% CI] | Spearman rho | Pred. SD | Paired MAE gain vs fold median [95% CI], p |
|---|---|---|---|---|
| Training-fold median | 1.012 | n/a | 0.000 | - |
| Ridge (rounded) | 1.062 [0.926, 1.198] | 0.440 | 1.407 | -0.049 [-0.216, 0.117], 0.5650 |
| Gradient boosting (continuous) | 0.780 [0.691, 0.874] | 0.613 | 0.891 | 0.232 [0.111, 0.351], <5e-4 |
| Gradient boosting (rounded) | 0.710 [0.599, 0.821] | 0.582 | 0.909 | 0.302 [0.173, 0.438], <5e-4 |
| Best eligible LLM, failure-aware MAE (Qwen3-1.7B v5) | 1.142 | - | - | - |

Across the 96-cell grid (both output forms) MAE ranges 0.654-1.239; 48 cells are significantly better than the fold median and 15 significantly worse (paired bootstrap). Observed SD of the target: 1.230. Positive values of the paired gain mean the model beats the median.

### 2.4 MB-2006, NAS 0-8 (regression), n = 163

| Model | MAE [95% CI] | Spearman rho | Pred. SD | Paired MAE gain vs fold median [95% CI], p |
|---|---|---|---|---|
| Training-fold median | 1.414 | n/a | 0.000 | - |
| Ridge (rounded) | 1.982 [1.742, 2.227] | 0.193 | 2.259 | -0.567 [-0.844, -0.307], <5e-4 |
| Gradient boosting (continuous) | 1.192 [1.055, 1.346] | 0.496 | 1.111 | 0.223 [0.070, 0.373], 0.0050 |
| Gradient boosting (rounded) | 1.202 [1.055, 1.368] | 0.459 | 1.157 | 0.212 [0.055, 0.368], 0.0050 |
| Best eligible LLM, failure-aware MAE (Qwen3-1.7B v5) | 1.687 | - | - | - |

Across the 96-cell grid (both output forms) MAE ranges 1.092-2.046; 48 cells are significantly better than the fold median and 48 significantly worse (paired bootstrap). Observed SD of the target: 1.714. Positive values of the paired gain mean the model beats the median.

### 2.5 Positive controls and limits of the claim

To rule out an information-free benchmark or a leaky pipeline, the same cross-validation was run on panels re-selected inside each training fold from the 14,643 expressed genes:

| Panel (selected inside the training fold) | MB-2001 accuracy [95% CI] | AUROC [95% CI] | McNemar p |
|---|---|---|---|
| top200 variance | 0.767 [0.699, 0.828] | [0.749, 0.886] | 0.0153 |
| top1000 variance | 0.798 [0.736, 0.859] | [0.810, 0.921] | 0.0011 |
| top5000 variance | 0.828 [0.767, 0.883] | [0.819, 0.926] | 9.0e-05 |
| supervised top 20 (Welch t) | 0.840 [0.785, 0.890] | [0.827, 0.933] | 2.4e-05 |

On MB-2005 (ridge, rounded output) the in-fold panels give: top200 variance MAE 1.130 [0.994, 1.278] (rho 0.371, paired gain -0.117); top1000 variance MAE 0.735 [0.636, 0.846] (rho 0.651, paired gain 0.278); top5000 variance MAE 0.735 [0.630, 0.833] (rho 0.642, paired gain 0.278).

**What the WS2 result does and does not show.** It shows that the frozen 200-gene representation contains stage and NAS information that simple models extract and the language models do not, with paired tests on identical items. It is a within-cohort cross-validation estimate of information content, not evidence of cross-cohort transfer: the release's own cross-cohort baselines (`results/baselines.json` in the release checkout) were at or below the majority rate. The comparison between classical and language models is nevertheless like-for-like in items, representation and paired statistics.

Figure: `ws2_tissue_llm_vs_classical.pdf` / `.png` (300 dpi). Tables: `ws2_tissue_classical_baselines.tsv`, `ws2_mcnemar_vs_evaluated_majority.tsv`, `ws2_positive_control_transcriptome.tsv`, `ws2_positive_control_supervised.tsv`.

## 3. Reviewer requirement 3 - controlled re-run with an adequate budget and full provenance (WS3)

### 3.1 Cost gate (paid API): dry run, approval, and what was executed

`api_cost_estimate.json` records the dry run: 17,256 API requests (WS3 re-run 12,776, MB-2003 backfill 580, WS4 API arms 3,900), estimated USD 124.27 (worst case USD 321.28) from live OpenRouter prices and token counts on the exact prompt texts. `api_calls_made = 0` describes the dry run itself, which made no paid call. The full plan costs more than the account balance, so it was executed as a prioritised subset after the workspace owner's approval in chat; the authorised scope and cap are recorded in `_intermediate/api_spend_approval.json`. Executed so far: 6,647 requests in 39 complete Q1-tier archives and 4 interrupted probes, USD 29.88 at the provider's per-request usage, with one request in flight at a time (Sections 5b, 5c and 4.3). The credential is read from the shell environment at run time and is not stored in the workspace. Two archived routes cannot be reproduced: `inception/mercury-2.5` is not listed on the router, and `google/gemini-2.5-pro` returns HTTP 404 on every route including `-preview` (catalogue checked 2026-12-15), so Gemini 2.5 Pro keeps its frozen numbers only. The request plan with a SHA-256 per prompt is `api_request_plan.jsonl`.

Valid coverage of the API models in the frozen archives (aligned items):

| Model | MB-2001 | MB-2002 | MB-2005 | MB-2006 | MB-8901 | MB-8911 |
|---|---|---|---|---|---|---|
| Claude Sonnet 4.5 | 13/163 | 2/163 | 136/162 | 163/163 | 54/112 | 105/179 |
| GPT-5.6 Luna | 11/163 | 0/163 | 20/162 | 0/163 | 72/112 | 102/179 |
| Gemini 2.5 Pro | 161/163 | 149/163 | 0/162 | 0/163 | 2/112 | 5/179 |
| Nova Pro | 42/163 | 125/163 | 155/162 | 143/163 | 59/112 | 74/179 |
| Llama 3.3 70B | 41/163 | 129/163 | 150/162 | 152/163 | 37/112 | 69/179 |
| GPT-4.1 | 139/163 | 163/163 | 162/162 | 163/163 | 14/112 | 17/179 |
| GPT-4o-mini | 124/163 | 154/163 | 149/162 | 162/163 | 105/112 | 176/179 |
| GPT-4.1-mini | - | - | - | - | - | - |
| DeepSeek Chat | 151/163 | 163/163 | 162/162 | 157/163 | 87/112 | 133/179 |
| Mercury-2.5 | 154/163 | 153/163 | 102/162 | 97/163 | - | - |
| Nemotron 120B | 163/163 | 163/163 | 131/162 | 155/163 | 0/112 | 0/179 |
| Qwen2.5 72B | - | - | - | - | - | - |
| Qwen3 235B | - | - | - | - | - | - |

Eligible API models not named in the plan and therefore not re-run: GPT-4.1-mini, Qwen2.5 72B, Qwen3 235B. Mercury-2.5 has no cfRNA archive. A model x task cell enters the re-run when its valid coverage is below 95%. Completion budgets assumed in the estimate: default 350, reasoning 1500, structured 250 tokens (cap default 2048, reasoning 4096).

### 3.2 Compact checkpoints: the archived budget is not the cause of their failures

The four eligible compact checkpoints were re-run with the archived generation contract (raw completion prompt, no chat template, greedy decoding, left-padded batches of 8, bfloat16, first line scored) and the budget raised from 24 / 30 to 128 tokens with a stop at the first newline, on a Colab A100 80 GB high-RAM runtime (torch 2.14.1+cu130, transformers 5.27.1, peft 0.22.0). Before any re-run the harness had to reproduce the archived first lines at the archived budget: Qwen3-0.6B v3 32/32; Qwen3-0.6B v5 32/32; Qwen3-1.7B v3 32/32; Qwen3-1.7B v5 31/32 exact (127/128). Over all 2,688 re-run items the first line is byte-identical to the archive in Qwen3-0.6B v3 96.9%, Qwen3-0.6B v5 95.7%, Qwen3-1.7B v3 95.1%, Qwen3-1.7B v5 95.2% of the items where the new run reached its newline within the archived budget; the remaining items are adjacent answers ("1" vs " 1", "F0" vs "F1", "10" vs "11"): near-ties resolved differently on other hardware.

| Model | Task | Valid before -> after | In-domain before -> after | Accuracy before -> after | McNemar p | In-domain MAE before -> after | Failure-aware MAE before -> after | Paired p |
|---|---|---|---|---|---|---|---|---|
| Qwen3-0.6B v3 | MB-2001 | 98 -> 99 | 98 -> 99 | 0.399 -> 0.399 | 1.0000 | - | - | - |
| Qwen3-0.6B v3 | MB-2002 | 163 -> 163 | 163 -> 163 | 0.202 -> 0.209 | 1.0000 | - | - | - |
| Qwen3-0.6B v3 | MB-2005 | 162 -> 162 | 162 -> 162 | - | - | 1.481 -> 1.481 | 1.481 -> 1.481 | 1.0000 |
| Qwen3-0.6B v3 | MB-2006 | 163 -> 163 | 155 -> 154 | - | - | 3.529 -> 3.519 | 3.748 -> 3.767 | 0.7030 |
| Qwen3-0.6B v5 | MB-2001 | 163 -> 163 | 163 -> 163 | 0.656 -> 0.656 | 1.0000 | - | - | - |
| Qwen3-0.6B v5 | MB-2002 | 163 -> 163 | 163 -> 163 | 0.196 -> 0.190 | 1.0000 | - | - | - |
| Qwen3-0.6B v5 | MB-2005 | 162 -> 162 | 140 -> 142 | - | - | 1.264 -> 1.260 | 1.636 -> 1.599 | 0.2600 |
| Qwen3-0.6B v5 | MB-2006 | 163 -> 163 | 157 -> 160 | - | - | 2.968 -> 2.938 | 3.153 -> 3.031 | 0.0710 |
| Qwen3-1.7B v3 | MB-2001 | 163 -> 163 | 163 -> 163 | 0.656 -> 0.656 | 1.0000 | - | - | - |
| Qwen3-1.7B v3 | MB-2002 | 163 -> 163 | 163 -> 163 | 0.190 -> 0.184 | 1.0000 | - | - | - |
| Qwen3-1.7B v3 | MB-2005 | 162 -> 162 | 161 -> 161 | - | - | 1.429 -> 1.425 | 1.444 -> 1.441 | 0.9430 |
| Qwen3-1.7B v3 | MB-2006 | 163 -> 163 | 162 -> 161 | - | - | 2.154 -> 2.217 | 2.190 -> 2.288 | 0.1710 |
| Qwen3-1.7B v5 | MB-2001 | 163 -> 163 | 163 -> 163 | 0.656 -> 0.656 | 1.0000 | - | - | - |
| Qwen3-1.7B v5 | MB-2002 | 163 -> 163 | 163 -> 163 | 0.245 -> 0.233 | 0.5000 | - | - | - |
| Qwen3-1.7B v5 | MB-2005 | 162 -> 162 | 162 -> 162 | - | - | 1.142 -> 1.148 | 1.142 -> 1.148 | 0.8310 |
| Qwen3-1.7B v5 | MB-2006 | 163 -> 163 | 158 -> 158 | - | - | 1.487 -> 1.516 | 1.687 -> 1.715 | 0.3790 |

Result: 0 of the 16 model x task comparisons change significantly. Raising the budget moves in-domain coverage by at most 3 items and never changes a conclusion. Qwen3-0.6B v3 is the exception in kind only: 413 of its 672 archived first lines were cut by the 30-token budget, but the longer continuations remain digit loops, so only 4 items become in-domain and 4 cease to be. The compact checkpoints fail because of what they generate, not because the budget stops them. The truncation-repair question therefore concerns the API models (empty, truncated and refused responses), which and Section 5b answers it with the Q1-tier re-run.

Compute: one Colab session (`masld-v4`, NVIDIA A100-SXM4-80GB, high-RAM shape) ran the validation, the four re-runs and the WS4 local arm in 34.4 minutes of driver time for 8.74 compute units; it was stopped after all 22 output files were downloaded and verified against `SHA256SUMS.colab.txt` (`_intermediate/colab_run/`).

Files: `ws3_truncation_recovery.tsv` (before / after for every eligible and diagnostic model), `ws3_updated_table2_tissue.tsv` (eligible compact rows re-scored at 128 tokens; API rows are superseded by the Q1-tier archives of Section 5b), `ws3_harness_fidelity.tsv` / `.json`, `ws3_rescore_summary.json`, `ws3_rerun_archives/<tag>__tissue__b128.jsonl` and `.meta.json`, `ws3_rerun_archives/validation/`, `SHA256SUMS.colab.txt`, `_intermediate/colab_run/` (driver status and log).

## 4. Reviewer requirement 4 - representation and prompting ablation (WS4)

### 4.1 Design

A 2 x 2 design on MB-2001 (n = 163) and MB-2005 (n = 162): gene naming (Ensembl IDs as in the frozen prompt vs HGNC symbols) x prompting (0-shot vs 5-shot). Five-shot exemplars are five GSE130970 samples, one per fibrosis stage (F0: 440438.1.X_4, F1: 440484.1.X_4, F2: 440383.1.X_1, F3: 440377.1.X_1, F4: 440411.1.X_7); GSE167523 carries no stage labels for this purpose (MB-12xx holds only a NASH-vs-NAFL binary task for GSE167523 (MB-1221); no fibrosis-stage labels). Zero overlap with the test cohort: no shared accession, 0 GSE135251 prompts in the exemplar pool, and the largest expression-profile correlation between any chosen exemplar and any of the 168 test samples is |r| = 0.521 over 18,660 genes (a duplicate specimen would give about 1). 64,350 of 65,000 test Ensembl IDs map to a symbol. Prompt lengths (Qwen tokenizer, measured): Ensembl 0-shot 4,043-4,058 tokens; HGNC 0-shot 1,970-1,985; Ensembl 5-shot 24,088-24,103; HGNC 5-shot 11,655-11,670. Files: `ws4_ablation_prompts.jsonl` (1,300 prompts with hashes), `ws4_ablation_manifest.json`, `ws4_cohort_overlap_check.tsv`.

### 4.2 Local arm: Qwen3-1.7B v5 (complete, 128 tokens, greedy)

| Task | Condition | Accuracy [95% CI] (invalid = error) | Predicted yes / no | In-domain | In-domain MAE [95% CI] | Spearman rho | Pred. SD | Pred. mean |
|---|---|---|---|---|---|---|---|---|
| MB-2001 | ensembl_0shot | 0.656 [0.583, 0.730] | yes 2 / no 161 | 163/163 | - | - | - | - |
| MB-2001 | hgnc_0shot | 0.577 [0.497, 0.650] | yes 37 / no 126 | 163/163 | - | - | - | - |
| MB-2001 | ensembl_5shot | 0.417 [0.337, 0.497] | yes 85 / no 78 | 163/163 | - | - | - | - |
| MB-2001 | hgnc_5shot | 0.362 [0.288, 0.442] | yes 160 / no 3 | 163/163 | - | - | - | - |
| MB-2005 | ensembl_0shot | - | - | 162/162 | 1.154 [1.025, 1.278] | 0.068 | 0.682 | 1.315 |
| MB-2005 | hgnc_0shot | - | - | 162/162 | 1.167 [1.012, 1.315] | 0.188 | 0.950 | 2.414 |
| MB-2005 | ensembl_5shot | - | - | 162/162 | 1.660 [1.475, 1.846] | 0.053 | 1.536 | 0.907 |
| MB-2005 | hgnc_5shot | - | - | 162/162 | 2.111 [1.920, 2.296] | 0.143 | 0.769 | 3.827 |

Paired contrasts on identical items (positive = condition better than the Ensembl 0-shot reference):

| Task | Contrast | Effect [95% CI] | Exact test | Better / worse items |
|---|---|---|---|---|
| MB-2001 | hgnc_0shot vs ensembl_0shot | -0.080 [-0.147, -0.012] | McNemar b = 11, c = 24, p = 0.0410 | 11 / 24 |
| MB-2001 | ensembl_5shot vs ensembl_0shot | -0.239 [-0.344, -0.135] | McNemar b = 22, c = 61, p = 2.2e-05 | 22 / 61 |
| MB-2001 | hgnc_5shot vs ensembl_0shot | -0.294 [-0.442, -0.147] | McNemar b = 55, c = 103, p = 0.0002 | 55 / 103 |
| MB-2005 | hgnc_0shot vs ensembl_0shot | -0.012 [-0.216, 0.185] | sign test p = 0.6241 | 49 / 55 |
| MB-2005 | ensembl_5shot vs ensembl_0shot | -0.506 [-0.691, -0.327] | sign test p = 7.6e-08 | 39 / 103 |
| MB-2005 | hgnc_5shot vs ensembl_0shot | -0.957 [-1.222, -0.685] | sign test p = 1.5e-06 | 49 / 110 |

Reading the 2 x 2 for the local arm alone (main effects averaged over the other factor; Section 4.5 does the same for every model that has all four cells):

* **Gene naming does not rescue the model.** MB-2001: HGNC minus Ensembl accuracy gain -0.067 [-0.135, 0.000] (sign test p = 0.0390); MB-2005: MAE reduction -0.231 [-0.466, 0.009] (p = 0.2211, interval includes 0). For this checkpoint, swapping Ensembl IDs for symbols leaves the zero-shot model where it was or makes it slightly worse.
* **Five-shot prompting with cross-cohort exemplars hurts this checkpoint.** MB-2001: -0.227 [-0.328, -0.123] (p = 8.2e-05); MB-2005: -0.725 [-0.849, -0.599] (p = 1.5e-16). In context the model drifts towards the exemplar answer style (HGNC 5-shot answers "yes" on 160 of 163 items; predicted mean stage 3.83) instead of using the test profile.
* The interaction is negligible for MB-2001 (0.025, p = 0.8392) and negative for MB-2005 (-0.438, p = 0.0065).

### 4.3 API arms: the same 2 x 2 under the Q1-tier protocol

Four API models were run with the protocol of Section 5b (JSON-schema constrained answer, `max_tokens` 2,048, `temperature 0`, one request in flight, full provenance): the two models named in the plan that can still be served (Claude Sonnet 4.5, GPT-4.1) and two current models as controls (DeepSeek V4 Flash, GLM-5.2). 24 of 32 API cells are measured; 8 are not run because the account balance ran out (listed under Limits). Every measured API cell has full valid coverage (100% of its items). Where an Ensembl 0-shot cell is marked as a Q1-tier re-run of the frozen prompt, it is the Section 5b / 5c archive of the same prompt bytes under the same protocol, reused rather than paid for twice; the reuse is verified against the prepared prompt text.

**MB-2001** (accuracy, invalid = error; n = 163; majority class 0.656)

| Model | Ensembl, 0-shot (frozen prompt) | HGNC, 0-shot | Ensembl, 5-shot | HGNC, 5-shot |
|---|---|---|---|---|
| Qwen3-1.7B v5 | 0.656 [0.583, 0.730] | 0.577 [0.497, 0.650] | 0.417 [0.337, 0.497] | 0.362 [0.288, 0.442] |
| Claude Sonnet 4.5 | 0.387 [0.313, 0.460] | 0.436 [0.362, 0.509] | not run | 0.374 [0.301, 0.448] |
| GPT-4.1 | 0.417 [0.337, 0.491] | 0.387 [0.313, 0.460] | 0.368 [0.294, 0.442] | 0.350 [0.276, 0.423] |
| DeepSeek V4 Flash | 0.663 [0.589, 0.736] | 0.656 [0.583, 0.730] | 0.380 [0.307, 0.454] | 0.509 [0.429, 0.589] |
| GLM-5.2 | 0.503 [0.429, 0.583] | 0.607 [0.534, 0.681] | not run | not run |

**MB-2005** (in-domain MAE; n = 162; training-fold median 1.012)

| Model | Ensembl, 0-shot (frozen prompt) | HGNC, 0-shot | Ensembl, 5-shot | HGNC, 5-shot |
|---|---|---|---|---|
| Qwen3-1.7B v5 | 1.154 [1.025, 1.278] | 1.167 [1.012, 1.315] | 1.660 [1.475, 1.846] | 2.111 [1.920, 2.296] |
| Claude Sonnet 4.5 | 1.136 [1.000, 1.272] | 1.000 [0.883, 1.111] | not run | not run |
| GPT-4.1 | 1.228 [1.092, 1.364] | 1.389 [1.228, 1.537] | 1.321 [1.173, 1.469] | 2.173 [1.975, 2.352] |
| DeepSeek V4 Flash | 1.191 [1.043, 1.340] | 1.309 [1.154, 1.469] | 1.747 [1.568, 1.932] | 2.198 [2.006, 2.383] |
| GLM-5.2 | 1.006 [0.895, 1.111] | not run | not run | not run |

Predicted classes on MB-2001 (yes / no) and the provenance of each cell:

| Model | Condition | Yes / no | Source |
|---|---|---|---|
| Qwen3-1.7B v5 | Ensembl, 0-shot | yes 2 / no 161 | re-run archive, local model, free text |
| Qwen3-1.7B v5 | HGNC, 0-shot | yes 37 / no 126 | re-run archive, local model, free text |
| Qwen3-1.7B v5 | Ensembl, 5-shot | yes 85 / no 78 | re-run archive, local model, free text |
| Qwen3-1.7B v5 | HGNC, 5-shot | yes 160 / no 3 | re-run archive, local model, free text |
| Claude Sonnet 4.5 | Ensembl, 0-shot | yes 150 / no 13 | Q1-tier archive reused (prompt byte-identical, same budget) |
| Claude Sonnet 4.5 | HGNC, 0-shot | yes 142 / no 21 | re-run archive, API, Q1-tier JSON-schema |
| Claude Sonnet 4.5 | Ensembl, 5-shot | - | no re-run archive (not yet run) |
| Claude Sonnet 4.5 | HGNC, 5-shot | yes 158 / no 5 | re-run archive, API, Q1-tier JSON-schema |
| GPT-4.1 | Ensembl, 0-shot | yes 109 / no 54 | re-run archive, API, Q1-tier JSON-schema |
| GPT-4.1 | HGNC, 0-shot | yes 154 / no 9 | re-run archive, API, Q1-tier JSON-schema |
| GPT-4.1 | Ensembl, 5-shot | yes 119 / no 44 | re-run archive, API, Q1-tier JSON-schema |
| GPT-4.1 | HGNC, 5-shot | yes 158 / no 5 | re-run archive, API, Q1-tier JSON-schema |
| DeepSeek V4 Flash | Ensembl, 0-shot | yes 3 / no 160 | Q1-tier archive reused (prompt byte-identical, same budget) |
| DeepSeek V4 Flash | HGNC, 0-shot | yes 34 / no 129 | re-run archive, API, Q1-tier JSON-schema |
| DeepSeek V4 Flash | Ensembl, 5-shot | yes 127 / no 36 | re-run archive, API, Q1-tier JSON-schema |
| DeepSeek V4 Flash | HGNC, 5-shot | yes 118 / no 45 | re-run archive, API, Q1-tier JSON-schema |
| GLM-5.2 | Ensembl, 0-shot | yes 33 / no 130 | Q1-tier archive reused (prompt byte-identical, same budget) |
| GLM-5.2 | HGNC, 0-shot | yes 46 / no 117 | re-run archive, API, Q1-tier JSON-schema |
| GLM-5.2 | Ensembl, 5-shot | - | no re-run archive (not yet run) |
| GLM-5.2 | HGNC, 5-shot | - | no re-run archive (not yet run) |


### 4.4 Paired contrasts for every model (identical items; positive = better)

Exact McNemar test for accuracy, exact sign test for MAE; paired bootstrap 95% CIs from 2,000 resamples. An effect is called significant in Section 4.5 only when the exact test and the interval both exclude zero. Factorial effects (naming and prompting main effects, interaction) need all four cells and are averaged over the other factor.

**MB-2001: accuracy gain** (n = 163)

| Contrast | Qwen3-1.7B v5 | Claude Sonnet 4.5 | GPT-4.1 | DeepSeek V4 Flash | GLM-5.2 |
|---|---|---|---|---|---|
| HGNC 0-shot vs Ensembl 0-shot | -0.080 [-0.147, -0.012] (p = 0.0410) | 0.049 [-0.012, 0.110] (p = 0.1686) | -0.031 [-0.117, 0.049] (p = 0.5601) | -0.006 [-0.074, 0.061] (p = 1.0000) | 0.104 [0.018, 0.184] (p = 0.0186) |
| Ensembl 5-shot vs Ensembl 0-shot | -0.239 [-0.344, -0.135] (p = 2.2e-05) | not identifiable | -0.049 [-0.129, 0.031] (p = 0.3020) | -0.282 [-0.417, -0.153] (p = 4.4e-05) | not identifiable |
| HGNC 5-shot vs Ensembl 0-shot | -0.294 [-0.442, -0.147] (p = 0.0002) | -0.012 [-0.067, 0.037] (p = 0.8145) | -0.067 [-0.153, 0.018] (p = 0.1608) | -0.153 [-0.282, -0.031] (p = 0.0248) | not identifiable |
| gene naming (HGNC - Ensembl) | -0.067 [-0.135, 0.000] (p = 0.0390) | not identifiable | -0.025 [-0.092, 0.043] (p = 0.3891) | 0.061 [0.003, 0.117] (p = 0.0567) | not identifiable |
| prompting (5-shot - 0-shot) | -0.227 [-0.328, -0.123] (p = 8.2e-05) | not identifiable | -0.043 [-0.092, 0.006] (p = 0.1608) | -0.215 [-0.319, -0.107] (p = 3.3e-05) | not identifiable |
| interaction (naming x prompting) | 0.025 [-0.086, 0.147] (p = 0.8392) | not identifiable | 0.012 [-0.067, 0.092] (p = 0.8830) | 0.135 [0.025, 0.252] (p = 0.0183) | not identifiable |

**MB-2005: in-domain MAE reduction** (n = 162)

| Contrast | Qwen3-1.7B v5 | Claude Sonnet 4.5 | GPT-4.1 | DeepSeek V4 Flash | GLM-5.2 |
|---|---|---|---|---|---|
| HGNC 0-shot vs Ensembl 0-shot | -0.012 [-0.216, 0.185] (p = 0.6241) | 0.136 [0.049, 0.216] (p = 0.0032) | -0.160 [-0.278, -0.037] (p = 0.0330) | -0.117 [-0.247, 0.019] (p = 0.1214) | not identifiable |
| Ensembl 5-shot vs Ensembl 0-shot | -0.506 [-0.691, -0.327] (p = 7.6e-08) | not identifiable | -0.093 [-0.247, 0.049] (p = 0.7310) | -0.556 [-0.815, -0.296] (p = 0.0016) | not identifiable |
| HGNC 5-shot vs Ensembl 0-shot | -0.957 [-1.222, -0.685] (p = 1.5e-06) | not identifiable | -0.944 [-1.123, -0.772] (p = 2.8e-19) | -1.006 [-1.302, -0.704] (p = 6.5e-08) | not identifiable |
| gene naming (HGNC - Ensembl) | -0.231 [-0.466, 0.009] (p = 0.2211) | not identifiable | -0.506 [-0.633, -0.361] (p = 2.1e-10) | -0.284 [-0.395, -0.170] (p = 4.7e-06) | not identifiable |
| prompting (5-shot - 0-shot) | -0.725 [-0.849, -0.599] (p = 1.5e-16) | not identifiable | -0.438 [-0.543, -0.343] (p = 8.0e-14) | -0.722 [-0.988, -0.454] (p = 9.0e-06) | not identifiable |
| interaction (naming x prompting) | -0.438 [-0.704, -0.173] (p = 0.0065) | not identifiable | -0.691 [-0.889, -0.469] (p = 5.0e-11) | -0.333 [-0.525, -0.148] (p = 0.0467) | not identifiable |

Failure-aware MAE contrasts (penalty 8 for a missing or out-of-range stage) are in `ws4_ablation_contrasts.tsv`.

**Every measured condition against its trivial baseline on the same items** (MB-2001: majority class 0.656, exact McNemar; MB-2005: training-fold median predictor, paired MAE reduction on its per-item answers with exact sign test). Classical reference points from Section 2: gradient boosting on the representation the language models see (frozen 200-gene panel, 2-dp values) reaches MB-2001 0.834; MB-2005 0.759; the best classical cell over all panels is MB-2001 0.834 (hist_gradient_boosting, frozen200|per_sample_z_allgenes|2dp); MB-2005 0.654 (hist_gradient_boosting, mad200_trainfold|per_sample_z_allgenes|float64).

**MB-2001: accuracy minus majority**

| Condition | Qwen3-1.7B v5 | Claude Sonnet 4.5 | GPT-4.1 | DeepSeek V4 Flash | GLM-5.2 |
|---|---|---|---|---|---|
| Ensembl, 0-shot | 0.000 [-0.018, 0.018] (p = 1.0000) | -0.270 [-0.405, -0.129] (p = 0.0004) | -0.239 [-0.362, -0.123] (p = 0.0002) | 0.006 [-0.012, 0.031] (p = 1.0000) | -0.153 [-0.215, -0.092] (p = 1.1e-05) |
| HGNC, 0-shot | -0.080 [-0.147, -0.012] (p = 0.0470) | -0.221 [-0.356, -0.086] (p = 0.0032) | -0.270 [-0.411, -0.123] (p = 0.0005) | 0.000 [-0.067, 0.067] (p = 1.0000) | -0.049 [-0.135, 0.031] (p = 0.3020) |
| Ensembl, 5-shot | -0.239 [-0.344, -0.135] (p = 2.8e-05) | not identifiable | -0.288 [-0.417, -0.160] (p = 2.0e-05) | -0.276 [-0.411, -0.141] (p = 8.1e-05) | not identifiable |
| HGNC, 5-shot | -0.294 [-0.436, -0.147] (p = 0.0002) | -0.282 [-0.423, -0.135] (p = 0.0003) | -0.307 [-0.448, -0.160] (p = 8.5e-05) | -0.147 [-0.276, -0.018] (p = 0.0338) | not identifiable |

**MB-2005: in-domain MAE reduction vs fold median**

| Condition | Qwen3-1.7B v5 | Claude Sonnet 4.5 | GPT-4.1 | DeepSeek V4 Flash | GLM-5.2 |
|---|---|---|---|---|---|
| Ensembl, 0-shot | -0.142 [-0.290, 0.000] (p = 0.0692) | -0.123 [-0.222, -0.025] (p = 0.0245) | -0.216 [-0.321, -0.105] (p = 0.0004) | -0.179 [-0.333, -0.025] (p = 0.0594) | 0.006 [-0.019, 0.037] (p = 1.0000) |
| HGNC, 0-shot | -0.154 [-0.309, -0.006] (p = 0.1915) | 0.012 [-0.062, 0.086] (p = 0.8714) | -0.377 [-0.512, -0.228] (p = 1.8e-05) | -0.296 [-0.500, -0.105] (p = 0.0467) | not identifiable |
| Ensembl, 5-shot | -0.648 [-0.889, -0.414] (p = 2.5e-05) | not identifiable | -0.309 [-0.451, -0.185] (p = 7.6e-05) | -0.735 [-0.914, -0.562] (p = 2.1e-13) | not identifiable |
| HGNC, 5-shot | -1.099 [-1.296, -0.895] (p = 5.5e-17) | not identifiable | -1.160 [-1.352, -0.963] (p = 3.2e-20) | -1.185 [-1.383, -0.988] (p = 1.8e-20) | not identifiable |

### 4.5 Reading across models

* **Gene naming at 0-shot (HGNC minus Ensembl), MB-2001 accuracy:** Qwen3-1.7B v5 -0.080 [-0.147, -0.012] (p = 0.0410); Claude Sonnet 4.5 0.049 [-0.012, 0.110] (p = 0.1686); GPT-4.1 -0.031 [-0.117, 0.049] (p = 0.5601); DeepSeek V4 Flash -0.006 [-0.074, 0.061] (p = 1.0000); GLM-5.2 0.104 [0.018, 0.184] (p = 0.0186). Replacing Ensembl IDs with gene symbols significantly improves accuracy for GLM-5.2 and significantly lowers accuracy for Qwen3-1.7B v5 and leaves the result statistically unchanged in Claude Sonnet 4.5, GPT-4.1, DeepSeek V4 Flash.
* What actually moves is the answer bias, not the discrimination. On MB-2001 (yes out of 163; the majority class is no) the number of yes answers is Qwen3-1.7B v5 2 with Ensembl -> 37 with HGNC; Claude Sonnet 4.5 150 with Ensembl -> 142 with HGNC; GPT-4.1 109 with Ensembl -> 154 with HGNC; DeepSeek V4 Flash 3 with Ensembl -> 34 with HGNC; GLM-5.2 33 with Ensembl -> 46 with HGNC. It shifts by at least 20 items in 3 of 5 models, towards yes in every one of them.
* **Gene naming at 0-shot, MB-2005 in-domain MAE:** Qwen3-1.7B v5 -0.012 [-0.216, 0.185] (p = 0.6241); Claude Sonnet 4.5 0.136 [0.049, 0.216] (p = 0.0032); GPT-4.1 -0.160 [-0.278, -0.037] (p = 0.0330); DeepSeek V4 Flash -0.117 [-0.247, 0.019] (p = 0.1214). Replacing Ensembl IDs with gene symbols significantly lowers MAE for Claude Sonnet 4.5 and significantly raises MAE for GPT-4.1 and leaves the result statistically unchanged in Qwen3-1.7B v5, DeepSeek V4 Flash.
* **Five-shot with Ensembl names (5-shot minus 0-shot), MB-2001 accuracy:** Qwen3-1.7B v5 -0.239 [-0.344, -0.135] (p = 2.2e-05); GPT-4.1 -0.049 [-0.129, 0.031] (p = 0.3020); DeepSeek V4 Flash -0.282 [-0.417, -0.153] (p = 4.4e-05). Adding five cross-cohort exemplars significantly lowers accuracy for Qwen3-1.7B v5, DeepSeek V4 Flash and leaves the result statistically unchanged in GPT-4.1.
* **Five-shot with HGNC names (5-shot minus 0-shot), MB-2001 accuracy:** Qwen3-1.7B v5 -0.215 [-0.350, -0.074] (p = 0.0022); Claude Sonnet 4.5 -0.061 [-0.117, -0.006] (p = 0.0525); GPT-4.1 -0.037 [-0.074, 0.000] (p = 0.1094); DeepSeek V4 Flash -0.147 [-0.270, -0.037] (p = 0.0160). Adding five cross-cohort exemplars significantly lowers accuracy for Qwen3-1.7B v5, DeepSeek V4 Flash and leaves the result statistically unchanged in Claude Sonnet 4.5, GPT-4.1.
* **Five-shot with Ensembl names (5-shot minus 0-shot), MB-2005 in-domain MAE:** Qwen3-1.7B v5 -0.506 [-0.691, -0.327] (p = 7.6e-08); GPT-4.1 -0.093 [-0.247, 0.049] (p = 0.7310); DeepSeek V4 Flash -0.556 [-0.815, -0.296] (p = 0.0016). Adding five cross-cohort exemplars significantly raises MAE for Qwen3-1.7B v5, DeepSeek V4 Flash and leaves the result statistically unchanged in GPT-4.1.
* **Five-shot with HGNC names (5-shot minus 0-shot), MB-2005 in-domain MAE:** Qwen3-1.7B v5 -0.944 [-1.130, -0.765] (p = 9.6e-19); GPT-4.1 -0.784 [-0.926, -0.648] (p = 1.2e-20); DeepSeek V4 Flash -0.889 [-1.185, -0.586] (p = 1.9e-05). Adding five cross-cohort exemplars significantly raises MAE for Qwen3-1.7B v5, GPT-4.1, DeepSeek V4 Flash.
* **Factorial effects, MB-2001** (models with all four cells: Qwen3-1.7B v5, GPT-4.1, DeepSeek V4 Flash): naming: Qwen3-1.7B v5 -0.067 (p = 0.0390), GPT-4.1 -0.025 (p = 0.3891), DeepSeek V4 Flash 0.061 (p = 0.0567); prompting: Qwen3-1.7B v5 -0.227 (p = 8.2e-05), GPT-4.1 -0.043 (p = 0.1608), DeepSeek V4 Flash -0.215 (p = 3.3e-05); interaction: Qwen3-1.7B v5 0.025 (p = 0.8392), GPT-4.1 0.012 (p = 0.8830), DeepSeek V4 Flash 0.135 (p = 0.0183).
* **Factorial effects, MB-2005** (models with all four cells: Qwen3-1.7B v5, GPT-4.1, DeepSeek V4 Flash): naming: Qwen3-1.7B v5 -0.231 (p = 0.2211), GPT-4.1 -0.506 (p = 2.1e-10), DeepSeek V4 Flash -0.284 (p = 4.7e-06); prompting: Qwen3-1.7B v5 -0.725 (p = 1.5e-16), GPT-4.1 -0.438 (p = 8.0e-14), DeepSeek V4 Flash -0.722 (p = 9.0e-06); interaction: Qwen3-1.7B v5 -0.438 (p = 0.0065), GPT-4.1 -0.691 (p = 5.0e-11), DeepSeek V4 Flash -0.333 (p = 0.0467).
* **Against the trivial baseline, MB-2001** (17 measured model x condition cells): 0 cells are significantly better than the baseline (none), 13 are significantly worse (Qwen3-1.7B v5, HGNC, 0-shot; Qwen3-1.7B v5, Ensembl, 5-shot; Qwen3-1.7B v5, HGNC, 5-shot; Claude Sonnet 4.5, Ensembl, 0-shot; Claude Sonnet 4.5, HGNC, 0-shot; Claude Sonnet 4.5, HGNC, 5-shot; GPT-4.1, Ensembl, 0-shot; GPT-4.1, HGNC, 0-shot; GPT-4.1, Ensembl, 5-shot; GPT-4.1, HGNC, 5-shot; DeepSeek V4 Flash, Ensembl, 5-shot; DeepSeek V4 Flash, HGNC, 5-shot; GLM-5.2, Ensembl, 0-shot), and 4 are not distinguishable from it.
* **Against the trivial baseline, MB-2005** (15 measured model x condition cells): 0 cells are significantly better than the baseline (none), 10 are significantly worse (Qwen3-1.7B v5, Ensembl, 5-shot; Qwen3-1.7B v5, HGNC, 5-shot; Claude Sonnet 4.5, Ensembl, 0-shot; GPT-4.1, Ensembl, 0-shot; GPT-4.1, HGNC, 0-shot; GPT-4.1, Ensembl, 5-shot; GPT-4.1, HGNC, 5-shot; DeepSeek V4 Flash, HGNC, 0-shot; DeepSeek V4 Flash, Ensembl, 5-shot; DeepSeek V4 Flash, HGNC, 5-shot), and 5 are not distinguishable from it.
* **The 5-shot harm survives an aligned exemplar representation.** The 5-shot exemplar blocks share only 4 of 200 panel genes with the evaluation prompts and are standardised within their own panel (mean 0, SD 1), whereas the evaluation prompts are standardised across the full measured feature space (panel mean about +0.8, zero-count floor about -0.6) - the original 5-shot arm therefore measures a cross-representation perturbation, not a clean few-shot effect. The same five exemplars were re-rendered on the evaluation panel with the identical recipe (197 of 200 genes resolved; a residual cross-cohort scale difference is inherent to the non-overlapping cohort and is disclosed in `ws4_aligned_manifest.json`) and re-run for deepseek-v4-flash: all four aligned cells remain significantly below their 0-shot reference - MB-2001 accuracy 0.356 (McNemar p = 1.6e-05) and 0.362 (McNemar p = 0.0001) against 0.663 at 0-shot; MB-2005 in-domain MAE 1.914 (sign test p = 2.8e-13) and 1.654 (sign test p = 1.1e-07) against 1.191. Against the original 5-shot cells, alignment changes the magnitude significantly in 2 of 4 cells (once better, once worse), so the representation mismatch contributes to the size of the effect but not its direction. The answer-bias flip persists in every 5-shot variant: 3 of 163 yes answers at 0-shot against 118-158 after five-shot prompting. Files: `ws4_aligned_prompts.jsonl`, `ws4_aligned_results.tsv`, `ws4_aligned_contrasts.tsv`, `ws4_aligned_summary.json`.
* **Best language-model cell anywhere in the design:** MB-2001 DeepSeek V4 Flash, Ensembl, 0-shot: accuracy 0.663; MB-2005 Claude Sonnet 4.5, HGNC, 0-shot: in-domain MAE 1.000. Gradient boosting on the representation the models see reaches 0.834 and 0.759, so the best language-model cell is 0.172 accuracy short on MB-2001 and 0.241 MAE short on MB-2005 (in-domain MAE; the smallest failure-aware MAE in the design is 1.000). No condition of the design closes that gap.

**Limits.** (i) The original 5-shot exemplar blocks are taken verbatim from the staged-liver training prompts: they share only 4 of 200 panel genes with the evaluation prompts and carry a different standardisation (z within their own panel, mean 0 and SD 1, against the evaluation prompts' z across the full measured feature space, panel mean about +0.8 and zero-count floor about -0.6), and the Ensembl 5-shot prompt is several times longer. The original 5-shot cells therefore measure a cross-representation perturbation, not a clean few-shot effect. The aligned re-run (Section 4.5, last bullet) re-renders the same exemplars on the evaluation representation and shows the harm persisting, so the direction of the prompting effect is robust to the mismatch - but a residual cross-cohort scale difference cannot be removed without using test-cohort samples, which the exposure contract forbids, and one model only was affordable for the aligned arm. (ii) The API models answer with a schema-constrained JSON object and the local checkpoint in free text, so an effect is compared within a model, never across models; the API cells are also tied to the provider versions served on 2026-12-15. (iii) Not run for lack of API balance: 8 cells (Claude Sonnet 4.5 MB-2001 Ensembl, 5-shot; Claude Sonnet 4.5 MB-2005 Ensembl, 5-shot; Claude Sonnet 4.5 MB-2005 HGNC, 5-shot; GLM-5.2 MB-2001 Ensembl, 5-shot; GLM-5.2 MB-2001 HGNC, 5-shot; GLM-5.2 MB-2005 HGNC, 0-shot; GLM-5.2 MB-2005 Ensembl, 5-shot; GLM-5.2 MB-2005 HGNC, 5-shot), USD 23.31 at list prices. (iv) Gemini 2.5 Pro cannot be run on any budget: its route is retired. (v) Ensembl 5-shot prompts exceed the 4,096-token limit of the original harness; the local arm used a 32,768-token limit and no prompt was truncated; for the API models the same prompt is about 13.6k tokens, inside every context window.

Files: `ws4_ablation_results.tsv`, `ws4_ablation_contrasts.tsv`, `ws4_ablation_summary.json`, `ws4_ablation_comparison.pdf` / `.png`, `ws3_rerun_archives/qwen3-1.7b-masld-v5__ws4_ablation.jsonl` (local arm), `ws3_rerun_archives/api__<tag>__ws4_<task>_<condition>__s2048*.jsonl` (API arms), `_intermediate/ws4_api_cost_estimate.json` (dry run before the spend), `api_cost_estimate.json` key `ws4_ablation_api_q1_tier`.

## 5. Reviewer requirement 5 - secondary-omics scope reconciliation (WS5)

### 5.1 Prompt counts reconcile with Table 1

Table 1: 13,967 test + 92,721 training = 106,688 prompts, which equals the abstract total of 106,688. The prompts directory holds 109,020 records; the difference is not in Table 1: MB-30xx DNAm train+test 92; MB-9xxx Fujiwara KU test 224; MB-40xx k-shot variant files (4) 2016. The 10,981 pairwise tissue prompts are derived from the same 168 samples as the 672 single-sample prompts. Prompt counts are generated prompts, not biological sample sizes.

### 5.2 Scoring contracts and what can be audited

| Family | Source | Test prompts | Tasks with a broken scoring contract | Eligible models with archives | API models with archives |
|---|---|---|---|---|---|
| MB-85xx | progression proxy (GSE185051) | 104 | MB-8501 | 3 | 0 |
| MB-86xx | whole-blood severity proxy (GSE267032) | 57 | MB-8601, MB-8602 | 0 | 0 |
| MB-87xx | liver-to-plasma proteomics (MSV000094959) | 422 | MB-8701 | 3 | 0 |
| MB-88xx | primary-hepatocyte perturbation (GSE247407) | 30 | none | 2 | 1 |

Contract breaks (frozen task-registry answer type vs the labels): MB-8501 (registry yes/no, labels progressive / stable), MB-8601 (yes/no, low / medium / high), MB-8602 (categorical, yes / no labels that the production `gold_value` rejects), MB-8701 (yes/no, platform names; all 206 prompts contain a literal `=nan` token). MB-86xx has archives only for the exposed v6/v7 checkpoints, so it cannot be reported with eligible models.

### 5.3 Results with a label-aware parser (eligible models only)

* **MB-8501 (progression proxy, n = 52):** Qwen3-0.6B v5 accuracy 0.038 [0.000, 0.096] (n = 52, 31 valid); Qwen3-1.7B v5 accuracy 0.173 [0.077, 0.288] (n = 52, 47 valid); majority 0.904; classical logistic regression 0.865 [0.769, 0.942]. Both compact models are far below the majority.
* **MB-8505 (n = 52):** Qwen3-1.7B v5 MAE 0.154 (rho 0.194); median baseline MAE 0.096.
* **MB-8701 (liver-to-plasma proteome, n = 206):** Qwen3-0.6B v5 accuracy 0.330 [0.272, 0.398] (n = 206, 206 valid); Qwen3-1.7B v5 accuracy 0.257 [0.199, 0.316] (n = 206, 206 valid); majority 0.350; classical logistic regression 1.000 (McNemar p = 9.2e-41). The features separate the classes almost perfectly; the compact models are at the majority.
* **MB-8705 (n = 216 prompts, 211 samples):** Qwen3-1.7B v5 MAE 1.151 (rho 0.279); median baseline MAE 0.818; classical gradient boosting 0.785.
* **MB-8801 (hepatocyte perturbation, 30 prompts from 5 donors):** GPT-4.1-mini-tool accuracy 0.833 [0.700, 0.967], item-level McNemar p = 0.0213; but at the donor level the model beats the majority in 4 donors, ties in 1 and trails in 0 (exact sign test p = 0.125; the smallest attainable p with 5 donors is 0.0625). Qwen3-0.6B v5 0.500, Qwen3-1.7B v5 0.433; classical logistic regression with donor-grouped cross-validation 0.733 [0.567, 0.867]. The item-level significance does not survive the donor-level analysis.

### 5.4 Scope options (decision needed)

| Option | Families removed | Test prompts removed | Remaining test prompts |
|---|---|---|---|
| P0 keep all, disclose counts | - | 0 | 13,967 |
| P1 remove families with no eligible-model archive | MB-86xx | 57 | 13,910 |
| P2 remove families with no API-model archive | MB-85xx, MB-86xx, MB-87xx | 583 | 13,384 |
| P3 report tissue and cfRNA only | MB-85xx, MB-86xx, MB-87xx, MB-88xx, MB-40xx geometric test | 1117 | 12,850 |

Files: `ws5_secondary_omics_results.tsv`, `ws5_corpus_contract_audit.tsv`, `ws5_archive_audit.tsv`, `ws5_mb8801_donor_level.tsv`, `ws5_scope_pruning_manifest.json`.

## 5b. Reviewer Q1 action items: executed

**Structured-output tier run.** 6 models now have Q1-tier re-runs (Claude Sonnet 4.5, DeepSeek Chat, GPT-5.6 Luna, Nova Pro from the archived roster, where their cells had fallen below 50% valid coverage; deepseek-v4-flash, glm-5.2 as current-model controls in Section 5c): 2,048 output tokens per request, `response_format` JSON-schema constraints, `temperature 0`, sequential execution, and per-response provenance (`provider_model_id`, `finish_reason`, `native_finish_reason`, exact prompt bytes and their SHA-256, usage tokens, per-request cost, UTC timestamp). Valid responses are read by a schema-aware extractor and labelled as such, so a JSON answer is no longer lost to the free-text parser.

**Frozen run versus Q1 tier, cell by cell.** This is the decisive evidence for the reviewer's Q1 item: the same model, the same frozen prompts, only the run changed (2,048 output tokens instead of the archived budget, JSON-schema constraint, sequential calls with usage accounting).

| Model | Task | Valid coverage (frozen -> Q1) | Metric (frozen -> Q1) | Spend USD | Resolved |
|---|---|---|---|---|---|
| Nova Pro | MB-2001 | 0.258 -> 1.000 | accuracy 0.166 -> 0.655 | 0.53 | yes |
| Claude Sonnet 4.5 | MB-2001 | 0.080 -> 1.000 | accuracy 0.049 -> 0.381 | 1.38 | yes |
| Claude Sonnet 4.5 | MB-2002 | 0.012 -> 1.000 | accuracy 0.006 -> 0.274 | 1.40 | yes |
| Claude Sonnet 4.5 | MB-8901 | 0.482 -> 1.000 | accuracy 0.134 -> 0.536 | 0.92 | yes |
| Claude Sonnet 4.5 | MB-8911 | 0.587 -> 1.000 | accuracy 0.307 -> 0.615 | 1.47 | no |
| DeepSeek Chat | MB-2003 | 0.820 -> 1.000 | accuracy 0.410 -> 0.569 | 0.20 | no |
| glm-5.2 | MB-2001 | n/a -> 0.286 | accuracy n/a -> 0.191 | 1.18 | still below 50% |
| GPT-5.6 Luna | MB-2001 | 0.068 -> 0.774 | accuracy 0.068 -> 0.446 | 0.18 | yes |

Cells resolved from below 50% to at least 50% coverage: 5 of 8. Total spend on the Q1 tier: USD 7.27.

| Model | Task | Valid / n | Coverage | Accuracy (invalid = error) | In-domain MAE | Spend USD | max_tokens |
|---|---|---|---|---|---|---|---|
| Nova Pro | MB-2001 | 168/168 | 1.000 | 0.655 | n/a | 0.5338 | 2048 |
| Claude Sonnet 4.5 | MB-2001 | 168/168 | 1.000 | 0.381 | n/a | 1.3811 | 2048 |
| Claude Sonnet 4.5 | MB-2002 | 168/168 | 1.000 | 0.274 | n/a | 1.4005 | 2048 |
| Claude Sonnet 4.5 | MB-8901 | 112/112 | 1.000 | 0.536 | n/a | 0.9224 | 2048 |
| Claude Sonnet 4.5 | MB-8911 | 179/179 | 1.000 | 0.615 | n/a | 1.4742 | 2048 |
| DeepSeek Chat | MB-2003 | 290/290 | 1.000 | 0.569 | n/a | 0.1953 | 2048 |
| GPT-5.6 Luna | MB-2001 | 130/168 | 0.774 | 0.446 | n/a | 0.1807 | 2048 |

**50% parseable-coverage rule applied.** 5 (model, task) cells fall below 50% coverage and leave the main leaderboard; every one of them is retained in `ws9_leaderboard_supplementary.tsv` with its coverage shown. Main leaderboard: 75 cells; supplementary: 5 cells.

| Model | Task | Parseable coverage |
|---|---|---|
| GPT-5.6 Luna | MB-2002 | 0.000 |
| Gemini 2.5 Pro | MB-2005 | 0.000 |
| GPT-5.6 Luna | MB-2005 | 0.125 |
| Gemini 2.5 Pro | MB-2006 | 0.000 |
| GPT-5.6 Luna | MB-2006 | 0.000 |

**Secondary omics kept as supplementary material.** 4 families, none removed; each carries its scoring-contract status and archive counts beside it (`ws9_secondary_omics_supplementary.tsv`).

**A second finding: the 2,048-token floor is insufficient for current frontier models.** The reviewer asks for at least 2,048 output tokens per request. Measured on MB-2001 with the frozen prompts and the JSON-schema constraint, current models split into two very different regimes:

| Model | Output cap | Items | Mean completion tokens | Truncated by the cap | Valid | Latency / request | Projected full task |
|---|---|---|---|---|---|---|---|
| claude-sonnet-4.5 | 2,048 | 168 | 9 | 0.000 | 1.000 | 1.7 s | 0.1 h |
| deepseek-v4-flash | 2,048 | 30 | 1,368 | yes | n/a | 17.0 s | 0.8 h |
| glm-5.2 | 2,048 | 168 | 1,696 | 0.714 | 0.286 | 6.6 s | 0.3 h |
| glm-5.2 | 8,192 | 36 | 5,647 | 0.556 | 0.389 | 17.9 s | 0.8 h |

Claude Sonnet 4.5 answers directly: 9 completion tokens on average, no truncation, 1.000 valid coverage at the reviewer's 2,048-token floor. For this model the floor is sufficient and the frozen failures were purely harness artefacts.
GLM-5.2 is a reasoning model: at 2,048 tokens it emits 1,696 tokens on average, truncates on 0.714 of items and reaches only 0.286 valid coverage. Raising the cap to 8,192 takes the mean to 5,647 tokens and still truncates on 0.556 of items at 17.9 s per request.
DeepSeek-v4-flash behaves the same way: 1,368 completion tokens on average before it answers. Neither model can be brought above 50% coverage by the reviewer's remedy at any practical budget.

This is a protocol problem the comment does not settle, and it should be stated rather than papered over: a fixed output floor is the wrong instrument for reasoning models running at benchmark scale, because the budget is consumed by the chain of thought before the answer begins. The two defensible options are to report reasoning models as out of scope for this benchmark with this evidence, or to add an explicit reasoning-disabled variant as the fair comparison. Either way the reported validity must be conditioned on the output regime, which is exactly what the reviewer is asking for.

Files: `ws3_rerun_archives/api__*__s2048.jsonl` (+ `.meta.json`), `_intermediate/reasoning_model_budget_probe.{tsv,json}`, `ws9_leaderboard_main.tsv`, `ws9_leaderboard_supplementary.tsv`, `ws9_secondary_omics_supplementary.tsv`, `ws9_final_tables_summary.json`, `_intermediate/ws8_spend_report_*.json`.

## 5c. Current frontier models, run fairly (WS11)

The reviewer's 2,048-token floor is not sufficient on its own for reasoning models: measured with the default provider settings, GLM-5.2 spent 1,696 tokens before answering and truncated on 71% of items, and DeepSeek-v4-flash 1,368 tokens. The fix is one protocol flag, `reasoning: {enabled: false}`, which makes the comparison fair and the run affordable. With that flag set, every frontier cell below reaches **100% valid coverage** at 2,048 output tokens and answers in about 7 tokens, so these are the first current-model numbers on this benchmark that are directly comparable to the classical baselines.

| Model | Task | Metric | Value [95% CI] | Baseline | Beats baseline | Paired gain [95% CI] | Exact test | Coverage | Out tokens | USD |
|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-v4-flash | MB-2001 | accuracy | 0.663 [0.589, 0.736] | 0.656 (training-fold majority) | yes | 0.006 [-0.012, 0.031] | McNemar p = 1.0000 | 1.000 | 7 | 0.03 |
| deepseek-v4-flash | MB-2002 | accuracy | 0.221 [0.160, 0.282] | 0.264 (training-fold majority) | no | -0.043 [-0.147, 0.061] | McNemar p = 0.4999 | 1.000 | 8 | 0.03 |
| deepseek-v4-flash | MB-2005 | mae | 1.191 [1.043, 1.339] | 1.012 (training-fold median) | no | -0.179 [-0.333, -0.025] | sign test p = 0.0594 | 1.000 | 7 | 0.03 |
| deepseek-v4-flash | MB-2006 | mae | 1.681 [1.472, 1.896] | 1.414 (training-fold median) | no | -0.267 [-0.436, -0.095] | sign test p = 0.0651 | 1.000 | 8 | 0.03 |
| glm-5.2 | MB-2001 | accuracy | 0.503 [0.429, 0.583] | 0.656 (training-fold majority) | no | -0.153 [-0.215, -0.092] | McNemar p = 1.1e-05 | 1.000 | 7 | 0.47 |
| glm-5.2 | MB-2002 | accuracy | 0.270 [0.203, 0.337] | 0.264 (training-fold majority) | yes | 0.006 [-0.098, 0.117] | McNemar p = 1.0000 | 1.000 | 8 | 0.40 |
| glm-5.2 | MB-2005 | mae | 1.006 [0.895, 1.111] | 1.012 (training-fold median) | yes | 0.006 [-0.018, 0.037] | sign test p = 1.0000 | 1.000 | 7 | 0.38 |
| glm-5.2 | MB-2006 | mae | 1.534 [1.362, 1.718] | 1.414 (training-fold median) | no | -0.120 [-0.236, -0.003] | sign test p = 0.1182 | 1.000 | 8 | 0.30 |

Full valid coverage in 8 of 8 cells at 2,048 output tokens. 3 of 8 are better than their paired baseline on the point estimate (deepseek-v4-flash on MB-2001, glm-5.2 on MB-2002, glm-5.2 on MB-2005), but **0 of 8 are significantly better** (significant means the exact paired test and the paired bootstrap interval both exclude zero). 4 cells are worse on the paired interval: deepseek-v4-flash on MB-2005 (gain -0.179 [-0.333, -0.025], exact p = 0.0594); deepseek-v4-flash on MB-2006 (gain -0.267 [-0.436, -0.095], exact p = 0.0651); glm-5.2 on MB-2001 (gain -0.153 [-0.215, -0.092], exact p = 1.1e-05); glm-5.2 on MB-2006 (gain -0.120 [-0.236, -0.003], exact p = 0.1182). Total spend USD 1.67.

The sharpest single number: GLM-5.2 on MB-2005 reaches an in-domain MAE of 1.006 [0.895, 1.111]. The training-fold median baseline is 1.012, so the model is 0.006 below that trivial benchmark, with a paired gain of 0.006 [-0.018, 0.037] (p = 0.9340). The interval crosses zero, so this is a point estimate of a marginal advantage, not a demonstrated one. Against the best classical cell for that task (0.654, hist_gradient_boosting (mad200_trainfold|per_sample_z_allgenes|float64); a different gene panel) the model is 0.352 MAE worse, and against the best classical cell on the representation the models see (0.759) it is 0.247 MAE worse. That gap is the finding that matters: with a fair run the frontier models are valid and roughly competitive with a trivial baseline, not with a trained model on the same 200-gene representation.

Two cautions that belong in the manuscript. First, these numbers are single runs at `temperature 0` with a controller-side schema, so they measure the model plus the constrained decoding path, which is the deployment condition for a benchmark and should be stated as such. Second, 5 of 8 cells are not better than the baseline even on the point estimate, and none is significantly better, so the benchmark remains hard: the finding is not that frontier models solve MASLD-Bench, it is that the previously reported near-zero validity was an artefact of the run and not a property of the models.

Files: `ws11_frontier_published.tsv`, `ws11_frontier_summary.json`, `ws3_rerun_archives/api__*_noreason.jsonl`, `_intermediate/reasoning_model_budget_probe.{tsv,json}`.

## 6. Self-verification (WS6)

| Check | Result | Evidence |
|---|---|---|
| No v6/v7 checkpoint in primary tissue tables | PASS | 0 violations; diagnostic tables keep the exposed rows explicitly labelled |
| Denominators | PASS | MB-2001 = 163, MB-2002 = 163, MB-2005 = 162, MB-2006 = 163, MB-2003 = 300, MB-8901 = 112, MB-8911 = 179 (recomputed from the frozen archives) |
| Provenance of new response records | PASS | 52 archives; every record has provider_model_id, finish_reason, prompt_sha256 and the full schema; 13,356/13,356 planned API requests hash to a frozen prompt |
| Figures | PASS | ws2_tissue_llm_vs_classical: 300 dpi, 4950x2580 px, 0 overlaps, 0 clipped; ws4_ablation_comparison: 300 dpi, 5280x2220 px, 0 overlaps, 0 clipped |
| Guardrails | PASS | 26 frozen corpora and 67 frozen archives byte-identical to the Phase 0 inventory; production parser hash unchanged; release checkout clean at a11d7f6; nothing written outside the run directory; every seed call site uses 20260929; bootstrap 2,000; API gate: approval recorded (True), 43 Q1-tier archives; exemplars disjoint |

Reproduce with `.venv/bin/python scripts/ws6_verify_consistency.py` (exit code 0 when all checks pass). One file outside the run directory changes during the session and is not written by this work: `logs/autopilot_stderr.log`, appended by the LaunchAgent `com.masld.autopilot`, which fails on every run because `scripts/autopilot.sh` no longer exists.

## 7. Open items that need a decision

1. **API balance.** The Q1-tier work has spent USD 29.88. Not run: 8 cells of the ablation (Claude Sonnet 4.5 MB-2001 Ensembl, 5-shot USD 6.70; Claude Sonnet 4.5 MB-2005 Ensembl, 5-shot USD 6.65; Claude Sonnet 4.5 MB-2005 HGNC, 5-shot USD 4.97; GLM-5.2 MB-2001 Ensembl, 5-shot USD 1.38; GLM-5.2 MB-2001 HGNC, 5-shot USD 1.03; GLM-5.2 MB-2005 HGNC, 0-shot USD 0.18; GLM-5.2 MB-2005 Ensembl, 5-shot USD 1.37; GLM-5.2 MB-2005 HGNC, 5-shot USD 1.03), USD 23.31 at list prices. A recharge of USD 24.31 covers them with a small margin; each unfinished cell resumes from its own archive, nothing already paid for is repeated. Gemini 2.5 Pro and Nemotron 120B cannot be run at any price (routes no longer listed); Mercury-2.5 has no router listing.
2. **Manuscript text corrections implied by WS1:** the Methods sentence on normalisation and gene selection; the patient-description sentence; the unit labels of expression values; the 100-gene pairwise prompts. These are text corrections to the frozen v3-freeze-17 artefacts and need a decision on whether they ship as an erratum or a new freeze.
3. **Scope of the secondary-omics tasks (WS5):** choose P0-P3 above and fix the four broken scoring contracts before any claim is made for MB-85xx, MB-86xx or MB-8701.
4. **MB-2003 pairwise set.** 16 of 17 eligible models now cover the canonical 300 pairs; still missing: Nemotron 120B (290 pairs; route not listed on the router). A mixed-budget row (part original budget, part Q1 tier) must be labelled as such in any table that uses it.

## 8. File index (all under `revisions/v4-revision-run/`)

Scripts are in `scripts/` (one per workstream, shared helpers in `ws_common.py`); intermediate working files in `_intermediate/`; new response archives with full provenance in `ws3_rerun_archives/`. `UPDATED_RELEASE_MANIFEST.json` lists every new file with its SHA-256.

