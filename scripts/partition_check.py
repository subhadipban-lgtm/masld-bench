#!/usr/bin/env python3
"""Check partition integrity on the rendered corpora.

The protocol's partition-integrity check asks whether any leakage unit appears on
both sides of a split, and warns that checks on individual records cannot catch a
pairwise item whose two members come from different partitions. This script
measures, per corpus file:

  n_samples        distinct sample keys in the file
  shared           samples shared with another corpus file, and which one

A sample shared between two files is only a leak if the two files sit on opposite
sides of a split; deciding that is the audit's job (docs/LEAKAGE_AUDIT.md), because
the split is a project design decision, not a property of the files.

Usage:
    python3 scripts/partition_check.py --prompts DIR --out results/tables/partition_check.tsv
"""
import argparse
import collections
import gzip
import json
import os
import sys


def sample_keys(path):
    keys = set()
    with gzip.open(path, "rt") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if set(rec) == {"__meta__"}:
                continue
            for part in str(rec.get("sample", "")).split("|"):
                if part:
                    keys.add(part)
    return keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    by_file = {}
    for name in sorted(os.listdir(args.prompts)):
        if not name.endswith(".jsonl.gz"):
            continue
        by_file[name] = sample_keys(os.path.join(args.prompts, name))

    rows = []
    names = sorted(by_file)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            shared = by_file[a] & by_file[b]
            if shared:
                rows.append({"file": a, "other_file": b, "shared_samples": len(shared)})
                rows.append({"file": b, "other_file": a, "shared_samples": len(shared)})

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write("file	other_file	shared_samples\n")
        for r in rows:
            fh.write(f"{r['file']}	{r['other_file']}	{r['shared_samples']}\n")

    print(f"files={len(by_file)} overlap_pairs={len(rows)//2} wrote {args.out}")


if __name__ == "__main__":
    main()
