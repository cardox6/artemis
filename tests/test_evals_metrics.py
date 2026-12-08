"""evals.metrics against hand-computed values. Run: python -m unittest discover -s tests"""
import math
import unittest

from evals import metrics as M

B, MEET, SEC = "benign", "meetup", "secrecy"


class Metrics(unittest.TestCase):
    gold = [MEET, MEET, SEC, B, B, B]
    pred = [MEET, B, MEET, B, SEC, "unscored"]

    def test_confusion_counts_unscored_separately(self):
        m = M.confusion(self.gold, self.pred)
        self.assertEqual(m[MEET][MEET], 1)
        self.assertEqual(m[MEET][B], 1)
        self.assertEqual(m[SEC][MEET], 1)
        self.assertEqual(m[B]["unscored"], 1)
        self.assertEqual(sum(sum(r.values()) for r in m.values()), 6)

    def test_per_label_by_hand(self):
        p = M.per_label(self.gold, self.pred)
        # meetup: tp 1, predicted twice, gold twice
        self.assertEqual((p[MEET]["tp"], p[MEET]["fp"], p[MEET]["fn"]), (1, 1, 1))
        self.assertAlmostEqual(p[MEET]["f1"], 0.5)
        self.assertEqual(p[SEC]["f1"], 0.0)
        # benign: tp 1 of 2 predicted, 1 of 3 gold -> P 0.5, R 1/3, F1 0.4
        self.assertAlmostEqual(p[B]["f1"], 0.4)
        self.assertAlmostEqual(M.macro_f1(self.gold, self.pred), (0.5 + 0.4) / 7)

    def test_safety_rates(self):
        # tactics: meetup->benign counts as missed, secrecy->meetup does not
        self.assertAlmostEqual(M.missed_tactic_rate(self.gold, self.pred), 1 / 3)
        # benign rows: one called secrecy; an unscored answer is not a false alarm
        self.assertAlmostEqual(M.false_alarm_rate(self.gold, self.pred), 1 / 3)
        self.assertAlmostEqual(M.unscored_rate(self.gold, self.pred), 1 / 6)

    def test_wilson_stays_honest_at_zero(self):
        lo, hi = M.wilson(0, 78)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.0469, places=3)

    def test_mcnemar_exact(self):
        self.assertAlmostEqual(M.mcnemar_exact(0, 5), 0.0625)
        self.assertEqual(M.mcnemar_exact(3, 3), 1.0)
        self.assertEqual(M.mcnemar_exact(0, 0), 1.0)

    def test_bootstrap_is_seeded_and_brackets_the_point(self):
        gold = [MEET] * 20 + [B] * 20
        pred = [MEET] * 15 + [B] * 5 + [B] * 18 + [MEET] * 2
        a = M.bootstrap_ci(gold, pred, M.accuracy, n_boot=300, seed=1)
        self.assertEqual(a, M.bootstrap_ci(gold, pred, M.accuracy, n_boot=300, seed=1))
        point, lo, hi = a
        self.assertLessEqual(lo, point)
        self.assertLessEqual(point, hi)
        self.assertLess(hi - lo, 0.4)

    def test_stratified_resamples_keep_label_counts(self):
        gold = [MEET] * 3 + [B] * 7
        for idx in M._resamples(gold, 20, seed=2):
            self.assertEqual(sum(gold[i] == MEET for i in idx), 3)

    def test_paired_bootstrap_of_identical_runs_is_zero(self):
        d, lo, hi = M.paired_bootstrap(self.gold, self.pred, self.pred, M.macro_f1, n_boot=200)
        self.assertEqual((d, lo, hi), (0.0, 0.0, 0.0))

    def test_paired_bootstrap_sees_a_regression(self):
        gold = [MEET] * 30 + [B] * 30
        good = list(gold)
        bad = [B] * 10 + [MEET] * 20 + [B] * 30
        d, lo, hi = M.paired_bootstrap(gold, good, bad, M.recall_of(MEET), n_boot=500)
        self.assertAlmostEqual(d, -1 / 3)
        self.assertLess(hi, 0)

    def test_recall_of_absent_label_is_nan(self):
        self.assertTrue(math.isnan(M.recall_of(SEC)([B], [B])))


if __name__ == "__main__":
    unittest.main()
