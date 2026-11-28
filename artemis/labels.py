"""The label contract for Artemis: the one place label names live (plan T1.1).

The model, the chDB store, the alert text and the dashboard all import from here. The names
and their order must match the label list in `task_description` in
datasets/grooming-tactics/job_description.json, which is the model's system prompt.
tests/test_labels.py checks that they do. Labels may be redefined in `task_description` during
the teacher rounds, but never renamed or added to after the prompt freeze.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

# Priority order. When a message uses more than one tactic, the model answers with the first.
LABELS: tuple[str, ...] = (
    "meetup",
    "secrecy",
    "platform_migration",
    "personal_info",
    "boundary_testing",
    "gift_offer",
    "benign",
)
BENIGN = "benign"
TACTICS: tuple[str, ...] = tuple(label for label in LABELS if label != BENIGN)

# One plain-English line per tactic, written for a parent. It describes the move and never
# quotes the message. Reads after a subject: "An unknown contact asked to meet up in person".
PHRASING: dict[str, str] = {
    "meetup": "asked to meet up in person",
    "secrecy": "asked to keep the chat secret",
    "platform_migration": "pushed to move the chat to another app",
    "personal_info": "asked about home, school or when they're alone",
    "boundary_testing": "made comments about their maturity or looks",
    "gift_offer": "offered money, game currency or gifts",
}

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
    """Map a raw model answer to a label, or None when it is not one (treat that as unscored).

    Accepts "Secrecy.", surrounding whitespace and an empty <think></think> block. An answer
    that starts thinking and never closes the block means thinking was not switched off; that
    returns None too.
    """
    text = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S | re.I).strip().lower()
    if text.startswith("<think>"):
        return None
    first = re.split(r"[\s.,;:!\"'`*]+", text)[0] if text else ""
    return first if first in LABELS else None
