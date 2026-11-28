import asyncio
import json

import pytest

from adapters import replay
from artemis import app, dashboard, labels
from artemis.store import Store

T1, T2 = labels.TACTICS[:2]


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.chdb"))
    yield s
    s.close()


@pytest.fixture(autouse=True)
def dashboard_url(monkeypatch):
    monkeypatch.setenv("ARTEMIS_DASHBOARD_URL", "http://192.0.2.1:3000")


def replay_file(tmp_path, rows):
    path = tmp_path / "chat.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return str(path)


def drive(store, board, path, classify, send):
    async def main():
        inbox = asyncio.Queue()
        await asyncio.gather(replay.run(inbox, path), app.pipeline(inbox, store, board, classify, send))

    asyncio.run(main())


def test_messages_update_the_board_and_one_sms_goes_out_at_the_threshold(store, tmp_path):
    path = replay_file(tmp_path, [{"contact_id": 7, "text": t} for t in ("a", "b", "c")])
    answers = {"a": T1, "b": T2, "c": T1}
    board, sent = dashboard.Board(), []
    drive(store, board, path, answers.__getitem__, sent.append)
    assert len(sent) == 1
    [contact] = board.snapshot["contacts"]
    assert contact["alerting"] is True and contact["counts"][T1] == 2


def test_the_board_shows_the_detector_offline_while_the_model_is_down(store, tmp_path):
    path = replay_file(tmp_path, [{"contact_id": 7, "text": "x"}])

    def down(text):
        raise ConnectionError("llama-server unreachable")

    board = dashboard.Board()
    drive(store, board, path, down, lambda text: None)
    assert board.snapshot["detector_online"] is False


def test_an_sms_that_fails_does_not_stop_the_scheduler(store, tmp_path):
    path = replay_file(tmp_path, [{"contact_id": 7, "text": t} for t in ("a", "b", "c")])

    def broken(text):
        raise RuntimeError("Vonage refused the SMS")

    board = dashboard.Board()
    drive(store, board, path, lambda text: T1, broken)
    assert board.snapshot["contacts"][0]["counts"][T1] == 3
