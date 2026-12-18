"""Tests for appointments.py (run with: python test_appointments.py)."""

import io
import os
import shutil
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch

import appointments
import storage


def _next_weekday(d):
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


class AppointmentTests(unittest.TestCase):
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

    def valid_date(self):
        """Tomorrow or the next weekday after it, in stored format."""
        return _next_weekday(date.today() + timedelta(days=1)).isoformat()

    def valid_input(self):
        """The same day as DD/MM/YYYY, for parse_booking_date."""
        return _next_weekday(date.today()
                             + timedelta(days=1)).strftime("%d/%m/%Y")

    def add_past_booking(self, status, days_ago=1, time="10:00"):
        """Save a booking that has already started directly, as an old
        appointment would be stored."""
        booking = {"id": 99, "patient": "patient1", "mhwp": "mhwp1",
                   "date": (date.today()
                            - timedelta(days=days_ago)).isoformat(),
                   "time": time, "status": status, "cancelled_by": None}
        appointments.save_bookings([booking])
        return booking

    # -- date and time validation ------------------------------------------

    def test_valid_date_accepted(self):
        self.assertEqual(
            appointments.parse_booking_date(self.valid_input()),
            date.fromisoformat(self.valid_date()),
        )

    def test_past_date_rejected(self):
        past = (date.today() - timedelta(days=1)).strftime("%d/%m/%Y")
        with self.assertRaises(appointments.ValidationError):
            appointments.parse_booking_date(past)

    def test_too_far_ahead_rejected(self):
        far = (date.today() + timedelta(weeks=5)).strftime("%d/%m/%Y")
        with self.assertRaises(appointments.ValidationError):
            appointments.parse_booking_date(far)

    def test_weekend_rejected(self):
        d = date.today() + timedelta(days=1)
        while d.weekday() < 5:  # advance to Saturday
            d += timedelta(days=1)
        with self.assertRaises(appointments.ValidationError):
            appointments.parse_booking_date(d.strftime("%d/%m/%Y"))

    def test_fake_date_rejected(self):
        with self.assertRaises(appointments.ValidationError):
            # 2027 is not a leap year
            appointments.parse_booking_date("29/02/2027")

    def test_format_timestamp(self):
        self.assertEqual(appointments.format_timestamp("2026-12-15T18:31:10"),
                         "Tue 15 Dec 2026, 18:31")

    def test_time_without_leading_zero_accepted(self):
        self.assertEqual(appointments.parse_booking_time("9:00"), "09:00")
        self.assertEqual(appointments.parse_booking_time(" 14:00 "), "14:00")

    def test_time_off_the_slots_rejected(self):
        for text in ("16:00", "9:30", "nine", "25:00", ""):
            with self.assertRaises(appointments.ValidationError):
                appointments.parse_booking_time(text)

    def test_bad_time_rejected(self):
        with self.assertRaises(appointments.ValidationError):
            appointments.request_booking("patient1", "mhwp1",
                                         self.valid_date(), "17:00")

    # -- booking lifecycle --------------------------------------------------

    def test_request_does_not_send_email(self):
        appointments.request_booking("patient1", "mhwp1", self.valid_date(),
                                     "10:00")
        self.assertEqual(appointments.load_emails(), [])

    def test_confirm_sends_two_emails(self):
        b = appointments.request_booking("patient1", "mhwp1",
                                         self.valid_date(), "10:00")
        appointments.confirm_booking(b["id"], "mhwp1")

        emails = appointments.load_emails()
        self.assertEqual(len(emails), 2)
        self.assertEqual({e["to"] for e in emails}, {"patient1", "mhwp1"})
        self.assertEqual(
            appointments.bookings_for("mhwp1")[0]["status"],
            appointments.CONFIRMED
        )

    def test_double_booking_rejected(self):
        d = self.valid_date()
        appointments.request_booking("patient1", "mhwp1", d, "10:00")
        with self.assertRaises(appointments.ValidationError):
            appointments.request_booking("patient2", "mhwp1", d, "10:00")

    def test_patient_cancel(self):
        d = self.valid_date()
        b = appointments.request_booking("patient1", "mhwp1", d, "10:00")
        appointments.confirm_booking(b["id"], "mhwp1")
        appointments.cancel_booking(b["id"], "patient1", "not needed")

        bk = appointments.bookings_for("patient1")[0]
        self.assertEqual(bk["status"], appointments.CANCELLED)
        self.assertEqual(bk["cancelled_by"], "patient1")
        # 2 from confirmation + 2 from cancellation
        self.assertEqual(len(appointments.load_emails()), 4)

    def test_only_mhwp_can_confirm(self):
        b = appointments.request_booking("patient1", "mhwp1",
                                         self.valid_date(), "10:00")
        with self.assertRaises(appointments.ValidationError):
            appointments.confirm_booking(b["id"], "mhwp2")

    def test_confirm_only_requested(self):
        b = appointments.request_booking("patient1", "mhwp1",
                                         self.valid_date(), "10:00")
        appointments.confirm_booking(b["id"], "mhwp1")
        with self.assertRaises(appointments.ValidationError):
            appointments.confirm_booking(b["id"], "mhwp1")

    def test_third_party_cannot_cancel(self):
        b = appointments.request_booking("patient1", "mhwp1",
                                         self.valid_date(), "10:00")
        with self.assertRaises(appointments.ValidationError):
            appointments.cancel_booking(b["id"], "mhwp2")

    def test_cannot_confirm_past(self):
        b = self.add_past_booking(appointments.REQUESTED)
        with self.assertRaises(appointments.ValidationError):
            appointments.confirm_booking(b["id"], "mhwp1")

    def test_cannot_cancel_past(self):
        b = self.add_past_booking(appointments.CONFIRMED)
        with self.assertRaises(appointments.ValidationError):
            appointments.cancel_booking(b["id"], "patient1")

    def test_upcoming_only_hides_past(self):
        self.add_past_booking(appointments.CONFIRMED)
        self.assertEqual(len(appointments.bookings_for("patient1")), 1)
        self.assertEqual(
            appointments.bookings_for("patient1", upcoming_only=True), [])

    def test_earlier_today_is_not_upcoming(self):
        b = self.add_past_booking(appointments.CONFIRMED, days_ago=0,
                                  time="00:00")
        with self.assertRaises(appointments.ValidationError):
            appointments.cancel_booking(b["id"], "patient1")
        self.assertEqual(appointments.cancel_bookings_for("patient1"), [])

    def test_cannot_cancel_twice(self):
        b = appointments.request_booking("patient1", "mhwp1",
                                         self.valid_date(), "10:00")
        appointments.cancel_booking(b["id"], "patient1")
        with self.assertRaises(appointments.ValidationError):
            appointments.cancel_booking(b["id"], "patient1")

    # -- calendar -----------------------------------------------------------

    def calendar_row(self, day):
        """The list of slot marks on the calendar row for ``day`` (a date), or
        None if it has no row."""
        label = (f"{appointments.DAYS[day.weekday()]} {day.day:02d} "
                 f"{appointments.MONTHS[day.month - 1]}")
        with patch("sys.stdout", io.StringIO()):  # plain text, no colours
            text = appointments.calendar_text("mhwp1")
        for line in text.splitlines():
            if line.startswith(label):
                return line[len(label):].split()
        return None

    def test_calendar_marks_requested_and_confirmed(self):
        d = self.valid_date()
        appointments.request_booking("patient1", "mhwp1", d, "10:00")
        b = appointments.request_booking("patient2", "mhwp1", d, "11:00")
        appointments.confirm_booking(b["id"], "mhwp1")
        row = self.calendar_row(date.fromisoformat(d))
        self.assertEqual(row, [".", "R", "C", ".", ".", ".", "."])

    def test_calendar_cancelled_slot_is_free(self):
        d = self.valid_date()
        b = appointments.request_booking("patient1", "mhwp1", d, "10:00")
        appointments.cancel_booking(b["id"], "patient1")
        self.assertEqual(self.calendar_row(date.fromisoformat(d))[1], ".")

    def test_calendar_today_unavailable_and_no_weekends(self):
        text = appointments.calendar_text("mhwp1")
        if date.today().weekday() < 5:
            self.assertEqual(self.calendar_row(date.today()),
                             ["-"] * len(appointments.SLOT_TIMES))
        self.assertNotIn("Sat ", text)
        self.assertNotIn("Sun ", text)

    # -- email --------------------------------------------------------------

    def test_send_email_writes_outbox(self):
        e = appointments.send_email("patient1", "Hello", "Body text")
        outbox = os.path.join(self.tmp, "outbox", f"{e['id']}.txt")
        self.assertTrue(os.path.exists(outbox))
        with open(outbox, encoding="utf-8") as fh:
            self.assertIn("Subject: Hello", fh.read())

    # -- queries and remove helpers ----------------------------------------

    def test_bookings_for_filters(self):
        d = self.valid_date()
        appointments.request_booking("patient1", "mhwp1", d, "10:00")
        appointments.request_booking("patient2", "mhwp2", d, "11:00")

        self.assertEqual(len(appointments.bookings_for("mhwp1")), 1)
        self.assertEqual(appointments.bookings_for(
            "mhwp1", status=appointments.CONFIRMED), [])

    def test_cancel_bookings_for(self):
        d = self.valid_date()
        appointments.request_booking("patient1", "mhwp1", d, "10:00")
        appointments.request_booking("patient1", "mhwp1", d, "11:00")

        changed = appointments.cancel_bookings_for("patient1", "reallocated")
        self.assertEqual(len(changed), 2)
        for b in appointments.bookings_for("patient1"):
            self.assertEqual(b["status"], appointments.CANCELLED)
        # 2 bookings x 2 people
        self.assertEqual(len(appointments.load_emails()), 4)

    def test_remove_appointments_for(self):
        d = self.valid_date()
        appointments.request_booking("patient1", "mhwp1", d, "10:00")
        appointments.send_email("patient1", "Hi", "there")

        appointments.remove_appointments_for("patient1")
        self.assertEqual(appointments.bookings_for("patient1"), [])
        self.assertEqual(appointments.emails_for("patient1"), [])

    # -- who may book and inbox --------------------------------------------

    def _seed_users(self):
        storage.save("users", {
            "patient1": {"role": "patient", "mhwp": "mhwp1"},
            "patient2": {"role": "patient", "mhwp": None},
            "patient3": {"role": "patient", "mhwp": "mhwp9"},
            "mhwp1": {"role": "mhwp", "disabled": False},
            "mhwp9": {"role": "mhwp", "disabled": True},
            "admin": {"role": "admin"},
        })

    def test_check_can_book_returns_mhwp(self):
        self._seed_users()
        self.assertEqual(appointments.check_can_book("patient1"), "mhwp1")

    def test_check_can_book_unallocated(self):
        self._seed_users()
        with self.assertRaises(appointments.ValidationError):
            appointments.check_can_book("patient2")

    def test_check_can_book_disabled_mhwp(self):
        self._seed_users()
        with self.assertRaises(appointments.ValidationError):
            appointments.check_can_book("patient3")

    def test_check_can_book_not_patient(self):
        self._seed_users()
        with self.assertRaises(appointments.ValidationError):
            appointments.check_can_book("admin")

    def test_mark_read(self):
        e = appointments.send_email("patient1", "Hi", "body")
        appointments.mark_read(e["id"])
        self.assertTrue(appointments.load_emails()[0]["read"])

    def test_emails_for_unread_first(self):
        a = appointments.send_email("patient1", "read", "a")
        appointments.send_email("patient1", "unread", "b")
        appointments.mark_read(a["id"])
        emails = appointments.emails_for("patient1")
        self.assertEqual([e["read"] for e in emails], [False, True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
