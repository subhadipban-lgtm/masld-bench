#!/usr/bin/env python3
"""Audit the frozen MASLD-Bench corpora against the protocol's QC checks.

The benchmark-construction protocol (LongevityBench, STAR Protocols) specifies
six rendered-file checks: value parity, answer leakage, partition integrity,
feature counts, label re-derivation, answer format, and duplicate hashing. Value
parity needs the source matrices and lives in the revision workspace
(ws1_prompt_metadata_audit.json). Partition integrity needs the unit mapping and
lives in docs/LEAKAGE_AUDIT.md. This script covers the checks that can be run on
the rendered corpora alone:

  token lengths       median / p90 / max per task, tiktoken cl100k_base
  answer balance      gold label distribution and majority-class baseline
  identifier exposure whether the sample key or source tag appears in the prompt
  label assertion     whether the payload states the label as a field
                      ("fibrosis=F3"), the only form of answer leakage that is
                      distinguishable from the instruction restating its options
  symbol exposure     whether a gene/drug-symbol answer appears in a rendered
                      candidate list
  duplicates          identical (prompt, answer) pairs within a task

A naive "does the answer string occur in the prompt" scan is not a valid check
here: every multiple-choice prompt restates its own option vocabulary, and every
numeric prompt contains ~200 values, so such a scan flags correct items. That
limitation is recorded in the audit output rather than left implicit.

Usage:
    python3 scripts/prompt_audit.py --prompts DIR --out OUTDIR
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
import re
import sys

TASK_RE = re.compile(r"(MB-\d{4})")

# Binary answers are part of the instruction vocabulary ("Answer yes or no") and
# of the clinical sentence ("no type-2 diabetes"); as answer assertions they are
# undetectable by string scan, so they rely on the value-parity check instead.
BINARY_VOCAB = {"yes", "no", "true", "false", "y", "n", "present", "absent"}

# The instruction sentence opens with one of these task verbs. Instructions vary
# in wording ("Answer yes or no", "Assign fibrosis stage: F0, F1, ..."), so the
# payload boundary is the last such marker, not a fixed keyword.
INSTR_MARKERS = (
    "Answer",
    "Assign",
    "Which ",
    "Does ",
    "Is ",
    "Predict",
    "Classify",
    "Identify",
    "Report the",
)

LABEL_FIELD = re.compile(
    r"(?:stage|fibrosis|nas|class|label|group|diagnosis|outcome)\s*[=:]\s*",
    re.IGNORECASE,
)
NUMERIC = re.compile(r"^-?\d+(?:\.\d+)?$")
SYMBOLISH = re.compile(r"^[A-Za-z][A-Za-z0-9\-\.]{2,}$")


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


def prompt_text(rec):
    if isinstance(rec.get("prompt"), str):
        return rec["prompt"]
    for key in ("messages", "conversation"):
        if isinstance(rec.get(key), list):
            parts = [
                m.get("content", "")
                for m in rec[key]
                if isinstance(m, dict) and m.get("role") == "user"
            ]
            if parts:
                return "\n".join(parts)
    return ""


def answer_text(rec):
    for key in ("answer", "label", "gold", "target", "output"):
        if key in rec:
            v = rec[key]
            return v if isinstance(v, str) else json.dumps(v)
    for key in ("messages", "conversation"):
        if isinstance(rec.get(key), list):
            parts = [
                m.get("content", "")
                for m in rec[key]
                if isinstance(m, dict) and m.get("role") == "assistant"
            ]
            if parts:
                return parts[-1]
    return ""


def bounded(token):
    """Regex matching token as a standalone word.

    KRT1 must not match KRT14, and a numeric sample key of 69 must not match the
    measurement value 0.69, so "." is excluded from the boundary as well as "\\w".
    """
    return r"(?<![\w.])" + re.escape(token) + r"(?![\w.])"


def payload_of(prompt):
    """Prompt text before the trailing instruction sentence."""
    idx = max((prompt.rfind(m) for m in INSTR_MARKERS), default=-1)
    if idx > 0:
        return prompt[:idx]
    return prompt


def pct(vals, q):
    if not vals:
        return None
    vals = sorted(vals)
    k = (len(vals) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(vals) - 1)
    return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)


def classify_answers(counter):
    """Return the answer type of a task: categorical, numeric, or symbol.

    Few distinct values means the task is a classification with a small label
    vocabulary, whatever the labels spell like ("low"/"high" are labels, not gene
    symbols). Open-vocabulary answers over many items are symbol lookups.
    """
    if not counter:
        return "empty"
    answers = list(counter)
    if all(NUMERIC.match(a) for a in answers):
        return "numeric"
    if len(counter) <= 8:
        return "categorical"
    if all(SYMBOLISH.match(a) for a in answers):
        return "symbol"
    return "categorical"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    import tiktoken

    enc = tiktoken.get_encoding("cl100k_base")

    def ntok(s):
        return len(enc.encode(s, disallowed_special=()))

    rows = []
    index = {}

    for name in sorted(os.listdir(args.prompts)):
        if not name.endswith(".jsonl.gz"):
            continue
        path = os.path.join(args.prompts, name)
        meta = read_meta(path)
        fallback_task = TASK_RE.search(name)
        fallback_task = fallback_task.group(1) if fallback_task else name

        # Pass 1: answer vocabulary per task (needed to type the answer).
        vocab = collections.defaultdict(collections.Counter)
        n_items = 0
        for rec in iter_records(path):
            n_items += 1
            task = str(rec.get("task", "")) or fallback_task
            a = answer_text(rec).strip()
            if a:
                vocab[task][a] += 1

        # Pass 2: the checks.
        stats = collections.defaultdict(
            lambda: {
                "tok": [],
                "chars": [],
                "answers": collections.Counter(),
                "id_in_prompt": 0,
                "src_in_prompt": 0,
                "label_asserted": 0,
                "symbol_in_payload": 0,
                "hashes": collections.Counter(),
                "samples": set(),
                "empty_answer": 0,
            }
        )

        for rec in iter_records(path):
            prompt = prompt_text(rec)
            answer = answer_text(rec).strip()
            sample = str(rec.get("sample", ""))
            source = str(rec.get("source", ""))
            task = str(rec.get("task", "")) or fallback_task
            s = stats[task]
            s["tok"].append(ntok(prompt))
            s["chars"].append(len(prompt))
            s["samples"].add(sample)
            if answer:
                s["answers"][answer] += 1
            else:
                s["empty_answer"] += 1
            s["hashes"][
                hashlib.sha256((prompt + "\x00" + answer).encode()).hexdigest()
            ] += 1

            # Identifier exposure: a route to look the record up.
            for part in sample.split("|"):
                if part and re.search(bounded(part), prompt):
                    s["id_in_prompt"] += 1
                    break
            if source and re.search(bounded(source), prompt, re.IGNORECASE):
                s["src_in_prompt"] += 1

            payload = payload_of(prompt)
            kind = classify_answers(vocab[task])

            # Label written as a field, e.g. "fibrosis=F3".
            if answer and answer.lower() not in BINARY_VOCAB:
                for m in LABEL_FIELD.finditer(payload):
                    tail = payload[m.end() :].strip()
                    if tail.replace(",", "").strip() == answer:
                        s["label_asserted"] += 1
                        break

            # Symbol answer visible in a rendered candidate list.
            if answer and kind == "symbol" and re.search(bounded(answer), payload):
                s["symbol_in_payload"] += 1

        for task, s in sorted(stats.items()):
            kind = classify_answers(s["answers"])
            top = s["answers"].most_common(1)[0] if s["answers"] else (None, 0)
            dupe = sum(c - 1 for c in s["hashes"].values() if c > 1)
            rows.append(
                {
                    "file": name,
                    "task": task,
                    "items": sum(s["answers"].values()) + s["empty_answer"],
                    "answer_type": kind,
                    "n_classes": len(s["answers"]),
                    "top_answer": top[0],
                    "majority_baseline": round(top[1] / max(sum(s["answers"].values()), 1), 4),
                    "tok_p50": round(pct(s["tok"], 0.5)),
                    "tok_p90": round(pct(s["tok"], 0.9)),
                    "tok_max": max(s["tok"]),
                    "id_in_prompt": s["id_in_prompt"],
                    "src_in_prompt": s["src_in_prompt"],
                    "label_asserted": s["label_asserted"],
                    "symbol_in_payload": s["symbol_in_payload"],
                    "duplicate_items": dupe,
                    "n_samples": len(s["samples"]),
                }
            )

        index[name] = {
            "meta": meta,
            "n_items": n_items,
            "tasks": sorted(stats),
            "n_samples": len(set().union(*[s["samples"] for s in stats.values()]))
            if stats
            else 0,
        }

    os.makedirs(args.out, exist_ok=True)
    hdr = [
        "file",
        "task",
        "items",
        "answer_type",
        "n_classes",
        "top_answer",
        "majority_baseline",
        "tok_p50",
        "tok_p90",
        "tok_max",
        "id_in_prompt",
        "src_in_prompt",
        "label_asserted",
        "symbol_in_payload",
        "duplicate_items",
        "n_samples",
    ]
    tsv = os.path.join(args.out, "prompt_audit.tsv")
    with open(tsv, "w") as fh:
        fh.write("	".join(hdr) + "\n")
        for r in rows:
            fh.write("	".join(str(r[h]) for h in hdr) + "\n")

    summary = {
        "tokenizer": "tiktoken:cl100k_base",
        "n_files": len(index),
        "n_tasks": len(rows),
        "n_items": sum(r["items"] for r in rows),
        "max_tok": max(r["tok_max"] for r in rows),
        "identifier_exposed": [
            {"task": r["task"], "file": r["file"], "count": r["id_in_prompt"]}
            for r in rows
            if r["id_in_prompt"]
        ],
        "label_asserted": [
            {"task": r["task"], "file": r["file"], "count": r["label_asserted"]}
            for r in rows
            if r["label_asserted"]
        ],
        "symbol_exposed": [
            {"task": r["task"], "file": r["file"], "count": r["symbol_in_payload"]}
            for r in rows
            if r["symbol_in_payload"]
        ],
        "duplicates": [
            {"task": r["task"], "file": r["file"], "count": r["duplicate_items"]}
            for r in rows
            if r["duplicate_items"]
        ],
        "majority_baseline_over_60pct": [
            {
                "task": r["task"],
                "file": r["file"],
                "answer_type": r["answer_type"],
                "top_answer": r["top_answer"],
                "baseline": r["majority_baseline"],
            }
            for r in rows
            if r["majority_baseline"] > 0.6
        ],
        "checks_not_covered_here": [
            "value parity: requires source matrices (see revision ws1_prompt_metadata_audit.json)",
            "partition integrity: requires unit-to-partition mapping (see docs/LEAKAGE_AUDIT.md)",
            "binary answer leakage: undetectable by string scan; relies on value parity",
            "numeric answer leakage: undetectable by string scan; relies on value parity",
            "annotation-release drift: no external annotation layer is used in these prompts",
        ],
    }
    with open(os.path.join(args.out, "prompt_audit_summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    with open(os.path.join(args.out, "corpus_index.json"), "w") as fh:
        json.dump(index, fh, indent=1, default=str)

    print(json.dumps(summary, indent=1))
    print(f"\nwrote {tsv}")


if __name__ == "__main__":
    main()
