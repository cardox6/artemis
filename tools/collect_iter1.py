#!/usr/bin/env python3
"""Add finished iteration-1 results (data/run/iter1/*) to the benchmarks. Safe to run again as more jobs finish.

The watcher scripts put metrics.json and predictions.jsonl of each finished job in data/run/iter1/<name>/.
Then: python tools/collect_iter1.py  (rewrites docs/benchmarks/ and the generated block in docs/results.md)
"""
import json, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "datasets/grooming-tactics/runs"
JOBS = {  # folder: (model, run name, dataset, job, price, params)
 "Qwen3-0.6B": ("Qwen3-0.6B", "main-1510", "59dfa2e8-90e3-45bb-866a-e8c11a5db54f", "c6d37fb0-8bff-49f3-af8a-673d846b7fa0", 0.19, "0.6B"),
 "Qwen3.5-0.8B": ("Qwen3.5-0.8B", "main-1510", "59dfa2e8-90e3-45bb-866a-e8c11a5db54f", "84e69ec4-4e70-4817-b517-adc0cf7b8ed9", 0.19, "0.8B"),
 "repeat": ("Qwen3-0.6B", "repeat-1510", "59dfa2e8-90e3-45bb-866a-e8c11a5db54f", "c1aeedcb-a876-41b3-831a-492f08592a95", 0.19, "0.6B"),
 "n250": ("Qwen3-0.6B", "curve-250", "a6246bb2-5841-4af8-b0e3-6dadaf26fa2e", "44a5a1fb-8de5-40e8-bb3f-84b1c9af1338", 0.04, "0.6B"),
 "n500": ("Qwen3-0.6B", "curve-500", "8f0c90fb-297e-4731-805d-27475e326530", "13933054-aabb-4ceb-b161-01dedc5c6b55", 0.07, "0.6B"),
 "n1000": ("Qwen3-0.6B", "curve-1000", "7981b04c-2e4f-4d27-8e6b-fcf6fb29f6d5", "fd938048-8fd3-4a9d-82d3-8dbf59139154", 0.13, "0.6B")}
mf = RUNS / "benchmarks-manifest.json"
M = json.loads(mf.read_text(encoding="utf-8"))
M["evals"] = [e for e in M["evals"] if e["round"] == "0" and e["eval_set"] == "test-231"]
ch = ROOT / "data/run/challenge-teacher/predictions.jsonl"
if ch.exists():
    (RUNS / "challenge-teacher").mkdir(exist_ok=True)
    shutil.copy(ch, RUNS / "challenge-teacher/predictions.jsonl")
    M["evals"].append(dict(round="0", run="A", date="2026-11-28", model="GLM-5.3-low-thinking", stage="teacher", params="", eval_set="challenge",
                           dataset_id="89f67b7d-20a4-48eb-a277-64b9bc2f1895", job_id="d62b5eaa-4c05-43fc-925b-263c6c35f6cc", price_usd_dry_run=0.43,
                           predictions="challenge-teacher/predictions.jsonl"))
waiting, plat = [], {}
for k, (model, run, ds, job, price, params) in JOBS.items():
    d = ROOT / "data/run/iter1" / k
    try:
        met = json.loads((d / "metrics.json").read_text(encoding="utf-8"))
        b, t = met["base_model_performance"]["binary"], met["tuned_model_performance"]["binary"]
        n = len((d / "predictions.jsonl").read_text(encoding="utf-8").splitlines())
    except (OSError, ValueError, KeyError, TypeError):
        waiting.append(f"{model} {run}"); continue
    dst = RUNS / "iter-1" / k; dst.mkdir(parents=True, exist_ok=True)
    for f in ("metrics.json", "predictions.jsonl"): shutil.copy(d / f, dst / f)
    c = dict(round="1", run=run, date="2026-11-28", model=model, params=params, eval_set="test-231", dataset_id=ds, job_id=job)
    M["evals"] += [dict(c, stage="base", price_usd_dry_run=0, platform_binary=b, n=n),
                   dict(c, stage="tuned", price_usd_dry_run=price, platform_binary=t, predictions=f"iter-1/{k}/predictions.jsonl")]
    plat[(model, run)] = (round(b * n), round(t * n), n)
