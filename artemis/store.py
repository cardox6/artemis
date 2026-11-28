"""On-device chDB store: one row per classified message, and the risk query over it.

A row is (ts, contact_id, known, label). `known` is 1 when the sender is in the child's
saved contacts. There is no column that could hold message text, and
`record()` refuses any label outside the contract, so text cannot be smuggled in as one.
"""
import json
from datetime import datetime

from chdb import session

from artemis import labels

WINDOW_DAYS = 3
# Saved contacts get a higher bar, never an exemption: a groomer can ask to be saved.
MIN_DISTINCT_TACTICS = 3
MIN_TOTAL_FLAGS = 4
UNKNOWN_MIN_DISTINCT_TACTICS = 2
UNKNOWN_MIN_TOTAL_FLAGS = 3

_STORABLE = labels.LABELS + (labels.UNSCORED,)
_TACTICS_SQL = ", ".join(f"'{t}'" for t in labels.TACTICS)

# The query that decides an alert. Only tactics count: benign and unscored rows are stored
# but can never trip it. A contact counts as known only if every flag in the window came
# while they were saved. `{now}` is the only placeholder and is always an int.
RISK_QUERY = f"""
SELECT contact_id, min(known) AS known, uniqExact(label) AS distinct_tactics, count() AS total_flags
FROM artemis.events
WHERE label IN ({_TACTICS_SQL})
  AND ts > toDateTime({{now}}) - INTERVAL {WINDOW_DAYS} DAY
GROUP BY contact_id
HAVING known = 1 AND (distinct_tactics >= {MIN_DISTINCT_TACTICS} OR total_flags >= {MIN_TOTAL_FLAGS})
    OR known = 0 AND (distinct_tactics >= {UNKNOWN_MIN_DISTINCT_TACTICS} OR total_flags >= {UNKNOWN_MIN_TOTAL_FLAGS})
ORDER BY contact_id
""".strip()


class Store:
    def __init__(self, path: str = "artemis.chdb"):
        self._session = session.Session(path)
        self._session.query("CREATE DATABASE IF NOT EXISTS artemis")
        self._session.query(
            "CREATE TABLE IF NOT EXISTS artemis.events "
            "(ts DateTime, contact_id Int64, known UInt8, label LowCardinality(String)) "
            "ENGINE = MergeTree ORDER BY (contact_id, ts)"
        )
        self._session.query(
            "CREATE TABLE IF NOT EXISTS artemis.alerts (ts DateTime, contact_id Int64) "
            "ENGINE = MergeTree ORDER BY (contact_id, ts)"
        )

    def record(self, contact_id, label: str, ts: datetime | None = None, known: bool = False) -> None:
        contact_id = int(contact_id)
        if label not in _STORABLE:
            raise ValueError("not a label")
        self._session.query(
            f"INSERT INTO artemis.events VALUES "
            f"(toDateTime({_seconds(ts)}), {contact_id}, {int(bool(known))}, '{label}')"
        )

    def at_risk(self, now: datetime | None = None) -> list[dict]:
        """Contacts over the threshold in the rolling window ending at `now`."""
        return self._rows(RISK_QUERY.format(now=_seconds(now)))

    def tactic_counts(self, contact_id, now: datetime | None = None) -> dict[str, int]:
        """Flags per tactic for one contact inside the window. What the parent is shown."""
        rows = self._rows(
            "SELECT label, count() AS n FROM artemis.events "
            f"WHERE contact_id = {int(contact_id)} AND label IN ({_TACTICS_SQL}) "
            f"AND ts > toDateTime({_seconds(now)}) - INTERVAL {WINDOW_DAYS} DAY "
            "GROUP BY label"
        )
        return {row["label"]: row["n"] for row in rows}

    def window_counts(self, now: datetime | None = None) -> list[dict]:
        """Every label per contact inside the window, benign and unscored included. For the dashboard."""
        return self._rows(
            "SELECT contact_id, min(known) AS known, label, count() AS n FROM artemis.events "
            f"WHERE ts > toDateTime({_seconds(now)}) - INTERVAL {WINDOW_DAYS} DAY "
            "GROUP BY contact_id, label ORDER BY contact_id, label"
        )

    def record_alert(self, contact_id, ts: datetime | None = None) -> None:
        self._session.query(
            f"INSERT INTO artemis.alerts VALUES (toDateTime({_seconds(ts)}), {int(contact_id)})"
        )

    def alerted(self, contact_id, now: datetime | None = None) -> bool:
        """True if this contact already triggered an alert inside the window ending at `now`."""
        rows = self._rows(
            "SELECT count() AS n FROM artemis.alerts "
            f"WHERE contact_id = {int(contact_id)} "
            f"AND ts > toDateTime({_seconds(now)}) - INTERVAL {WINDOW_DAYS} DAY"
        )
        return rows[0]["n"] > 0

    def reset(self) -> None:
        """Empty both tables, alert de-dup included. For re-running the demo between takes."""
        self._session.query("TRUNCATE TABLE artemis.events")
        self._session.query("TRUNCATE TABLE artemis.alerts")

    def close(self) -> None:
        self._session.close()

    def _rows(self, sql: str) -> list[dict]:
        out = self._session.query(sql, "JSONEachRow").data()
        return [json.loads(line) for line in out.splitlines()]


def _seconds(when: datetime | None) -> int:
    return int((when or datetime.now()).timestamp())
