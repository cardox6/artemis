"""Run folders: one per model x split x time, so every reported number can be traced back.

    evals/runs/<run_id>/
      predictions.csv   one row per call: row id, gold, prediction, latency, tokens. No message text.
      meta.json         model sha256, prompt sha256, dataset sha256, git commit, settings, source
      metrics.json      recomputed from predictions.csv by `eval.py score`; CI checks it still matches

Imported runs (platform downloads, the hackathon laptop runs) get the same layout, with what
their source did not record (per-call latency, tokens) left empty rather than invented.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import subprocess
from pathlib import Path

from artemis import labels as contract
from evals import golden, metrics

RUNS = golden.ROOT / "evals" / "runs"
COLUMNS = ["row_id", "split", "repeat", "gold", "pred", "correct", "raw_if_invalid", "latency_ms",
           "prompt_tokens", "completion_tokens", "ts"]


def git_state() -> dict:
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=golden.ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return ""
    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(run("status", "--porcelain", "--untracked-files=no"))}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def parse(raw: str | None) -> tuple[str, str]:
    """(prediction, raw_if_invalid). Same parse as the app (artemis.labels.parse_label).

    Raw output is kept only when it is not a label, cut to 24 characters, to debug the parse.
    It is the model's output, never the message: and the golden messages are synthetic."""
    label = contract.parse_label(raw)
    return (label, "") if label else (contract.UNSCORED, (raw or "")[:24].replace("\n", " "))


def write(run_id: str, rows: list[dict], meta: dict, root: Path = RUNS) -> Path:
    d = root / run_id
    if d.exists():
        raise FileExistsError(f"{d} exists: run ids are never reused")
    d.mkdir(parents=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, COLUMNS, lineterminator="\n", extrasaction="raise")
    w.writeheader()
    for row in rows:
        w.writerow({c: row.get(c, "") for c in COLUMNS})
    (d / "predictions.csv").write_bytes(buf.getvalue().encode("utf-8"))
    meta = {"run_id": run_id, **meta}
    (d / "meta.json").write_bytes((json.dumps(meta, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return d


def read_predictions(run_dir: Path) -> list[dict]:
    with open(run_dir / "predictions.csv", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def read_meta(run_dir: Path) -> dict:
    return json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))


def aligned(run_dir: Path, repeat: int = 0) -> tuple[list[dict], list[str], list[str]]:
    """Golden rows of the run's split, with gold and prediction lists in golden order."""
    meta = read_meta(run_dir)
    rows = golden.load(meta["dataset"]["split"])
    preds = {r["row_id"]: r["pred"] for r in read_predictions(run_dir) if int(r["repeat"] or 0) == repeat}
    missing = [r["id"] for r in rows if r["id"] not in preds]
    if missing:
        raise ValueError(f"{run_dir.name}: {len(missing)} golden rows have no prediction, e.g. {missing[0]}")
    return rows, [r["label"] for r in rows], [preds[r["id"]] for r in rows]


def determinism(run_dir: Path) -> dict | None:
    """With --repeats > 1: how many rows changed label between repeats of the same model."""
    by = {}
    for r in read_predictions(run_dir):
        by.setdefault(r["row_id"], {})[int(r["repeat"] or 0)] = r["pred"]
    repeats = max((max(v) for v in by.values()), default=0) + 1
    if repeats < 2:
        return None
    flips = sum(len(set(v.values())) > 1 for v in by.values())
    return {"repeats": repeats, "rows": len(by), "rows_that_changed": flips}


def latency(run_dir: Path) -> dict | None:
    ms = sorted(float(r["latency_ms"]) for r in read_predictions(run_dir) if r["latency_ms"])
    if not ms:
        return read_meta(run_dir).get("latency_reported")
    q = lambda p: round(metrics._percentile(ms, p), 1)
    return {"calls": len(ms), "p50_ms": q(0.5), "p95_ms": q(0.95), "max_ms": round(ms[-1], 1)}


def score(run_dir: Path, n_boot: int = 2000, seed: int = 13) -> dict:
    _, gold, pred = aligned(run_dir)
    out = {"run_id": run_dir.name, **metrics.summary(gold, pred, n_boot, seed),
           "latency": latency(run_dir), "determinism": determinism(run_dir)}
    return out


def write_metrics(run_dir: Path, m: dict) -> None:
    (run_dir / "metrics.json").write_bytes((json.dumps(m, indent=1) + "\n").encode("utf-8"))


def all_runs(root: Path = RUNS) -> list[Path]:
    return sorted(p for p in root.iterdir() if (p / "meta.json").exists()) if root.exists() else []