mf.write_text(json.dumps(M, indent=1) + "\n", encoding="utf-8", newline="\n")
subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/benchmarks.py")], check=True, cwd=ROOT)
B = json.loads((ROOT / "docs/benchmarks/benchmarks.json").read_text(encoding="utf-8"))
L = ["| Model | Run | Base | Tuned (platform exact match) | Tuned, our parse (95% interval) | Macro F1 | Missed tactics | False alarms |", "|---|---|---|---|---|---|---|---|"]
for b in B:
    if b["stage"] == "tuned":
        pb, pt, n = plat[(b["model"], b["run"])]
        L.append(f"| {b['model']} | {b['run']} | {pb}/{n} ({100*pb/n:.1f}%) | {pt}/{n} ({100*pt/n:.1f}%) | {b['correct']}/{n} ({100*b['ci_low']:.1f} to {100*b['ci_high']:.1f}%) | {b['macro_f1']:.3f} | {b['missed_tactics']}/{b['tactic_n']} | {b['false_alarms']}/{b['benign_n']} |")
t = [b for b in B if b["stage"] == "teacher"]
S = "\n".join(["<!-- benchmarks:start (written by tools/collect_iter1.py) -->", "## Benchmarks", "",
 "Iteration 1, 231 test rows. Every training run is listed.", "", *L, "",
 "Still running or not collected: " + (", ".join(waiting) or "none") + ".", "",
 "Teacher (GLM 5.3 low-thinking): " + "; ".join(f"{b['eval_set']} run {b['run']} {b['correct']}/{b['n']}" for b in t) + ".", "",
 "Teacher errors on the challenge set: two boundary_testing rows called gift_offer, one platform_migration row called personal_info (two tactics in one",
 "message, the priority order decides), and one benign row called boundary_testing. Nothing was changed because of them.", "",
 "![Accuracy](benchmarks/accuracy.png)", "", *(["![F1 per label, tuned](benchmarks/f1_per_label.png)", ""] if (ROOT / "docs/benchmarks/f1_per_label.png").exists() else []),
 "![Question-mark cue](benchmarks/question_mark_cue.png)", "",
 "**What these show.** The base students mostly fail the task as written and the tuned ones mostly do it, on text from a different generator than the training rows.", "",
 "**What they don't.** The test set is synthetic and easy (the teacher gets 230 and 231 of 231), and no person has read it. Small differences between runs may be noise.",
 "Tactics have 18 to 35 test rows each. Our parse ignores case and trailing punctuation, so it can differ from the platform's exact match by a row.",
 "The platform gives no per-row answers for base students, so their per-label numbers are blank. Curve runs also train for fewer steps.", "",
 "Data: [`benchmarks.csv`](benchmarks/benchmarks.csv), [`data_quality.csv`](benchmarks/data_quality.csv), confusion files in `benchmarks/confusion/`.",
 "<!-- benchmarks:end -->"])
p = ROOT / "docs/results.md"; x = p.read_text(encoding="utf-8")
x = re.sub(r"<!-- benchmarks:start.*?benchmarks:end -->", lambda m: S, x, flags=re.S) if "<!-- benchmarks:start" in x else x.rstrip() + "\n\n" + S + "\n"
x = re.sub(r"Last updated: [^\n]*", "Last updated: 2026-11-28 23:35 (iteration 1 results as they finish: see Benchmarks at the end)", x, count=1)
x = x.replace("Iteration 1 is training on Dataset", "Iteration 1 trained on Dataset")
x = x.replace("Training $0.38.\n**Total about $3.07.**", "Training $0.38,\nbenchmark trainings $0.43, teacher on the challenge set $0.43. **Total about $3.93.**")
p.write_text(x, encoding="utf-8", newline="\n")
print("waiting:", waiting or "none")
