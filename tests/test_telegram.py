"""The Telegram adapter, without Telegram: fake events with the attributes Telethon gives us."""
import asyncio
from types import SimpleNamespace

from adapters import telegram
from artemis.scheduler import Message


def event(text="hi", sender_id=42, out=False, sender=None, voice=None):
    sender = sender if sender is not None else SimpleNamespace(contact=False)

    async def get_sender():
        return sender

    async def download_media(file):
        assert file is bytes  # in memory, never a file on disk
        return b"OggS-audio"

    return SimpleNamespace(raw_text=text, sender_id=sender_id, out=out, get_sender=get_sender,
                           voice=voice, download_media=download_media)


def convert(e, transcribe=None):
    return asyncio.run(telegram.to_message(e, transcribe))


def test_a_voice_note_is_transcribed_and_scored_as_text():
    heard = {}

    def transcribe(audio):
        heard["audio"] = audio
        return "dont tell your mum"

    message = convert(event("", 42, voice=object()), transcribe)
    assert message == Message(42, "dont tell your mum", known=False)
    assert heard["audio"] == b"OggS-audio"


def test_a_voice_note_that_cannot_be_transcribed_is_passed_on_without_text():
    def transcribe(audio):
        raise OSError("gradium unreachable")

    assert convert(event("", 42, voice=object()), transcribe) == Message(42, None, known=False)


def test_a_transcribed_voice_note_is_logged_without_its_text(capsys):
    convert(event("", 42, voice=object()), lambda audio: "dont tell your mum")
    log = capsys.readouterr().out
    assert "voice note from 42: transcribed, 4 words" in log
    assert "dont tell" not in log


def test_a_failed_voice_note_is_logged_with_the_reason(capsys):
    def transcribe(audio):
        raise OSError("gradium unreachable")

    convert(event("", 42, voice=object()), transcribe)
    log = capsys.readouterr().err
    assert "voice note from 42: transcription FAILED (gradium unreachable)" in log
    assert "unscored" in log


def test_a_voice_note_is_skipped_when_transcription_is_off():
    assert convert(event("", 42, voice=object())) is None


def test_the_childs_own_voice_notes_are_not_transcribed():
    def transcribe(audio):
        raise AssertionError("should not be called")

    assert convert(event("", 1, out=True, voice=object()), transcribe) is None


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
