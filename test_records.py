"""Tests for records.py: the mood chart, the dashboard and patient records
(run with: python -m unittest)."""

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta

import records
import storage
from users import MHWP, Patient


def days_ago(days):
    """The date a number of days before today, as YYYY-MM-DD."""
    return (date.today() - timedelta(days=days)).isoformat()


def days_ahead(days):
    """The date a number of days after today, as YYYY-MM-DD."""
    return (date.today() + timedelta(days=days)).isoformat()


class RecordsTests(unittest.TestCase):
    def setUp(self):
        """Point the shared storage at an empty temporary folder, so the real
        data is never touched."""
        self.tmp = tempfile.mkdtemp()
        self.real_data_dir = storage.DATA_DIR
        storage.DATA_DIR = self.tmp

    def tearDown(self):
        """Put the storage folder back and delete the temporary one."""
        storage.DATA_DIR = self.real_data_dir
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- helpers ------------------------------------------------------------

    def booking(self, booking_id, patient, date_str, status):
        """A booking with mhwp1 at 10:00, as appointments.py stores it."""
        return {"id": booking_id, "patient": patient, "mhwp": "mhwp1",
                "date": date_str, "time": "10:00", "status": status,
                "cancelled_by": None}

    def dashboard_output(self):
        """Run mhwp1's dashboard with two patients and one other MHWP's
        patient, and return what it printed."""
        users = {
            "mhwp1": MHWP("mhwp1", "", "James", "Okafor", "james@example.com"),
            "patient1": Patient("patient1", "", "Amelia", "Hughes",
                                "amelia@example.com", "tom@example.com",
                                "mhwp1"),
            "patient2": Patient("patient2", "", "Oliver", "Bennett",
                                "oliver@example.com", "grace@example.com",
                                "mhwp1"),
            "patient3": Patient("patient3", "", "Chloe", "Wright",
                                "chloe@example.com", "mark@example.com",
                                "mhwp2"),
        }
        storage.save("moods", [{"patient": "patient1", "date": days_ago(1),
                                "score": 5, "comment": ""}])
        storage.save("records",
                     {"patient1": {"conditions": ["Anxiety"], "notes": []}})
        storage.save("bookings",
                     [self.booking(1, "patient1", days_ahead(7), "confirmed")])
        output = io.StringIO()
        with redirect_stdout(output):
            records.dashboard(users["mhwp1"], users)
        return output.getvalue()

    # -- mood chart ---------------------------------------------------------

    def test_mood_chart_with_no_entries(self):
        self.assertIn("No moods recorded",
                      records.mood_chart([], date.today()))

    def test_mood_chart_average_and_lowest(self):
        entries = [{"date": days_ago(1), "score": 5},
                   {"date": days_ago(3), "score": 2}]
        chart = records.mood_chart(entries, date.today())
        self.assertIn("Average 3.5", chart)
        self.assertIn("lowest 2", chart)

    def test_mood_chart_shows_14_days_and_gaps(self):
        chart = records.mood_chart([{"date": days_ago(1), "score": 4}],
                                   date.today())
        lines = chart.splitlines()
        # 14 days, a blank line, then the average line
        self.assertEqual(len(lines), 16)
        self.assertEqual(sum("no entry" in line for line in lines), 13)

    # -- latest mood and upcoming appointments ------------------------------

    def test_latest_mood_is_the_most_recent(self):
        moods = [{"date": days_ago(5), "score": 2},
                 {"date": days_ago(1), "score": 6},
                 {"date": days_ago(3), "score": 4}]
        self.assertEqual(records.latest_mood(moods)["score"], 6)
        self.assertIsNone(records.latest_mood([]))

    def test_upcoming_appointments_leaves_out_past_cancelled_and_others(self):
        storage.save("bookings", [
            self.booking(1, "patient1", days_ahead(3), "requested"),
            self.booking(2, "patient1", days_ahead(4), "cancelled"),
            self.booking(3, "patient1", days_ago(2), "confirmed"),
            self.booking(4, "patient2", days_ahead(3), "confirmed"),
        ])
        self.assertEqual(
            [b["id"] for b in records.upcoming_appointments("patient1")], [1])

    # -- records ------------------------------------------------------------

    def test_remove_record_for(self):
        storage.save("records",
                     {"patient1": {"conditions": ["Anxiety"], "notes": []},
                      "patient2": {"conditions": [], "notes": []}})
        records.remove_record_for("patient1")
        self.assertEqual(list(storage.load("records")), ["patient2"])

    # -- dashboard ----------------------------------------------------------

    def test_dashboard_summary_shows_each_patient(self):
        output = self.dashboard_output()
        self.assertIn("Dashboard: 2 patient(s)", output)
        self.assertIn("Amelia Hughes", output)
        self.assertIn("Light green (Good)", output)
        self.assertIn("Oliver Bennett", output)

    def test_dashboard_says_none_for_missing_data(self):
        oliver_row = [line for line in self.dashboard_output().splitlines()
                      if line.startswith("Oliver Bennett")][0]
        # no conditions, moods, questionnaires or appointments
        self.assertEqual(oliver_row.split().count("none"), 5)

    def test_dashboard_shows_questionnaire_scores_and_history(self):
        storage.save("screenings", [
            {"patient": "patient1", "questionnaire": "PHQ-9",
             "timestamp": "2026-11-18T18:30:00", "answers": [1] * 7 + [0, 0]},
            {"patient": "patient1", "questionnaire": "PHQ-9",
             "timestamp": "2026-12-02T18:30:00",
             "answers": [2] * 6 + [1, 0, 0]}])
        output = self.dashboard_output()
        self.assertIn("13 (Moderate)", output)
        self.assertIn("PHQ-9: 7 (Mild) on 18 Nov -> 13 (Moderate) on 02 Dec, "
                      "up 6", output)
        self.assertIn("No questionnaires completed.", output)  # Oliver

    def test_dashboard_lists_alerts_not_yet_reviewed(self):
        storage.save("alerts", [
            {"id": 1, "patient": "patient1", "reason": "test reason",
             "urgent": True, "sent_to": "mhwp1",
             "timestamp": "2026-12-15T18:31:00", "reviewed": False},
            {"id": 2, "patient": "patient2", "reason": "old reason",
             "urgent": False, "sent_to": "mhwp1",
             "timestamp": "2026-12-14T09:00:00", "reviewed": True}])
        output = self.dashboard_output()
        self.assertIn("Wellbeing alerts not yet reviewed (1)", output)
        self.assertIn("URGENT  Tue 15 Dec 2026, 18:31", output)
        self.assertNotIn("old reason", output)

    def test_dashboard_only_shows_the_mhwps_own_patients(self):
        self.assertNotIn("Chloe Wright", self.dashboard_output())


if __name__ == "__main__":
    unittest.main()
