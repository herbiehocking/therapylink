"""Tests for alerts.py (run with: python -m unittest)."""

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from unittest.mock import patch

import alerts
import appointments
import storage
import wellbeing


def days_ago(days):
    """Return the date a number of days before today, as YYYY-MM-DD."""
    return (date.today() - timedelta(days=days)).isoformat()


class AlertTests(unittest.TestCase):
    """Tests for spotting risks and raising alerts."""

    def setUp(self):
        """Point the shared storage at a temporary folder holding the sample
        data."""
        self.tmp = tempfile.mkdtemp()
        self.real_data_dir = storage.DATA_DIR
        storage.DATA_DIR = self.tmp
        for name, data in storage.sample_data().items():
            storage.save(name, data)
        storage.save("emails", [])

    def tearDown(self):
        """Put the storage folder back and delete the temporary one."""
        storage.DATA_DIR = self.real_data_dir
        shutil.rmtree(self.tmp, ignore_errors=True)

    def emails_to(self, to):
        """Return the subjects of the emails sent to a username or
        address."""
        return [e["subject"] for e in appointments.load_emails()
                if e["to"] == to]

    def test_low_mood_streak(self):
        today = date.today()
        low = [{"date": days_ago(n), "score": s}
               for n, s in ((0, 1), (1, 2), (2, 2))]
        self.assertTrue(alerts.low_mood_streak(low, today))
        self.assertFalse(alerts.low_mood_streak(low[:2], today))  # 2 days
        better = low[:2] + [{"date": days_ago(2), "score": 3}]
        self.assertFalse(alerts.low_mood_streak(better, today))
        gap = [low[0], low[2], {"date": days_ago(3), "score": 1}]
        self.assertFalse(alerts.low_mood_streak(gap, today))

    def test_alert_goes_to_the_mhwp(self):
        alert = alerts.raise_alert("patient1", "Severe PHQ-9 score (21)")
        self.assertEqual(alert["sent_to"], "mhwp1")
        self.assertEqual(self.emails_to("mhwp1"),
                         ["Wellbeing alert: Amelia Hughes"])
        self.assertEqual(self.emails_to("tom.hughes@example.com"), [])

    def test_urgent_alert_also_emails_the_emergency_contact(self):
        alerts.raise_alert("patient1", "PHQ-9 question 9", urgent=True)
        self.assertEqual(self.emails_to("mhwp1"),
                         ["URGENT Wellbeing alert: Amelia Hughes"])
        self.assertEqual(self.emails_to("tom.hughes@example.com"),
                         ["Please check on Amelia"])

    def test_admin_told_when_there_is_no_enabled_mhwp(self):
        self.assertEqual(alerts.raise_alert("patient6", "x")["sent_to"],
                         "admin")  # unallocated
        users = storage.load_users()
        users["mhwp1"].disabled = True
        storage.save_users(users)
        self.assertEqual(alerts.raise_alert("patient1", "x")["sent_to"],
                         "admin")

    def test_same_reason_only_once_a_day(self):
        first = alerts.raise_alert("patient1", "x")
        self.assertEqual(alerts.raise_alert("patient1", "x")["id"],
                         first["id"])
        alerts.raise_alert("patient1", "y")
        self.assertEqual(len(self.emails_to("mhwp1")), 2)
        self.assertIsNone(alerts.raise_alert("nobody", "x"))

    def test_who_was_told(self):
        self.assertEqual(alerts.who_was_told(
            {"sent_to": "mhwp1", "urgent": True}),
            "So that you get support, your MHWP and your emergency contact "
            "have been told.")
        self.assertIn("the TherapyLink admin has been told",
                      alerts.who_was_told({"sent_to": "admin",
                                           "urgent": False}))

    def test_three_very_low_moods_alert_the_mhwp(self):
        storage.save("moods", [
            {"patient": "patient1", "date": days_ago(n), "score": 2,
             "comment": ""} for n in (1, 2)])
        output = io.StringIO()
        with patch("builtins.input", side_effect=["1", "rough day"]), \
                redirect_stdout(output):
            wellbeing.record_mood(storage.load_users()["patient1"])
        self.assertIn("your MHWP has been told", output.getvalue())
        self.assertEqual(self.emails_to("mhwp1"),
                         ["Wellbeing alert: Amelia Hughes"])

    def test_review_and_remove(self):
        first = alerts.raise_alert("patient1", "x")
        alerts.raise_alert("patient2", "y")
        self.assertEqual(len(alerts.alerts_for(["patient1", "patient2"])), 2)
        self.assertTrue(alerts.mark_reviewed(first["id"]))
        self.assertFalse(alerts.mark_reviewed(999))
        self.assertEqual([a["patient"] for a in alerts.alerts_for(
            ["patient1", "patient2"])], ["patient2"])
        self.assertEqual(len(alerts.alerts_for(["patient1"],
                                               include_reviewed=True)), 1)
        alerts.remove_alerts_for("patient1")
        self.assertEqual(alerts.alerts_for(["patient1"],
                                           include_reviewed=True), [])

    def test_describe_and_review_menu(self):
        alert = alerts.raise_alert("patient1", "severe PHQ-9 score (21 out "
                                   "of 27)")
        self.assertTrue(alerts.describe(alert).startswith("Alert "))
        self.assertIn("Amelia Hughes: severe PHQ-9 score (21 out of 27)",
                      alerts.describe(alert))
        users = storage.load_users()
        output = io.StringIO()
        with patch("builtins.input", side_effect=["1"]), \
                redirect_stdout(output):
            alerts.review_menu(users["mhwp1"], users)
        self.assertIn("Alert marked as reviewed.", output.getvalue())
        self.assertIn("There are no wellbeing alerts to review.",
                      output.getvalue())
        self.assertEqual(alerts.alerts_for(["patient1"]), [])

    def test_mhwp_only_reviews_their_own_patients(self):
        alerts.raise_alert("patient3", "x")  # Chloe is mhwp2's patient
        users = storage.load_users()
        output = io.StringIO()
        with patch("builtins.input", side_effect=[]), \
                redirect_stdout(output):
            alerts.review_menu(users["mhwp1"], users)
        self.assertIn("There are no wellbeing alerts to review.",
                      output.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
