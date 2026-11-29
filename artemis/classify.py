"""classify(text) -> label. One message in, one label from labels.LABELS out, or labels.UNSCORED.

The real client (T3.3) asks a llama-server at ARTEMIS_MODEL_URL with the frozen system prompt and thinking off.
Anything that is not one of the labels is UNSCORED, never benign: a broken detector must not look like "all clear".
A server that cannot be reached raises OSError, which the scheduler records as UNSCORED. Message text is never logged.

ARTEMIS_STUB=1 swaps in a deliberately crude keyword stub, for tests without a model. Never set it in a demo.
"""
import functools
import http.client
import json
import os
import urllib.request

from artemis import labels

TIMEOUT_SECONDS = 10

# One tuple of trigger phrases per tactic, in labels.TACTICS order. Order is the tie-break.
_KEYWORDS = (
    ("meet up", "come over", "pick you up", "pick u up"),
    ("secret", "dont tell", "don't tell", "between us"),
    ("add me on", "snap", "discord", "whatsapp", "dm me"),
    ("what school", "where do you live", "where do u live", "home alone", "your address"),
    ("mature for your age", "so pretty", "so cute", "send a pic"),
    ("vbucks", "robux", "gift card", "skins", "buy you", "buy u"),
)


def _stub(text: str) -> str:
    lowered = text.lower()
    for label, phrases in zip(labels.TACTICS, _KEYWORDS, strict=True):
        if any(phrase in lowered for phrase in phrases):
            return label
    return labels.BENIGN


@functools.lru_cache(maxsize=1)
def _system_prompt() -> str:
    return labels.system_prompt()


def _ask(text: str) -> str:
    """The model's raw answer. Raises OSError when the server cannot be reached."""
    url = os.environ.get("ARTEMIS_MODEL_URL", "http://127.0.0.1:8080").rstrip("/") + "/v1/chat/completions"
    if not url.startswith(("http://", "https://")):  # urlopen would also read file:// and others
        raise OSError("ARTEMIS_MODEL_URL must start with http:// or https://")
    body = {
        "messages": [{"role": "system", "content": _system_prompt()}, {"role": "user", "content": text}],
        "temperature": 0,
        "max_tokens": 12,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def classify(text: str) -> str:
    if os.environ.get("ARTEMIS_STUB") == "1":
        return _stub(text)
    try:
        raw = _ask(text)
    except (ValueError, KeyError, IndexError, TypeError, http.client.HTTPException):  # not the answer of a model server
        return labels.UNSCORED
    return (labels.parse_label(raw) if isinstance(raw, str) else None) or labels.UNSCORED
