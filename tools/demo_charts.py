#!/usr/bin/env python3
"""Charts for the video, from the saved laptop runs and docs/benchmarks/benchmarks.json. Needs matplotlib."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = Path(__file__).resolve().parent.parent
L = R / "datasets/grooming-tactics/runs/laptop"
OUT = R / "docs/demo"
BG, INK, MUT = "#fcfcfb", "#0b0b0b", "#52514e"
C = {"base": "#eb6834", "tuned": "#2a78d6", "teacher": "#4a3aa7"}
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "font.size": 14, "text.color": INK, "axes.labelcolor": MUT, "xtick.color": INK,
                     "ytick.color": MUT, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c9c8c2"})
def acc(name):
    o = [json.loads(l) for l in (L / name / "predictions.jsonl").read_text(encoding="utf-8").splitlines()]
    return sum(x["prediction"]["content"].strip() == x["completion"]["content"].strip() for x in o), len(o)
B = json.loads((R / "docs/benchmarks/benchmarks.json").read_text(encoding="utf-8"))
T = {s: [(b["correct"], b["n"]) for b in B if b["stage"] == "teacher" and b["eval_set"] == s][0] for s in ("test-231", "challenge")}
fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.6), sharey=True)
for ax, s, key, title in ((axes[0], "test", "test-231", "Test set: 231 easy synthetic messages"), (axes[1], "challenge", "challenge", "Challenge set: 72 hard messages")):
    bars = [("0.6B\nbase", "base", acc(f"Qwen3-0.6B-base-{s}")), ("0.6B\ntuned", "tuned", acc(f"Qwen3-0.6B-tuned-{s}")),
            ("0.8B\nbase", "base", acc(f"Qwen3.5-0.8B-base-{s}")), ("0.8B\ntuned", "tuned", acc(f"Qwen3.5-0.8B-tuned-{s}")), ("GLM 5.3\nteacher", "teacher", T[key])]
    for i, (_, c, (k, n)) in enumerate(bars):
        ax.bar(i, 100 * k / n, 0.6, color=C[c])
        ax.text(i, 100 * k / n + 1.5, f"{100 * k / n:.1f}%" if k < n and 100 * k / n >= 99.5 else f"{100 * k / n:.0f}%", ha="center", fontsize=15, weight="bold")
        ax.text(i, 3, f"{k}/{n}", ha="center", fontsize=11, color="white")
    ax.set_xticks(range(5), [b[0] for b in bars], fontsize=12)
    ax.set_title(title, loc="left", fontsize=14, pad=14)
    ax.set_ylim(0, 110)
    ax.set_yticks(range(0, 101, 25))
    ax.grid(axis="y", color="#e6e5df", lw=.8)
    ax.set_axisbelow(True)
axes[0].set_ylabel("Exact match, %")
fig.text(0.01, 0.01, "Students: Q8_0 on a laptop CPU. Teacher: distil labs platform. Synthetic messages, not real chats; not yet read by people.", fontsize=10, color=MUT)
fig.tight_layout(rect=(0, .04, 1, 1))
fig.savefig(OUT / "base_tuned_teacher.png", dpi=150)
pts = sorted([(int(b["run"].split("-")[1]), 100 * b["correct"] / b["n"]) for b in B if b["stage"] == "tuned" and b["model"] == "Qwen3-0.6B" and b["run"].split("-")[0] in ("curve", "main")])
base = next(100 * b["correct"] / b["n"] for b in B if b["stage"] == "base" and b["model"] == "Qwen3-0.6B")
fig, ax = plt.subplots(figsize=(12.8, 5.6))
P = [(0, base)] + pts
ax.plot(*zip(*P), color=C["tuned"], lw=2.5, marker="o", ms=10, mec=BG, mew=2)
for x, y in P:
    ax.annotate(f"{y:.0f}%", (x, y), textcoords="offset points", xytext=(0, 12) if x else (14, -16), ha="center" if x else "left", weight="bold")
ax.set_xlim(-60, 1600)
ax.set_ylim(0, 108)
ax.set_xlabel("Synthetic training messages (Qwen3-0.6B; 0 = stock model)")
ax.set_ylabel("Exact match on 231 test messages, %")
ax.grid(axis="y", color="#e6e5df", lw=.8)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(OUT / "learning_curve.png", dpi=150)
