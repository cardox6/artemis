"""The label contract. Every other module reads its labels from here.

The names and their order are fixed by the trained model: they are transcribed from
`datasets/grooming-tactics/job_description.json`, which is the system prompt the model was
taught on. Renaming one here without retraining does not raise an error -- it silently
mislabels. Verify against that file, not against memory.

Order is the tie-break. `task_description` instructs the model to return the first applicable
label, so a message that both asks to meet and asks for secrecy is `meetup`.
"""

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

assert set(PHRASING) == set(TACTICS), "PHRASING must cover every tactic and nothing else"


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
