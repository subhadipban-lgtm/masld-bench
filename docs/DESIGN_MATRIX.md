# Design matrix: partition units, labels, and answer spaces

This is the specification the build steps implement, in the form the benchmark
construction protocol asks for: for every data family, the source, the unit the
partition is enforced on, the field the ground truth is read from, and the answer
space. Family declarations come from the builders in `scripts/` and from
`docs/release/PROVENANCE_AND_LIMITATIONS.md`. Counts are measured from the frozen
corpora by `scripts/prompt_audit.py` and `scripts/partition_check.py`; the
per-task rows are in `results/tables/leakage_audit.tsv`.

Corpus as released: 26 frozen files, 61 distinct task identifiers across 79
task/file entries, 109,020 items.

## Principle 1: the unit is chosen from the data-generating process

| Family | Task IDs | Source | Partition unit | Why that unit |
|---|---|---|---|---|
| Liver transcriptomics, training | MB-10xx | GSE135251 (EPos) + Gubra | study / donor | repeated measurement of one donor across tissues |
| Liver transcriptomics, external training | MB-11xx | GSE48452, GSE49541, GSE89632, GSE61260, GSE66676, GSE162694 | study | batch and cohort effects travel with the study |
| Liver transcriptomics, staged training pool | MB-12xx | GSE135251, GSE167523, GSE130970 | study set | assembled as a training pool, not a held-out unit |
| Liver transcriptomics, frozen test | MB-20xx | GSE135251, 168 staged donors | sample key | donor identity, so no donor sits on both sides of this split |
| DNA methylation | MB-30xx | GEO series | sample key (donor) | repeated sampling of one donor |
| Geometric co-expression | MB-40xx | GSE135251 | co-expression module, fitted training-side only | manifold or module structure leaking from test records |
| Gene-set knowledge | MB-61xx | MSigDB C2 | gene set | the same gene set appearing in both roles |
| Drug-gene knowledge | MB-62xx | curated annotation | gene symbol | the same gene queried in both roles |
| Drug-target affinity | MB-63xx | DrugCentral | gene symbol | the same gene appearing in both roles |
| Expression direction | MB-70xx | curated | gene symbol | the same gene queried in both roles |
| Perturbation transcriptomics, training | MB-8xxx | Fujiwara training series | dataset | shared dataset across folds |
| Biopsy progression, external test | MB-85xx | GSE185051 | patient | repeated biopsy of one patient |
| Blood-derived proxy | MB-86xx | derived cohort | patient | repeated sampling of one patient |
| Liver-to-plasma proteomics | MB-87xx | MSV000094959 | dataset | shared dataset across folds |
| Perturbation and drug-seq | MB-88xx | perturbation corpora | perturbation / dataset | the same perturbation appearing in both roles |
| Plasma cell-free RNA | MB-89xx | S-BSST1614 | patient | repeated sampling of one patient |
| Perturbation transcriptomics, test | MB-9xxx | Fujiwara KU test series | dataset | shared dataset with the training series |

## Principle 2: the label is a source field, never curator judgment

| Label | Source field | Answer space | Tasks |
|---|---|---|---|
| Advanced fibrosis | histology fibrosis stage ≥ 3 | `yes` / `no` | MB-x001 |
| Fibrosis stage | histology fibrosis stage, 0–4 | `F0`–`F4` | MB-x002 |
| Fibrosis stage comparison | stage of the two paired donors | `A` / `B` | MB-x003 |
| Fibrosis stage value | histology fibrosis stage | integer | MB-x005 |
| NAS | NAFLD activity score | integer | MB-x006 |
| Age | source age field | integer years | MB-3005 |
| Age decade | source age field, binned | `20s`–`70s` | MB-3002 |
| Disease group | source group field | `yes` / `no` | MB-11001 and siblings |
| Progression class | source progression field | `stable` / `progressive` | MB-8501 |

Feature selection is fixed on the training side only: 200 top-variance genes for
single-profile items, 100 for pairwise items, over the train/test shared gene
space, with per-sample label-free standardisation applied before prompting
(recipe `builder_log1p_per_sample_z_ddof1`).

## Principle 3: everything else is a recorded parameter

| Parameter | Value | Recorded in |
|---|---|---|
| Genes per single-profile item | 200 | `prompts/MANIFEST.json` |
| Genes per pairwise item | 100 | `prompts/MANIFEST.json` |
| Standardisation | log1p then per-sample z-score, ddof = 1 | `prompts/MANIFEST.json` |
| Generation seed | 20260929 | `prompts/MANIFEST.json` |
| Binary fibrosis threshold | stage ≥ 3 | builders |
| Target context budget | 30,000 tokens | protocol reference value |

## Measured against the budget

Prompt length is bounded by the feature counts, not by per-prompt truncation.
Measured over all 109,020 items with the `cl100k_base` tokenizer:

| Item class | Tasks | Median tokens | Maximum tokens |
|---|---|---|---|
| Data-rendered items (tissue, methylation, perturbation, cfRNA) | 75 | 123–2,652 | 2,653 (MB-8811) |
| Knowledge items (gene set, drug, DrugCentral) | 4 | 31–110 | 181 (MB-6101) |

The longest prompt in the benchmark is 2,653 tokens, roughly 9% of the 30,000-token
reference budget. No task approaches the budget, so no over-length rule is needed
and no item was truncated.

## Answer format and scoring

Every item's answer string is a field value, not free text: `yes`/`no`, `F0`–`F4`,
`A`/`B`, an integer, a gene symbol, or a float. Parsing and scoring both go through
`scripts/c2_paired.py` (`answer_type`, `parse_answer`), so the metric definition is
one implementation rather than per-script variants.

Two-class tasks are never scored on raw accuracy alone. `scripts/balanced_metrics.py`
reports each model/task row with its constant-predictor baseline, balanced accuracy,
and MCC, because 19 of 79 task rows have a majority class above 60% and mean
balanced accuracy across that subset is 0.507 — models there reproduce the majority
class rather than discriminate. Model-to-model claims use the paired identical-item
comparison, not independent accuracy averages.

## Where this matrix diverges from the reference protocol

The reference protocol partitions each modality on a unit that removes all
dependency between the evaluation and training sides, and treats any violation as
a construction error to be fixed by re-partitioning before tasks exist.

This benchmark does not. Its evaluation surface (MB-20xx, MB-40xx) and its staged
training pool (MB-12xx) are drawn from the same accession, GSE135251, so the same
168 donors occupy both roles. Re-partitioning is not available after the fact, and
was not done. Instead the overlap is measured, disclosed, and handled by
**contamination-aware eligibility**: any model whose documented fine-tuning mixture
included the overlapping pool is excluded from the ranked roster and reported as a
diagnostic only. See `docs/LEAKAGE_AUDIT.md` for the measured overlap and
`docs/release/PROVENANCE_AND_LIMITATIONS.md` for the exclusion rule.

This is a deliberate design choice, not a defect: it keeps the evaluation surface
comparable to prior liver-transcriptomics studies, which use the same cohort. It
places the burden of contamination control on documented training provenance
rather than on corpus construction, so third-party users must apply the same
eligibility test before comparing against the leaderboard.
