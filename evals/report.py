"""Regression report between two runs on the same golden rows, and the quality gate built on it."""
from __future__ import annotations

import json
from pathlib import Path

from evals import golden, metrics, runs

HIGHER_IS_BETTER = {"accuracy", "macro_f1", *(f"recall_{t}" for t in metrics.TACTICS)}


def compare(run_a: Path, run_b: Path, n_boot: int = 2000, seed: int = 13) -> dict:
    """Everything that changed from run A (old) to run B (new). Refuses runs on different rows."""
    ma, mb = runs.read_meta(run_a), runs.read_meta(run_b)
    if ma["dataset"]["sha256"] != mb["dataset"]["sha256"]:
        raise ValueError("the two runs scored different golden sets: not comparable")
    rows, gold, pa = runs.aligned(run_a)
    _, _, pb = runs.aligned(run_b)
    ra = lambda x: round(x, 4)
    stats = {}
    for name, fn in metrics.STATS.items():
        d, lo, hi = metrics.paired_bootstrap(gold, pa, pb, fn, n_boot, seed)
        stats[name] = {"a": ra(fn(gold, pa)), "b": ra(fn(gold, pb)), "delta": ra(d), "ci95": [ra(lo), ra(hi)]}
    a_only = sum(g == x != y for g, x, y in zip(gold, pa, pb))
    b_only = sum(g == y != x for g, x, y in zip(gold, pa, pb))
    flips = [{"row_id": r["id"], "gold": g, "a": x, "b": y, "change": "fixed" if g == y else "broke" if g == x else "still wrong"}
             for r, g, x, y in zip(rows, gold, pa, pb) if x != y]
    return {"a": run_a.name, "b": run_b.name, "split": ma["dataset"]["split"], "n": len(gold),
            "same_prompt": ma["prompt_sha256"] == mb["prompt_sha256"],
            "same_model": ma["model"].get("sha256") == mb["model"].get("sha256") and ma["model"].get("sha256") is not None,
            "stats": stats, "only_a_right": a_only, "only_b_right": b_only,
            "mcnemar_p": metrics.mcnemar_exact(a_only, b_only), "flips": flips}


def markdown(c: dict, show_text: bool = False) -> str:
    text = {r["id"]: r["text"] for r in golden.load(c["split"])} if show_text else {}
    out = [f"## {c['b']} vs {c['a']} ({c['split']}, {c['n']} rows)", "",
           f"Same prompt: {'yes' if c['same_prompt'] else 'NO'}. Same model file: {'yes' if c['same_model'] else 'no'}.", "",
           "| Metric | A | B | B - A | 95% paired bootstrap |", "|---|---|---|---|---|"]
    for name, s in c["stats"].items():
        out.append(f"| {name} | {s['a']:.3f} | {s['b']:.3f} | {s['delta']:+.3f} | {s['ci95'][0]:+.3f} to {s['ci95'][1]:+.3f} |")
    out += ["", f"Right in A only: {c['only_a_right']}, in B only: {c['only_b_right']}, exact McNemar p = {c['mcnemar_p']:.3g}.", ""]
    if c["flips"]:
        out += ["| Row | Gold | A | B | Change |" + (" Text |" if show_text else ""), "|---|---|---|---|---|" + ("---|" if show_text else "")]
        for f in sorted(c["flips"], key=lambda f: (f["change"], f["gold"])):
            out.append(f"| {f['row_id']} | {f['gold']} | {f['a']} | {f['b']} | {f['change']} |"
                       + (f" {text[f['row_id']]} |" if show_text else ""))
    else:
        out.append("No row changed label.")
    return "\n".join(out) + "\n"


def gate(policy: dict, root: Path = runs.RUNS) -> tuple[bool, list[str]]:
    """(passed, lines). Per metric, on the paired bootstrap of (candidate - baseline), oriented so
    that positive means worse:

        FAIL  the whole interval is worse than the seed noise, at alpha 0.05 (macro F1, missed
              tactics, false alarms) or 0.05/6 (each per-tactic recall: one family, Bonferroni)
        WARN  only the uncorrected 95% interval is: worth a look, does not block
        ok    otherwise

    Seed noise is how much two trainings of the same data differ; the interval is this test set's
    sampling noise for this pair of runs. Unscored answers fail outright."""
    ok, lines = True, []
    noise = policy.get("seed_noise", {}).get("values", {})
    n_boot, seed = policy.get("resamples", 2000), policy.get("seed", 13)
    recalls = [m for m in policy["metrics"] if m.startswith("recall_")]
    for split, base_id in policy["baseline"].items():
        cand_id = policy["candidate"][split]
        c = compare(root / base_id, root / cand_id, n_boot, seed)
        _, gold, pa = runs.aligned(root / base_id)
        _, _, pb = runs.aligned(root / cand_id)
        lines.append(f"[{split}] candidate {cand_id} vs baseline {base_id}")
        for name in policy["metrics"]:
            s = c["stats"][name]
            sign = -1 if name in HIGHER_IS_BETTER else 1  # turns every metric into "bigger is worse"
            floor = noise.get(name, 0.0)

            def worse_interval(alpha):
                _, lo, hi = metrics.paired_bootstrap(gold, pa, pb, metrics.STATS[name], n_boot, seed, alpha)
                return sorted((sign * lo + 0.0, sign * hi + 0.0))  # + 0.0 turns -0.0 into 0.0

            # Per-tactic recalls are one family of six tests: Bonferroni, so that six small labels
            # do not turn a pass of an unchanged model into a coin flip.
            family = 0.05 / len(recalls) if name in recalls else 0.05
            lo_block, _ = worse_interval(family)
            lo_warn, hi_warn = worse_interval(0.05)
            if lo_block > floor + 1e-9:
                verdict = "FAIL"
            elif lo_warn > floor + 1e-9:
                verdict = "WARN"
            else:
                verdict = "ok  "
            ok &= verdict != "FAIL"
            lines.append(f"  {verdict} {name:28} {s['a']:.3f} -> {s['b']:.3f}  worse by {sign * s['delta'] + 0.0:+.3f}"
                         f" (95%: {lo_warn:+.3f} to {hi_warn:+.3f}; seed noise {floor:.3f})")
        unscored = c["stats"]["unscored_rate"]["b"]
        if unscored > policy.get("max_unscored_rate", 0.0):
            ok = False
            lines.append(f"  FAIL unscored_rate {unscored:.3f}: answers the app could not parse")
    return ok, lines


def load_policy(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
