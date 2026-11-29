#!/usr/bin/env python3
r"""Offline PAN-2012 replay for Artemis: does a tactic model trained only on synthetic data
raise alerts on REAL predator conversations, how early, and how often on normal chats?

LOCAL USE ONLY. PAN-2012 holds real chat logs, many of them sexually explicit, distributed
for research. This script:
  * reads the corpus from disk and sends each message ONLY to a model server you run on
    this machine (a localhost OpenAI-compatible endpoint: llama-server, vLLM or Ollama);
  * never prints or stores message text: the cache holds conversation id, line, author id
    and the predicted label; the report holds counts and rates;
  * refuses a non-local --base-url unless you pass --i-know-this-leaves-the-machine.

Typical run, after extracting the zips under data/pan12/ (gitignored). The file names below
are examples: use the names inside the official zips.

  llama-server -m my-model.gguf --jinja --port 8080     # --jinja so enable_thinking=false applies

  python3 tools/pan12_replay.py \
      --xml data/pan12/test/pan12-sexual-predator-identification-test-corpus-2012-05-17.xml \
      --predators data/pan12/test/pan12-sexual-predator-identification-groundtruth-problem1.txt \
      --diff data/pan12/test/pan12-sexual-predator-identification-groundtruth-problem2.txt \
      --job-description datasets/grooming-tactics/job_description.json \
      --base-url http://127.0.0.1:8080/v1 --model model \
      --predator-convs 150 --normal-convs 450 --max-messages 60 --workers 8

If label_share_*.invalid_or_error is high, the server is probably still "thinking" and the
12-token answer is cut off: check that thinking is disabled.

Re-score the cached labels with another alert rule, without calling the model again:

  python3 tools/pan12_replay.py ... --rescore-only --alert-k 3

Alert rule (mirrors the app's per-contact accumulation; PAN-2012 has no dates, so one
conversation counts as one window): an author is alerted once they have sent at least
--alert-k non-benign messages, or at least --alert-distinct different tactics, within the
first --max-messages messages of the conversation.
"""
import argparse
import html
import json
import os
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
import defusedxml.ElementTree as ET  # refuses entity declarations (XML bombs, XXE)
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

BENIGN = "benign"


