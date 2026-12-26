import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from keohunter import Opportunity, dedupe, extract_deadline, score_opportunity


class DeadlineTests(unittest.TestCase):
    def test_iso_date(self):
        self.assertEqual(extract_deadline("Deadline 2027-03-01"), "2027-03-01")

    def test_long_date(self):
        self.assertEqual(extract_deadline("Entries close March 1, 2027"), "2027-03-01")

    def test_no_date(self):
        self.assertIsNone(extract_deadline("Rolling applications"))


class ScoringTests(unittest.TestCase):
    def test_vietnam_global_scores_positive(self):
        opp = Opportunity(
            title="AI Hackathon",
            url="https://example.com/a",
            category="contests",
            snippet="Open worldwide including Vietnam. Cash prize. Deadline March 1, 2027.",
        )
        scored = score_opportunity(opp, today=date(2026, 12, 27))
        self.assertGreater(scored.score, 0)
        self.assertEqual(scored.deadline, "2027-03-01")

    def test_us_only_scores_negative(self):
        opp = Opportunity(
            title="Sweepstakes",
            url="https://example.com/b",
            category="giveaways",
            snippet="US residents only. Entry fee applies.",
        )
        scored = score_opportunity(opp, today=date(2026, 12, 27))
        self.assertLess(scored.score, 0)

    def test_past_deadline_penalized(self):
        opp = Opportunity(
            title="Old contest",
            url="https://example.com/c",
            category="contests",
            snippet="Worldwide cash prize. Deadline 2020-01-01.",
        )
        scored = score_opportunity(opp, today=date(2026, 12, 27))
        self.assertLess(scored.score, 0)


class DedupeTests(unittest.TestCase):
    def test_dedupe_keeps_best_score(self):
        low = Opportunity(title="A", url="https://example.com/x", category="contests", score=1)
        high = Opportunity(title="A", url="https://example.com/x/", category="contests", score=5)
        result = dedupe([low, high])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].score, 5)


if __name__ == "__main__":
    unittest.main()
