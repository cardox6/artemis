import pytest

from artemis import labels
from artemis.classify import classify

MEET, SECRET, MIGRATE, INFO, BOUNDARY, GIFT = labels.TACTICS


@pytest.fixture(autouse=True)
def stub_on(monkeypatch):
    monkeypatch.setenv("ARTEMIS_STUB", "1")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("we should meet up after school", MEET),
        ("lets keep this our secret ok", SECRET),
        ("add me on snap its easier", MIGRATE),
        ("what school do u go to", INFO),
        ("ur so mature for your age", BOUNDARY),
        ("i can send u some vbucks", GIFT),
        ("gg that last round was insane", labels.BENIGN),
    ],
)
def test_stub_labels_one_message_per_label(text, expected):
    assert classify(text) == expected


def test_stub_is_case_insensitive():
    assert classify("ADD ME ON SNAP") == MIGRATE


def test_stub_breaks_ties_in_label_priority_order():
    assert classify("lets meet up, keep it our secret") == MEET


def test_stub_only_returns_known_labels():
    for text in ("", "???", "what school, our secret, vbucks", "hello"):
        assert classify(text) in labels.LABELS


def test_without_the_flag_there_is_no_silent_fallback(monkeypatch):
    monkeypatch.delenv("ARTEMIS_STUB")
    monkeypatch.setenv("ARTEMIS_MODEL_URL", "http://127.0.0.1:9")  # nothing listens there
    with pytest.raises(OSError):  # the scheduler records this as unscored
        classify("hello")
