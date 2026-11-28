"""The Telegram adapter, without Telegram: fake events with the attributes Telethon gives us."""
import asyncio
from types import SimpleNamespace

from adapters import telegram
from artemis.scheduler import Message


def event(text="hi", sender_id=42, out=False, sender=None):
    sender = sender if sender is not None else SimpleNamespace(contact=False)

    async def get_sender():
        return sender

    return SimpleNamespace(raw_text=text, sender_id=sender_id, out=out, get_sender=get_sender)


def convert(e):
    return asyncio.run(telegram.to_message(e))


def test_a_message_from_someone_the_child_has_not_saved_is_unknown():
    assert convert(event("hey", 42)) == Message(42, "hey", known=False)


def test_a_message_from_a_saved_contact_is_known():
    assert convert(event("hey", 11, sender=SimpleNamespace(contact=True))) == Message(11, "hey", known=True)


def test_the_childs_own_messages_are_not_scored():
    assert convert(event("hey", 1, out=True)) is None


def test_a_message_with_no_text_is_skipped():
    assert convert(event("", 42)) is None


def test_a_sender_that_is_not_a_person_counts_as_unknown():
    channel = SimpleNamespace()  # a Channel has no `contact` attribute
    assert convert(event("promo", 99, sender=channel)) == Message(99, "promo", known=False)
