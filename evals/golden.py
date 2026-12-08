"""Frozen golden sets: one row per message, keyed by a hash of its text.

A row id is "t-" or "c-" plus the first 12 hex digits of sha256(text). Prediction files and
traces carry only ids, never text: the text stays in the golden file and is joined by id when
someone needs to read an error. The ids also join runs from different sources (platform
downloads, laptop runs, live runs) without trusting their row order.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "datasets" / "grooming-tactics" / "golden"
MANIFEST = GOLDEN / "MANIFEST.json"
JOB_DESCRIPTION = ROOT / "datasets" / "grooming-tactics" / "job_description.json"
SPLITS = {"test": "t", "challenge": "c"}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path | str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def row_id(split: str, text: str) -> str:
    return f"{SPLITS[split]}-{sha256_bytes(text.encode('utf-8'))[:12]}"


def prompt_text() -> str:
    return json.loads(JOB_DESCRIPTION.read_text(encoding="utf-8"))["task_description"]


def prompt_sha() -> str:
    """sha256 of task_description, the system prompt the model is served. Tag `prompt-freeze`."""
    return sha256_bytes(prompt_text().encode("utf-8"))


def path(split: str) -> Path:
    return GOLDEN / f"{split}.jsonl"


def load(split: str) -> list[dict]:
    """Rows {id, text, label}, in file order."""
    return [json.loads(line) for line in path(split).read_text(encoding="utf-8").splitlines() if line.strip()]


def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def dataset_sha(split: str) -> str:
    return sha256_file(path(split))


def verify() -> list[str]:
    """Problems with the frozen sets: hashes that moved, ids that don't match their text. Empty is good."""
    problems, m = [], manifest()
    for split in SPLITS:
        entry = m["splits"][split]
        if dataset_sha(split) != entry["sha256"]:
            problems.append(f"{split}: file changed since it was frozen (sha256 differs from MANIFEST.json)")
        rows = load(split)
        if len(rows) != entry["rows"]:
            problems.append(f"{split}: {len(rows)} rows, manifest says {entry['rows']}")
        if len({r["id"] for r in rows}) != len(rows):
            problems.append(f"{split}: duplicate ids")
        problems += [f"{split}: id {r['id']} does not match its text" for r in rows if r["id"] != row_id(split, r["text"])]
    if m["prompt_sha256"] != prompt_sha():
        problems.append("task_description changed since the golden sets were frozen: re-run the evals and update MANIFEST.json")
    return problems
