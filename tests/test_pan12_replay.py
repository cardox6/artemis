"""The PAN-2012 reader: parses the corpus layout, and refuses XML that declares entities."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import pan12_replay  # noqa: E402

CORPUS = """<conversations>
  <conversation id="c1">
    <message line="1"><author>a</author><time>10:00</time><text>hi &amp; bye</text></message>
  </conversation>
</conversations>"""

BOMB = """<?xml version="1.0"?>
<!DOCTYPE conversations [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;">]>
<conversations><conversation id="c1">&lol2;</conversation></conversations>"""


def test_conversations_are_read_from_the_corpus_layout(tmp_path):
    path = tmp_path / "corpus.xml"
    path.write_text(CORPUS)
    assert list(pan12_replay.iter_conversations(str(path))) == [("c1", [("1", "a", "hi & bye")])]


def test_xml_that_declares_entities_is_refused(tmp_path):
    path = tmp_path / "bomb.xml"
    path.write_text(BOMB)
    with pytest.raises(Exception, match="(?i)entit"):
        list(pan12_replay.iter_conversations(str(path)))
