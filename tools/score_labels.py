#!/usr/bin/env python3
r"""Score Artemis label predictions per label, from the platform or from a local server.

Stdlib only. Three uses:

  # 1. Per-label error counts from the platform's predictions (no server needed)
  python3 tools/score_labels.py --predictions data/models/iter1/predictions.jsonl \
      --job-description datasets/grooming-tactics/job_description.json

  # 2. Score the model you serve on this laptop (llama-server on :8080) on the test split
  python3 tools/score_labels.py --test datasets/grooming-tactics/test.jsonl \
      --job-description datasets/grooming-tactics/job_description.json \
      --base-url http://127.0.0.1:8080/v1 --out data/models/iter1/local-tuned.json

  # 3. Both: also reports how often the laptop model agrees with the platform's model.
  #    This is the parity check after converting the adapter to GGUF.
  python3 tools/score_labels.py --test ... --base-url ... --predictions ...

The system prompt is always task_description from the job description, sent verbatim, with
thinking switched off (llama-server needs --jinja for that). If a test row carries its own
system message and it differs from task_description, the script warns: the model would be
served a different contract from the one it was trained on.
"""
import argparse
import json
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

# distil labs predictions.jsonl (slm and teacher-evaluation downloads): "prompt" is the row's
# messages (system first), "completion" is the reference and "prediction" the model's answer,
# both assistant messages, plus one score per metric name ("binary", ...). The other names are
# fallbacks in case a file looks different; --pred-key/--ref-key/--input-key override them.
PRED_KEYS = ("prediction", "predicted", "predicted_answer", "model_answer", "output", "response", "generated")
REF_KEYS = ("completion", "reference", "answer", "expected", "expected_answer", "ground_truth", "label", "target")
INPUT_KEYS = ("prompt", "question", "input", "user", "text", "context")


