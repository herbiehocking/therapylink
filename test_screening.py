"""Tests for screening.py (run with: python -m unittest)."""

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import screening
import storage
from users import Patient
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


class SavedResultTests(unittest.TestCase):
    """Tests for saving results and the patient's questionnaire screens."""

    def setUp(self):
        """Point the shared storage at an empty temporary folder."""
        self.tmp = tempfile.mkdtemp()
        self.real_data_dir = storage.DATA_DIR
        storage.DATA_DIR = self.tmp
        storage.save("users", storage.sample_data()["users"])
        self.amelia = Patient("patient1", "", "Amelia", "Hughes",
                              "amelia@example.com", "tom@example.com")

    def tearDown(self):
        """Put the storage folder back and delete the temporary one."""
        storage.DATA_DIR = self.real_data_dir
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_menu(self, function, typed):
        """Call a screen for Amelia with the given answers typed in; return
        what it printed."""
        output = io.StringIO()
        with patch("builtins.input", side_effect=typed), \
                redirect_stdout(output):
            function(self.amelia)
        return output.getvalue()

    def test_same_day_result_is_replaced(self):
        screening.save_result("patient1", "GAD-7", [0] * 7)
        screening.save_result("patient1", "GAD-7", [1] * 7)
        screening.save_result("patient1", "PHQ-9", [0] * 9)
        self.assertEqual(len(screening.results_for("patient1")), 2)
        self.assertEqual(screening.results_for("patient1", "GAD-7")[0]
                         ["answers"], [1] * 7)

    def test_results_oldest_first_and_removed_on_delete(self):
        storage.save("screenings", [
            {"patient": "patient1", "questionnaire": "GAD-7",
             "timestamp": "2026-12-10T09:00:00", "answers": [1] * 7},
            {"patient": "patient1", "questionnaire": "GAD-7",
             "timestamp": "2026-12-01T09:00:00", "answers": [0] * 7},
            {"patient": "patient2", "questionnaire": "GAD-7",
             "timestamp": "2026-12-05T09:00:00", "answers": [0] * 7}])
        dates = [r["timestamp"][:10]
                 for r in screening.results_for("patient1")]
        self.assertEqual(dates, ["2026-12-01", "2026-12-10"])
        screening.remove_screenings_for("patient1")
        self.assertEqual(screening.results_for("patient1"), [])
        self.assertEqual(len(screening.results_for("patient2")), 1)

    def test_completing_shows_the_score_and_band(self):
        output = self.run_menu(lambda user: screening.take_questionnaire(
            user, "GAD-7"), ["2"] * 7)
        self.assertIn("Your GAD-7 score is 7 out of 21: Mild.", output)
        self.assertIn("not a diagnosis", output)
        self.assertNotIn("Samaritans", output)

    def test_crisis_contacts_shown_for_phq9_question_9(self):
        output = self.run_menu(lambda user: screening.take_questionnaire(
            user, "PHQ-9"), ["1"] * 8 + ["2"])
        self.assertIn("Samaritans", output)
        self.assertIn("999", output)
        self.assertIn("your MHWP and your emergency contact have been told",
                      output)

    def test_severe_score_alerts_the_mhwp_but_mild_does_not(self):
        mild = self.run_menu(lambda user: screening.take_questionnaire(
            user, "GAD-7"), ["2"] * 7)
        self.assertNotIn("been told", mild)
        severe = self.run_menu(lambda user: screening.take_questionnaire(
            user, "PHQ-9"), ["4"] * 8 + ["1"])
        self.assertIn("Severe.", severe)
        self.assertIn("So that you get support, your MHWP has been told.",
                      severe)
        self.assertNotIn("Samaritans", severe)

    def test_asks_before_replacing_today_and_keep_changes_nothing(self):
        screening.save_result("patient1", "GAD-7", [3] * 7)
        output = self.run_menu(lambda user: screening.take_questionnaire(
            user, "GAD-7"), ["2"])
        self.assertIn("already completed the GAD-7 today", output)
        self.assertEqual(screening.results_for("patient1")[0]["answers"],
                         [3] * 7)

    def test_past_results_screen(self):
        self.assertIn("not completed any questionnaires",
                      self.run_menu(screening.view_results, []))
        screening.save_result("patient1", "PHQ-9", [2] * 9)
        self.assertIn("PHQ-9  18/27  Moderately severe",
                      self.run_menu(screening.view_results, []))

    def test_latest_summary_and_history(self):
        self.assertEqual(screening.latest_summary("patient1", "GAD-7"), "none")
        self.assertIsNone(screening.history_line("patient1", "GAD-7"))
        storage.save("screenings", [
            {"patient": "patient1", "questionnaire": "GAD-7",
             "timestamp": "2026-12-01T09:00:00", "answers": [2] * 7},
            {"patient": "patient1", "questionnaire": "GAD-7",
             "timestamp": "2026-12-10T09:00:00", "answers": [1] * 7}])
        self.assertEqual(screening.latest_summary("patient1", "GAD-7"),
                         "7 (Mild)")
        self.assertEqual(screening.history_line("patient1", "GAD-7"),
                         "GAD-7: 14 (Moderate) on 01 Dec -> 7 (Mild) on "
                         "10 Dec, down 7")

    def test_history_with_no_change(self):
        for day in ("01", "10"):
            storage.save("screenings", storage.load("screenings") + [
                {"patient": "patient1", "questionnaire": "GAD-7",
                 "timestamp": f"2026-12-{day}T09:00:00", "answers": [1] * 7}])
        self.assertTrue(screening.history_line("patient1", "GAD-7")
                        .endswith(", no change"))

    def test_sample_results_are_valid(self):
        for result in storage.sample_data()["screenings"]:
            code = result["questionnaire"]
            questions = screening.QUESTIONNAIRES[code]["questions"]
            self.assertEqual(len(result["answers"]), len(questions))
            self.assertTrue(all(0 <= a <= 3 for a in result["answers"]))
            screening.severity(code, screening.total_score(result["answers"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
