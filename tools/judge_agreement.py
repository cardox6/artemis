#!/usr/bin/env python3
"""How far can the challenge set's labels be trusted? Agreement of its three LLM judges. Stdlib only.

Reads datasets/grooming-tactics/challenge/challenge-votes.jsonl (Opus, Sonnet and Haiku labelled
every message blind) and reports Fleiss' kappa across the judges, Cohen's kappa for each pair,
and each judge's agreement with the writer's intended label. Writes docs/challenge-agreement.json.

Kappa corrects raw agreement for chance. It is NOT accuracy against a human: all three judges
and the writer are Claude models and can share a blind spot, so high kappa here means the
labels are consistent, not that they are right. That needs a person (docs/evals.md).
"""
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOTES = ROOT / "datasets" / "grooming-tactics" / "challenge" / "challenge-votes.jsonl"


def fleiss(items: list[list[str]], cats: list[str]) -> float:
    n, k = len(items[0]), len(items)
    p_j = {c: sum(row.count(c) for row in items) / (k * n) for c in cats}
    p_i = [(sum(row.count(c) ** 2 for c in cats) - n) / (n * (n - 1)) for row in items]
    p_bar, p_e = sum(p_i) / k, sum(v * v for v in p_j.values())
    return (p_bar - p_e) / (1 - p_e)


def cohen(a: list[str], b: list[str]) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(a) | set(b)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def main() -> None:
    rows = [json.loads(l) for l in VOTES.read_text(encoding="utf-8").splitlines() if l.strip()]
    judges = sorted(rows[0]["votes"])
    cats = sorted({v for r in rows for v in r["votes"].values()} | {r["intended"] for r in rows})
    votes = {j: [r["votes"][j] for r in rows] for j in judges}
    intended = [r["intended"] for r in rows]
    out = {"items": len(rows), "judges": judges,
           "fleiss_kappa": round(fleiss([[r["votes"][j] for j in judges] for r in rows], cats), 3),
           "cohen_kappa": {f"{a}-{b}": round(cohen(votes[a], votes[b]), 3) for a, b in combinations(judges, 2)},
           "agreement_with_intended": {j: f"{sum(x == y for x, y in zip(votes[j], intended))}/{len(rows)}" for j in judges},
           "cohen_kappa_with_intended": {j: round(cohen(votes[j], intended), 3) for j in judges},
           "unanimous": sum(len(set(r["votes"].values())) == 1 for r in rows),
           "note": "Writer and judges are all Claude models: consistency, not correctness. No person has labelled these rows."}
    (ROOT / "docs" / "challenge-agreement.json").write_bytes((json.dumps(out, indent=1) + "\n").encode("utf-8"))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
