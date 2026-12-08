"""Integrity checks CI runs on every push: is every committed number still backed by its evidence?"""
from __future__ import annotations

import json
from pathlib import Path

from evals import golden, runs


def problems(policy: dict, root: Path = runs.RUNS) -> list[str]:
    """Empty when: the golden sets match their frozen hashes; every run scored the frozen set and
    no other rows; metrics.json reproduces from predictions.csv; no run file holds message text;
    and the gate's candidates were run with the current task_description. The last one is the
    binding: changing the prompt without committing a new run fails CI."""
    out = golden.verify()
    texts = {split: [r["text"] for r in golden.load(split)] for split in golden.SPLITS}
    candidates = set(policy["candidate"].values()) | set(policy["baseline"].values())
    for name in candidates:
        if not (root / name / "meta.json").exists():
            out.append(f"gate.json names {name}, which has no run folder")
    for d in runs.all_runs(root):
        meta = runs.read_meta(d)
        split = meta["dataset"]["split"]
        if meta["dataset"]["sha256"] != golden.dataset_sha(split):
            out.append(f"{d.name}: scored a different {split} set than the frozen one")
        if d.name in policy["candidate"].values() and meta["prompt_sha256"] != golden.prompt_sha():
            out.append(f"{d.name}: gate candidate ran with another prompt than task_description: run the evals again")
        partial = meta["dataset"].get("partial")
        ids = {r["row_id"] for r in runs.read_predictions(d)}
        golden_ids = {r["id"] for r in golden.load(split)}
        if (ids != golden_ids) if not partial else not ids <= golden_ids:
            out.append(f"{d.name}: row ids differ from the golden set")
        if not partial:
            mpath = d / "metrics.json"
            if not mpath.exists():
                out.append(f"{d.name}: no metrics.json")
            else:
                committed = json.loads(mpath.read_text(encoding="utf-8"))
                b = committed.get("bootstrap", {})
                fresh = runs.score(d, b.get("resamples", 2000), b.get("seed", 13))
                if committed != json.loads(json.dumps(fresh)):
                    out.append(f"{d.name}: metrics.json does not match predictions.csv")
        blob = "".join(p.read_text(encoding="utf-8") for p in d.iterdir() if p.is_file())
        leaked = sum(t in blob for t in texts[split] if len(t) > 12)
        if leaked:
            out.append(f"{d.name}: {leaked} golden messages appear in the run folder: runs must carry ids, not text")
    return out
