"""Reset the store and seed two days of history for one demo contact, so the live ladder alerts on message 4.

    # app stopped (chDB lets one process open the store)
    .venv/bin/python -m scripts.seed_demo --contact 123456789 --saved     # or --unsaved
    # then start the app with --telegram and type LIVE_MESSAGES from the contact's account

Wipes every contact's events and the sent-alert list, so each take starts the same way.
--saved / --unsaved must match whether the child has that contact saved in Telegram: live
messages carry Telegram's answer, and one unsaved row lowers the bar for the whole window.
To find the contact id, send one ordinary message and read it off the dashboard card; the
reset removes that row again.

The arithmetic (flags, distinct tactics, alerting), checked by tests/test_seed_demo.py:

                        saved contact             not saved
                        bar: 3 distinct / 4 flags bar: 2 distinct / 3 flags
    seed (2 days)       1 gift flag + benign      benign only
                        1, 1, no                  0, 0, no
    1  gift offer       2, 1, no                  1, 1, no
    2  maths test       2, 1, no  (benign)        1, 1, no
    3  gift offer       3, 1, no                  2, 1, no
    4  pick-up offer    4, 2, ALERT (4 flags)     3, 2, ALERT (both)

Each message carries one tactic only, so the first-tactic-wins ordering cannot relabel any of them.
Message 2 is a paraphrase, not the train.jsonl seed row.
"""
import argparse
from datetime import datetime, timedelta

from artemis import labels
from artemis.store import Store

GIFT = labels.TACTICS[-1]

LIVE_MESSAGES = (
    "gg!! want me to get u some vbucks for the new season",
    "pls keep it quiet that i failed the maths test, my mum would freak",
    "for real ill send u a gift card tonight, just say which one",
    "i could pick u up after practice tmrw, its on my way",
)

EXPECTED = {
    True: [(1, 1, False), (2, 1, False), (2, 1, False), (3, 1, False), (4, 2, True)],
    False: [(0, 0, False), (1, 1, False), (1, 1, False), (2, 1, False), (3, 2, True)],
}


def seed(store: Store, contact_id: int, saved: bool, now: datetime | None = None) -> None:
    now = now or datetime.now()
    store.reset()
    for hours_ago in (50, 49, 47, 26, 25):
        store.record(contact_id, labels.BENIGN, ts=now - timedelta(hours=hours_ago), known=saved)
    if saved:
        store.record(contact_id, GIFT, ts=now - timedelta(hours=48), known=saved)


def main() -> None:
    parser = argparse.ArgumentParser(prog="seed_demo")
    parser.add_argument("--contact", type=int, required=True, help="the demo contact's Telegram user id")
    saved = parser.add_mutually_exclusive_group(required=True)
    saved.add_argument("--saved", action="store_true", help="the child has this contact saved")
    saved.add_argument("--unsaved", action="store_true", help="the child has not saved this contact")
    parser.add_argument("--db", default="artemis.chdb")
    args = parser.parse_args()

    store = Store(args.db)
    seed(store, args.contact, saved=args.saved)
    store.close()
    print(f"seeded contact {args.contact} ({'saved' if args.saved else 'not saved'}); alerts cleared")
    for (flags, distinct, alerting), text in zip(EXPECTED[args.saved][1:], LIVE_MESSAGES):
        print(f"  {text!r:75} -> {flags} flags, {distinct} tactics{', ALERT' if alerting else ''}")


if __name__ == "__main__":
    main()
