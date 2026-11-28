"""Replay adapter: feed the inbox from a JSONL file instead of a live platform.

One line per message: {"contact_id": 7, "text": "...", "known": true}; `known` is optional
and defaults to an unsaved contact. No network, no account. Same
interface as any other adapter -- put Messages on the inbox, then None when finished.
"""
import asyncio
import json

from artemis.scheduler import Message


async def run(inbox: asyncio.Queue, path: str, delay: float = 0) -> None:
    with open(path) as lines:
        for line in lines:
            row = json.loads(line)
            await inbox.put(Message(row["contact_id"], row["text"], known=row.get("known", False)))
            await asyncio.sleep(delay)  # spaces messages out so the dashboard can be watched
    await inbox.put(None)
