#!/usr/bin/env python3
"""Rebuild docs/benchmarks/ from the run folders. Needs matplotlib for the charts (--no-charts skips them).

Reads datasets/grooming-tactics/runs/benchmarks-manifest.json (which runs exist, ids, prices, hand-read checks)
and each run's rows or predictions. Computes everything it can; what the platform doesn't provide stays blank.
Intervals are 95% Wilson intervals. Macro F1 is the plain mean over the 7 labels.
"""
import argparse, collections, csv, json, math, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "datasets/grooming-tactics/runs"
OUT = ROOT / "docs/benchmarks"
sys.path.insert(0, str(ROOT / "tools"))
import qa_rows  # noqa: E402
from score_labels import parse_label  # noqa: E402

LABELS = qa_rows.labels_from(qa_rows.JOB_DESCRIPTION)


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - h) / d), min(1.0, (c + h) / d)


def text(v):
    return v if isinstance(v, str) else v["content"] if isinstance(v, dict) else v[-1]["content"]


def score(path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        o = json.loads(line)
        rows.append((text(o["completion"]).strip().lower(), parse_label(text(o["prediction"]), LABELS)))
    n, ok = len(rows), sum(r == p for r, p in rows)
    ben = [p for r, p in rows if r == "benign"]
    tac = [p for r, p in rows if r != "benign"]
    per, f1s = {}, []
    for lab in LABELS:
        tp = sum(r == p == lab for r, p in rows)
        pred, ref = sum(p == lab for _, p in rows), sum(r == lab for r, _ in rows)
        pr, rc = tp / pred if pred else 0.0, tp / ref if ref else 0.0
        f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
        f1s.append(f1)
        per.update({f"{lab}_n": ref, f"{lab}_p": round(pr, 4), f"{lab}_r": round(rc, 4), f"{lab}_f1": round(f1, 4)})
    lo, hi = wilson(ok, n)
    res = {"n": n, "correct": ok, "accuracy": round(ok / n, 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4),
           "macro_f1": round(sum(f1s) / len(f1s), 4),
           "false_alarms": sum(p != "benign" and p in LABELS for p in ben), "benign_n": len(ben),
           "missed_tactics": sum(p == "benign" for p in tac), "tactic_n": len(tac),
           "invalid": sum(p not in LABELS for _, p in rows)}
    res["false_alarm_rate"] = round(res["false_alarms"] / len(ben), 4)
    res["tactic_miss_rate"] = round(res["missed_tactics"] / len(tac), 4)
    return {**res, **per}, collections.Counter(rows)


def quality(m):
    f = RUNS / m["run"] / "rows.jsonl"
    R = [json.loads(l)["messages"] for l in f.read_text(encoding="utf-8").splitlines()]
    T = [(x[-2]["content"], x[-1]["content"]) for x in R]
    by = {l: [t for t, a in T if a == l] for l in LABELS}
    q = lambda l: sum("?" in t for t in by[l])
    grams = collections.defaultdict(set)
    for i, (t, a) in enumerate(T):
        w = re.findall(r"[a-z0-9']+", t.lower().replace("’", "'"))
        for j in range(len(w) - 3):
            grams[(a, " ".join(w[j:j + 4]))].add(i)
    against = "runs/test-full-1/rows.jsonl" if m["kind"] == "train" else "train.jsonl"
    o = subprocess.run([sys.executable, "-X", "utf8", "tools/qa_rows.py", str(f), "--against",
                        f"datasets/grooming-tactics/{against}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
    num = lambda rx: int((re.search(rx, o) or [0, 0])[1])
    return {"run": m["run"], "kind": m["kind"], "dataset_id": m["dataset_id"], "rows": len(T), "requested": m["requested"],
            **{f"n_{l}": len(by[l]) for l in LABELS},
            "wrong_labels": m["wrong"], "labels_checked": m["checked"], "check_note": m["note"],
            "question_personal_info": q("personal_info"), "question_benign": q("benign"),
            "question_share_personal_info": round(q("personal_info") / len(by["personal_info"]), 4) if by["personal_info"] else "",
            "question_share_benign": round(q("benign") / len(by["benign"]), 4),
            "phrases_4word_in_3plus_rows": sum(len(v) >= 3 for v in grams.values()),
            "qa_schema": num(r"\[1\] Schema: (\d+)"), "qa_safety": num(r"\[3\] Safety screen: (\d+)"),
            "qa_meta": num(r"\[4\] Meta.*?: (\d+) row"), "qa_format": num(r"\[5\] Format: (\d+)"),
            "qa_exact_dup": num(r"\[6\] Duplicates: (\d+)"), "qa_near_dup": num(r"(\d+) near pair"),
            "qa_leaks": num(r"\[7\] Leakage.*?: (\d+) pair"), "cue_warnings": num(r"shortcut warnings: (\d+)"),
            "price_usd_dry_run": m["price"]}


def table(path, rows):
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(rows)
    path.with_suffix(".json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n")


def charts(B, Q):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "font.size": 10, "text.color": "#0b0b0b",
                         "axes.labelcolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e",
                         "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c9c8c2"})
    S = ["#2a78d6", "#eb6834", "#4a3aa7"]

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(OUT / name, dpi=200, metadata={"Software": None})
        plt.close(fig)

    A, seen = [], set()
    for b in B:  # a base model is the same in every run: show it once
        key = (b["model"], b["stage"], b["eval_set"], "" if b["stage"] == "base" else b["run"])
        if b.get("accuracy") not in ("", None) and key not in seen:
            seen.add(key)
            A.append(b)
    if A:
        fig, ax = plt.subplots(figsize=(8.5, 1.3 + 0.5 * len(A)))
        for i, b in enumerate(reversed(A)):
            c = {"teacher": S[2], "base": S[1]}.get(b["stage"], S[0])
            lo, hi = 100 * b["ci_low"], 100 * b["ci_high"]
            ax.plot([lo, hi], [i, i], color=c, lw=2)
            ax.plot(100 * b["accuracy"], i, "o", color=c, ms=8, mec="#fcfcfb", mew=2)
            ax.text(101.5, i, f"{100 * b['accuracy']:.1f}%", va="center", color="#0b0b0b")
        ax.set_yticks(range(len(A)), [f"{b['model']} {b['stage']}{'' if b['stage'] == 'base' else ', ' + b['run']}\n{b['eval_set']}, n={b['n']}" for b in reversed(A)], fontsize=8)
        ax.set_xlim(0, 112)
        ax.set_xticks(range(0, 101, 20))
        ax.set_ylim(-0.6, len(A) - 0.4)
        ax.grid(axis="x", color="#e6e5df", lw=0.8)
        ax.set_axisbelow(True)
        ax.set_xlabel("Exact match, %  (line: 95% interval)")
        used = [(s, c) for s, c in (("teacher", S[2]), ("base", S[1]), ("tuned", S[0])) if any(b["stage"] == s for b in A)]
        if len(used) > 1:
            ax.legend(handles=[plt.Line2D([], [], color=c, marker="o", lw=2, label=s) for s, c in used], frameon=False,
                      loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3)
        save(fig, "accuracy.png")
    P = [b for b in A if b["stage"] == "tuned" and b.get("meetup_f1") not in ("", None) and b["eval_set"].startswith("test") and b["run"].startswith("main")][-2:]
    if P:
        fig, ax = plt.subplots(figsize=(8.5, 3.9))
        for i, b in enumerate(P):
            for y, lab in enumerate(reversed(LABELS)):
                yy = y + (0.14 if i == 0 else -0.14)
                ax.plot(b[f"{lab}_f1"], yy, "os"[i], color=S[i], ms=8, mec="#fcfcfb", mew=1.5, label=f"{b['model']} tuned" if y == 0 else None)
        ax.set_yticks(range(len(LABELS)), [f"{l} (n={P[0][l + '_n']})" for l in reversed(LABELS)])
        low = min(b[f"{l}_f1"] for b in P for l in LABELS)
        ax.set_xlim(max(0, math.floor(low * 10) / 10 - 0.1), 1.02)
        ax.grid(axis="x", color="#e6e5df", lw=0.8)
        ax.set_axisbelow(True)
        ax.set_xlabel("F1 on the test set (axis does not start at 0)")
        ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
        save(fig, "f1_per_label.png")
    Q = [q for q in Q if q["question_share_personal_info"] != ""]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    for ax, kind, title in ((axes[0], "test", "Test data (Kimi writes)"), (axes[1], "train", "Training data (GLM writes)")):
        K = [q for q in Q if q["kind"] == kind]
        x = list(range(len(K)))
        for key, name, c, mk, dy in (("question_share_personal_info", "personal_info", S[0], "o", 8), ("question_share_benign", "benign", S[1], "s", 8)):
            y = [100 * q[key] for q in K]
            ax.plot(x, y, color=c, lw=2, marker=mk, ms=8, mec="#fcfcfb", mew=1.5, label=name)
            for i in {0, len(K) - 1}:
                ax.annotate(f"{y[i]:.0f}%", (x[i], y[i]), textcoords="offset points", xytext=(0, dy), ha="center", fontsize=9)
        ax.set_xticks(x, [q["run"].replace("test-", "").replace("train-", "") for q in K])
        ax.set_xlim(-0.4, len(K) - 0.6)
        ax.set_ylim(0, 100)
        ax.set_title(title, fontsize=10, loc="left", pad=8)
        ax.grid(axis="y", color="#e6e5df", lw=0.8)
        ax.set_axisbelow(True)
    axes[0].set_ylabel('Rows containing "?", %')
    axes[1].legend(frameon=False, loc="upper right")
    save(fig, "question_mark_cue.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-charts", action="store_true")
    a = ap.parse_args()
    M = json.loads((RUNS / "benchmarks-manifest.json").read_text(encoding="utf-8"))
    (OUT / "confusion").mkdir(parents=True, exist_ok=True)
    Q = [quality(m) for m in M["data"]]
    table(OUT / "data_quality.csv", Q)
    B = []
    for m in M["evals"]:
        r = {k: m[k] for k in ("round", "run", "date", "model", "stage", "params", "eval_set", "dataset_id", "job_id", "price_usd_dry_run")}
        if m.get("predictions"):
            s, conf = score(RUNS / m["predictions"])
            r.update(s)
            r["parse_correct"] = s["correct"]
            if m.get("platform_binary") is not None:  # headline = the platform's strict exact match; per-label = our parse
                k = round(m["platform_binary"] * s["n"])
                lo, hi = wilson(k, s["n"])
                r.update(correct=k, accuracy=round(k / s["n"], 4), ci_low=round(lo, 4), ci_high=round(hi, 4))
            with (OUT / "confusion" / f"{m['round']}_{m['run']}_{m['model']}_{m['stage']}_{m['eval_set']}.csv".replace(" ", "-")).open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh, lineterminator="\n")
                cols = LABELS + sorted({p for _, p in conf} - set(LABELS))
                w.writerow(["reference \\ predicted"] + cols)
                for ref in LABELS:
                    w.writerow([ref] + [conf[(ref, c)] for c in cols])
        else:  # only the platform's overall score exists (base students)
            k = round(m["platform_binary"] * m["n"])
            lo, hi = wilson(k, m["n"])
            r.update(n=m["n"], correct=k, accuracy=round(k / m["n"], 4), ci_low=round(lo, 4), ci_high=round(hi, 4))
        B.append(r)
    table(OUT / "benchmarks.csv", B)
    if not a.no_charts:
        charts(B, Q)
    for b in B:
        print(b["round"], b["run"], b["model"], b["stage"], b["eval_set"], f"{b['correct']}/{b['n']}", [b["ci_low"], b["ci_high"]], b.get("macro_f1", ""))


if __name__ == "__main__":
    main()
