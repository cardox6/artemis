from datetime import datetime, timedelta

import pytest

from artemis import labels
from artemis.store import Store

T1, T2, T3 = labels.TACTICS[:3]
NOW = datetime(2026, 11, 29, 12, 0, 0)


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.chdb"))
    yield s
    s.close()


def at_risk_ids(store):
    return [row["contact_id"] for row in store.at_risk(now=NOW)]


def test_no_table_has_anywhere_to_put_message_text(store):
    columns = store._rows(
        "SELECT table, name FROM system.columns WHERE database = 'artemis' ORDER BY table, name"
    )
    assert columns == [
        {"table": "alerts", "name": "contact_id"},
        {"table": "alerts", "name": "ts"},
        {"table": "events", "name": "contact_id"},
        {"table": "events", "name": "known"},
        {"table": "events", "name": "label"},
        {"table": "events", "name": "ts"},
    ]


def test_label_column_cannot_carry_message_text(store):
    with pytest.raises(ValueError):
        store.record(1, "dont tell anyone about this", ts=NOW)


def test_three_distinct_tactics_from_a_saved_contact_returns_the_contact(store):
    for label in (T1, T2, T3):
        store.record(7, label, ts=NOW - timedelta(hours=1), known=True)
    assert store.at_risk(now=NOW) == [
        {"contact_id": 7, "known": 1, "distinct_tactics": 3, "total_flags": 3}
    ]


def test_two_distinct_tactics_from_a_saved_contact_does_not_return_the_contact(store):
    for label in (T1, T2, T2):
        store.record(7, label, ts=NOW - timedelta(hours=1), known=True)
    assert at_risk_ids(store) == []


def test_four_flags_of_one_tactic_from_a_saved_contact_returns_the_contact(store):
    for _ in range(4):
        store.record(7, T1, ts=NOW - timedelta(hours=1), known=True)
    assert at_risk_ids(store) == [7]


def test_two_distinct_tactics_from_an_unsaved_contact_returns_the_contact(store):
    for label in (T1, T2):
        store.record(7, label, ts=NOW - timedelta(hours=1), known=False)
    assert store.at_risk(now=NOW) == [
        {"contact_id": 7, "known": 0, "distinct_tactics": 2, "total_flags": 2}
    ]


def test_three_flags_of_one_tactic_from_an_unsaved_contact_returns_the_contact(store):
    for _ in range(3):
        store.record(7, T1, ts=NOW - timedelta(hours=1), known=False)
    assert at_risk_ids(store) == [7]


def test_two_flags_of_one_tactic_from_an_unsaved_contact_does_not_return_the_contact(store):
    for _ in range(2):
        store.record(7, T1, ts=NOW - timedelta(hours=1), known=False)
    assert at_risk_ids(store) == []


def test_a_contact_is_unsaved_unless_the_adapter_says_otherwise(store):
    for label in (T1, T2):
        store.record(7, label, ts=NOW)
    assert at_risk_ids(store) == [7]


def test_being_saved_mid_window_does_not_raise_the_bar(store):
    store.record(7, T1, ts=NOW - timedelta(hours=2), known=False)
    store.record(7, T2, ts=NOW - timedelta(hours=1), known=True)
    assert at_risk_ids(store) == [7]


def test_a_flag_four_days_old_is_outside_the_window(store):
    store.record(7, T1, ts=NOW - timedelta(days=4), known=True)
    store.record(7, T2, ts=NOW - timedelta(days=1), known=True)
    store.record(7, T3, ts=NOW - timedelta(hours=1), known=True)
    assert at_risk_ids(store) == []


def test_flags_are_counted_per_contact_not_pooled(store):
    store.record(7, T1, ts=NOW, known=True)
    store.record(7, T2, ts=NOW, known=True)
    store.record(8, T3, ts=NOW, known=True)
    assert at_risk_ids(store) == []


def test_benign_is_stored_but_never_counted(store):
    for _ in range(10):
        store.record(7, labels.BENIGN, ts=NOW)
    assert store._rows("SELECT count() AS n FROM artemis.events") == [{"n": 10}]
    assert at_risk_ids(store) == []


def test_unscored_is_stored_but_never_counted(store):
    for _ in range(10):
        store.record(7, labels.UNSCORED, ts=NOW)
    assert store._rows("SELECT count() AS n FROM artemis.events") == [{"n": 10}]
    assert at_risk_ids(store) == []


def test_contact_id_is_coerced_to_int(store):
    for label in (T1, T2, T3):
        store.record("7", label, ts=NOW)
    assert at_risk_ids(store) == [7]


def test_sql_in_contact_id_is_rejected_and_nothing_is_written(store):
    with pytest.raises(ValueError):
        store.record("7; DROP TABLE artemis.events", T1, ts=NOW)
    assert store._rows("SELECT count() AS n FROM artemis.events") == [{"n": 0}]


def test_sql_in_label_is_rejected_and_nothing_is_written(store):
    with pytest.raises(ValueError):
        store.record(7, "x'); DROP TABLE artemis.events; --", ts=NOW)
    assert store._rows("SELECT count() AS n FROM artemis.events") == [{"n": 0}]


def test_tactic_counts_are_per_tactic_for_one_contact_inside_the_window(store):
    store.record(7, T1, ts=NOW - timedelta(days=4))
    store.record(7, T1, ts=NOW - timedelta(hours=2))
    store.record(7, T1, ts=NOW - timedelta(hours=1))
    store.record(7, T2, ts=NOW)
    store.record(7, labels.BENIGN, ts=NOW)
    store.record(7, labels.UNSCORED, ts=NOW)
    store.record(8, T3, ts=NOW)
    assert store.tactic_counts(7, now=NOW) == {T1: 2, T2: 1}


def test_a_contact_counts_as_alerted_only_within_the_window_after_an_alert(store):
    assert store.alerted(7, now=NOW) is False
    store.record_alert(7, ts=NOW - timedelta(days=1))
    assert store.alerted(7, now=NOW) is True
    assert store.alerted(8, now=NOW) is False
    assert store.alerted(7, now=NOW + timedelta(days=3)) is False


def test_window_counts_are_per_contact_per_label_with_saved_state(store):
    store.record(7, T1, ts=NOW - timedelta(days=4), known=True)
    store.record(7, T1, ts=NOW, known=True)
    store.record(7, labels.BENIGN, ts=NOW, known=True)
    store.record(8, labels.UNSCORED, ts=NOW)
    assert store.window_counts(now=NOW) == [
        {"contact_id": 7, "known": 1, "label": labels.BENIGN, "n": 1},
        {"contact_id": 7, "known": 1, "label": T1, "n": 1},
        {"contact_id": 8, "known": 0, "label": labels.UNSCORED, "n": 1},
    ]
