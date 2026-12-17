#!/usr/bin/env python3
"""Emit the per-task leakage audit required by the benchmark construction protocol.

The protocol's final QC step asks for one entry per task recording: the unit the
partition was enforced on, the source of the ground-truth label, whether the
evaluation task shares its feature/annotation schema with a training task, whether
any subject, gene, or study could appear in both roles, the contamination risk
grade, and what the audit does not cover.

Family-level declarations below are read from the builders and from
docs/release/PROVENANCE_AND_LIMITATIONS.md. Item counts, token lengths, and
answer balance are measured from the rendered corpora by scripts/prompt_audit.py;
overlap counts are measured by scripts/partition_check.py. Do not edit the numbers
by hand: re-run the scripts.

Usage:
    python3 scripts/make_leakage_audit.py \
        --audit results/tables/prompt_audit.tsv \
        --overlap results/tables/partition_check.tsv \
        --out results/tables/leakage_audit.tsv
"""
import argparse
import csv
import os

# Partition unit is the data-generating unit chosen before any task was defined.
# risk is the answer-recoverable-from-public-text grade; note what the unit does
# and does not separate.
FAMILIES = {
    "MB-10": {
        "family": "liver transcriptomics, training",
        "partition_unit": "study (GSE135251 EPos + Gubra contributed cohorts)",
        "leak_prevented": "repeated measurement of one donor across tissues",
        "label_source": "histology fibrosis stage and NAS from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "MB-40xx train (same 135 donors, both training side)",
    },
    "MB-11": {
        "family": "liver transcriptomics, external training",
        "partition_unit": "study (GSE48452/GSE49541/GSE89632/GSE61260/GSE66676/GSE162694)",
        "leak_prevented": "shared study or batch across folds",
        "label_source": "histology fibrosis stage, NAS, disease group from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
    "MB-12": {
        "family": "liver transcriptomics, staged training pool",
        "partition_unit": "study set (GSE135251 + GSE167523 + GSE130970)",
        "leak_prevented": "none at sample level against the MB-20xx/MB-40xx test surface",
        "label_source": "histology fibrosis stage, NASH-vs-NAFL group from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "MB-20xx test (all 168), MB-40xx test (all 168)",
    },
    "MB-20": {
        "family": "liver transcriptomics, frozen test",
        "partition_unit": "sample key (168 staged GSE135251 donors)",
        "leak_prevented": "reuse of a donor across folds, within this task family only",
        "label_source": "histology fibrosis stage from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "MB-12xx training pool (all 168), MB-40xx test (all 168)",
    },
    "MB-30": {
        "family": "DNA methylation",
        "partition_unit": "sample key (donor)",
        "leak_prevented": "repeated sampling of one donor",
        "label_source": "chronological age / age decade from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
    "MB-40": {
        "family": "liver transcriptomics, geometric co-expression",
        "partition_unit": "co-expression module fitted on the training side only",
        "leak_prevented": "manifold or module structure fitted on test records",
        "label_source": "histology fibrosis stage, NAS, disease group from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "MB-12xx training pool (all 168 test donors), MB-20xx test (all 168)",
    },
    "MB-61": {
        "family": "gene-set membership knowledge",
        "partition_unit": "gene set (MSigDB C2)",
        "leak_prevented": "the same gene set appearing on both sides",
        "label_source": "MSigDB gene-set membership",
        "shares_schema_with_train": "n/a (training-side knowledge task)",
        "overlap_with": "none",
    },
    "MB-62": {
        "family": "drug-gene knowledge",
        "partition_unit": "gene symbol",
        "leak_prevented": "the same gene queried on both sides",
        "label_source": "curated drug-gene annotation",
        "shares_schema_with_train": "n/a (training-side knowledge task)",
        "overlap_with": "none",
    },
    "MB-63": {
        "family": "drug-target affinity knowledge",
        "partition_unit": "gene symbol (DrugCentral pipe-list split per gene)",
        "leak_prevented": "the same gene appearing in both roles",
        "label_source": "DrugCentral affinity records",
        "shares_schema_with_train": "n/a (training-side knowledge task)",
        "overlap_with": "none",
    },
    "MB-70": {
        "family": "differential expression direction",
        "partition_unit": "gene symbol",
        "leak_prevented": "the same gene queried on both sides",
        "label_source": "curated age-related expression direction",
        "shares_schema_with_train": "n/a (training-side knowledge task)",
        "overlap_with": "none",
    },
    "MB-80": {
        "family": "perturbation transcriptomics, training",
        "partition_unit": "dataset (Fujiwara training series)",
        "leak_prevented": "shared dataset across folds",
        "label_source": "curated perturbation effect from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
    "MB-85": {
        "family": "biopsy progression, external test",
        "partition_unit": "patient (GSE185051 pediatric biopsies)",
        "leak_prevented": "repeated biopsy of one patient",
        "label_source": "fibrosis stage, progression class from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
    "MB-86": {
        "family": "blood-derived proxy, test",
        "partition_unit": "patient",
        "leak_prevented": "repeated sampling of one patient",
        "label_source": "source-record class label",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
    "MB-87": {
        "family": "liver-to-plasma proteomics, test",
        "partition_unit": "dataset (MSV000094959)",
        "leak_prevented": "shared dataset across folds",
        "label_source": "source-record platform class and masked-protein values",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
    "MB-88": {
        "family": "perturbation and drug-seq",
        "partition_unit": "perturbation / dataset",
        "leak_prevented": "the same perturbation appearing in both roles",
        "label_source": "curated perturbation effect from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
    "MB-89": {
        "family": "plasma cell-free RNA, test",
        "partition_unit": "patient (S-BSST1614)",
        "leak_prevented": "repeated sampling of one patient",
        "label_source": "source-record clinical class label",
        "shares_schema_with_train": "yes",
        "overlap_with": "MB-89xx amcvar/test (108 shared patients, test side only)",
    },
    "MB-90": {
        "family": "perturbation transcriptomics, test",
        "partition_unit": "dataset (Fujiwara KU test series)",
        "leak_prevented": "shared dataset with the training series",
        "label_source": "curated perturbation effect from source metadata",
        "shares_schema_with_train": "yes",
        "overlap_with": "none",
    },
}

# What no string-level scan can establish, per the protocol's own list.
AUDIT_EXCLUDES = (
    "contamination of undisclosed pretraining corpora (cannot be excluded for closed models); "
    "cross-domain reuse of genes, CpG sites or subjects; "
    "binary and numeric answer leakage, which is not detectable by string scan and relies on "
    "value parity against source records; "
    "patient-identity overlap beyond exact sample-key matching"
)


def family_for(task):
    key = task[:5]
    return FAMILIES.get(key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", required=True, help="prompt_audit.tsv")
    ap.add_argument("--overlap", help="partition_check.tsv")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.audit), delimiter="	"))

    overlap = {}
    if args.overlap and os.path.exists(args.overlap):
        for r in csv.DictReader(open(args.overlap), delimiter="	"):
            overlap.setdefault(r["file"], []).append(
                f"{r['other_file']}={r['shared_samples']}"
            )

    out_rows = []
    for r in rows:
        task = r["task"]
        fam = family_for(task)
        if fam is None:
            fam = {
                "family": "undeclared",
                "partition_unit": "undeclared",
                "leak_prevented": "undeclared",
                "label_source": "undeclared",
                "shares_schema_with_train": "undeclared",
                "overlap_with": "undeclared",
            }
        measured_ov = ";".join(sorted(overlap.get(r["file"], []))) or "none"
        out_rows.append(
            {
                "task": task,
                "file": r["file"],
                "items": r["items"],
                "family": fam["family"],
                "partition_unit": fam["partition_unit"],
                "leak_prevented": fam["leak_prevented"],
                "label_source": fam["label_source"],
                "shares_schema_with_train": fam["shares_schema_with_train"],
                "declared_overlap": fam["overlap_with"],
                "measured_shared_samples": measured_ov,
                "answer_type": r["answer_type"],
                "majority_baseline": r["majority_baseline"],
                "tok_max": r["tok_max"],
                "identifier_in_prompt": r["id_in_prompt"],
                "label_asserted_in_payload": r["label_asserted"],
                "symbol_in_payload": r["symbol_in_payload"],
                "duplicate_items": r["duplicate_items"],
                "audit_does_not_cover": AUDIT_EXCLUDES,
            }
        )

    out_rows.sort(key=lambda x: (x["task"], x["file"]))
    hdr = list(out_rows[0])
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=hdr, delimiter="	", quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        for r in out_rows:
            w.writerow(r)

    undeclared = sorted({r["task"] for r in out_rows if r["family"] == "undeclared"})
    print(f"tasks={len(out_rows)}")
    print(f"undeclared_families={undeclared}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
