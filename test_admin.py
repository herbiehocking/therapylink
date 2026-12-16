"""Tests for admin.py (run with: python test_admin.py)."""

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import admin
import alerts
import storage


class AdminTests(unittest.TestCase):
    def setUp(self):
        """Point the shared storage at a temporary folder holding the sample
        data."""
        self.tmp = tempfile.mkdtemp()
        self.real_data_dir = storage.DATA_DIR
        storage.DATA_DIR = self.tmp
        for name, data in storage.sample_data().items():
            storage.save(name, data)
        self.users = storage.load_users()

    def tearDown(self):
        """Put the storage folder back and delete the temporary one."""
        storage.DATA_DIR = self.real_data_dir
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_quietly(self, function, user):
        """Call an admin function as the given user and return what it
        printed."""
        output = io.StringIO()
        with redirect_stdout(output):
            function(user, self.users)
        return output.getvalue()

    def run_with_input(self, function, typed):
        """Call an admin function as the admin, typing the given answers, and
        return what it printed."""
        with patch("builtins.input", side_effect=typed):
            return self.run_quietly(function, self.users["admin"])

    def test_disabled_mhwp_is_not_offered(self):
        self.users["mhwp1"].disabled = True
        # patient6, then back
        output = self.run_with_input(admin.allocate_patient, ["6", "0"])
        self.assertNotIn("(mhwp1)", output)
        self.assertIn("(mhwp2)", output)
        self.assertIsNone(storage.load_users()["patient6"].mhwp)

    def test_no_enabled_mhwps(self):
        for username in ("mhwp1", "mhwp2", "mhwp3"):
            self.users[username].disabled = True
        # stops before asking anything
        output = self.run_with_input(admin.allocate_patient, [])
        self.assertIn("There are no enabled MHWPs to allocate patients to.",
                      output)

    def test_empty_lists_say_so(self):
        # every patient and MHWP deleted
        self.users = {"admin": self.users["admin"]}
        self.assertEqual(self.run_with_input(admin.change_user_status, []),
                         "\nThere are no patients or MHWPs to disable or "
                         "enable.\n")
        self.assertEqual(self.run_with_input(admin.edit_user_details, []),
                         "\nThere are no patients or MHWPs to edit.\n")
        self.assertEqual(self.run_with_input(admin.delete_user, []),
                         "\nThere are no patients or MHWPs to delete.\n")

    def test_allocating_to_the_same_mhwp_says_already(self):
        # patient1 is already with mhwp1
        output = self.run_with_input(admin.allocate_patient, ["1", "1"])
        self.assertIn("Amelia Hughes is already allocated to James Okafor.",
                      output)

    def test_only_admin_passes_the_check(self):
        with redirect_stdout(io.StringIO()):
            self.assertTrue(admin.is_admin(self.users["admin"]))
            self.assertFalse(admin.is_admin(self.users["patient1"]))
            self.assertFalse(admin.is_admin(self.users["mhwp1"]))

    def test_deleting_a_patient_removes_their_alerts(self):
        alerts.raise_alert("patient4", "x")
        self.run_with_input(admin.delete_user, ["7", "1"])  # Mohammed Khan
        self.assertEqual(alerts.alerts_for(["patient4"],
                                           include_reviewed=True), [])

    def test_non_admins_are_refused_and_nothing_changes(self):
        before = storage.load("users")
        functions = (admin.allocate_patient, admin.edit_user_details,
                     admin.delete_user, admin.change_user_status,
                     admin.show_admin_summary)
        for function in functions:
            for username in ("patient1", "mhwp1"):
                output = self.run_quietly(function, self.users[username])
                self.assertEqual(output,
                                 "Permission Denied: Admin Access Required\n")
        self.assertEqual(storage.load("users"), before)

    def test_admin_can_see_the_summary(self):
        output = self.run_quietly(admin.show_admin_summary,
                                  self.users["admin"])
        self.assertIn("Patients: 6", output)
        self.assertIn("MHWPs: 3", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
