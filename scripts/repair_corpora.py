#!/usr/bin/env python3
"""Produce a repaired freeze candidate: deduplicated and position-balanced.

Two defects in the shipped freeze are mechanical and fixable without touching the
sources:

  duplicate items   identical (prompt, answer) pairs within a task
  positional prior  pairwise presentation order follows data order, so "always A"
                    or "always B" scores well above chance on some tasks

This script streams the frozen corpora and writes a repaired copy to a NEW
directory, leaving the released files untouched. It emits an updated MANIFEST with
per-file hashes and a repairs section, plus a before/after report. Adopting the
result is a version bump, because prompt text and item counts change.

Records keep their schema: only `prompt` and `answer` move for swapped pairs, and
`sample` stays canonical so downstream grouping is unaffected.

Usage:
    python3 scripts/repair_corpora.py --prompts DIR --out DIR --seed 20260929
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from balance_pairwise_positions import flip, split_prompt  # noqa: E402

PAIR_ANSWERS = {"A", "B"}


def sha16_bytes(b):
    return hashlib.sha256(b).hexdigest()[:16]


def read_meta(path):
    with gzip.open(path, "rt") as fh:
        first = json.loads(fh.readline())
    return first.get("__meta__", {}), set(first) == {"__meta__"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20260929)
    ap.add_argument(
        "--version", default="v3-freeze-18-posbalanced-dedup", help="manifest version"
    )
    args = ap.parse_args()

    rng = random.Random(args.seed)
    os.makedirs(args.out, exist_ok=True)

    manifest = {
        "version": args.version,
        "created": "",  # filled below from the source manifest
        "seed": args.seed,
        "repairs": {
            "dedupe": "identical (prompt, answer) pairs within a file, first kept",
            "pairwise_order": f"seeded rng.Random({args.seed}), 50% swap per pair",
        },
        "counts": {},
        "files": {},
        "repair_report": {},
    }

    for name in sorted(os.listdir(args.prompts)):
        if not name.endswith(".jsonl.gz"):
            continue
        src = os.path.join(args.prompts, name)
        meta, has_meta = read_meta(src)
        if not manifest["created"]:
            manifest["created"] = meta.get("created", "")

        seen = set()
        kept = dupes = swapped = pairs = 0
        buf = bytearray()
        buf += (json.dumps({"__meta__": {**meta, "repairs": manifest["repairs"]}}) + "\n").encode()

        with gzip.open(src, "rt") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if set(rec) == {"__meta__"}:
                    continue

                key = hashlib.sha256(
                    (rec.get("prompt", "") + "\x00" + str(rec.get("answer", ""))).encode()
                ).hexdigest()
                if key in seen:
                    dupes += 1
                    continue
                seen.add(key)

                if str(rec.get("answer", "")).strip() in PAIR_ANSWERS:
                    parts = split_prompt(rec.get("prompt", ""))
                    if parts is not None:
                        pairs += 1
                        intro, body, tail = parts
                        if rng.random() < 0.5:
                            body = [body[1], body[0]]
                            rec["answer"] = flip(str(rec["answer"]).strip())
                            swapped += 1
                        rec["prompt"] = intro + "\n\n".join(body) + "\n\n" + tail

                kept += 1
                buf += (json.dumps(rec) + "\n").encode()

        dst = os.path.join(args.out, name)
        with gzip.GzipFile(dst, "wb", mtime=0) as out:
            out.write(bytes(buf))

        manifest["counts"][name] = kept
        manifest["files"][name] = sha16_bytes(bytes(buf))
        manifest["repair_report"][name] = {
            "items_kept": kept,
            "duplicates_removed": dupes,
            "pairs_present": pairs,
            "pairs_swapped": swapped,
        }
        if dupes or swapped:
            print(
                f"{name}: kept={kept} dupes_removed={dupes} "
                f"pairs={pairs} swapped={swapped}"
            )

    with open(os.path.join(args.out, "MANIFEST.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)

    total_dupes = sum(v["duplicates_removed"] for v in manifest["repair_report"].values())
    total_swapped = sum(v["pairs_swapped"] for v in manifest["repair_report"].values())
    total_pairs = sum(v["pairs_present"] for v in manifest["repair_report"].values())
    print(f"\nfiles={len(manifest['files'])} items={sum(manifest['counts'].values())}")
    print(f"duplicates_removed={total_dupes} pairs={total_pairs} pairs_swapped={total_swapped}")
    print(f"wrote {args.out}/ + MANIFEST.json")


if __name__ == "__main__":
    main()
