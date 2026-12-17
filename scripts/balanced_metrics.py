#!/usr/bin/env python3
"""Compute imbalance-robust metrics from the archived prediction runs.

Raw accuracy is uninterpretable on a task where a constant predictor already
clears 90%. This script recomputes, per model and task, the metrics that survive
class imbalance: balanced accuracy and MCC, beside raw accuracy and the
constant-predictor baseline.

An unparsed prediction is reported as missing, not as a wrong answer: a run whose
`parsed` field is null throughout has no valid predictions at all, and scoring it
as 0% accuracy would misrepresent a failed run as a defeated model. Coverage is
therefore reported separately, and accuracy is computed over parseable items.

Reads results/frontier_runs/<model>__<corpus>.jsonl.gz records of the form
{task, sample, answer, raw, error, model_version, parsed}.

Usage:
    python3 scripts/balanced_metrics.py --runs DIR --out results/tables/balanced_metrics.csv
"""
import argparse
import collections
import glob
import gzip
import json
import os
import re
import sys

NUM = re.compile(r"^-?\d+(?:\.\d+)?$")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from c2_paired import answer_type as _answer_type, parse_answer as _parse_answer
except Exception:  # parser unavailable: fall back to the stored field only
    _answer_type = _parse_answer = None


def iter_runs(runs_dir):
    for path in sorted(glob.glob(os.path.join(runs_dir, "*.jsonl.gz"))):
        base = os.path.basename(path)[: -len(".jsonl.gz")]
        # Filenames are owner__model__corpus (API models) or model__corpus
        # (local checkpoints), so the corpus is the LAST "__" field; splitting
        # on the first instead merges gpt-4.1 and gpt-4.1-mini into one "openai"
        # row and mixes their predictions.
        model, _, corpus = base.rpartition("__")
        with gzip.open(path, "rt") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                rec["__corpus"] = corpus
                rec["__model"] = model
                yield rec


def norm(v):
    if v is None:
        return None
    s = str(v).strip().strip(".")
    if not s or s.lower() in ("none", "nan", "null"):
        return None
    return s


def cmp_key(v):
    """Comparison key: case and a trailing full stop are not meaningful
    differences between a gold label and a model's answer."""
    return v.strip().strip(".").lower()


def resolve_prediction(rec):
    """Return (prediction, origin).

    The archived `parsed` column is null for many runs even though `raw` holds a
    perfectly good answer, so trusting it alone understates model performance.
    The authoritative scorers re-parse `raw`; this does the same, and reports which
    path produced each prediction so the provenance stays visible.
    """
    stored = norm(rec.get("parsed"))
    if stored is not None:
        return stored, "stored"
    if _parse_answer is None or _answer_type is None:
        return None, "no_parser"
    raw = rec.get("raw")
    if raw is None:
        return None, "no_raw"
    try:
        parsed = _parse_answer(str(raw), _answer_type(str(rec.get("task", ""))))
    except Exception:
        return None, "unparsable"
    parsed = norm(parsed)
    return (parsed, "reparsed") if parsed is not None else (None, "unparsable")


def mcc(tp, tn, fp, fn):
    denom = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    if denom == 0:
        return 0.0
    return (tp * tn - fp * fn) / (denom ** 0.5)