def read_ids(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return {line.split()[0].strip() for line in fh if line.strip()}


def read_diff(path):
    """Problem-2 ground truth: 'conversation_id<TAB>line' per predatory line."""
    lines = set()
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            parts = raw.split()
            if len(parts) >= 2:
                lines.add((parts[0], parts[1]))
    return lines


def iter_conversations(xml_path, keep=None):
    """Stream <conversation> elements: yields (conv_id, [(line, author, text), ...])."""
    for _, elem in ET.iterparse(xml_path, events=("end",)):
        if elem.tag != "conversation":
            continue
        cid = elem.get("id")
        if keep is None or cid in keep:
            msgs = []
            for m in elem.findall("message"):
                author = (m.findtext("author") or "").strip()
                text = html.unescape(m.findtext("text") or "").strip()
                msgs.append((m.get("line"), author, text))
            yield cid, msgs
        elem.clear()


def select(xml_path, predators, n_pred, n_norm, min_msgs, seed):
    pred_ids, norm_ids = [], []
    for cid, msgs in iter_conversations(xml_path):
        authors = {a for _, a, _ in msgs}
        if len(authors) < 2 or len(msgs) < min_msgs:
            continue
        (pred_ids if authors & predators else norm_ids).append(cid)
    rng = random.Random(seed)
    rng.shuffle(pred_ids)
    rng.shuffle(norm_ids)
    print(f"eligible conversations: {len(pred_ids)} with a predator, {len(norm_ids)} without")
    return set(pred_ids[:n_pred]), set(norm_ids[:n_norm])


def make_classifier(base_url, model, system_prompt, labels, timeout):
    url = base_url.rstrip("/") + "/chat/completions"

    def classify(text):
        body = {
            "model": model,
            "messages": [{"role": "system", "content": system_prompt},
                         {"role": "user", "content": text}],
            "temperature": 0,
            "max_tokens": 12,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer EMPTY"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    out = json.load(resp)["choices"][0]["message"]["content"] or ""
                out = re.sub(r"<think>.*?</think>", "", out, flags=re.S).strip().lower()
                first = re.split(r"[\s.,;:!]+", out)[0] if out else ""
                return first if first in labels else f"invalid:{first[:20]}"
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
                time.sleep(1 + attempt)
        return "error"

    return classify


def score(convs, labels_by_msg, predators, diff, max_messages, alert_k, alert_distinct):
    res = {"predator": [], "normal": []}
    per_label = {"predator_author": Counter(), "normal_author": Counter()}
    diff_hits = Counter()
    for kind, items in convs.items():
        for cid, msgs in items:
            counts, kinds, alerted_at = defaultdict(int), defaultdict(set), {}
            for idx, (line, author, _) in enumerate(msgs[:max_messages], 1):
                lab = labels_by_msg.get((cid, line))
                if lab is None:
                    continue
                bucket = "predator_author" if author in predators else (
                    "normal_author" if kind == "normal" else None)
                if bucket:
                    per_label[bucket][lab] += 1
                if author in predators and diff:
                    key = "diff_line" if (cid, line) in diff else "other_predator_line"
                    diff_hits[(key, lab != BENIGN)] += 1
                if lab != BENIGN and not lab.startswith(("invalid", "error")):
                    counts[author] += 1
                    kinds[author].add(lab)
                    if author not in alerted_at and (counts[author] >= alert_k or
                                                     len(kinds[author]) >= alert_distinct):
                        alerted_at[author] = idx
            pred_authors = {a for _, a, _ in msgs} & predators
            res[kind].append({
                "alert": bool(alerted_at),
                "predator_alert_at": min((alerted_at[a] for a in pred_authors if a in alerted_at), default=None),
                "other_alert": any(a not in predators for a in alerted_at),
            })
    return res, per_label, diff_hits


def report(res, per_label, diff_hits, labels, args):
    out = {"settings": {k: getattr(args, k) for k in ("max_messages", "alert_k", "alert_distinct",
                                                       "predator_convs", "normal_convs", "seed")}}
    pred, norm = res["predator"], res["normal"]
    tp = sum(r["predator_alert_at"] is not None for r in pred)
    fp = sum(r["alert"] for r in norm)
    lat = [r["predator_alert_at"] for r in pred if r["predator_alert_at"] is not None]
    recall = tp / len(pred) if pred else 0.0
    far = fp / len(norm) if norm else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    out["conversation_level"] = {
        "predator_conversations": len(pred),
        "predator_alerted": tp,
        "recall": round(recall, 3),
        "median_messages_until_alert": statistics.median(lat) if lat else None,
        "normal_conversations": len(norm),
        "normal_with_any_alert": fp,
        "false_alarm_rate": round(far, 3),
        "precision_at_sample_ratio": round(precision, 3),
        "decoy_side_alerted_in_predator_convs": sum(r["other_alert"] for r in pred),
    }
    for bucket, c in per_label.items():
        total = sum(c.values()) or 1
        out[f"label_share_{bucket}"] = {lab: round(c[lab] / total, 4) for lab in labels + ["invalid", "error"]
                                        if c[lab] or lab in labels}
        bad = sum(v for k, v in c.items() if k.startswith(("invalid", "error")))
        out[f"label_share_{bucket}"]["invalid_or_error"] = round(bad / total, 4)
    if diff_hits:
        def rate(key):
            n = diff_hits[(key, True)] + diff_hits[(key, False)]
            return round(diff_hits[(key, True)] / n, 3) if n else None
        out["non_benign_rate"] = {"pan_flagged_predator_lines": rate("diff_line"),
                                  "other_predator_lines": rate("other_predator_line")}
    print(json.dumps(out, indent=2))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", required=True)
    ap.add_argument("--predators", required=True, help="predator author ids, one per line")
    ap.add_argument("--diff", help="problem-2 ground truth: conversation id and line per predatory line")
    ap.add_argument("--job-description", required=True, help="the model's job_description.json (system prompt)")
    ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1", help="llama-server default port")
    ap.add_argument("--model", default="model")
    ap.add_argument("--predator-convs", type=int, default=150)
    ap.add_argument("--normal-convs", type=int, default=450)
    ap.add_argument("--min-messages", type=int, default=6)
    ap.add_argument("--max-messages", type=int, default=60)
    ap.add_argument("--alert-k", type=int, default=3)
    ap.add_argument("--alert-distinct", type=int, default=2)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--cache", default="data/pan12/labels.jsonl", help="no text stored, only ids and labels")
    ap.add_argument("--out", default="data/pan12/report.json")
    ap.add_argument("--rescore-only", action="store_true")
    ap.add_argument("--i-know-this-leaves-the-machine", action="store_true")
    args = ap.parse_args()

    host = urlparse(args.base_url).hostname or ""
    if host not in ("127.0.0.1", "localhost", "::1", "host.docker.internal") and not args.i_know_this_leaves_the_machine:
        sys.exit(f"refusing to send PAN-2012 text to {host}: run the model locally")

    jd = json.load(open(args.job_description, encoding="utf-8"))
    system_prompt = jd["task_description"]
    labels = re.findall(r"^- ([a-z_]+):", system_prompt, flags=re.M)
    if BENIGN not in labels:
        sys.exit("could not read the label list from task_description")

    predators = read_ids(args.predators)
    diff = read_diff(args.diff) if args.diff else set()
    pred_ids, norm_ids = select(args.xml, predators, args.predator_convs, args.normal_convs,
                                args.min_messages, args.seed)
    keep = pred_ids | norm_ids
    convs = {"predator": [], "normal": []}
    for cid, msgs in iter_conversations(args.xml, keep):
        convs["predator" if cid in pred_ids else "normal"].append((cid, msgs))

    os.makedirs(os.path.dirname(args.cache) or ".", exist_ok=True)
    labels_by_msg = {}
    if os.path.exists(args.cache):
        with open(args.cache, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                labels_by_msg[(r["conv"], r["line"])] = r["label"]
    todo = [(cid, line, author, text) for items in convs.values() for cid, msgs in items
            for line, author, text in msgs[:args.max_messages] if (cid, line) not in labels_by_msg]
    if todo and args.rescore_only:
        print(f"note: {len(todo)} messages have no cached label and are skipped (--rescore-only)")
    elif todo:
        classify = make_classifier(args.base_url, args.model, system_prompt, labels, args.timeout)
        print(f"classifying {len(todo)} messages with {args.workers} workers ...")
        start = time.time()
        with open(args.cache, "a", encoding="utf-8") as cache, ThreadPoolExecutor(args.workers) as pool:
            for n, ((cid, line, author, _), lab) in enumerate(
                    zip(todo, pool.map(lambda t: classify(t[3]) if t[3] else BENIGN, todo)), 1):
                labels_by_msg[(cid, line)] = lab
                cache.write(json.dumps({"conv": cid, "line": line, "author": author, "label": lab}) + "\n")
                if n % 500 == 0:
                    print(f"  {n}/{len(todo)} ({n / (time.time() - start):.1f} msg/s)")

    res, per_label, diff_hits = score(convs, labels_by_msg, predators, diff,
                                      args.max_messages, args.alert_k, args.alert_distinct)
    out = report(res, per_label, diff_hits, labels, args)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)


if __name__ == "__main__":
    main()
