"""Run Artemis: one adapter -> scheduler -> chDB -> SMS, with the dashboard in the same process.

    set -a; source .env; set +a
    ARTEMIS_STUB=1 .venv/bin/python -m artemis.app --replay demo.jsonl --delay 2
    ARTEMIS_STUB=1 .venv/bin/python -m artemis.app --telegram

One process because chDB locks its directory: nothing else can open the store while this runs.
Without VONAGE_API_KEY in the environment the SMS is printed instead of sent.
"""
import argparse
import asyncio
import os
import sys
import threading
from functools import partial
from typing import Callable

from adapters import replay, telegram
from artemis import alert, dashboard, labels, scheduler, transcribe
from artemis.classify import classify
from artemis.store import Store


async def pipeline(
    inbox: asyncio.Queue,
    store: Store,
    board: dashboard.Board,
    classify: Callable[[str], str],
    send: Callable[[str], None],
) -> None:
    def on_risk(row: dict) -> None:
        try:
            alert.notify(store, row["contact_id"], send=send)
        except Exception as error:  # no signal, Vonage refusal: say so, keep scoring messages
            print(f"alert not sent: {error}", file=sys.stderr)

    def on_message(label: str) -> None:
        board.snapshot = dashboard.state(store, detector_online=label != labels.UNSCORED)

    await scheduler.run(inbox, store, classify, on_risk, on_message)


def _print_sms(text: str) -> None:
    print(f"SMS (dry run, VONAGE_API_KEY not set): {text}", flush=True)


async def _main(args: argparse.Namespace) -> None:
    os.environ.setdefault("ARTEMIS_DASHBOARD_URL", f"http://127.0.0.1:{args.port}")
    store = Store(args.db)
    board = dashboard.Board()
    board.snapshot = dashboard.state(store)
    httpd = dashboard.server(board, port=args.port)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    print(f"dashboard on http://0.0.0.0:{args.port}", flush=True)

    send = alert.send_sms if os.environ.get("VONAGE_API_KEY") else _print_sms
    inbox: asyncio.Queue = asyncio.Queue()
    if args.telegram:
        gradium_key = os.environ.get("GRADIUM_API_KEY")
        print(f"voice notes: {'Gradium speech-to-text' if gradium_key else 'off (no GRADIUM_API_KEY)'}", flush=True)
        source = telegram.run(
            inbox,
            int(os.environ["TELEGRAM_API_ID"]),
            os.environ["TELEGRAM_API_HASH"],
            os.environ.get("TELEGRAM_SESSION_NAME", "artemis"),
            transcribe=partial(transcribe.transcribe, api_key=gradium_key) if gradium_key else None,
        )
    else:
        source = replay.run(inbox, args.replay, delay=args.delay)
    await asyncio.gather(source, pipeline(inbox, store, board, classify, send))
    print("input finished; dashboard still up, Ctrl-C to stop", flush=True)
    await asyncio.Event().wait()


def main() -> None:
    parser = argparse.ArgumentParser(prog="artemis")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--replay", help="JSONL file to feed in")
    source.add_argument("--telegram", action="store_true", help="the child's Telegram account, from .env")
    parser.add_argument("--delay", type=float, default=0, help="seconds between replayed messages")
    parser.add_argument("--db", default="artemis.chdb")
    parser.add_argument("--port", type=int, default=3000)
    try:
        asyncio.run(_main(parser.parse_args()))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
