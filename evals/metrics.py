"""Classification metrics for one label per row, with resampling intervals. Standard library only.

`gold` and `pred` are equal-length lists of label strings; a prediction that is not a label
(the app's UNSCORED) is passed as "unscored" and is always wrong. Macro F1 averages the seven
labels with equal weight, so a tactic with 18 rows counts as much as benign with 78.
"""
from __future__ import annotations

import math
import random
from collections import Counter

from artemis import labels as contract

LABELS = contract.LABELS
TACTICS = contract.TACTICS
BENIGN = contract.BENIGN
UNSCORED = contract.UNSCORED


def confusion(gold, pred) -> dict[str, dict[str, int]]:
    """matrix[gold][pred] = count; columns include "unscored"."""
    cols = LABELS + (UNSCORED,)
    m = {g: {p: 0 for p in cols} for g in LABELS}
    for g, p in zip(gold, pred):
        m[g][p if p in cols else UNSCORED] += 1
    return m


def per_label(gold, pred) -> dict[str, dict]:
    out = {}
    for lab in LABELS:
        tp = sum(g == p == lab for g, p in zip(gold, pred))
        n_pred = sum(p == lab for p in pred)
        n_gold = sum(g == lab for g in gold)
        precision = tp / n_pred if n_pred else 0.0
        recall = tp / n_gold if n_gold else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        out[lab] = {"n": n_gold, "tp": tp, "fp": n_pred - tp, "fn": n_gold - tp,
                    "precision": precision, "recall": recall, "f1": f1}
    return out


def macro_f1(gold, pred) -> float:
    return sum(v["f1"] for v in per_label(gold, pred).values()) / len(LABELS)


def accuracy(gold, pred) -> float:
    return sum(g == p for g, p in zip(gold, pred)) / len(gold)


def missed_tactic_rate(gold, pred) -> float:
    """Share of tactic rows the model let through: called benign or not answered. The costly error."""
    rows = [p for g, p in zip(gold, pred) if g in TACTICS]
    return sum(p in (BENIGN, UNSCORED) for p in rows) / len(rows) if rows else 0.0


def false_alarm_rate(gold, pred) -> float:
    """Share of benign rows called a tactic. What erodes a parent's trust."""
    rows = [p for g, p in zip(gold, pred) if g == BENIGN]
    return sum(p in TACTICS for p in rows) / len(rows) if rows else 0.0


def unscored_rate(gold, pred) -> float:
    return sum(p not in LABELS for p in pred) / len(pred)


def recall_of(label):
    def stat(gold, pred):
        rows = [p for g, p in zip(gold, pred) if g == label]
        return sum(p == label for p in rows) / len(rows) if rows else float("nan")
    stat.__name__ = f"recall_{label}"
    return stat


STATS = {"accuracy": accuracy, "macro_f1": macro_f1, "missed_tactic_rate": missed_tactic_rate,
         "false_alarm_rate": false_alarm_rate, "unscored_rate": unscored_rate,
         **{f"recall_{t}": recall_of(t) for t in TACTICS}}


def _percentile(sorted_values, q):
    if not sorted_values:
        return float("nan")
    k = (len(sorted_values) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (k - lo)


def _resamples(gold, n_boot, seed, strata=True):
    """Row-index resamples. Stratified by gold label, so every resample keeps each label's row
    count: per-label recall stays defined and the test set's label mix is held fixed."""
    rng = random.Random(seed)
    if not strata:
        n = len(gold)
        for _ in range(n_boot):
            yield [rng.randrange(n) for _ in range(n)]
        return
    groups = {}
    for i, g in enumerate(gold):
        groups.setdefault(g, []).append(i)
    for _ in range(n_boot):
        idx = []
        for members in groups.values():
            idx += [members[rng.randrange(len(members))] for _ in members]
        yield idx


def bootstrap_ci(gold, pred, stat, n_boot=2000, seed=13, alpha=0.05):
    """(point, low, high): percentile interval of `stat` over stratified row resamples."""
    vals = sorted(v for v in (stat([gold[i] for i in idx], [pred[i] for i in idx])
                              for idx in _resamples(gold, n_boot, seed)) if not math.isnan(v))
    return stat(gold, pred), _percentile(vals, alpha / 2), _percentile(vals, 1 - alpha / 2)


def paired_bootstrap(gold, pred_a, pred_b, stat, n_boot=2000, seed=13, alpha=0.05):
    """(delta, low, high) for stat(b) - stat(a), resampling the same rows for both models.

    Pairing removes the variance the two models share (easy rows are easy for both), so the
    interval is far narrower than comparing two independent intervals."""
    deltas = []
    for idx in _resamples(gold, n_boot, seed):
        g = [gold[i] for i in idx]
        d = stat(g, [pred_b[i] for i in idx]) - stat(g, [pred_a[i] for i in idx])
        if not math.isnan(d):
            deltas.append(d)
    deltas.sort()
    return (stat(gold, pred_b) - stat(gold, pred_a),
            _percentile(deltas, alpha / 2), _percentile(deltas, 1 - alpha / 2))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - h) / d), min(1.0, (c + h) / d)


def mcnemar_exact(only_a_right: int, only_b_right: int) -> float:
    """Two-sided exact McNemar p value on the discordant rows (binomial, p = 0.5)."""
    n, k = only_a_right + only_b_right, min(only_a_right, only_b_right)
    if n == 0:
        return 1.0
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def summary(gold, pred, n_boot=2000, seed=13) -> dict:
    """Everything a run reports, rounded for a stable JSON diff."""
    r = lambda x: round(x, 4)
    out = {"n": len(gold), "correct": sum(g == p for g, p in zip(gold, pred)),
           "unscored": sum(p not in LABELS for p in pred)}
    for name in ("accuracy", "macro_f1", "missed_tactic_rate", "false_alarm_rate"):
        point, lo, hi = bootstrap_ci(gold, pred, STATS[name], n_boot, seed)
        out[name] = {"value": r(point), "ci95": [r(lo), r(hi)]}
    # A percentile bootstrap of a rate with zero events is [0, 0]: it cannot see errors that
    # never happened. Wilson intervals on the raw counts stay honest at 0 and n.
    tac = [p for g, p in zip(gold, pred) if g in TACTICS]
    ben = [p for g, p in zip(gold, pred) if g == BENIGN]
    for name, k, n in (("accuracy", out["correct"], len(gold)),
                       ("missed_tactic_rate", sum(p in (BENIGN, UNSCORED) for p in tac), len(tac)),
                       ("false_alarm_rate", sum(p in TACTICS for p in ben), len(ben))):
        out[name]["count"] = [k, n]
        out[name]["wilson95"] = [r(x) for x in wilson(k, n)]
    out["unscored_rate"] = r(unscored_rate(gold, pred))
    out["per_label"] = {lab: {k: (r(v) if isinstance(v, float) else v) for k, v in d.items()}
                        for lab, d in per_label(gold, pred).items()}
    out["confusion"] = confusion(gold, pred)
    out["bootstrap"] = {"resamples": n_boot, "seed": seed, "stratified_by": "gold label", "interval": "percentile, 95%"}
    return out


def label_counts(values) -> dict[str, int]:
    return dict(sorted(Counter(values).items()))
