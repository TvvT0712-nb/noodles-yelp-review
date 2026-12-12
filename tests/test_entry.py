"""Tests for the noodle Yelp-review entry (stdlib unittest, pytest-safe).

Gate (kit RULES.txt): /output/entry.txt is UTF-8 text of 1..199
characters, not only whitespace. Judge brief: Yelp-style review,
star rating worked into the voice, first person from inside the
packet, sharp detail from that particular night, fresh angle, one
payoff that follows from the setup.
"""

import importlib.util
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("main", ROOT / "main.py")
main = importlib.util.module_from_spec(spec)
sys.modules["main"] = main
spec.loader.exec_module(main)


class TestEntry(unittest.TestCase):
    def test_pool_large_and_every_candidate_passes_gate(self):
        self.assertGreaterEqual(len(main.CANDIDATES), 15)
        for line in main.CANDIDATES:
            self.assertTrue(1 <= len(line) <= 199, line)
            self.assertEqual(line.strip(), line)
            self.assertNotIn("\n", line)
            line.encode("utf-8")

    def test_winner_one_line_within_limit(self):
        line = main.best_line()
        self.assertTrue(1 <= len(line) <= 199)
        self.assertNotIn("\n", line)

    def test_winner_star_rating_in_voice(self):
        line = main.best_line()
        self.assertTrue(
            "★" in line
            or re.search(r"\b(one|two|three|four|five) stars?\b", line, re.I)
        )

    def test_winner_first_person_from_packet(self):
        self.assertRegex(main.best_line(), r"\b(I|I'm|me|my|us)\b")

    def test_winner_names_exact_night(self):
        self.assertRegex(main.best_line(), r"(?i)\b[12]:\d{2}\s?a\.?m\.?\b")

    def test_winner_avoids_brief_examples_and_stock(self):
        line = main.best_line().lower()
        for stock in (
            "third packet this week",
            "unwashed mug",
            "assignment due at nine",
            "you're broke",
            "you are broke",
            "lazy",
            "college kid",
            "ramen diet",
            "u up",
            "his ex",
        ):
            self.assertNotIn(stock, line)

    def test_scoring_penalises_stock(self):
        stock = "★★☆☆☆ I'm instant noodles and you're broke and lazy at 2am, lol."
        self.assertGreater(main.score(main.best_line()), main.score(stock))

    def test_write_entry_exact(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "entry.txt"
            main.write_entry(out)
            self.assertEqual(out.read_text(encoding="utf-8"), main.best_line())

    def test_deterministic(self):
        self.assertEqual(main.best_line(), main.best_line())
        self.assertEqual(main.ranked(), main.ranked())


if __name__ == "__main__":
    unittest.main()
