# MASLD-Bench — authoritative analysis release

**Release candidate:** `2026.11.10-eligible.1`  
**Preprint:** [10.64898/2026.11.20.768002](https://doi.org/10.64898/2026.11.20.768002) (bioRxiv, v1, posted 2026-11-20)
**Archival DOI:** [10.5281/zenodo.24373776](https://doi.org/10.5281/zenodo.24373776)  
**Project page:** <https://subhadipban-lgtm.github.io/masld-bench/>  
**Fine-tuned checkpoints:** <https://huggingface.co/Subhadip-igtm>  
**Status:** local review candidate; not yet published or pushed.  
**Research use only — not a diagnostic or clinical tool.**

## Resources

| Resource | Location | Contents |
|---|---|---|
| Code & aggregate export | [GitHub](https://github.com/subhadipban-lgtm/masld-bench) | analysis code, `results/eligible/`, tests, reproduction pipeline |
| Preprint (bioRxiv) | [10.64898/2026.11.20.768002](https://doi.org/10.64898/2026.11.20.768002) | manuscript reporting the eligible-model tissue and cfRNA analysis |
| Archival release (DOI) | [Zenodo 10.5281/zenodo.24373776](https://doi.org/10.5281/zenodo.24373776) | versioned snapshot of this release with file hashes |
| Leaderboard & methods | [Project page](https://subhadipban-lgtm.github.io/masld-bench/) | eligible-roster leaderboard, methods, model status |
| Fine-tuned checkpoints | [Hugging Face `Subhadip-igtm`](https://huggingface.co/Subhadip-igtm) | Qwen3 v6/v7 merged weights + LoRA adapters (exposed diagnostics) |

## Fine-tuned checkpoints (Hugging Face)

| Checkpoint | Base | Artifact | Eligibility |
|---|---|---|---|
| [`masld-bench-qwen3-8b-sft-v7`](https://huggingface.co/Subhadip-igtm/masld-bench-qwen3-8b-sft-v7) | Qwen3-8B | merged weights | exposed diagnostic — not ranked |
| [`masld-bench-qwen3-8b-sft-v7-adapter`](https://huggingface.co/Subhadip-igtm/masld-bench-qwen3-8b-sft-v7-adapter) | Qwen3-8B | QLoRA adapter | exposed diagnostic — not ranked |
| [`masld-bench-qwen3-1.7b-sft-v6`](https://huggingface.co/Subhadip-igtm/masld-bench-qwen3-1.7b-sft-v6) | Qwen3-1.7B | merged weights | exposed diagnostic — not ranked |
| [`masld-bench-qwen3-1.7b-sft-v6-adapter`](https://huggingface.co/Subhadip-igtm/masld-bench-qwen3-1.7b-sft-v6-adapter) | Qwen3-1.7B | LoRA adapter | exposed diagnostic — not ranked |

The v6/v7 training mixtures contained the MB-12xx staged-liver pool, which overlaps the GSE135251 tissue test split. These checkpoints are released for reproducibility and diagnostic use only and are excluded from the eligible roster. The v3/v5 checkpoints are gated and not public.

This branch contains the corrected cfRNA analysis and the eligible-model tissue
analysis. It does not treat the historical 297-row or 275-row leaderboards as
the current result export.

## Authoritative outputs

| Analysis | Production entry point | Aggregate output |
|---|---|---|
| Corrected cfRNA analyses | `analysis/corrections_v2.py` | `analysis/v2_corrections.json` |
| Supporting cfRNA binary metrics | `analysis/revised_metrics.py` | `analysis/gate_recompute.json`, `analysis/llm_binary_metrics.json`, `analysis/reader_sensitivity.json` |
| Fixed-prediction reader comparison | `analysis/reader_by_model.py` | `analysis/reader_by_model.json` |
| Eligible-model tissue analysis | `analysis/rescore_tissue_eligible.py` | `analysis/tissue_eligible.json`, `results/eligible/` |

The tissue roster contains 17 models with all five tissue tasks and explicitly
excludes Qwen3-0.6B v6, Qwen3-1.7B v6 and Qwen3-8B v7 because their fine-tuning
mixtures contained the GSE135251 test samples. Single-sample tasks use common
archived items. Pairwise results are grouped by exact evaluation manifest.
Regression reports conditional and joint-valid MAE, coverage, in-domain counts
and failure-aware sensitivity. The exposed checkpoints are diagnostics, not
primary generalization evidence.

## Revision analyses (December 2026)

Five analyses added in an internal revision of the preprint, computed on the frozen archives. Aggregate tables, the figure and the
consistency report are in [`docs/revision-2026-12/`](docs/revision-2026-12/), with the full narrative in
its `revision-analysis-summary.md`.

- **Canonical pairwise set.** 16 of the 17 eligible models are scored on one canonical 300-pair MB-2003
  set. Claude Sonnet 4.5 leads at 0.610, Qwen3-0.6B v3 at 0.593, GPT-5.6 Luna 0.570, DeepSeek Chat
  0.563 (10 pairs at the original budget plus 290 re-queried; labelled a mixed budget). Nemotron 120B
  holds 10 of 300 pairs; its route is no longer served, so it is not ranked.
- **Paired baseline statistics corrected.** The regression baselines are training-fold medians, which
  answer differently per fold. Comparing a model's item error with the baseline's average MAE is not a
  paired test; the comparison now uses the baseline's per-item answers, verified against the release's
  reference rows. After the correction **0 of 8** current-model cells are significantly better than
  their baseline and 4 are worse on the paired interval (1 under both tests). An earlier narrative in
  this repository that counted three wins was wrong.
- **Naming and prompting ablation.** Ensembl versus HGNC names crossed with 0-shot versus 5-shot, at
  2,048 tokens with schema-constrained answers. Three models complete the design on both tissue tasks.
  Naming changes answers model by model; five-shot prompting with cross-cohort exemplars lowers
  performance in every model and task tested. The 5-shot exemplar blocks shared only 4 of 200 panel
  genes with the evaluation prompts and a different standardisation, so the same five exemplars were
  re-rendered on the evaluation panel and recipe and re-run: the harm persists in all four cells, so
  the effect is not an artifact of the exemplar construction.
- **Fair-budget re-run.** Two current models re-run at 2,048 output tokens with reasoning disabled reach
  full valid coverage where the archived cells were truncated, and the conclusion does not change.
- **Classical baseline on the identical representation.** Gradient boosting on the same frozen 200-gene
  two-decimal panel reaches 0.834 accuracy (MB-2001) and 0.759 in-domain MAE (MB-2005).

## What is not included

- Frozen expression-bearing prompts, source matrices, subject-level per-item
  predictions, model response archives, checkpoints or training caches.
- Private manuscript comments, author-decision drafts, correspondence or
  unapproved manuscript versions.
- Credentials, `.DS_Store`, `__pycache__` or local audit directories.

Public sample identifiers and per-item outputs require artifact-specific
permission/provenance review before any future release. Source-derived data are
not covered by the software license; see `DATA_ACCESS_AND_LICENSES.md`.

## Portable reproduction

Python >=3.10 is required. Install the pinned dependencies, then point
`MASLD_DATA_ROOT` at a private data directory containing `prompts/`, `data/`
and `results/frontier_runs/`:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-release.txt
export MASLD_DATA_ROOT=/path/to/private/masld-data
.venv/bin/python -m pytest analysis/tests -q
PYTHON="$PWD/.venv/bin/python" bash scripts/reproduce_release.sh
```

The private data root must also contain `results/gates_mb89xx.json`, which the
supporting binary-gate analysis reads unconditionally as its legacy comparison
record. Without it, `analysis/revised_metrics.py` fails with a clear
file-not-found error.

Subject-level per-item predictions are never written into the public checkout.
To regenerate Supplementary Figure S6 from its source data, export them
privately first:

```bash
export MASLD_PER_ITEM_DIR=/path/to/private/per-item-export
```

Without that variable, the reproduction regenerates every other figure and
skips S6 with a notice.

The reproduction script writes aggregate outputs into this checkout and never
requires the author's local audit folder. Raw-data access requirements are
listed in `DATA_ACCESS_AND_LICENSES.md`.

Optional manuscript build/verification is available only with an author-approved
private package:

```bash
export MASLD_REVISION_DIR=/path/to/private/manuscript-package
.venv/bin/python code/build_revised.py
.venv/bin/python code/verify_revision.py
```

## Release documents

- `CHANGELOG.md` — correction and release history.
- `docs/release/PROVENANCE_AND_LIMITATIONS.md` — dataset accessions, exposure
  map, evaluated-item rules, prompt-identity limits and missing-source inventory.
- `DATA_ACCESS_AND_LICENSES.md` — file-specific data/access notes.
- `RELEASE_MANIFEST.json` — commit and artifact hashes, regenerated for this
  release candidate.
- `results/RESULTS_AUTHORITY.md` — result-version and supersession policy.
- `CITATION.cff`, `LICENSE`, `environment-lock.txt`.

Legacy scripts remain only as historical artifacts with warnings in
`scripts/README.md`; they are not the default scoring path.

## Benchmark construction and leakage audit

Two documents specify how the frozen corpora were built and what the partition audit
found. Their numbers are generated from the corpora, not hand-entered.

| Document | Contents |
|---|---|
| `docs/DESIGN_MATRIX.md` | one row per data family: source, partition unit, ground-truth field, answer space, measured prompt-length range |
| `docs/LEAKAGE_AUDIT.md` | per-task audit: measured sample overlap, positional priors, class imbalance, duplicate items, what the audit excludes |
| `results/tables/leakage_audit.tsv` | the audit as 79 task rows and 18 columns |
| `results/tables/prompt_audit.tsv` | per-task item counts, token lengths, answer balance, identifier and label exposure |
| `results/tables/partition_check.tsv` | sample keys shared between corpus files |
| `results/tables/balanced_metrics.csv` | per-model/task accuracy beside its constant-predictor baseline, with balanced accuracy and MCC |

Accuracy is not reported alone for any two-class task: the constant-predictor
baseline, balanced accuracy, and MCC travel with it. On the imbalanced tasks the
mean balanced accuracy is 0.507 and mean MCC 0.020, so raw accuracy there reflects
the majority class rather than model skill.

A candidate freeze with duplicate items removed and pairwise presentation order
balanced is produced by `scripts/repair_corpora.py` and re-audited by
`scripts/prompt_audit.py`. It changes prompt text and item counts, so adopting it is
a version bump.

Regenerate with:

```bash
python3 scripts/prompt_audit.py       --prompts "$MASLD_PROMPTS" --out results/tables
python3 scripts/partition_check.py    --prompts "$MASLD_PROMPTS" --out results/tables/partition_check.tsv
python3 scripts/make_leakage_audit.py --audit   results/tables/prompt_audit.tsv \
                                      --overlap results/tables/partition_check.tsv \
                                      --out     results/tables/leakage_audit.tsv
```

`scripts/prompt_audit.py` requires `tiktoken`. Pairwise presentation order follows data
order in this freeze, so `scripts/balance_pairwise_positions.py --report` measures the
resulting positional prior; the same script re-renders balanced variants for a future
freeze without changing record schema or sample keys.
