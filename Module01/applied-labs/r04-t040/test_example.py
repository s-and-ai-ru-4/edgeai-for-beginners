import unittest

from example import preflight


# Explicit expected-result table: (text, budget, retained, removed_count, truncated)
CASES = [
    ("one two three four", 3, ["one", "two", "three"], 1, True),   # required case
    ("", 3, [], 0, False),                                         # empty input
    ("one two", 5, ["one", "two"], 0, False),                      # under budget
    ("one two three", 3, ["one", "two", "three"], 0, False),       # exact boundary
    ("  one \t two\nthree  ", 2, ["one", "two"], 1, True),         # messy whitespace
    ("one two", 0, [], 2, True),                                   # zero budget
]


class TestPreflight(unittest.TestCase):
    def test_expected_table(self):
        for text, budget, retained, removed, truncated in CASES:
            with self.subTest(text=text, budget=budget):
                r = preflight(text, budget)
                self.assertEqual(r["retained"], retained)
                self.assertEqual(r["removed_count"], removed)
                self.assertEqual(r["truncated"], truncated)

    def test_independent_calculation(self):
        # Simpler independent approach: str.split() plus arithmetic, same inputs.
        for text, budget, *_ in CASES:
            with self.subTest(text=text, budget=budget):
                words = text.split()
                r = preflight(text, budget)
                self.assertEqual(r["retained"], words[:budget])
                self.assertEqual(r["removed_count"], max(0, len(words) - budget))

    def test_negative_budget_rejected(self):
        with self.assertRaises(ValueError):
            preflight("one two", -1)

    def test_label_says_approximation(self):
        self.assertIn("approximation", preflight("a", 1)["tokenizer"])


if __name__ == "__main__":
    unittest.main()
