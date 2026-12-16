"""Tests for screening.py (run with: python -m unittest)."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import screening
from validation import ValidationError


class ScreeningTests(unittest.TestCase):
    """Tests for PHQ-9 and GAD-7 scoring, bands and questions."""

    def test_question_counts(self):
        self.assertEqual(len(screening.QUESTIONNAIRES["PHQ-9"]["questions"]),
                         9)
        self.assertEqual(len(screening.QUESTIONNAIRES["GAD-7"]["questions"]),
                         7)

    def test_highest_band_matches_the_highest_possible_score(self):
        for code, questionnaire in screening.QUESTIONNAIRES.items():
            highest = 3 * len(questionnaire["questions"])
            self.assertEqual(questionnaire["bands"][-1][0], highest, code)

    def test_phq9_band_boundaries(self):
        expected = {0: "Minimal", 4: "Minimal", 5: "Mild", 9: "Mild",
                    10: "Moderate", 14: "Moderate",
                    15: "Moderately severe", 19: "Moderately severe",
                    20: "Severe", 27: "Severe"}
        for total, band in expected.items():
            self.assertEqual(screening.severity("PHQ-9", total), band, total)

    def test_gad7_band_boundaries(self):
        expected = {0: "Minimal", 4: "Minimal", 5: "Mild", 9: "Mild",
                    10: "Moderate", 14: "Moderate", 15: "Severe",
                    21: "Severe"}
        for total, band in expected.items():
            self.assertEqual(screening.severity("GAD-7", total), band, total)

    def test_impossible_totals_and_codes_refused(self):
        for code, total in (("PHQ-9", 28), ("GAD-7", 22), ("PHQ-9", -1),
                            ("XYZ", 3)):
            with self.assertRaises(ValidationError):
                screening.severity(code, total)

    def test_total_score(self):
        self.assertEqual(screening.total_score([0, 1, 2, 3, 3]), 9)

    def test_crisis_support_only_for_phq9_question_9(self):
        calm = [0] * 9
        risk = [0] * 8 + [1]
        self.assertFalse(screening.needs_crisis_support("PHQ-9", calm))
        self.assertTrue(screening.needs_crisis_support("PHQ-9", risk))
        self.assertFalse(screening.needs_crisis_support("GAD-7", [3] * 7))

    def ask(self, typed):
        """Run the GAD-7 with the given answers typed in; return the result
        and what it printed."""
        output = io.StringIO()
        with patch("builtins.input", side_effect=typed), \
                redirect_stdout(output):
            result = screening.ask_questionnaire("GAD-7")
        return result, output.getvalue()

    def test_answers_are_scored_0_to_3(self):
        result, output = self.ask(["1", "2", "3", "4", "1", "1", "x", "2"])
        self.assertEqual(result, [0, 1, 2, 3, 0, 0, 1])
        self.assertIn("GAD-7 question 7 of 7", output)
        self.assertIn("Please enter a number from 0 to 4.", output)

    def test_cancel_part_way_returns_none(self):
        result, _ = self.ask(["2", "0"])
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
