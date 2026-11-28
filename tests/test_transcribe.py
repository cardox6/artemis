"""Gradium speech-to-text, without the network: a fake urlopen returning the NDJSON stream."""
import io
import json

import pytest

from artemis import transcribe


def fake_urlopen(lines, seen):
    def urlopen(request, timeout):
        seen["request"] = request
        return io.BytesIO("\n".join(json.dumps(line) for line in lines).encode())

    return urlopen


def test_the_text_pieces_are_joined_into_one_transcript(monkeypatch):
    seen = {}
    lines = [{"type": "text", "text": "dont tell", "start_s": 0.1}, {"type": "text", "text": "your mum"},
             {"type": "end_text", "stop_s": 1.2}]
    monkeypatch.setattr(transcribe.urllib.request, "urlopen", fake_urlopen(lines, seen))

    assert transcribe.transcribe(b"OggS...", api_key="k") == "dont tell your mum"
    request = seen["request"]
    assert request.get_header("X-api-key") == "k"
    assert request.get_header("Content-type") == "audio/ogg"
    assert request.data == b"OggS..."


def test_an_error_in_the_stream_raises_oserror(monkeypatch):
    monkeypatch.setattr(transcribe.urllib.request, "urlopen",
                        fake_urlopen([{"type": "error", "message": "bad audio"}], {}))
    with pytest.raises(OSError, match="bad audio"):
        transcribe.transcribe(b"x", api_key="k")
