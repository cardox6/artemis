#!/usr/bin/env python3
r"""Load every run folder into chDB (embedded ClickHouse) as trace tables and run the analysis queries.

    python tools/traces.py                      # load evals/runs, run every evals/sql/*.sql
    python tools/traces.py --query 02_latency   # one query
    python tools/traces.py --sql "SELECT count() FROM evals.calls"

Needs chdb (requirements.txt), so Linux or macOS. On Windows, in the app image:
    docker run --rm -v ${PWD}:/work artemis-app python tools/traces.py

Two tables, no message text in either (the golden text stays in datasets/.../golden and is
joined by row_id only when someone reads an error):
    evals.runs   one row per run: model, its sha256, prompt sha256, dataset sha256, source, cost basis
    evals.calls  one row per model call: run, row, gold, prediction, latency, tokens, time
In production the same calls table would be fed by the app's own trace rows; here it is fed by
eval runs, which is the part a weekend project can show honestly.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evals import runs  # noqa: E402

SQL = ROOT / "evals" / "sql"

DDL = [
    "CREATE DATABASE IF NOT EXISTS evals",
    """CREATE TABLE evals.runs (
        run_id String, created String, source LowCardinality(String), model LowCardinality(String),
        model_kind LowCardinality(String), model_sha256 String, prompt_sha256 String,
        split LowCardinality(String), dataset_sha256 String, usd_per_call Float64
    ) ENGINE = MergeTree ORDER BY run_id""",
    """CREATE TABLE evals.calls (
        run_id String, row_id String, split LowCardinality(String), repeat UInt8,
        gold LowCardinality(String), pred LowCardinality(String), correct UInt8, unscored UInt8,
        latency_ms Nullable(Float64), prompt_tokens Nullable(UInt32), completion_tokens Nullable(UInt32),
        ts Nullable(DateTime('UTC'))
    ) ENGINE = MergeTree ORDER BY (run_id, row_id, repeat)""",
]


def rows_for(run_dir: Path) -> tuple[dict, list[dict]]:
    m = runs.read_meta(run_dir)
    run = {"run_id": m["run_id"], "created": m["created"], "source": "live" if m["source"] == "live" else "imported",
           "model": m["model"]["name"], "model_kind": m["model"].get("kind", ""), "model_sha256": m["model"].get("sha256", ""),
           "prompt_sha256": m["prompt_sha256"], "split": m["dataset"]["split"], "dataset_sha256": m["dataset"]["sha256"],
           "usd_per_call": m.get("cost", {}).get("usd_per_call", 0.0)}
    num = lambda v, f: f(v) if v not in ("", None) else None
    calls = [{"run_id": m["run_id"], "row_id": r["row_id"], "split": r["split"], "repeat": int(r["repeat"] or 0),
              "gold": r["gold"], "pred": r["pred"], "correct": int(r["correct"]), "unscored": int(r["pred"] == "unscored"),
              "latency_ms": num(r["latency_ms"], float), "prompt_tokens": num(r["prompt_tokens"], int),
              "completion_tokens": num(r["completion_tokens"], int),
              "ts": (r["ts"][:19].replace("T", " ") if r["ts"] else None)} for r in runs.read_predictions(run_dir)]
    return run, calls


def load(session, root: Path = runs.RUNS) -> int:
    for stmt in DDL:
        session.query(stmt)
    n = 0
    for d in runs.all_runs(root):
        run, calls = rows_for(d)
        session.query("INSERT INTO evals.runs FORMAT JSONEachRow " + json.dumps(run))
        session.query("INSERT INTO evals.calls FORMAT JSONEachRow " + "\n".join(json.dumps(c) for c in calls))
        n += len(calls)
    return n


def queries() -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(SQL.glob("*.sql"))}


def run_query(session, sql: str) -> str:
    return session.query(sql, "PrettyCompactMonoBlock").data()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", help="one file name from evals/sql, without .sql")
    ap.add_argument("--sql", help="any SQL against evals.runs and evals.calls")
    a = ap.parse_args()
    try:
        from chdb import session as chs
    except ImportError:
        sys.exit("chdb is not installed (it has no Windows build): run this in the app image, see the docstring")
    s = chs.Session()
    n = load(s)
    print(f"loaded {len(runs.all_runs())} runs, {n} calls\n")
    if a.sql:
        print(run_query(s, a.sql))
        return
    for name, sql in queries().items():
        if a.query and name != a.query:
            continue
        title = sql.splitlines()[0].lstrip("- ").strip()
        print(f"== {name}: {title}\n{run_query(s, sql)}")


if __name__ == "__main__":
    main()
