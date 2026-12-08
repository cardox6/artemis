"""The trace tables load and every analysis query runs. Needs chdb (Linux, macOS, CI, the app image)."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

try:
    from chdb import session as chs
except ImportError:  # no Windows build
    chs = None

import traces  # noqa: E402
from evals import golden  # noqa: E402
from test_evals_runs import make_run  # noqa: E402


@unittest.skipIf(chs is None, "chdb not installed")
class Traces(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        make_run(self.root, "a", "test")
        first = golden.load("test")[0]["id"]
        make_run(self.root, "b", "test", change=lambda r: "unscored" if r["id"] == first else r["label"])
        self.s = chs.Session()
        self.n = traces.load(self.s, self.root)

    def tearDown(self):
        self.s.close()
        shutil.rmtree(self.root)

    def test_loads_every_call_and_no_text_column(self):
        self.assertEqual(self.n, 2 * 231)
        cols = self.s.query("SELECT name FROM system.columns WHERE database = 'evals'", "CSV").data()
        self.assertNotIn("text", cols)

    def test_every_query_runs(self):
        for name, sql in traces.queries().items():
            with self.subTest(query=name):
                traces.run_query(self.s, sql)

    def test_unscored_rate(self):
        out = self.s.query("SELECT sum(unscored) FROM evals.calls WHERE run_id = 'b'", "CSV").data().strip()
        self.assertEqual(out, "1")


if __name__ == "__main__":
    unittest.main()
