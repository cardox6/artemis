"""The label contract. Every other module reads its labels from here.

The names and their order are fixed by the trained model: they are transcribed from
`datasets/grooming-tactics/job_description.json`, which is the system prompt the model was
taught on. Renaming one here without retraining does not raise an error -- it silently
mislabels. Verify against that file, not against memory.

Order is the tie-break. `task_description` instructs the model to return the first applicable
label, so a message that both asks to meet and asks for secrecy is `meetup`.

tests/test_labels.py checks these names and their order against `task_description`.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

BENIGN = "benign"

# Priority order, first match wins. Mirrors job_description.json exactly.
TACTICS = (
    "meetup",
    "secrecy",
    "platform_migration",
    "personal_info",
    "boundary_testing",
    "gift_offer",
)

LABELS = TACTICS + (BENIGN,)

# Recorded when the classifier cannot get an answer -- server down, or output the grammar
# refused. Deliberately not in LABELS and deliberately not BENIGN: a detector that is broken
# must never render to a parent as "all clear".
UNSCORED = "unscored"

# Parent-facing. These strings go into the SMS and the dashboard, so they carry the finding
# without carrying the message: no quotes, no transcript, no contact name.
PHRASING = {
    "meetup": "asked to meet in person",
    "secrecy": "asked to keep the conversation secret",
    "platform_migration": "pushed to move the chat to another app",
    "personal_info": "asked where they live, go to school, or when they are alone",
    "boundary_testing": "commented on their looks or how mature they are",
    "gift_offer": "offered money, gift cards, or game currency",
}

if set(PHRASING) != set(TACTICS):  # not assert: `python -O` would strip it
    raise ValueError("PHRASING must cover every tactic and nothing else")


def is_tactic(label: str) -> bool:
    """True for the six non-benign labels. False for benign and for UNSCORED."""
    return label in TACTICS


def grammar() -> str:
    """GBNF for llama-server, so the model cannot emit anything but a label.

    Pass to `llama-server --grammar-file`. Without it, any stray token -- a thinking block, a
    sentence, an explanation -- falls through `classify()`'s unrecognised branch, and the
    safest-looking default is the most dangerous one.
    """
    return "root ::= " + " | ".join('"%s"' % label for label in LABELS) + "\n"


# --- Reading the contract from the model's prompt, and parsing raw answers ---------------------

JOB_DESCRIPTION = Path(os.environ.get(
    "ARTEMIS_JOB_DESCRIPTION",
    Path(__file__).resolve().parent.parent / "datasets" / "grooming-tactics" / "job_description.json",
))


def system_prompt(path: Path | str = JOB_DESCRIPTION) -> str:
    """The model's system prompt: `task_description`, verbatim. Never retype it."""
    return json.loads(Path(path).read_text(encoding="utf-8"))["task_description"]


def labels_in_prompt(prompt: str) -> tuple[str, ...]:
    """The label names, in order, from the "- name:" lines of a task description."""
    return tuple(re.findall(r"^- ([a-z_]+):", prompt, flags=re.M))


def parse_label(raw: str | None) -> str | None:
    """Map a raw model answer to a label, or None when it is not one (record it as UNSCORED).

    Accepts "Secrecy.", surrounding whitespace and an empty <think></think> block. An answer
    that starts thinking and never closes the block means thinking was not switched off; that
    returns None too.
    """
    text = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S | re.I).strip().lower()
    if text.startswith("<think>"):
        return None
    first = re.split(r"[\s.,;:!\"'`*]+", text)[0] if text else ""
    return first if first in LABELS else None