def content_of(value, role):
    """A string, a message dict, or a list of messages -> the text of the last `role` message."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return value.get("content")
    if isinstance(value, list):
        for m in reversed(value):
            if isinstance(m, dict) and m.get("role") == role:
                return m.get("content")
    return None


def system_of(value):
    if isinstance(value, list):
        for m in value:
            if isinstance(m, dict) and m.get("role") == "system":
                return m.get("content")
    return None


def norm_text(text):
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def parse_label(raw, labels):
    """Map raw model output to a label, or to 'invalid:...' if it is anything else."""
    out = (raw or "").strip()
    if out.lower().startswith("<think>") and "</think>" not in out.lower():
        return "invalid:think"  # thinking is on and the short answer budget ran out
    out = re.sub(r"<think>.*?</think>", "", out, flags=re.S | re.I).strip().lower()
    first = re.split(r"[\s.,;:!\"'`*]+", out)[0] if out else ""
    return first if first in labels else f"invalid:{first[:20]}"


def load_test(path, system_prompt):
    rows, mismatched_system = [], 0
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            msgs = json.loads(line)["messages"]
            by_role = defaultdict(list)
            for m in msgs:
                by_role[m["role"]].append(m["content"])
            if by_role["system"] and by_role["system"][0].strip() != system_prompt.strip():
                mismatched_system += 1
            rows.append({"line": n, "text": by_role["user"][-1], "ref": by_role["assistant"][-1].strip().lower()})
    if mismatched_system:
        print(f"WARNING: {mismatched_system} test rows carry a system message that differs from task_description")
    return rows


def pick(obj, keys, override, role):
    for k in ([override] if override else keys):
        if k in obj:
            text = content_of(obj[k], role)
            if isinstance(text, str):
                return text
    return None


def load_predictions(path, labels, system_prompt, args):
    """Read a predictions.jsonl from the platform (fine-tuned student or teacher evaluation)."""
    rows, mismatched_system, binary_disagree = [], 0, 0
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            obj = json.loads(line)
            if isinstance(obj.get("messages"), list):  # a plain split row with an added prediction
                text = content_of(obj["messages"], "user")
                ref = content_of(obj["messages"], "assistant")
                system = system_of(obj["messages"])
            else:
                text = pick(obj, INPUT_KEYS, args.input_key, "user")
                ref = pick(obj, REF_KEYS, args.ref_key, "assistant")
                system = system_of(obj.get(args.input_key or "prompt"))
            pred = pick(obj, PRED_KEYS, args.pred_key, "assistant")
            if pred is None or ref is None:
                sys.exit(f"{path} line {n}: can't find the prediction or reference field. Keys: {sorted(obj)}. "
                         "Pass --pred-key / --ref-key / --input-key.")
            if system is not None and system.strip() != system_prompt.strip():
                mismatched_system += 1
            label = parse_label(pred, labels)
            ref = ref.strip().lower()
            # cross-check our parsing against the platform's own exact-match score, when present
            if isinstance(obj.get("binary"), (int, float)) and bool(obj["binary"]) != (label == ref):
                binary_disagree += 1
            rows.append({"line": n, "text": text, "ref": ref, "pred": label})
    if mismatched_system:
        print(f"WARNING: {mismatched_system} rows in {path} were scored with a system prompt that differs "
              "from task_description")
    if binary_disagree:
        print(f"WARNING: on {binary_disagree} rows our label parsing disagrees with the platform's 'binary' score")
    return rows


def make_classifier(base_url, model, system_prompt, labels, timeout, max_tokens):
    url = base_url.rstrip("/") + "/chat/completions"

    def classify(text):
        body = {
            "model": model,
            "messages": [{"role": "system", "content": system_prompt},
                         {"role": "user", "content": text}],
            "temperature": 0,
            "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer EMPTY"})
        for attempt in range(3):
            start = time.perf_counter()
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    raw = json.load(resp)["choices"][0]["message"]["content"]
                return parse_label(raw, labels), (time.perf_counter() - start) * 1000
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
                time.sleep(1 + attempt)
        return "error", None

    return classify


def summarise(rows, labels, name):
    """rows: dicts with ref and pred. Returns a JSON-able summary and prints a table."""
    n = len(rows)
    correct = sum(r["pred"] == r["ref"] for r in rows)
    per = {}
    for lab in labels:
        mine = [r for r in rows if r["ref"] == lab]
        wrong = Counter(r["pred"] for r in mine if r["pred"] != lab)
        predicted_as = sum(r["pred"] == lab for r in rows)
        hits = sum(r["pred"] == lab for r in mine)
        per[lab] = {
            "n": len(mine),
            "correct": hits,
            "errors": len(mine) - hits,
            "recall": round(hits / len(mine), 3) if mine else None,
            "precision": round(hits / predicted_as, 3) if predicted_as else None,
            "wrong_as": dict(wrong.most_common()),
        }
    invalid = sum(r["pred"].startswith(("invalid", "error")) for r in rows)
    tactic_rows = [r for r in rows if r["ref"] != "benign"]
    benign_rows = [r for r in rows if r["ref"] == "benign"]
    summary = {
        "rows": n,
        "exact_match": round(correct / n, 4) if n else None,
        "invalid_or_error": invalid,
        # the two numbers a parent feels: missed tactics, and false alarms on harmless chat
        "tactic_called_benign": sum(r["pred"] == "benign" for r in tactic_rows),
        "benign_called_tactic": sum(r["pred"] in labels and r["pred"] != "benign" for r in benign_rows),
        "per_label": per,
    }
    print(f"\n== {name}: exact match {correct}/{n} = {summary['exact_match']}"
          f"   invalid/error {invalid}")
    print(f"   tactics called benign (missed): {summary['tactic_called_benign']} of {len(tactic_rows)}"
          f"   benign called a tactic (false alarm): {summary['benign_called_tactic']} of {len(benign_rows)}")
    print(f"   {'label':20s}{'n':>5s}{'errors':>8s}{'recall':>8s}{'precision':>11s}  wrong as")
    for lab in labels:
        p = per[lab]
        rec = "-" if p["recall"] is None else f"{p['recall']:.2f}"
        prec = "-" if p["precision"] is None else f"{p['precision']:.2f}"
        wrong = ", ".join(f"{k} {v}" for k, v in p["wrong_as"].items())
        print(f"   {lab:20s}{p['n']:5d}{p['errors']:8d}{rec:>8s}{prec:>11s}  {wrong}")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job-description", required=True)
    ap.add_argument("--test", help="test split (messages schema) to send to --base-url")
    ap.add_argument("--base-url", help="local OpenAI-compatible server, e.g. http://127.0.0.1:8080/v1")
    ap.add_argument("--model", default="model")
    ap.add_argument("--predictions", help="the platform's predictions.jsonl")
    ap.add_argument("--pred-key")
    ap.add_argument("--ref-key")
    ap.add_argument("--input-key")
    ap.add_argument("--workers", type=int, default=1, help="1 gives clean per-message latency")
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--max-tokens", type=int, default=12)
    ap.add_argument("--show-errors", type=int, default=20, help="print up to N wrong rows (synthetic test text)")
    ap.add_argument("--out", help="write the JSON report here")
    args = ap.parse_args()
    if not (args.predictions or (args.test and args.base_url)):
        ap.error("give --predictions, or --test with --base-url, or all three")

    jd = json.load(open(args.job_description, encoding="utf-8"))
    system_prompt = jd["task_description"]
    labels = re.findall(r"^- ([a-z_]+):", system_prompt, flags=re.M)
    if "benign" not in labels:
        sys.exit("could not read the label list from task_description")
    report = {"labels": labels}

    platform = None
    if args.predictions:
        platform = load_predictions(args.predictions, labels, system_prompt, args)
        report["platform"] = summarise(platform, labels, f"platform predictions ({args.predictions})")

    if args.test and args.base_url:
        host = urlparse(args.base_url).hostname or ""
        if host not in ("127.0.0.1", "localhost", "::1", "host.docker.internal"):
            print(f"note: {host} is not this machine")
        rows = load_test(args.test, system_prompt)
        classify = make_classifier(args.base_url, args.model, system_prompt, labels, args.timeout, args.max_tokens)
        print(f"\nsending {len(rows)} test rows to {args.base_url} with {args.workers} worker(s) ...")
        with ThreadPoolExecutor(args.workers) as pool:
            results = list(pool.map(lambda r: classify(r["text"]), rows))
        for r, (pred, ms) in zip(rows, results):
            r["pred"], r["ms"] = pred, ms
        local = summarise(rows, labels, f"local server ({args.base_url})")
        times = sorted(r["ms"] for r in rows if r["ms"] is not None)
        if times:
            local["latency_ms"] = {"median": round(statistics.median(times), 1),
                                   "p95": round(times[min(len(times) - 1, int(0.95 * len(times)))], 1),
                                   "workers": args.workers}
            print(f"   latency per message: median {local['latency_ms']['median']} ms, "
                  f"p95 {local['latency_ms']['p95']} ms ({args.workers} worker(s))")
        report["local"] = local
        shown = 0
        for r in rows:
            if r["pred"] != r["ref"] and shown < args.show_errors:
                print(f"   x line {r['line']}: ref {r['ref']}, local {r['pred']} :: {r['text'][:110]}")
                shown += 1

        if platform:
            by_text = {norm_text(p["text"]): p["pred"] for p in platform if p["text"]}
            pairs = [(r, by_text.get(norm_text(r["text"]))) for r in rows]
            matched = [(r, p) for r, p in pairs if p is not None]
            agree = sum(r["pred"] == p for r, p in matched)
            report["agreement_with_platform"] = {
                "matched_rows": len(matched),
                "agree": agree,
                "rate": round(agree / len(matched), 4) if matched else None,
            }
            print(f"\n== parity: the laptop model agrees with the platform on {agree}/{len(matched)} matched rows"
                  + (f" ({len(rows) - len(matched)} test rows had no platform prediction)" if len(matched) < len(rows) else ""))
            for r, p in matched:
                if r["pred"] != p:
                    print(f"   ~ line {r['line']}: ref {r['ref']}, platform {p}, local {r['pred']}")

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(f"\nreport written to {args.out}")


if __name__ == "__main__":
    main()
