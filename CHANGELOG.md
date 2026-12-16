## Unreleased — additional analyses of the preprint (2026-12-15)

Corrections to this section (2026-12-16):

- `docs/revision-2026-12/figure_naming_prompting_ablation.png` and `.pdf` had been published as
  text-decoded copies and could not be opened; both are replaced by the regenerated files.
- `ws4_ablation_contrasts.tsv`: for `accuracy_gain` rows, `mean_condition` and `mean_reference` are
  accuracies. They had held error rates, which read as the opposite of the paired estimate.
- `ws6_verification_report.json` no longer carries the workspace owner's Drive account name in
  reported paths.
- Wording: these analyses were added in an internal revision of the preprint. The manuscript has not
  been peer reviewed, and nothing here is a response to reviewers.

- Added `docs/revision-2026-12/` with the revision tables, the naming-by-prompting figure and the
  consistency report. Aggregate numbers only: no per-sample predictions, prompt text or responses.
- Canonical 300-pair MB-2003 set now covers 16 of the 17 eligible models after re-querying DeepSeek
  Chat on the canonical pairs; Nemotron 120B cannot be re-queried (route no longer served).
- Corrected the regression baseline comparison to a genuinely paired test using the training-fold
  baseline's per-item predictions. The frontier result becomes weaker for the models: 0 of 8 cells
  significantly better than baseline, 4 worse on the paired interval.
- Added the gene-naming by prompting ablation and the 2,048-token re-run of two current models with
  reasoning disabled.
- Corrected the 5-shot arm after an external re-analysis of the archives: its exemplar blocks
  shared only 4 of 200 panel genes with the evaluation prompts and a within-panel standardisation.
  The same exemplars re-rendered on the evaluation representation (`ws4_aligned_*`) keep the
  five-shot harm in all four cells re-run, so the prompting effect is not an artifact of the
  exemplar construction.
- `RELEASE_MANIFEST.json` and release `2026.11.10-eligible.1` are unchanged; these tables are additive.

# Changelog

## Unreleased — merged `masld-llm-bench` workspace (2026-11-23)

- Imported the `subhadipban-lgtm/masld-llm-bench` build workspace into this
  repository per `MIGRATION_FROM_MASLD_LLM_BENCH.md`. Evaluation platform
  (`platform/`), correct builders, aggregate-only result summaries, the
  freeze-16 manifest (as historical provenance), the cohort manifest and the
  blood-cohort search record.
- Corrected `scripts/build_mb86xx.py` from the local freeze-8 builder to the
  freeze-16 rebuild (2026-10-19 header off-by-one): the previous copy paired
  every item with the preceding patient's expression.
- Sanitised local absolute paths (including one Drive path containing a
  personal email) across all imported and legacy scripts to
  `MASLD_DATA_ROOT` / `MASLD_REVISION_DIR` / `MASLD_PLATFORM_ROOT` /
  `DRIVE_DATA_DIR` defaults. No personal identifiers remain in the tree.
- Fixed `platform/pyproject.toml` license metadata (`Proprietary` → Apache-2.0).
- Corrected one mis-specified platform test
  (`test_archive_model_name_decoding`: archives split on the LAST `__`).
- The published release tag `v2026.11.10-eligible.1` is unchanged and
  remains the current artifact; `RELEASE_MANIFEST.json` authoritative files
  were not modified. `results/leaderboard.csv` remains historical (v7 rows are
  trained-on-test diagnostics and are not part of the eligible roster).
- Excluded: corpora, `frontier_runs/` archives, GEO source data, quarantine,
  logs, docking outputs, internal Cell-strategy docs and pre-correction
  result files. See `MIGRATION_FROM_MASLD_LLM_BENCH.md`.

## 2026.11.10-eligible.1 — local release candidate

- Removed the superseded static-site scaffold (`site/`) and the October results
  drafts (`docs/RESULTS_DRAFT.md`, `docs/RESULTS_DRAFT_MB89xx_SECTIONS.md`)
  inherited from `main`. They carried withdrawn claims ("first LLM-positive",
  "statistically tied", a universal ~13-point reader-noise ceiling, kappa
  0.384) and the historical 297-row leaderboard. All remain recoverable in Git
  history and the private workspace archive; the site is to be regenerated from
  the eligible export before any deployment.

- Added the corrected cfRNA production analyses and aggregate outputs.
- Added the 17-model eligible tissue analysis with explicit exclusion of the
  three checkpoints exposed to MB-12xx.
- Added aligned evaluated-item scoring, pairwise-manifest separation,
  biological-sample cluster intervals, conditional and joint-valid regression
  sensitivity, coverage and domain checks.
- Corrected the aligned five-class majority to 43/163 = 0.264 and distinguished
  it from uniform-choice chance 0.200.
- Added the fixed-prediction AMC reader comparison on 108 shared samples with
  verified prompt-byte identity.
- Added 38 production tests, release verification code and figure generation.
- Replaced personal absolute paths with `MASLD_DATA_ROOT`,
  `MASLD_ELIGIBLE_OUTPUT_DIR` and `MASLD_REVISION_DIR` configuration.
- Added a new explicitly versioned result export; historical 297-row and
  275-row leaderboards are not the current result authority.
- Excluded subject-level data, response archives, private correspondence,
  credentials and unapproved manuscript material.

Earlier project history is retained in the source repository, but legacy result
files are not authoritative for this release.

## 2026.11.10-eligible.1 (review fixes)

- Removed the legacy Figure 3 generation from `code/make_revised_figs.py`;
  Figure 3 is written only by `code/regenerate_eligible_figs.py` from
  eligible-model results. Added a release-integrity test for this.
- Removed the superseded classifier-based ordinal blocks from
  `gate_recompute.json`; the artifact now carries an explicit
  `ordinal_superseded_by` pointer to `v2_corrections.json` part3_ordinal.
- Documented the `PYTHON="$PWD/.venv/bin/python"` invocation and the
  `results/gates_mb89xx.json` input requirement.

## 2026.11.10-eligible.1 (fresh-checkout hygiene)

- Subject-level per-item predictions are now exported only to
  `MASLD_PER_ITEM_DIR` and are never written into the public checkout by
  default.
- Figure generation writes only the public figure directories; Supplementary
  Figure S6 regeneration requires the private per-item export and is skipped
  with a notice otherwise.
- The complete documented reproduction command was verified in a fresh clone
  with a fresh pinned environment.
