"""Telegram adapter: the child's own account, read as an MTProto client. No bot in the chat.

Messages that have already arrived on the child's account are put on the in-memory inbox and
nothing else: no file, no database. The child's own messages are not scored. `known` is
Telegram's own answer to "is this sender in the child's saved contacts".

The first run asks for the phone number and login code in the terminal. A teammate types
them; that step is never automated. The resulting `.session` file is a full-account
credential and is gitignored.

Voice notes are transcribed only when a `transcribe(audio) -> str` is given. The audio is
downloaded into memory, never to a file. If transcription fails, the message goes on with no
text, and the scheduler records it as unscored.
"""
import asyncio
import sys
import time
from typing import Callable

from telethon import TelegramClient, events

from artemis.scheduler import Message


async def to_message(event, transcribe: Callable[[bytes], str] | None = None) -> Message | None:
    if event.out:
        return None
    if event.voice and transcribe is not None:
        text = await _transcribe(event, transcribe)
    elif event.raw_text:
        text = event.raw_text
    else:
        return None
    sender = await event.get_sender()
    return Message(event.sender_id, text, known=bool(getattr(sender, "contact", False)))


async def _transcribe(event, transcribe: Callable[[bytes], str]) -> str | None:
    """Logs the outcome, never the transcript: message text is not written anywhere."""
    started = time.monotonic()
    try:
        audio = await event.download_media(file=bytes)
        text = await asyncio.to_thread(transcribe, audio)
    except OSError as error:
        print(f"voice note from {event.sender_id}: transcription FAILED ({error}); recorded as unscored",
              file=sys.stderr, flush=True)
        return None
    print(f"voice note from {event.sender_id}: transcribed, {len(text.split())} words, "
          f"{time.monotonic() - started:.1f}s", flush=True)
    return text


async def run(
    inbox: asyncio.Queue,
    api_id: int,
    api_hash: str,
    session: str,
    transcribe: Callable[[bytes], str] | None = None,
) -> None:
    client = TelegramClient(session, api_id, api_hash)

    @client.on(events.NewMessage(incoming=True))
    async def on_new_message(event) -> None:
        message = await to_message(event, transcribe)
        if message is not None:
            await inbox.put(message)

    await client.start()
    print("telegram connected; waiting for messages", flush=True)
    await client.run_until_disconnected()
    await inbox.put(None)
