"""Run folders, the diff report and the gate, on temporary runs built from the real golden set."""
import shutil
import tempfile
import unittest
from pathlib import Path

from evals import check, golden, report, runs


def make_run(root, run_id, split, change=None, prompt=None):
    rows = golden.load(split)
    calls = []
    for r in rows:
        pred = change(r) if change else r["label"]
        calls.append({"row_id": r["id"], "split": split, "repeat": 0, "gold": r["label"], "pred": pred,
                      "correct": int(pred == r["label"])})
    meta = {"created": "test", "source": "test", "model": {"name": "test", "sha256": "x"},
            "prompt_sha256": prompt or golden.prompt_sha(),
            "dataset": {"split": split, "sha256": golden.dataset_sha(split), "rows": len(rows)}}
    d = runs.write(run_id, calls, meta, root)
    runs.write_metrics(d, runs.score(d, n_boot=200))
    return d


class RunsAndGate(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.root)

    def policy(self, base, cand):
        return {"baseline": {"test": base}, "candidate": {"test": cand}, "resamples": 300, "seed": 13,
                "metrics": ["macro_f1", "missed_tactic_rate", "false_alarm_rate", "recall_meetup"],
                "seed_noise": {"values": {"macro_f1": 0.008}}}

    def test_run_folder_round_trip_carries_no_text(self):
        d = make_run(self.root, "perfect", "test")
        header = (d / "predictions.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
        self.assertNotIn("text", header)
        _, gold, pred = runs.aligned(d)
        self.assertEqual(gold, pred)
        self.assertEqual(runs.score(d, n_boot=200)["correct"], 231)
        with self.assertRaises(FileExistsError):
            make_run(self.root, "perfect", "test")

    def test_gate_passes_an_identical_candidate(self):
        make_run(self.root, "base", "test")
        make_run(self.root, "same", "test")
        ok, lines = report.gate(self.policy("base", "same"), self.root)
        self.assertTrue(ok, lines)

    def test_gate_fails_when_meetup_is_missed(self):
        make_run(self.root, "base", "test")
        make_run(self.root, "worse", "test", change=lambda r: "benign" if r["label"] == "meetup" and r["id"] < "t-8" else r["label"])
        ok, lines = report.gate(self.policy("base", "worse"), self.root)
        self.assertFalse(ok)
        self.assertTrue(any(l.startswith("  FAIL recall_meetup") for l in lines), lines)

    def test_gate_fails_on_unparseable_answers(self):
        make_run(self.root, "base", "test")
        first = golden.load("test")[0]["id"]
        make_run(self.root, "broken", "test", change=lambda r: "unscored" if r["id"] == first else r["label"])
        ok, lines = report.gate(self.policy("base", "broken"), self.root)
        self.assertFalse(ok)

    def test_diff_lists_flips_and_refuses_other_sets(self):
        a = make_run(self.root, "a", "test")
        first = golden.load("test")[0]
        b = make_run(self.root, "b", "test", change=lambda r: "meetup" if r["id"] == first["id"] else r["label"])
        c = report.compare(a, b, n_boot=200)
        self.assertEqual([f["row_id"] for f in c["flips"]], [first["id"]])
        self.assertIn(first["id"], report.markdown(c))
        self.assertNotIn(first["text"], report.markdown(c))
        other = make_run(self.root, "ch", "challenge")
        with self.assertRaises(ValueError):
            report.compare(a, other)

    def test_check_binds_the_prompt(self):
        make_run(self.root, "base", "test")
        make_run(self.root, "stale", "test", prompt="0" * 64)
        self.assertEqual(check.problems(self.policy("base", "base"), self.root), [])
        found = check.problems(self.policy("base", "stale"), self.root)
        self.assertTrue(any("another prompt" in p for p in found), found)

    def test_check_finds_text_in_a_run(self):
        d = make_run(self.root, "leaky", "test")
        (d / "notes.txt").write_text(golden.load("test")[3]["text"], encoding="utf-8")
        found = check.problems(self.policy("leaky", "leaky"), self.root)
        self.assertTrue(any("golden messages appear" in p for p in found), found)


class CommittedEvidence(unittest.TestCase):
    """The same checks CI runs, on the committed run folders."""

    def test_golden_sets_verify(self):
        self.assertEqual(golden.verify(), [])

    def test_committed_runs_reproduce_and_bind(self):
        self.assertEqual(check.problems(report.load_policy(golden.ROOT / "evals" / "gate.json")), [])


if __name__ == "__main__":
    unittest.main()
