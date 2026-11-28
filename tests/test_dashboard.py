import json
import threading
import urllib.request
from datetime import datetime, timedelta

import pytest

from artemis import dashboard, labels
from artemis.store import RISK_QUERY, WINDOW_DAYS, Store

T1, T2, T3 = labels.TACTICS[:3]
NOW = datetime(2026, 11, 29, 12, 0, 0)


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.chdb"))
    yield s
    s.close()


def contact(state, contact_id):
    return next(c for c in state["contacts"] if c["contact_id"] == contact_id)


def test_every_contact_gets_a_counter_for_all_seven_labels_zeros_included(store):
    store.record(7, T1, ts=NOW)
    store.record(7, T1, ts=NOW)
    store.record(7, labels.BENIGN, ts=NOW)
    counts = contact(dashboard.state(store, now=NOW), 7)["counts"]
    assert list(counts) == list(labels.LABELS)
    assert counts[T1] == 2 and counts[labels.BENIGN] == 1 and counts[T2] == 0


def test_counters_only_cover_the_window(store):
    store.record(7, T1, ts=NOW - timedelta(days=WINDOW_DAYS + 1))
    store.record(7, T2, ts=NOW)
    counts = contact(dashboard.state(store, now=NOW), 7)["counts"]
    assert counts[T1] == 0 and counts[T2] == 1


def test_a_contact_over_the_threshold_is_marked_alerting_and_others_are_not(store):
    for label in (T1, T2):
        store.record(7, label, ts=NOW)
    store.record(8, T1, ts=NOW)
    state = dashboard.state(store, now=NOW)
    assert contact(state, 7)["alerting"] is True
    assert contact(state, 8)["alerting"] is False


def test_saved_and_unsaved_contacts_are_told_apart(store):
    store.record(7, T1, ts=NOW, known=True)
    store.record(8, T1, ts=NOW, known=False)
    state = dashboard.state(store, now=NOW)
    assert contact(state, 7)["known"] is True
    assert contact(state, 8)["known"] is False


def test_state_carries_the_query_that_decides_alerts_and_the_parent_phrasing(store):
    state = dashboard.state(store, now=NOW)
    assert state["risk_query"] == RISK_QUERY
    assert state["window_days"] == WINDOW_DAYS
    assert state["phrasing"] == labels.PHRASING
    assert state["labels"] == list(labels.LABELS)


def test_detector_status_is_passed_through(store):
    assert dashboard.state(store, now=NOW)["detector_online"] is True
    assert dashboard.state(store, now=NOW, detector_online=False)["detector_online"] is False


@pytest.fixture
def server():
    board = dashboard.Board()
    httpd = dashboard.server(board, host="127.0.0.1", port=0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield board, f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def get(url):
    with urllib.request.urlopen(url, timeout=5) as response:
        return response.headers["Content-Type"], response.read().decode()


def test_state_endpoint_serves_the_latest_snapshot(server):
    board, base = server
    board.snapshot = {"contacts": [], "detector_online": False}
    kind, body = get(base + "/state")
    assert kind.startswith("application/json")
    assert json.loads(body) == {"contacts": [], "detector_online": False}


def test_page_is_served_with_the_never_stored_panel_and_the_offline_banner(server):
    _, base = server
    kind, body = get(base + "/")
    assert kind.startswith("text/html")
    assert "never stored" in body
    assert "detector offline" in body.lower()
    assert 'name="viewport"' in body


def test_unknown_paths_are_404(server):
    _, base = server
    with pytest.raises(urllib.error.HTTPError) as error:
        get(base + "/etc/passwd")
    assert error.value.code == 404


def test_the_page_is_told_both_alert_bars_so_it_can_show_how_close_a_contact_is(store):
    from artemis import store as store_module

    bars = dashboard.state(store, now=NOW)["thresholds"]
    assert bars == {
        "saved": {"distinct": store_module.MIN_DISTINCT_TACTICS, "flags": store_module.MIN_TOTAL_FLAGS},
        "unsaved": {
            "distinct": store_module.UNKNOWN_MIN_DISTINCT_TACTICS,
            "flags": store_module.UNKNOWN_MIN_TOTAL_FLAGS,
        },
    }
