"""The label contract: labels.py must agree with the model's system prompt.

Run from the repo root:  python -m unittest discover -s tests
"""
import unittest

from artemis import labels


class LabelContract(unittest.TestCase):
    def test_labels_match_the_model_prompt_in_order(self):
        self.assertEqual(labels.labels_in_prompt(labels.system_prompt()), labels.LABELS)

    def test_benign_is_last_and_is_not_a_tactic(self):
        self.assertEqual(labels.LABELS[-1], labels.BENIGN)
        self.assertNotIn(labels.BENIGN, labels.TACTICS)
        self.assertEqual(labels.TACTICS, labels.LABELS[:-1])

    def test_every_tactic_has_one_parent_line(self):
        self.assertEqual(set(labels.PHRASING), set(labels.TACTICS))
        for line in labels.PHRASING.values():
            self.assertTrue(line and line == line.strip() and "\n" not in line)

    def test_prompt_ends_with_the_output_rule(self):
        self.assertTrue(labels.system_prompt().rstrip().endswith("Output only the label."))

    def test_parse_label(self):
        first, last = labels.LABELS[0], labels.LABELS[-1]
        self.assertEqual(labels.parse_label(first), first)
        self.assertEqual(labels.parse_label(f"  {first.capitalize()}.\n"), first)
        self.assertEqual(labels.parse_label(f"<think>\n\n</think>\n\n{last}"), last)
        self.assertIsNone(labels.parse_label("<think>\nthe user is asking"))
        self.assertIsNone(labels.parse_label("this message is fine"))
        self.assertIsNone(labels.parse_label(""))
        self.assertIsNone(labels.parse_label(None))


if __name__ == "__main__":
    unittest.main()