def numeric_domain(task, golds):
    """Prediction domain for a regression task, matching the release convention.

    analysis/rescore_tissue_eligible.py fixes fibrosis to 0-4 and NAS to 0-8 and
    excludes out-of-domain predictions from its published MAE, so a model that
    answers 1e29 does not distort the score. Other regression tasks take their
    domain from the observed gold range.
    """
    if task == "MB-2005":
        return (0.0, 4.0)
    if task == "MB-2006":
        return (0.0, 8.0)
    if golds:
        return (min(golds), max(golds))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    pairs = collections.defaultdict(list)
    origins = collections.Counter()
    for rec in iter_runs(args.runs):
        gold = norm(rec.get("answer"))
        if gold is None:
            continue
        pred, origin = resolve_prediction(rec)
        origins[origin] += 1
        pairs[(rec["__model"], str(rec.get("task")))].append((gold, pred))

    rows = []
    for (model, task), obs in sorted(pairs.items()):
        golds = [g for g, _ in obs]
        vocab = sorted(set(golds))
        valid = [(g, p) for g, p in obs if p is not None]
        n, n_valid = len(obs), len(valid)
        counts = collections.Counter(golds)
        top_class, top_n = counts.most_common(1)[0]

        base_row = {
            "model": model,
            "task": task,
            "n": n,
            "n_valid": n_valid,
            "coverage": round(n_valid / n, 4) if n else None,
            "n_classes": len(vocab),
            "majority_baseline": round(top_n / n, 4) if n else None,
            "constant_predictor": top_class,
            "n_out_of_domain": 0,
        }

        if all(NUM.match(g) for g in vocab):
            domain = numeric_domain(task, [float(g) for g in vocab])
            errs = []
            n_ood = 0
            for g, p in valid:
                try:
                    pg, pp = float(g), float(p)
                except ValueError:
                    continue
                if domain is not None and not (domain[0] <= pp <= domain[1]):
                    n_ood += 1
                    continue
                errs.append(abs(pg - pp))
            rows.append(
                {
                    **base_row,
                    "metric": "mae",
                    "accuracy": None,
                    "balanced_accuracy": None,
                    "mcc": None,
                    "mae": round(sum(errs) / len(errs), 4) if errs else None,
                    "n_out_of_domain": n_ood,
                }
            )
            continue

        correct = sum(1 for g, p in valid if cmp_key(p) == cmp_key(g))
        recalls = {}
        for cls in vocab:
            idx = [
                cmp_key(p) == cmp_key(cls)
                for g, p in valid
                if cmp_key(g) == cmp_key(cls)
            ]
            recalls[cls] = (sum(idx) / len(idx)) if idx else None
        vals = [v for v in recalls.values() if v is not None]
        bal = sum(vals) / len(vals) if vals else None

        if len(vocab) == 2 and n_valid:
            pos = cmp_key(vocab[1])
            tp = sum(1 for g, p in valid if cmp_key(g) == pos and cmp_key(p) == pos)
            tn = sum(1 for g, p in valid if cmp_key(g) != pos and cmp_key(p) != pos)
            fp = sum(1 for g, p in valid if cmp_key(g) != pos and cmp_key(p) == pos)
            fn = sum(1 for g, p in valid if cmp_key(g) == pos and cmp_key(p) != pos)
            m = mcc(tp, tn, fp, fn)
        else:
            m = None

        rows.append(
            {
                **base_row,
                "metric": "accuracy",
                "accuracy": round(correct / n_valid, 4) if n_valid else None,
                "balanced_accuracy": round(bal, 4) if bal is not None else None,
                "mcc": round(m, 4) if m is not None else None,
                "mae": None,
            }
        )

    hdr = [
        "model",
        "task",
        "n",
        "n_valid",
        "coverage",
        "n_classes",
        "metric",
        "accuracy",
        "balanced_accuracy",
        "mcc",
        "majority_baseline",
        "constant_predictor",
        "mae",
        "n_out_of_domain",
    ]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write(",".join(hdr) + "\n")
        for r in rows:
            fh.write(",".join("" if r[h] is None else str(r[h]) for h in hdr) + "\n")

    acc = [r for r in rows if r["metric"] == "accuracy"]
    scored = [r for r in acc if r["n_valid"]]
    dead = [r for r in acc if not r["n_valid"]]
    infl = [r for r in scored if r["majority_baseline"] > 0.6]
    print(f"rows={len(rows)} accuracy_rows={len(acc)} numeric_rows={len(rows)-len(acc)}")
    print(f"prediction_origin={dict(origins)}")
    print(f"rows_with_no_valid_predictions={len(dead)}")
    print(f"accuracy_rows_on_imbalanced_tasks={len(infl)}")
    if infl:
        above = sum(1 for r in infl if r["accuracy"] > r["majority_baseline"])
        print(f"  of those, rows beating the constant predictor: {above}/{len(infl)}")
        gaps = sorted(r["accuracy"] - r["majority_baseline"] for r in infl)
        print(f"  median(accuracy - baseline) = {gaps[len(gaps)//2]:+.4f}")
    covs = sorted(r["coverage"] for r in acc if r["coverage"] is not None)
    if covs:
        print(f"  coverage median={covs[len(covs)//2]:.3f} min={covs[0]:.3f}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
