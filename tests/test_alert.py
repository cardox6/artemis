import io
import json
import urllib.parse
from datetime import datetime, timedelta

import pytest

from artemis import alert, labels
from artemis.store import Store

T1, T2, T3 = labels.TACTICS[:3]
NOW = datetime(2026, 11, 29, 12, 0, 0)
URL = "http://192.0.2.1:3000"


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.chdb"))
    yield s
    s.close()


@pytest.fixture(autouse=True)
def dashboard_url(monkeypatch):
    monkeypatch.setenv("ARTEMIS_DASHBOARD_URL", URL)


def test_body_is_phrasing_counts_and_the_link_and_nothing_else():
    text = alert.body({T1: 2, T2: 1}, URL)
    assert text == (
        f"Artemis: 3 safety flags from one contact in the last 3 days - "
        f"{labels.PHRASING[T1]} (x2); {labels.PHRASING[T2]}. {URL}"
    )


def test_body_is_plain_ascii_so_it_is_not_sent_as_a_unicode_sms():
    assert alert.body({t: 1 for t in labels.TACTICS}, URL).isascii()


def test_body_lists_tactics_in_contract_order():
    text = alert.body({T3: 1, T1: 1}, URL)
    assert text.index(labels.PHRASING[T1]) < text.index(labels.PHRASING[T3])


def test_notify_sends_one_sms_built_from_the_stored_counts(store):
    for label in (T1, T2, T3):
        store.record(7, label, ts=NOW)
    sent = []
    assert alert.notify(store, 7, now=NOW, send=sent.append) is True
    assert sent == [alert.body({T1: 1, T2: 1, T3: 1}, URL)]


def test_crossing_the_threshold_twice_in_one_window_sends_one_sms(store):
    for label in (T1, T2, T3):
        store.record(7, label, ts=NOW)
    sent = []
    alert.notify(store, 7, now=NOW, send=sent.append)
    store.record(7, T1, ts=NOW + timedelta(hours=1))
    assert alert.notify(store, 7, now=NOW + timedelta(hours=1), send=sent.append) is False
    assert len(sent) == 1


def test_a_different_contact_still_alerts(store):
    sent = []
    for contact in (7, 8):
        store.record(contact, T1, ts=NOW)
        alert.notify(store, contact, now=NOW, send=sent.append)
    assert len(sent) == 2


def test_a_failed_send_is_not_remembered_so_the_next_message_retries(store):
    store.record(7, T1, ts=NOW)

    def broken(text):
        raise RuntimeError("no signal")

    with pytest.raises(RuntimeError):
        alert.notify(store, 7, now=NOW, send=broken)
    sent = []
    assert alert.notify(store, 7, now=NOW, send=sent.append) is True


def fake_vonage(monkeypatch, reply):
    requests = []

    def urlopen(request, timeout):
        requests.append(request)
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(alert.urllib.request, "urlopen", urlopen)
    for name, value in {
        "VONAGE_API_KEY": "k",
        "VONAGE_API_SECRET": "s",
        "VONAGE_FROM": "Artemis",
        "PARENT_PHONE": "4915100000000",
    }.items():
        monkeypatch.setenv(name, value)
    return requests


def test_send_sms_posts_the_text_to_the_parent_with_credentials_from_env(monkeypatch):
    requests = fake_vonage(monkeypatch, {"messages": [{"status": "0"}]})
    alert.send_sms("hello")
    assert requests[0].full_url == "https://rest.nexmo.com/sms/json"
    assert urllib.parse.parse_qs(requests[0].data.decode()) == {
        "api_key": ["k"],
        "api_secret": ["s"],
        "from": ["Artemis"],
        "to": ["4915100000000"],
        "text": ["hello"],
    }


def test_send_sms_raises_when_vonage_rejects_the_message(monkeypatch):
    fake_vonage(monkeypatch, {"messages": [{"status": "29", "error-text": "Non-Whitelisted Destination"}]})
    with pytest.raises(RuntimeError, match="Non-Whitelisted Destination"):
        alert.send_sms("hello")
