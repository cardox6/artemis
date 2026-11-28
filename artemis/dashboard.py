"""The parent dashboard: one page and one JSON endpoint, served from the scheduler's process.

chDB locks its directory to one process, so the dashboard cannot open the store itself. And
the HTTP server runs on its own thread, so it never touches the store either: the scheduler
builds a snapshot with `state()` after each message and the server only hands that out.
"""
import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from artemis import labels
from artemis.store import (
    MIN_DISTINCT_TACTICS,
    MIN_TOTAL_FLAGS,
    RISK_QUERY,
    UNKNOWN_MIN_DISTINCT_TACTICS,
    UNKNOWN_MIN_TOTAL_FLAGS,
    WINDOW_DAYS,
    Store,
)

PAGE = Path(__file__).resolve().parent.parent / "dashboard" / "index.html"


def state(store: Store, now: datetime | None = None, detector_online: bool = True) -> dict:
    """Everything the page shows. Labels, counts and contact ids only, never message text."""
    alerting = {row["contact_id"] for row in store.at_risk(now)}
    contacts: dict[int, dict] = {}
    for row in store.window_counts(now):
        entry = contacts.setdefault(
            row["contact_id"],
            {
                "contact_id": row["contact_id"],
                "known": True,
                "alerting": row["contact_id"] in alerting,
                "counts": dict.fromkeys(labels.LABELS, 0),
            },
        )
        entry["known"] = entry["known"] and bool(row["known"])
        if row["label"] in entry["counts"]:  # unscored is shown by the banner, not a counter
            entry["counts"][row["label"]] = row["n"]
    return {
        "contacts": list(contacts.values()),
        "labels": list(labels.LABELS),
        "phrasing": labels.PHRASING,
        "window_days": WINDOW_DAYS,
        "risk_query": RISK_QUERY,
        "thresholds": {
            "saved": {"distinct": MIN_DISTINCT_TACTICS, "flags": MIN_TOTAL_FLAGS},
            "unsaved": {"distinct": UNKNOWN_MIN_DISTINCT_TACTICS, "flags": UNKNOWN_MIN_TOTAL_FLAGS},
        },
        "detector_online": detector_online,
    }


class Board:
    """Holds the latest snapshot. Replacing the dict is atomic, so no lock is needed."""

    def __init__(self) -> None:
        self.snapshot: dict = {"contacts": [], "detector_online": True}


def server(board: Board, host: str = "0.0.0.0", port: int = 3000) -> ThreadingHTTPServer:
    page = PAGE.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/":
                self._send(200, "text/html; charset=utf-8", page)
            elif self.path == "/state":
                self._send(200, "application/json", json.dumps(board.snapshot).encode())
            else:
                self._send(404, "text/plain", b"not found")

        def _send(self, status: int, kind: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args) -> None:  # 500 ms polling would flood the terminal
            pass

    return ThreadingHTTPServer((host, port), Handler)
