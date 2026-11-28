"""On-device chDB store: one row per classified message, and the risk query over it.

A row is (ts, contact_id, label). There is no column that could hold message text, and
`record()` refuses any label outside the contract, so text cannot be smuggled in as one.
"""
import json
from datetime import datetime

from chdb import session

from artemis import labels

WINDOW_DAYS = 3
MIN_DISTINCT_TACTICS = 3
MIN_TOTAL_FLAGS = 4

_STORABLE = labels.LABELS + (labels.UNSCORED,)

# The query that decides an alert. Only tactics count: benign and unscored rows are stored
# but can never trip it. `{now}` is the only placeholder and is always an int.
RISK_QUERY = f"""
SELECT contact_id, uniqExact(label) AS distinct_tactics, count() AS total_flags
FROM artemis.events
WHERE label IN ({", ".join(f"'{t}'" for t in labels.TACTICS)})
  AND ts > toDateTime({{now}}) - INTERVAL {WINDOW_DAYS} DAY
GROUP BY contact_id
HAVING distinct_tactics >= {MIN_DISTINCT_TACTICS} OR total_flags >= {MIN_TOTAL_FLAGS}
ORDER BY contact_id
""".strip()


class Store:
    def __init__(self, path: str = "artemis.chdb"):
        self._session = session.Session(path)
        self._session.query("CREATE DATABASE IF NOT EXISTS artemis")
        self._session.query(
            "CREATE TABLE IF NOT EXISTS artemis.events "
            "(ts DateTime, contact_id Int64, label LowCardinality(String)) "
            "ENGINE = MergeTree ORDER BY (contact_id, ts)"
        )

    def record(self, contact_id, label: str, ts: datetime | None = None) -> None:
        contact_id = int(contact_id)
        if label not in _STORABLE:
            raise ValueError("not a label")
        seconds = int((ts or datetime.now()).timestamp())
        self._session.query(
            f"INSERT INTO artemis.events VALUES (toDateTime({seconds}), {contact_id}, '{label}')"
        )

    def at_risk(self, now: datetime | None = None) -> list[dict]:
        """Contacts over the threshold in the rolling window ending at `now`."""
        seconds = int((now or datetime.now()).timestamp())
        return self._rows(RISK_QUERY.format(now=seconds))

    def close(self) -> None:
        self._session.close()

    def _rows(self, sql: str) -> list[dict]:
        out = self._session.query(sql, "JSONEachRow").data()
        return [json.loads(line) for line in out.splitlines()]
