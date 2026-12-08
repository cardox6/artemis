#!/usr/bin/env python3
r"""Artemis evals: score a model on a frozen golden set, compare runs, gate changes. Stdlib only.

  # one command: start llama-server for the model, score both golden sets, write run folders
  python tools/eval.py run --model tuned --split all --server ..\laptop-build\bin\llama-server.exe
  python tools/eval.py run --model base --url http://127.0.0.1:8081       # a server you started
  python tools/eval.py run --model tuned --repeats 3                        # determinism check

  python tools/eval.py score evals/runs/<run_id>          # recompute and print metrics.json
  python tools/eval.py diff  evals/runs/<A> evals/runs/<B> [--show-text]   # regression report
  python tools/eval.py gate                                 # evals/gate.json: exit 1 on regression
  python tools/eval.py check                                # CI: hashes bind, metrics reproduce
  python tools/eval.py backfill                             # import the hackathon's committed runs

`--model teacher` cannot run here (GLM 5.3 is a cloud model on the distil labs platform): its
committed runs are re-scored by `backfill`. GGUF files are looked up in --gguf-dir
(default ..\laptop-build\gguf, or ARTEMIS_GGUF_DIR).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evals import client, golden, metrics, report, runs  # noqa: E402

REGISTRY = json.loads((ROOT / "evals" / "models.json").read_text(encoding="utf-8"))
POLICY = ROOT / "evals" / "gate.json"


def resolve(name: str) -> tuple[str, dict]:
    name = REGISTRY["aliases"].get(name, name)
    if name not in REGISTRY["models"]:
        sys.exit(f"unknown model {name!r}; known: {', '.join([*REGISTRY['aliases'], *REGISTRY['models']])}")
    return name, REGISTRY["models"][name]


def print_summary(run_dir: Path, m: dict) -> None:
    f = lambda k: f"{m[k]['value']:.3f} ({m[k]['ci95'][0]:.3f}-{m[k]['ci95'][1]:.3f})"
    print(f"{run_dir.name}: {m['correct']}/{m['n']} right, macro F1 {f('macro_f1')}, "
          f"missed tactics {m['missed_tactic_rate']['count'][0]}/{m['missed_tactic_rate']['count'][1]}, "
          f"false alarms {m['false_alarm_rate']['count'][0]}/{m['false_alarm_rate']['count'][1]}, unscored {m['unscored']}")
    print("  " + "  ".join(f"{lab} P{d['precision']:.2f}/R{d['recall']:.2f}" for lab, d in m["per_label"].items()))
    if m.get("latency"):
        print(f"  latency {m['latency']}")
    if m.get("determinism"):
        print(f"  determinism {m['determinism']}")


def cmd_run(a) -> None:
    name, model = resolve(a.model)
    if model["kind"] != "local":
        sys.exit(f"{name} is not a local model: its committed runs are imported with `backfill`")
    gguf = Path(a.gguf_dir) / model["gguf"]
    if not gguf.exists():
        sys.exit(f"{gguf} not found (see README: Setup)")
    if not a.skip_hash and golden.sha256_file(gguf) != model["sha256"]:
        sys.exit(f"{gguf.name} does not match the sha256 in evals/models.json: a different model under the same name")
    problems = golden.verify()
    if problems:
        sys.exit("golden sets do not verify:\n  " + "\n  ".join(problems))
    splits = list(golden.SPLITS) if a.split == "all" else [a.split]
    system = golden.prompt_text()

    def go(url: str) -> None:
        client.ask(url, system, "hi")  # loads the system prompt into the server's cache; not counted (as score_local.py)
        for split in splits:
            rows = golden.load(split)[: a.limit or None]
            started = runs.now()
            calls = []
            for rep in range(a.repeats):
                for i, r in enumerate(rows):
                    res = client.ask(url, system, r["text"])
                    pred, raw_bad = runs.parse(res["raw"])
                    calls.append({"row_id": r["id"], "split": split, "repeat": rep, "gold": r["label"], "pred": pred,
                                  "correct": int(pred == r["label"]), "raw_if_invalid": raw_bad, "latency_ms": res["latency_ms"],
                                  "prompt_tokens": res["prompt_tokens"], "completion_tokens": res["completion_tokens"], "ts": runs.now()})
                    if (i + 1) % 50 == 0:
                        print(f"  {split} repeat {rep}: {i + 1}/{len(rows)}", flush=True)
            stamp = started.replace(":", "").replace("-", "")[:15]  # the run id carries the start time
            run_id = a.run_id or f"{stamp}-{name}-{split}" + (f"-n{a.limit}" if a.limit else "")
            meta = {"created": started, "finished": runs.now(), "source": "live",
                    "model": {"name": name, "kind": "local", "file": model["gguf"], "sha256": model["sha256"],
                              "distil_job": model.get("distil_job", "")},
                    "prompt_sha256": golden.prompt_sha(),
                    "dataset": {"split": split, "file": f"datasets/grooming-tactics/golden/{split}.jsonl",
                                "sha256": golden.dataset_sha(split), "rows": len(rows), "partial": bool(a.limit)},
                    "params": {**client.PARAMS, "parse": "artemis.labels.parse_label", "repeats": a.repeats},
                    "runtime": {"server": "llama-server (llama.cpp)", "threads": a.threads, "host": "laptop CPU"},
                    "cost": {"usd_per_call": 0.0, "basis": "local model; the cost is CPU time, see latency"},
                    "git": runs.git_state()}
            d = runs.write(run_id, calls, meta)
            if not a.limit:
                m = runs.score(d)
                runs.write_metrics(d, m)
                print_summary(d, m)
            else:
                print(f"{d.name}: partial run ({a.limit} rows), not scored")

    if a.server:
        with client.Server(Path(a.server), gguf, a.port, a.threads) as srv:
            go(srv.url)
    else:
        go(a.url)


def cmd_score(a) -> None:
    d = Path(a.run)
    m = runs.score(d)
    runs.write_metrics(d, m)
    print_summary(d, m)


def cmd_diff(a) -> None:
    c = report.compare(Path(a.a), Path(a.b))
    md = report.markdown(c, a.show_text)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
    print(md)


def cmd_gate(a) -> None:
    ok, lines = report.gate(report.load_policy(Path(a.policy)))
    print("\n".join(lines))
    print("GATE PASSED" if ok else "GATE FAILED")
    sys.exit(0 if ok else 1)


def cmd_check(a) -> None:
    """Every committed run binds to the frozen golden set and prompt, and its metrics reproduce."""
    from evals import check
    problems = check.problems(report.load_policy(Path(a.policy)))
    for p in problems:
        print("FAIL", p)
    print(f"checked {len(runs.all_runs())} runs: {'OK' if not problems else f'{len(problems)} problems'}")
    sys.exit(1 if problems else 0)


def cmd_backfill(a) -> None:
    from evals import backfill
    for d in backfill.run_all():
        print_summary(d, json.loads((d / "metrics.json").read_text(encoding="utf-8")))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--model", required=True, help="tuned | base | a name from evals/models.json")
    r.add_argument("--split", default="all", choices=["all", *golden.SPLITS])
    r.add_argument("--url", default="http://127.0.0.1:8080", help="a llama-server you started")
    r.add_argument("--server", help="path to llama-server: start it for this run and stop it after")
    r.add_argument("--port", type=int, default=8095)
    r.add_argument("--threads", type=int, default=8)
    r.add_argument("--gguf-dir", default=os.environ.get("ARTEMIS_GGUF_DIR", str(ROOT.parent / "laptop-build" / "gguf")))
    r.add_argument("--repeats", type=int, default=1)
    r.add_argument("--limit", type=int, default=0, help="first N rows only: a smoke test, never scored")
    r.add_argument("--run-id")
    r.add_argument("--skip-hash", action="store_true", help="don't hash the GGUF (saves ~3 s per file)")
    s = sub.add_parser("score"); s.add_argument("run")
    d = sub.add_parser("diff"); d.add_argument("a"); d.add_argument("b"); d.add_argument("--show-text", action="store_true"); d.add_argument("--out")
    g = sub.add_parser("gate"); g.add_argument("--policy", default=str(POLICY))
    c = sub.add_parser("check"); c.add_argument("--policy", default=str(POLICY))
    sub.add_parser("backfill")
    a = ap.parse_args()
    {"run": cmd_run, "score": cmd_score, "diff": cmd_diff, "gate": cmd_gate, "check": cmd_check, "backfill": cmd_backfill}[a.cmd](a)


if __name__ == "__main__":
    main()
