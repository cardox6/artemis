"""The parent alert: one SMS per contact per window, carrying the finding and never the text.

The body is built only from labels.PHRASING, counts and the dashboard link. It is kept to
plain ASCII so it goes out as a normal SMS rather than a unicode one.
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Callable

from artemis import labels
from artemis.store import WINDOW_DAYS, Store


def body(counts: dict[str, int], url: str) -> str:
    findings = "; ".join(
        labels.PHRASING[tactic] + (f" (x{counts[tactic]})" if counts[tactic] > 1 else "")
        for tactic in labels.TACTICS
        if tactic in counts
    )
    return (
        f"Artemis: {sum(counts.values())} safety flags from one contact "
        f"in the last {WINDOW_DAYS} days - {findings}. {url}"
    )


def send_sms(text: str) -> None:
    """Send through Vonage's SMS API. Raises if Vonage does not accept the message."""
    form = urllib.parse.urlencode(
        {
            "api_key": os.environ["VONAGE_API_KEY"],
            "api_secret": os.environ["VONAGE_API_SECRET"],
            "from": os.environ["VONAGE_FROM"],
            "to": os.environ["PARENT_PHONE"],
            "text": text,
        }
    ).encode()
    request = urllib.request.Request("https://rest.nexmo.com/sms/json", data=form)
    with urllib.request.urlopen(request, timeout=10) as response:
        message = json.load(response)["messages"][0]
    if message["status"] != "0":
        raise RuntimeError(f"Vonage refused the SMS: {message.get('error-text', message['status'])}")


def notify(
    store: Store,
    contact_id: int,
    now: datetime | None = None,
    send: Callable[[str], None] = send_sms,
) -> bool:
    """Alert the parent about a contact over the threshold. False if already alerted this window."""
    if store.alerted(contact_id, now):
        return False
    send(body(store.tactic_counts(contact_id, now), os.environ["ARTEMIS_DASHBOARD_URL"]))
    store.record_alert(contact_id, now)
    return True
