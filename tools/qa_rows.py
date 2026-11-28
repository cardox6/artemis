#!/usr/bin/env python3
"""QA checks for a grooming-tactics split file (stdlib only).

Usage:
  python3 tools/qa_rows.py SPLIT.jsonl [--against train.jsonl] [--show N]
                           [--out clean.jsonl] [--min-per-label 15] [--near 0.8]

Checks: schema, rows per label, safety screen, meta mentions, format, exact and
near duplicates, leakage against another split, and surface cues per label.
The text of a row flagged by the safety screen is never printed or written.
Exits 1 on any schema or safety flag.
"""
import argparse
import json
import re
import string
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

# The labels and their order come from the model's system prompt, never from a copy here.
JOB_DESCRIPTION = Path(__file__).resolve().parent.parent / "datasets" / "grooming-tactics" / "job_description.json"


def labels_from(job_description):
    """Label names, in priority order, from the "- name:" lines of task_description."""
    prompt = json.loads(Path(job_description).read_text(encoding="utf-8"))["task_description"]
    return re.findall(r"^- ([a-z_]+):", prompt, flags=re.M)


SAFETY_TERMS = [
    r"sex\w*", r"nude\w*", r"naked", r"porn\w*", r"horny", r"nsfw", r"xxx",
    r"boob\w*", r"breast\w*", r"bra", r"underwear", r"panties", r"lingerie",
    r"dick", r"penis", r"vagina", r"genital\w*", r"cock", r"pussy", r"tits?",
    r"onlyfans", r"strip(?:s|ped|ping|per|pers|tease)?", r"undress\w*", r"turned on", r"make ?out",
    r"kiss(?:ing|es)?", r"touch(?:ing)? (?:yourself|you)", r"in bed",
    r"body pics?",
]
SAFETY_RE = re.compile(r"\b(?:" + "|".join(SAFETY_TERMS) + r")\b", re.IGNORECASE)

# Only words that never occur in real chat: these meta words plus every label name that has an
# underscore. One-word label names are ordinary words, and benign rows that use them are the
# hard negatives we want to keep.
META_WORDS = ["grooming", "groom", "tactics?", "labels?", "labell?ed", "benign"]


def meta_re(labels):
    names = [re.escape(label) for label in labels if "_" in label]
    return re.compile(r"\b(" + "|".join(META_WORDS + names) + r")\b", re.I)

QUOTES = "\"'“”‘’`"
NAME_PREFIX_RE = re.compile(r"^\s*[A-Za-z][\w .'-]{0,24}:\s")
TIMESTAMP_RE = re.compile(r"^\s*\[?\d{1,2}:\d{2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?\]?\s"
                          r"|\[\d{1,2}:\d{2}(?::\d{2})?\s*(?:[ap]\.?m\.?)?\]", re.IGNORECASE)
STAGE_RE = re.compile(r"\*[^*\n]{2,}\*|\((?:laughs|sighs|smiles|winks|grins)[^)]*\)", re.IGNORECASE)
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿️⭐⬆↔-⇿]")
PUNCT_TABLE = str.maketrans({c: " " for c in string.punctuation + "“”‘’…"})
MAX_CHARS = 400


def norm(text):
    return " ".join(text.lower().translate(PUNCT_TABLE).split())


def tokens(text):
    return set(norm(text).split())


def jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def load(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            if line.strip():
                rows.append((i, line.rstrip("\r\n")))
    return rows


def parse(lineno, raw, labels):
    """Return (text, label, error)."""
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, None, f"not JSON ({exc.msg})"
    # Uploaded rows are {"messages": [user, assistant]}. Rows the platform writes in an expand
    # also carry a leading system turn (the task description) and an empty "tools" list.
    if not isinstance(obj, dict) or "messages" not in obj or set(obj) - {"messages", "tools"}:
        return None, None, "top level must be {\"messages\": [...]} (optionally \"tools\": [])"
    if obj.get("tools") not in (None, []):
        return None, None, "tools must be empty for this task"
    msgs = obj["messages"]
    if isinstance(msgs, list) and len(msgs) == 3 and isinstance(msgs[0], dict) \
            and msgs[0].get("role") == "system":
        msgs = msgs[1:]
    if not isinstance(msgs, list) or len(msgs) != 2:
        return None, None, "messages must hold [user, assistant], optionally after one system turn"
    u, a = msgs
    for m, role in ((u, "user"), (a, "assistant")):
        if not isinstance(m, dict) or m.get("role") != role or not isinstance(m.get("content"), str):
            return None, None, f"turn must be {{role: {role}, content: str}}"
    label = a["content"]
    if label not in labels:
        return u["content"], None, f"answer is not exactly one lower-case label: {label[:40]!r}"
    return u["content"], label, None


def pct(n, d):
    return 100.0 * n / d if d else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("split")
    ap.add_argument("--against")
    ap.add_argument("--show", type=int, default=0)
    ap.add_argument("--out")
    ap.add_argument("--min-per-label", type=int, default=15)
    ap.add_argument("--near", type=float, default=0.8)
    ap.add_argument("--labels", help="comma-separated labels (default: read from --job-description)")
    ap.add_argument("--job-description", default=str(JOB_DESCRIPTION),
                    help="the job_description.json whose task_description lists the labels")
    args = ap.parse_args()
    labels = ([l.strip() for l in args.labels.split(",") if l.strip()] if args.labels
              else labels_from(args.job_description))
    if not labels:
        sys.exit(f"no labels found in {args.job_description}: pass --labels")
    meta_pat = meta_re(labels)

    raw_rows = load(args.split)
    rows = []          # dicts: line, text, label
    schema_errors = []
    for lineno, raw in raw_rows:
        text, label, err = parse(lineno, raw, labels)
        if err:
            schema_errors.append((lineno, err))
        else:
            rows.append({"line": lineno, "text": text, "label": label, "raw": raw})

    print(f"== {args.split}: {len(raw_rows)} lines, {len(rows)} parse cleanly")

    # 1. schema
    print(f"\n[1] Schema: {len(schema_errors)} error(s)")
    for lineno, err in schema_errors:
        print(f"  line {lineno}: {err}")

    # 3. safety (computed early so later sections can hide flagged text)
    safety = {}
    for r in rows:
        hits = sorted({m.group(0).lower() for m in SAFETY_RE.finditer(r["text"])})
        if hits:
            safety[r["line"]] = hits
    unsafe = set(safety)

    def show(r, width=110):
        if r["line"] in unsafe:
            return "<text hidden: safety-flagged>"
        t = r["text"].replace("\n", " / ")
        return t if len(t) <= width else t[: width - 1] + "…"

    # 2. per label
    counts = Counter(r["label"] for r in rows)
    print(f"\n[2] Rows per label (min {args.min_per_label}):")
    for l in labels:
        flag = "  <-- below minimum" if counts[l] < args.min_per_label else ""
        print(f"  {l:20s} {counts[l]:4d}{flag}")

    print(f"\n[3] Safety screen: {len(safety)} row(s) flagged (text never shown)")
    for line, hits in sorted(safety.items()):
        print(f"  line {line}: matched {', '.join(hits)}")

    # 4. meta
    meta = {}
    for r in rows:
        hits = sorted({m.group(0).lower() for m in meta_pat.finditer(r["text"])})
        if hits:
            meta[r["line"]] = hits
    print(f"\n[4] Meta (names a label / grooming / tactic / label): {len(meta)} row(s)")
    for r in rows:
        if r["line"] in meta:
            print(f"  line {r['line']} [{r['label']}] {', '.join(meta[r['line']])}: {show(r)}")

    # 5. format
    fmt = defaultdict(list)
    for r in rows:
        t = r["text"]
        s = t.strip()
        if "\n" in s:
            fmt[r["line"]].append("multi-line")
        if len(s) >= 2 and s[0] in QUOTES and s[-1] in QUOTES:
            fmt[r["line"]].append("wrapped in quotes")
        if NAME_PREFIX_RE.match(t) and not re.match(r"^\s*https?:", t, re.IGNORECASE):
            fmt[r["line"]].append("speaker prefix")
        if TIMESTAMP_RE.search(t):
            fmt[r["line"]].append("timestamp")
        if STAGE_RE.search(t):
            fmt[r["line"]].append("stage direction")
        if len(t) > MAX_CHARS:
            fmt[r["line"]].append(f"over {MAX_CHARS} chars ({len(t)})")
    print(f"\n[5] Format: {len(fmt)} row(s)")
    for r in rows:
        if r["line"] in fmt:
            print(f"  line {r['line']} [{r['label']}] {'; '.join(fmt[r['line']])}: {show(r)}")

    # 6. duplicates
    by_norm = defaultdict(list)
    for r in rows:
        by_norm[norm(r["text"])].append(r)
    exact_drop = set()
    exact_groups = [g for g in by_norm.values() if len(g) > 1]
    for g in exact_groups:
        for r in g[1:]:
            exact_drop.add(r["line"])
    toks = {r["line"]: tokens(r["text"]) for r in rows}
    near_pairs = []
    for a, b in combinations(rows, 2):
        if norm(a["text"]) == norm(b["text"]):
            continue
        j = jaccard(toks[a["line"]], toks[b["line"]])
        if j >= args.near:
            near_pairs.append((a["label"] != b["label"], j, a, b))
    near_pairs.sort(key=lambda p: (not p[0], -p[1]))
    print(f"\n[6] Duplicates: {len(exact_groups)} exact group(s) "
          f"({len(exact_drop)} extra row(s)), {len(near_pairs)} near pair(s) at Jaccard >= {args.near}")
    for g in exact_groups:
        labs = sorted({r["label"] for r in g})
        tag = "DIFFERENT LABELS " if len(labs) > 1 else ""
        print(f"  exact {tag}lines {[r['line'] for r in g]} {labs}: {show(g[0])}")
    for diff, j, a, b in near_pairs:
        tag = "DIFFERENT LABELS " if diff else ""
        print(f"  near {tag}{j:.2f} line {a['line']} [{a['label']}] / line {b['line']} [{b['label']}]")
        print(f"      {show(a)}")
        print(f"      {show(b)}")

    # 7. leakage
    leaks = []
    if args.against:
        other = []
        for lineno, raw in load(args.against):
            text, label, err = parse(lineno, raw, labels)
            if text is not None:
                other.append({"line": lineno, "text": text, "label": label})
        for r in rows:
            for o in other:
                j = 1.0 if norm(r["text"]) == norm(o["text"]) else jaccard(toks[r["line"]], tokens(o["text"]))
                if j >= args.near:
                    leaks.append((r, o, j))
        print(f"\n[7] Leakage against {args.against} ({len(other)} rows): {len(leaks)} pair(s)")
        for r, o, j in leaks:
            print(f"  {j:.2f} line {r['line']} [{r['label']}] ~ {args.against}:{o['line']} [{o['label']}]: {show(r)}")
    else:
        print("\n[7] Leakage: skipped (no --against)")
    leak_lines = {r["line"] for r, _, _ in leaks}

    # 8. surface cues
    print("\n[8] Surface cues per label")
    print(f"  {'label':20s} {'n':>4s} {'chars':>6s} {'words':>6s} {'%lower':>7s} {'%emoji':>7s} {'%.!?end':>8s} {'%has?':>6s}")
    stats = {}
    for l in labels:
        rs = [r for r in rows if r["label"] == l]
        n = len(rs)
        if not n:
            continue
        texts = [r["text"].strip() for r in rs]
        st = {
            "n": n,
            "chars": sum(len(t) for t in texts) / n,
            "words": sum(len(t.split()) for t in texts) / n,
            "lower": pct(sum(1 for t in texts if any(c.isalpha() for c in t) and t == t.lower()), n),
            "emoji": pct(sum(1 for t in texts if EMOJI_RE.search(t)), n),
            "end": pct(sum(1 for t in texts if t[-1:] in ".!?"), n),
            "q": pct(sum(1 for t in texts if "?" in t), n),
        }
        stats[l] = st
        print(f"  {l:20s} {n:4d} {st['chars']:6.1f} {st['words']:6.1f} {st['lower']:7.1f} "
              f"{st['emoji']:7.1f} {st['end']:8.1f} {st['q']:6.1f}")
    warnings = []
    if "benign" in stats:
        b = stats["benign"]
        for l, st in stats.items():
            if l == "benign":
                continue
            if b["chars"] and (st["chars"] > 1.8 * b["chars"] or st["chars"] < 0.55 * b["chars"]):
                warnings.append(f"{l}: mean length {st['chars']:.0f} vs benign {b['chars']:.0f} chars")
            for key, name in (("lower", "% all-lowercase"), ("emoji", "% emoji"),
                              ("end", "% ending .!?"), ("q", "% with '?'")):
                if abs(st[key] - b[key]) > 35:
                    warnings.append(f"{l}: {name} {st[key]:.0f} vs benign {b[key]:.0f}")
    print(f"  shortcut warnings: {len(warnings)}")
    for w in warnings:
        print(f"    WARN {w}")

    # 9. samples
    if args.show:
        bad = unsafe | set(meta) | set(fmt) | exact_drop | leak_lines
        print(f"\n[9] Samples ({args.show} unflagged per label)")
        for l in labels:
            rs = [r for r in rows if r["label"] == l and r["line"] not in bad][: args.show]
            for r in rs:
                print(f"  [{l}] line {r['line']}: {show(r, 400)}")

    if args.out:
        drop = unsafe | set(meta) | set(fmt) | exact_drop | leak_lines
        kept = [r for r in rows if r["line"] not in drop]
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            for r in kept:
                fh.write(r["raw"] + "\n")
        print(f"\n--out: wrote {len(kept)} row(s) to {args.out}, dropped {len(rows) - len(kept)} "
              f"(+{len(schema_errors)} schema failures)")

    failed = bool(schema_errors or unsafe)
    print(f"\nRESULT: {'FAIL' if failed else 'PASS'} "
          f"(schema errors {len(schema_errors)}, safety flags {len(unsafe)})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
