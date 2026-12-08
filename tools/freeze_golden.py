#!/usr/bin/env python3
"""Freeze the golden sets once, from the committed runs. Kept so the freeze can be reproduced.

The 231-row test set was never committed on its own (datasets/grooming-tactics/test.jsonl is
empty): its rows live inside every prediction file of that split. This takes them from the
teacher's round-1 run A, checks that every other test run holds exactly the same rows, and
writes datasets/grooming-tactics/golden/{test,challenge}.jsonl plus MANIFEST.json.

    python tools/freeze_golden.py          # refuses to overwrite an existing freeze
    python tools/freeze_golden.py --check  # recompute and compare, change nothing
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evals import golden  # noqa: E402

RUNS = ROOT / "datasets" / "grooming-tactics" / "runs"
SOURCES = {"test": RUNS / "teacher-round-1" / "A" / "predictions.jsonl",
           "challenge": RUNS / "challenge-teacher" / "predictions.jsonl"}


def rows_of(predictions: Path) -> list[tuple[str, str]]:
    out = []
    for line in predictions.read_text(encoding="utf-8").splitlines():
        o = json.loads(line)
        user = [m for m in o["prompt"] if m["role"] == "user"][-1]["content"]
        out.append((user, o["completion"]["content"].strip()))
    return out


def build() -> dict[str, list[dict]]:
    built = {}
    for split, src in SOURCES.items():
        rows = rows_of(src)
        want = sorted(rows)
        n = 72 if split == "challenge" else 231
        for other in RUNS.rglob("predictions.jsonl"):
            r = rows_of(other)
            if len(r) == n and sorted(r) != want:
                sys.exit(f"{other} has {n} rows but not the same ones as {src}")
        built[split] = [{"id": golden.row_id(split, t), "text": t, "label": g} for t, g in rows]
    challenge = ROOT / "datasets" / "grooming-tactics" / "challenge" / "challenge.jsonl"
    msgs = [json.loads(l)["messages"] for l in challenge.read_text(encoding="utf-8").splitlines() if l.strip()]
    if sorted((m[0]["content"], m[1]["content"]) for m in msgs) != sorted((r["text"], r["label"]) for r in built["challenge"]):
        sys.exit("challenge/challenge.jsonl and the challenge runs disagree")
    return built


def serialise(rows: list[dict]) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    built = build()
    if a.check:
        bad = [s for s, rows in built.items() if serialise(rows) != golden.path(s).read_bytes()]
        sys.exit(f"differs from the committed freeze: {bad}" if bad else 0)
    if golden.MANIFEST.exists():
        sys.exit("already frozen; a golden set is changed on purpose, by hand, with a new version in MANIFEST.json")
    golden.GOLDEN.mkdir(parents=True, exist_ok=True)
    splits = {}
    for split, rows in built.items():
        golden.path(split).write_bytes(serialise(rows))
        splits[split] = {"file": f"{split}.jsonl", "rows": len(rows), "sha256": golden.dataset_sha(split),
                         "labels": dict(sorted(collections.Counter(r["label"] for r in rows).items())),
                         "source": str(SOURCES[split].relative_to(ROOT)).replace("\\", "/")}
    manifest = {"version": 1, "frozen": "2026-12-08", "prompt_sha256": golden.prompt_sha(), "prompt_tag": "prompt-freeze",
                "splits": splits,
                "notes": ["Synthetic, non-explicit messages. Test rows written by Kimi K3.1 Pro, labels checked by a GLM 5.3 "
                          "validator and 3 Claude Sonnet reviewers; challenge rows written by Claude Sonnet and judged by "
                          "Opus, Sonnet and Haiku. No person has read either set.",
                          "Test excludes the 8 demo rows. Never train or tune prompts on the challenge set."]}
    golden.MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
