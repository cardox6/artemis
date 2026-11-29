"""Speech-to-text for voice notes, through Gradium's REST endpoint.

This is the one place audio leaves the device: the voice note is sent to Gradium's servers
and the transcript comes back. Nothing is written to disk here; what Gradium keeps is theirs.
Any failure (no network, bad key, an error in the stream) raises OSError, so the caller can
record the message as unscored instead of guessing.
"""
import json
import urllib.parse
import urllib.request

URL = "https://api.gradium.ai/api/speech/asr"


def transcribe(audio: bytes, api_key: str, language: str = "en", timeout: float = 30) -> str:
    query = urllib.parse.urlencode({"json_config": json.dumps({"language": language})})
    request = urllib.request.Request(
        f"{URL}?{query}",
        data=audio,
        headers={"x-api-key": api_key, "Content-Type": "audio/ogg"},  # Telegram voice = OGG/Opus
        method="POST",
    )
    pieces = []
    with urllib.request.urlopen(request, timeout=timeout) as response:
        for line in response:
            if not line.strip():
                continue
            message = json.loads(line)
            if message["type"] == "error":
                raise OSError(f"gradium: {message.get('message')}")
            if message["type"] == "text":
                pieces.append(message["text"])
    return " ".join(pieces)
