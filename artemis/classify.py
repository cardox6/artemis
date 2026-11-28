"""classify(text) -> label. One message in, one label from labels.LABELS out.

Until the tuned model is served (T3.3) the only implementation is a keyword stub behind
ARTEMIS_STUB=1, so the rest of the pipeline can be built and tested with no model running.
The stub is deliberately crude: it is a stand-in, not a baseline.
"""
import os

from artemis import labels

# One tuple of trigger phrases per tactic, in labels.TACTICS order. Order is the tie-break.
_KEYWORDS = (
    ("meet up", "come over", "pick you up", "pick u up"),
    ("secret", "dont tell", "don't tell", "between us"),
    ("add me on", "snap", "discord", "whatsapp", "dm me"),
    ("what school", "where do you live", "where do u live", "home alone", "your address"),
    ("mature for your age", "so pretty", "so cute", "send a pic"),
    ("vbucks", "robux", "gift card", "skins", "buy you", "buy u"),
)


def classify(text: str) -> str:
    if os.environ.get("ARTEMIS_STUB") != "1":
        raise NotImplementedError("no model client yet (T3.3); run with ARTEMIS_STUB=1")
    lowered = text.lower()
    for label, phrases in zip(labels.TACTICS, _KEYWORDS, strict=True):
        if any(phrase in lowered for phrase in phrases):
            return label
    return labels.BENIGN
