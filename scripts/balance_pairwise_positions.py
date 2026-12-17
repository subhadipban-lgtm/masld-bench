#!/usr/bin/env python3
"""Re-render pairwise items with a seeded, balanced presentation order.

Pairwise items ask which of two records has the greater ground-truth value. If the
presentation order is fixed by data (the earlier-indexed record is always patient
A), the answer distribution inherits whatever correlation the index has with the
label, and a model can score above chance by always answering A.

This script rewrites each pairwise item with a presentation order drawn from a
seeded RNG and remaps the answer accordingly. The record schema is unchanged:
only the prompt body and the answer move. The canonical key stays in `sample`, so
grouping and pairing logic downstream is unaffected.

Measuring the existing order first is the point of --report: it tells you whether a
given corpus already has a positional prior worth fixing.

Usage:
    # measure only, no files written
    python3 scripts/balance_pairwise_positions.py --prompts DIR --report

    # re-render into a separate directory, seeded
    python3 scripts/balance_pairwise_positions.py --prompts DIR --out OUTDIR --seed 20260929
"""
import argparse
import collections
import gzip
import json
import os
import random
import sys

PAIR_ANSWERS = {"A", "B"}


def iter_records(path):
    with gzip.open(path, "rt") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if set(rec) == {"__meta__"}:
                continue
            yield rec


def read_meta(path):
    with gzip.open(path, "rt") as fh:
        first = json.loads(fh.readline())
    return first.get("__meta__", {}) if set(first) == {"__meta__"} else {}


def split_prompt(prompt):
    """Return (intro, [patient_block, patient_block]) or None if not pairwise.

    The prompt is an intro line, then two patient blocks separated by a blank line.
    Everything after the second block is the question and is not touched.
    """
    idx = prompt.find("Patient ")
    if idx <= 0:
        return None
    intro, rest = prompt[:idx], prompt[idx:]
    blocks = rest.split("\n\n")
    if len(blocks) < 2:
        return None
    # The final block carries the question; keep it out of the swap.
    tail = blocks[-1]
    body = blocks[:-1]
    if len(body) != 2:
        return None
    if not all("Patient " in b for b in body):
        return None
    return intro, body, tail


def flip(answer):
    return "B" if answer == "A" else "A"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out")
    ap.add_argument("--seed", type=int, default=20260929)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--only", help="restrict to corpus filenames containing this")
    args = ap.parse_args()

    if not args.report and not args.out:
        sys.exit("give --report, or --out DIR to write re-rendered corpora")

    rng = random.Random(args.seed)
    report = {}
    written = 0

    for name in sorted(os.listdir(args.prompts)):
        if not name.endswith(".jsonl.gz"):
            continue
        if args.only and args.only not in name:
            continue
        path = os.path.join(args.prompts, name)
        meta = read_meta(path)

        per_task = collections.defaultdict(collections.Counter)
        n_pairs = 0
        n_unparsed = 0
        out_recs = []

        for rec in iter_records(path):
            answer = str(rec.get("answer", "")).strip()
            if answer not in PAIR_ANSWERS:
                out_recs.append(rec)
                continue
            parts = split_prompt(rec.get("prompt", ""))
            if parts is None:
                n_unparsed += 1
                out_recs.append(rec)
                continue
            n_pairs += 1
            task = str(rec.get("task", ""))
            per_task[task][answer] += 1

            if args.report:
                continue

            intro, body, tail = parts
            if rng.random() < 0.5:
                body = [body[1], body[0]]
                answer = flip(answer)
            new = dict(rec)
            new["prompt"] = intro + "\n\n".join(body) + "\n\n" + tail
            new["answer"] = answer
            out_recs.append(new)
            per_task[task][answer] += 0  # balance is measured on the source

        if per_task:
            report[name] = {
                "pairs": n_pairs,
                "unparsed_pairs": n_unparsed,
                "source_balance": {
                    t: dict(c) for t, c in sorted(per_task.items())
                },
            }

        if not args.report:
            os.makedirs(args.out, exist_ok=True)
            dst = os.path.join(args.out, name)
            with gzip.open(dst, "wt") as fh:
                m = dict(meta)
                m["presentation_order"] = (
                    f"seeded rng.Random({args.seed}), 50% swap per pair"
                )
                fh.write(json.dumps({"__meta__": m}) + "\n")
                for rec in out_recs:
                    fh.write(json.dumps(rec) + "\n")
            written += 1

    print(json.dumps({"seed": args.seed, "written": written, "report": report}, indent=1))


if __name__ == "__main__":
    main()
