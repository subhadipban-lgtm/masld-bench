# Revision analyses (2026-12-15)

Analyses added in an internal revision of the preprint, computed on the frozen archives the release already ships. Every number here is
reproduced by a script in the private analysis workspace; this directory carries the aggregate tables,
the figure and the consistency report so the claims can be checked without re-running models.

## What was added

| Analysis | Files |
|---|---|
| Canonical 300-pair MB-2003 set, with the 290-pair backfill for DeepSeek Chat | `ws1_mb2003_canonical300_scores.tsv`, `ws1_mb2003_backfill_summary.json` |
| Per-item predictions of the training-fold baselines (required for a paired test) | `ws2_reference_predictions_summary.json` |
| Gene naming (Ensembl vs HGNC) x prompting (0-shot vs 5-shot) ablation | `ws4_ablation_results.tsv`, `ws4_ablation_contrasts.tsv`, `ws4_ablation_summary.json`, `figure_naming_prompting_ablation.png` / `.pdf` |
| 5-shot arm with the exemplar representation aligned to the evaluation panel and recipe | `ws4_aligned_results.tsv`, `ws4_aligned_contrasts.tsv`, `ws4_aligned_summary.json`, `ws4_aligned_manifest.json` |
| Figure for the aligned arm | `figure_aligned_5shot_arm.png` / `.pdf` |
| Current models re-run at 2,048 output tokens with reasoning disabled | `ws11_frontier_published.tsv`, `ws11_frontier_summary.json` |
| Cross-check of the derived tables and the claims | `ws6_verification_report.json` |
| Full narrative | `revision-analysis-summary.md` |

## Results in one paragraph

Sixteen of the seventeen eligible models now sit on one canonical 300-pair pairwise set (Claude Sonnet
4.5 0.610, Qwen3-0.6B v3 0.593, GPT-5.6 Luna 0.570, DeepSeek Chat 0.563); Nemotron 120B holds 10 of the
300 pairs and cannot be re-queried because its route is no longer served. Gene naming and prompting
change answers without closing the gap: on the ablation, no measured language-model condition is
significantly better than its trivial baseline, and five-shot prompting with cross-cohort exemplars
lowers performance in every model tested.

**A second correction, from an external re-analysis of the archives.** The 5-shot exemplar blocks were taken verbatim from the staged-liver training prompts, so they shared only 4 of 200 panel genes with the evaluation prompts and carried a within-panel standardisation against the evaluation prompts' across-feature standardisation - the original 5-shot arm measured a cross-representation perturbation, not a clean few-shot effect. The same five exemplars were re-rendered on the evaluation panel and recipe (197 of 200 genes; a residual cross-cohort scale difference is disclosed in `ws4_aligned_manifest.json`) and re-run for DeepSeek V4 Flash: the harm persists in all four cells (MB-2001 accuracy 0.36 versus 0.66 at 0-shot, McNemar p <= 1.6e-04; MB-2005 in-domain MAE 1.65-1.91 versus 1.19, sign test p <= 1.1e-07), and the yes-answer bias flip (3 of 163 at 0-shot against 135-158 after five-shot prompting) is unchanged, so the direction of the prompting effect is not an artifact of the exemplar construction.

Gradient boosting on the identical frozen 200-gene
two-decimal panel reaches 0.834 accuracy (MB-2001) and 0.759 in-domain MAE (MB-2005), where the best
language-model cells reach 0.663 and 1.000. At a fair 2,048-token budget with reasoning disabled, all
current-model cells reach full valid coverage and **none is significantly better than its paired
baseline**.

## One correction to an earlier version of this repository's narrative

The first pass compared each regression model item's error against the baseline's *average* MAE, which
is not a paired test. `ws2_reference_predictions_summary.json` records the reconstruction of the
baseline's per-item answers and their verification against the release's reference rows (4 of 4 exact).
After the correction the frontier result is weaker for the models, not stronger: 0 of 8 cells
significantly better, 4 worse on the paired interval, 1 worse under both the interval and the exact
paired test.

## What is not here

No per-sample predictions, no prompt text, no model responses, no credentials. Pairwise accuracy on the
canonical set counts an invalid answer as an error; a model whose row mixes the original and the
2,048-token budget is labelled `mixed_budget = 1` and must not be ranked as a single clean number.

## Frozen release unchanged

`2026.11.10-eligible.1` and `RELEASE_MANIFEST.json` are untouched. These tables are additive and are not
part of that manifest.
