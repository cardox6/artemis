"""Telegram adapter: the child's own account, read as an MTProto client. No bot in the chat.

Messages that have already arrived on the child's account are put on the in-memory inbox and
nothing else: no file, no database. The child's own messages are not scored. `known` is
Telegram's own answer to "is this sender in the child's saved contacts".

The first run asks for the phone number and login code in the terminal. A teammate types
them; that step is never automated. The resulting `.session` file is a full-account
credential and is gitignored.
"""
import asyncio

from telethon import TelegramClient, events

from artemis.scheduler import Message


async def to_message(event) -> Message | None:
    if event.out or not event.raw_text:
        return None
    sender = await event.get_sender()
    return Message(event.sender_id, event.raw_text, known=bool(getattr(sender, "contact", False)))


async def run(inbox: asyncio.Queue, api_id: int, api_hash: str, session: str) -> None:
    client = TelegramClient(session, api_id, api_hash)

    @client.on(events.NewMessage(incoming=True))
    async def on_new_message(event) -> None:
        message = await to_message(event)
        if message is not None:
            await inbox.put(message)

    await client.start()
    print("telegram connected; waiting for messages", flush=True)
    await client.run_until_disconnected()
    await inbox.put(None)
