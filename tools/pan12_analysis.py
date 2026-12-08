#!/usr/bin/env python3
r"""Where do the PAN-2012 false alarms come from? Per-tactic analysis of the cached replay labels.

Reads only the label cache that tools/pan12_replay.py wrote (conversation id, line, author id,
predicted label: no text) and PAN's list of predator author ids. It never opens the corpus XML.
Writes counts and rates only, safe to commit: docs/pan2012-analysis.json.

    python tools/pan12_analysis.py \
        --cache data/pan12/labels-08b.jsonl \
        --predators ..\pan12\test\pan12-sexual-predator-identification-groundtruth-problem1.txt

Everything here is diagnostic. The alert rule was fixed before the replay; the ablation and
the rule table below show where errors come from, and are NOT used to pick a new rule: tuning
on these 180 conversations would make them a training set and the replay would stop being a
fair check. A new rule needs new, separately held-out real data.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from artemis.labels import BENIGN, TACTICS  # noqa: E402
from evals.metrics import wilson  # noqa: E402

MAX_MESSAGES, ALERT_K, ALERT_DISTINCT = 40, 3, 2  # the replay's settings, fixed before it ran


def load(cache: Path, predators_file: Path):
    predators = {l.split()[0] for l in predators_file.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()}
    convs = defaultdict(list)
    for line in cache.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        convs[r["conv"]].append((int(r["line"]), r["author"], r["label"]))
    for msgs in convs.values():
        msgs.sort()
    kind = {cid: "predator" if {a for _, a, _ in msgs} & predators else "normal" for cid, msgs in convs.items()}
    return convs, kind, predators


def is_flag(label: str, ignore=frozenset()) -> bool:
    return label in TACTICS and label not in ignore


def alerts(msgs, k=ALERT_K, distinct=ALERT_DISTINCT, ignore=frozenset()):
    """{author: (message index of the alert, Counter of tactics that author was flagged for)}."""
    counts, kinds, out = Counter(), defaultdict(Counter), {}
    for idx, (_, author, lab) in enumerate(msgs[:MAX_MESSAGES], 1):
        if not is_flag(lab, ignore):
            continue
        counts[author] += 1
        kinds[author][lab] += 1
        if author not in out and (counts[author] >= k or len(kinds[author]) >= distinct):
            out[author] = idx
    return {a: (i, kinds[a]) for a, i in out.items()}


def headline(convs, kind, predators, **rule):
    tp = fp = 0
    for cid, msgs in convs.items():
        al = alerts(msgs, **rule)
        if kind[cid] == "predator":
            tp += any(a in predators for a in al)
        else:
            fp += bool(al)
    n_pred = sum(v == "predator" for v in kind.values())
    return {"predator_alerted": tp, "predator_conversations": n_pred,
            "normal_alerted": fp, "normal_conversations": len(kind) - n_pred}


def analyse(convs, kind, predators) -> dict:
    out = {"settings": {"max_messages": MAX_MESSAGES, "alert_k": ALERT_K, "alert_distinct": ALERT_DISTINCT},
           "headline": headline(convs, kind, predators)}

    # 1. Message level: how often each tactic is predicted, by who wrote the message
    groups = {"normal_conversations": Counter(), "predator_messages": Counter(), "other_side_in_predator_conversations": Counter()}
    for cid, msgs in convs.items():
        for _, author, lab in msgs[:MAX_MESSAGES]:
            g = "normal_conversations" if kind[cid] == "normal" else (
                "predator_messages" if author in predators else "other_side_in_predator_conversations")
            groups[g][lab if lab in TACTICS or lab == BENIGN else "invalid"] += 1
    per_1k = {}
    for g, c in groups.items():
        n = sum(c.values())
        per_1k[g] = {"messages": n, **{t: round(1000 * c[t] / n, 1) for t in TACTICS}}
    out["flags_per_1000_messages"] = per_1k
    out["lift_predator_vs_normal"] = {t: (round(per_1k["predator_messages"][t] / per_1k["normal_conversations"][t], 2)
                                          if per_1k["normal_conversations"][t] else None) for t in TACTICS}

    # 2. Conversation level: in how many conversations does each tactic show up at all
    seen = {"normal": Counter(), "predator_by_predator": Counter()}
    for cid, msgs in convs.items():
        if kind[cid] == "normal":
            seen["normal"].update({lab for _, _, lab in msgs[:MAX_MESSAGES] if lab in TACTICS})
        else:
            seen["predator_by_predator"].update({lab for _, a, lab in msgs[:MAX_MESSAGES] if lab in TACTICS and a in predators})
    out["conversations_with_tactic"] = {k: dict(sorted(v.items())) for k, v in seen.items()}

    # 3. What the false alerts are made of: tactics behind each alerted author in normal conversations
    drivers = Counter()
    for cid, msgs in convs.items():
        if kind[cid] != "normal":
            continue
        for _, tactics in alerts(msgs).values():
            drivers.update(set(tactics))
    out["false_alerts_involving_tactic"] = dict(drivers.most_common())

    # 4. Leave one tactic out (diagnostic only): alerts left if that tactic were never counted
    out["ablation_drop_one_tactic"] = {t: headline(convs, kind, predators, ignore=frozenset({t})) for t in TACTICS}

    # 5. The rule's trade-off on these conversations (diagnostic only, not a selection)
    out["rule_table"] = [{"alert_k": k, "alert_distinct": d, **headline(convs, kind, predators, k=k, distinct=d)}
                         for k in (2, 3, 4, 5, 6) for d in (2, 3, 99)]
    for row in out["rule_table"]:
        lo, hi = wilson(row["normal_alerted"], row["normal_conversations"])
        row["normal_alert_rate_wilson95"] = [round(lo, 3), round(hi, 3)]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", default="data/pan12/labels-08b.jsonl")
    ap.add_argument("--predators", required=True)
    ap.add_argument("--out", default="docs/pan2012-analysis.json")
    a = ap.parse_args()
    convs, kind, predators = load(Path(a.cache), Path(a.predators))
    res = analyse(convs, kind, predators)
    h = res["headline"]
    if (h["predator_alerted"], h["normal_alerted"]) != (38, 63):
        sys.exit(f"does not reproduce the replay (38/60, 63/120): {h}")
    res["source"] = {"model": "qwen3.5-0.8b-tuned (iteration 1, Q8_0)", "corpus": "PAN-2012 test, 60 predator + 120 normal conversations, seed 7",
                     "replay": "docs/results.md, PAN-2012 offline replay", "text": "none: ids and labels only"}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_bytes((json.dumps(res, indent=1) + "\n").encode("utf-8"))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
