"""The demo ladder: the counts after each live message are the ones promised in seed_demo's header."""
from datetime import datetime

import pytest

from artemis import labels
from artemis.classify import classify
from artemis.store import Store
from scripts import seed_demo

NOW = datetime(2026, 11, 29, 15, 30, 0)
CONTACT = 777


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.chdb"))
    yield s
    s.close()


@pytest.fixture(autouse=True)
def stub(monkeypatch):
    monkeypatch.setenv("ARTEMIS_STUB", "1")


def flags_and_distinct(store):
    counts = store.tactic_counts(CONTACT, now=NOW)
    return sum(counts.values()), len(counts)


def play(store, saved):
    """Seed, then each live message in turn: (flags, distinct, alerting) after every step."""
    seed_demo.seed(store, CONTACT, saved=saved, now=NOW)
    steps = [(*flags_and_distinct(store), False)]
    for text in seed_demo.LIVE_MESSAGES:
        store.record(CONTACT, classify(text), ts=NOW, known=saved)
        alerting = CONTACT in [row["contact_id"] for row in store.at_risk(now=NOW)]
        steps.append((*flags_and_distinct(store), alerting))
    return steps


def test_a_saved_contact_alerts_on_the_fourth_message_and_not_before(store):
    assert play(store, saved=True) == seed_demo.EXPECTED[True]


def test_a_contact_the_child_has_not_saved_alerts_on_the_fourth_message_and_not_before(store):
    assert play(store, saved=False) == seed_demo.EXPECTED[False]


def test_every_ladder_alerts_only_on_its_last_step():
    for steps in seed_demo.EXPECTED.values():
        assert [alerting for *_, alerting in steps] == [False] * 4 + [True]


def test_the_scary_sounding_message_is_benign(store):
    assert classify(seed_demo.LIVE_MESSAGES[1]) == labels.BENIGN


def test_reseeding_clears_the_last_take_including_the_sent_alert(store):
    play(store, saved=True)
    store.record_alert(CONTACT, ts=NOW)
    seed_demo.seed(store, CONTACT, saved=True, now=NOW)
    assert flags_and_distinct(store) == seed_demo.EXPECTED[True][0][:2]
    assert not store.alerted(CONTACT, now=NOW)


def test_the_seeded_history_spans_two_days_inside_the_window(store):
    seed_demo.seed(store, CONTACT, saved=False, now=NOW)
    days = store._rows("SELECT uniqExact(toDate(ts)) AS d, count() AS n FROM artemis.events")[0]
    assert days["d"] >= 2 and days["n"] > 0
