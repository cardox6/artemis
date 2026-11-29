"""The scheduler: inbox -> classify -> record -> risk check.

The inbox is an in-memory asyncio.Queue that an adapter fills. It is the only place message
text lives; nothing here writes it anywhere. The scheduler knows nothing about Telegram or
any other platform -- that is the adapter's job.
"""
import asyncio
from datetime import datetime
from typing import Callable, NamedTuple

from artemis import labels
from artemis.store import Store


class Message(NamedTuple):
    contact_id: int
    text: str | None  # None: the message could not be read (e.g. a voice note not transcribed)
    ts: datetime | None = None
    known: bool = False  # sender is in the child's saved contacts


async def run(
    inbox: asyncio.Queue,
    store: Store,
    classify: Callable[[str], str],
    on_risk: Callable[[dict], None],
    on_message: Callable[[str], None] = lambda label: None,
) -> None:
    """Consume the inbox until an adapter puts None on it. `on_message` hears each recorded label."""
    while (message := await inbox.get()) is not None:
        try:
            label = labels.UNSCORED if message.text is None else classify(message.text)
        except OSError:  # model server unreachable: say so, never guess benign
            label = labels.UNSCORED
        store.record(message.contact_id, label, message.ts, message.known)
        on_message(label)
        for row in store.at_risk(message.ts):
            if row["contact_id"] == int(message.contact_id):
                on_risk(row)
