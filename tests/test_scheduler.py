import asyncio
import json

import pytest

from adapters import replay
from artemis import labels, scheduler
from artemis.scheduler import Message
from artemis.store import Store

T1, T2, T3 = labels.TACTICS[:3]


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.chdb"))
    yield s
    s.close()


def run(store, messages, classify, on_risk=lambda rows: None, on_message=lambda label: None):
    async def main():
        inbox = asyncio.Queue()
        for message in messages:
            inbox.put_nowait(message)
        inbox.put_nowait(None)
        await scheduler.run(inbox, store, classify, on_risk, on_message)

    asyncio.run(main())


def stored_labels(store):
    return [r["label"] for r in store._rows("SELECT label FROM artemis.events ORDER BY ts, label")]


def test_a_message_without_text_is_recorded_unscored_not_classified(store):
    def classify(text):
        raise AssertionError("should not be called")

    run(store, [Message(7, None)], classify)
    assert stored_labels(store) == [labels.UNSCORED]


def test_each_message_is_classified_and_recorded(store):
    answers = {"a": T1, "b": labels.BENIGN}
    run(store, [Message(7, "a"), Message(7, "b")], answers.__getitem__)
    assert sorted(stored_labels(store)) == sorted([T1, labels.BENIGN])


def test_classifier_being_down_records_unscored_and_keeps_going(store):
    def flaky(text):
        if text == "down":
            raise ConnectionError("llama-server unreachable")
        return T1

    run(store, [Message(7, "down"), Message(7, "up")], flaky)
    assert sorted(stored_labels(store)) == sorted([labels.UNSCORED, T1])


def test_on_risk_fires_only_once_the_threshold_is_crossed(store):
    calls = []
    answers = {"a": T1, "b": T2, "c": T3}
    run(
        store,
        [Message(7, "a", known=True), Message(7, "b", known=True), Message(7, "c", known=True)],
        answers.__getitem__,
        on_risk=calls.append,
    )
    assert calls == [{"contact_id": 7, "known": 1, "distinct_tactics": 3, "total_flags": 3}]


def test_an_unsaved_contact_crosses_the_threshold_one_tactic_sooner(store):
    calls = []
    answers = {"a": T1, "b": T2}
    run(store, [Message(7, "a"), Message(7, "b")], answers.__getitem__, on_risk=calls.append)
    assert calls == [{"contact_id": 7, "known": 0, "distinct_tactics": 2, "total_flags": 2}]


def test_on_risk_is_about_the_sender_not_other_contacts_already_at_risk(store):
    for label in (T1, T2, T3):
        store.record(8, label)
    calls = []
    run(store, [Message(7, "hi")], lambda text: labels.BENIGN, on_risk=calls.append)
    assert calls == []


def test_replay_adapter_drives_the_scheduler_with_no_network_and_no_model(store, tmp_path):
    source = tmp_path / "chat.jsonl"
    rows = [{"contact_id": 7, "text": "one"}, {"contact_id": 7, "text": "two"}, {"contact_id": 9, "text": "three"}]
    source.write_text("".join(json.dumps(r) + "\n" for r in rows))

    async def main():
        inbox = asyncio.Queue()
        await asyncio.gather(
            replay.run(inbox, str(source)),
            scheduler.run(inbox, store, lambda text: labels.BENIGN, lambda row: None),
        )

    asyncio.run(main())
    assert store._rows("SELECT contact_id, count() AS n FROM artemis.events GROUP BY contact_id ORDER BY contact_id") == [
        {"contact_id": 7, "n": 2},
        {"contact_id": 9, "n": 1},
    ]


def test_replay_adapter_passes_on_whether_the_contact_is_saved(tmp_path):
    source = tmp_path / "chat.jsonl"
    rows = [{"contact_id": 7, "text": "one", "known": True}, {"contact_id": 9, "text": "two"}]
    source.write_text("".join(json.dumps(r) + "\n" for r in rows))

    async def main():
        inbox = asyncio.Queue()
        await replay.run(inbox, str(source))
        return [inbox.get_nowait() for _ in range(3)]

    assert asyncio.run(main()) == [Message(7, "one", known=True), Message(9, "two", known=False), None]


def test_on_message_hears_each_label_after_it_is_recorded(store):
    heard = []

    def on_message(label):
        heard.append((label, len(stored_labels(store))))

    def flaky(text):
        if text == "down":
            raise ConnectionError("llama-server unreachable")
        return T1

    run(store, [Message(7, "up"), Message(7, "down")], flaky, on_message=on_message)
    assert heard == [(T1, 1), (labels.UNSCORED, 2)]
