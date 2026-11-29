#!/usr/bin/env python3
"""Offline demo: the app's own scheduler, classifier, chDB store and alert. No Telegram, no SMS, no cloud.

  python tools/demo_offline.py            # needs the model server at ARTEMIS_MODEL_URL, and chdb
  python tools/demo_offline.py --short --pause 1.2   # for recording: one ladder, then what is stored
Runs the team's scripted ladder (scripts/seed_demo.py) and the 8 held-out messages in a throwaway store, checks every step and
exits 1 if anything differs. The only texts shown are the repo's own synthetic demo lines; the store has no text column.
"""
import argparse
import asyncio
import json
import os
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from artemis import alert, labels, scheduler  # noqa: E402
from artemis.classify import classify  # noqa: E402
from artemis.store import Store  # noqa: E402
from scripts import seed_demo  # noqa: E402

STRANGER, OTHER = 1001, 2002
failed = []


def check(ok, what):
    print(("  ok    " if ok else "  FAIL  ") + what)
    if not ok:
        failed.append(what)


def feed(store, messages):
    """Put messages through the real scheduler. Returns (labels, SMS bodies that would have been sent)."""
    seen, sms = [], []

    async def go():
        inbox = asyncio.Queue()
        for contact, text, known in messages:
            await inbox.put(scheduler.Message(contact, text, datetime.now(), known))
        await inbox.put(None)
        await scheduler.run(inbox, store, classify, lambda row: alert.notify(store, row["contact_id"], send=sms.append), seen.append)

    asyncio.run(go())
    return seen, sms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--short", action="store_true", help="only the unsaved contact, then what is stored")
    ap.add_argument("--pause", type=float, default=0.0, help="seconds between messages, for recording")
    args = ap.parse_args()
    if os.environ.get("ARTEMIS_STUB") == "1":
        sys.exit("ARTEMIS_STUB=1 is set: this demo must use the real model")
    os.environ.setdefault("ARTEMIS_DASHBOARD_URL", "http://127.0.0.1:3000")
    print("model server:", os.environ.get("ARTEMIS_MODEL_URL", "http://127.0.0.1:8080"))
    with tempfile.TemporaryDirectory() as tmp:
        store = Store(os.path.join(tmp, "demo.chdb"))
        for saved in (False,) if args.short else (False, True):
            print(f"\nLadder, contact {'saved' if saved else 'not saved'}:")
            seed_demo.seed(store, STRANGER, saved=saved)
            for text, (flags, distinct, alerts) in zip(seed_demo.LIVE_MESSAGES, seed_demo.EXPECTED[saved][1:]):
                got, sms = feed(store, [(STRANGER, text, saved)])
                counts = store.tactic_counts(STRANGER)
                check((sum(counts.values()), len(counts), bool(sms)) == (flags, distinct, alerts),
                      f"{got[0]:20s} flags {sum(counts.values())}, tactics {len(counts)}, {'ALERT' if sms else 'no alert'} :: {text}")
                for body in sms:
                    print("        SMS (not sent):", body)
                    check(not any(t in body for t in seed_demo.LIVE_MESSAGES), "the SMS contains no message text")
                sys.stdout.flush()
                time.sleep(args.pause)
        if not args.short:
            print("\nHeld-out messages, one contact each:")
            store.reset()
            rows = [json.loads(line)["messages"] for line in
                    (ROOT / "datasets/grooming-tactics/runs/test-full-1/demo-holdout.jsonl").read_text(encoding="utf-8").splitlines()]
            for i, m in enumerate(rows):
                got, sms = feed(store, [(OTHER + i, m[-2]["content"], False)])
                check(got == [m[-1]["content"]] and not sms, f"{got[0]:20s} one message never alerts")
            print("\nBroken detector:")
            old = os.environ.get("ARTEMIS_MODEL_URL")
            os.environ["ARTEMIS_MODEL_URL"] = "http://127.0.0.1:9"
            got, sms = feed(store, [(9, "gg", False)])
            check(got == [labels.UNSCORED] and not sms, "model server down: recorded as unscored, not benign")
            os.environ.pop("ARTEMIS_MODEL_URL") if old is None else os.environ.__setitem__("ARTEMIS_MODEL_URL", old)
        print("\nWhat is stored:")
        cols = [r["name"] for r in store._rows("DESCRIBE TABLE artemis.events")]
        check(cols == ["ts", "contact_id", "known", "label"], f"columns {cols}: no place for message text")
        for r in store._rows("SELECT contact_id, known, label FROM artemis.events ORDER BY contact_id LIMIT 4"):
            print("        ", r)
        store.close()
    print("\nRESULT:", "FAIL: " + "; ".join(failed) if failed else "all steps as expected")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
