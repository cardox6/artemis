"""Import the hackathon's committed prediction files as run folders, so old and new runs compare.

Sources: distil labs platform downloads (tuned students and the GLM teacher; the platform gives
no per-row answers for stock students) and the laptop runs of 29 Nov (tools/score_local.py,
Q8_0, llama.cpp b12843). Per-call latency and tokens were not recorded then: the laptop's
aggregate latency.json is kept as `latency_reported`; everything else is left empty.
"""
from __future__ import annotations

import json
from pathlib import Path

from evals import golden, runs

SRC = golden.ROOT / "datasets" / "grooming-tactics" / "runs"
REGISTRY = json.loads((golden.ROOT / "evals" / "models.json").read_text(encoding="utf-8"))["models"]

LAPTOP = [(f"{size}-{stage}", f"{folder}-{stage.replace('it2-tuned', 'it2-tuned')}")
          for size, folder in (("qwen3-0.6b", "Qwen3-0.6B"), ("qwen3.5-0.8b", "Qwen3.5-0.8B"))
          for stage in ("base", "tuned", "it2-tuned")]

# (run id, source folder, split, model name, platform job, usd per run from the dry-run price, note)
PLATFORM = [
    ("20261128-platform-glm-5.3-teacher-test-A", "teacher-round-1/A", "test", "glm-5.3-teacher", "dcfad094-fe7b-4e56-b2c2-90661d83dd3a", 0.72, "teacher round 1, run A"),
    ("20261128-platform-glm-5.3-teacher-test-B", "teacher-round-1/B", "test", "glm-5.3-teacher", "88abe956-51e4-449b-9927-d1f56a308ecf", 0.72, "teacher round 1, run B: same prompt and data as A"),
    ("20261128-platform-glm-5.3-teacher-challenge", "challenge-teacher", "challenge", "glm-5.3-teacher", "d62b5eaa-4c05-43fc-925b-263c6c35f6cc", 0.43, ""),
    ("20261129-platform-qwen3-0.6b-tuned-test-main", "iter-1/Qwen3-0.6B", "test", "qwen3-0.6b-tuned", "c6d37fb0-8bff-49f3-af8a-673d846b7fa0", 0.19, "iteration 1, 1,510 rows"),
    ("20261129-platform-qwen3-0.6b-tuned-test-repeat", "iter-1/repeat", "test", "qwen3-0.6b-tuned (repeat training)", "c1aeedcb-a876-41b3-831a-492f08592a95", 0.19, "same data and settings as main: a second training, for seed noise"),
    ("20261129-platform-qwen3-0.6b-tuned-test-n250", "iter-1/n250", "test", "qwen3-0.6b-tuned (250 rows)", "44a5a1fb-8de5-40e8-bb3f-84b1c9af1338", 0.04, "learning curve"),
    ("20261129-platform-qwen3-0.6b-tuned-test-n500", "iter-1/n500", "test", "qwen3-0.6b-tuned (500 rows)", "13933054-aabb-4ceb-b161-01dedc5c6b55", 0.07, "learning curve"),
    ("20261129-platform-qwen3-0.6b-tuned-test-n1000", "iter-1/n1000", "test", "qwen3-0.6b-tuned (1000 rows)", "fd938048-8fd3-4a9d-82d3-8dbf59139154", 0.13, "learning curve"),
    ("20261129-platform-qwen3.5-0.8b-tuned-test-main", "iter-1/Qwen3.5-0.8B", "test", "qwen3.5-0.8b-tuned", "84e69ec4-4e70-4817-b517-adc0cf7b8ed9", 0.19, "iteration 1, 1,510 rows"),
    ("20261129-platform-qwen3-0.6b-it2-tuned-test", "iter-2/Qwen3-0.6B", "test", "qwen3-0.6b-it2-tuned", "805b7756-27aa-4861-8436-56035f9a22c3", 0.25, "iteration 2: rows chosen from iteration 1's test errors, so test is a dev set here"),
    ("20261129-platform-qwen3.5-0.8b-it2-tuned-test", "iter-2/Qwen3.5-0.8B", "test", "qwen3.5-0.8b-it2-tuned", "79f6ee99-48d1-4008-ab8e-5fb1303c6ba2", 0.25, "iteration 2: rows chosen from iteration 1's test errors, so test is a dev set here"),
]


def _calls(predictions: Path, split: str) -> list[dict]:
    out = []
    for line in predictions.read_text(encoding="utf-8").splitlines():
        o = json.loads(line)
        text = [m for m in o["prompt"] if m["role"] == "user"][-1]["content"]
        gold = o["completion"]["content"].strip()
        pred, raw_bad = runs.parse(o["prediction"]["content"])
        out.append({"row_id": golden.row_id(split, text), "split": split, "repeat": 0, "gold": gold, "pred": pred,
                    "correct": int(pred == gold), "raw_if_invalid": raw_bad})
    return out


def _meta(split, model: dict, source: str, created: str, extra: dict) -> dict:
    return {"created": created, "source": f"imported from {source}",
            "model": model, "prompt_sha256": golden.prompt_sha(),
            "dataset": {"split": split, "file": f"datasets/grooming-tactics/golden/{split}.jsonl",
                        "sha256": golden.dataset_sha(split), "rows": golden.manifest()["splits"][split]["rows"]},
            "params": {"temperature": 0, "max_tokens": 12, "parse": "artemis.labels.parse_label", "repeats": 1},
            "git": {"commit": "", "note": "imported: the run predates the harness; see the source folder's git history"},
            **extra}


def run_all(root: Path = runs.RUNS) -> list[Path]:
    made = []
    for name, folder in LAPTOP:
        for split in golden.SPLITS:
            src = SRC / "laptop" / f"{folder}-{split}"
            run_id = f"20261129-laptop-{name}-{split}"
            if (root / run_id).exists():
                continue
            reg = REGISTRY[name]
            lat = json.loads((src / "latency.json").read_text(encoding="utf-8"))
            meta = _meta(split, {"name": name, "kind": "local", "file": reg["gguf"], "sha256": reg["sha256"],
                                 "sha256_source": "registry, matched by file name (the run predates hashing)",
                                 "distil_job": reg.get("distil_job", "")},
                         f"datasets/grooming-tactics/runs/laptop/{src.name}", "2026-11-29",
                         {"runtime": {"server": "llama-server b12843", "threads": 8, "host": "laptop CPU, other work running"},
                          "latency_reported": {"calls": lat["n"], "p50_ms": lat["median_ms"], "p95_ms": lat["p95_ms"], "max_ms": lat["max_ms"]},
                          "cost": {"usd_per_call": 0.0, "basis": "local model"}})
            made.append(runs.write(run_id, _calls(src / "predictions.jsonl", split), meta, root))
    for run_id, folder, split, model, job, usd, note in PLATFORM:
        if (root / run_id).exists():
            continue
        rows = golden.manifest()["splits"][split]["rows"]
        meta = _meta(split, {"name": model, "kind": "platform", "distil_job": job},
                     f"datasets/grooming-tactics/runs/{folder}", run_id[:8],
                     {"runtime": {"server": "distil labs platform"}, "note": note,
                      "cost": {"usd_per_call": round(usd / rows, 5), "basis": f"dry-run price ${usd} for the job / {rows} rows (estimate)"}})
        made.append(runs.write(run_id, _calls(SRC / folder / "predictions.jsonl", split), meta, root))
    for d in made:
        runs.write_metrics(d, runs.score(d))
    return made
