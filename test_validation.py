"""Tests for the new-account checks in validation.py (run with: python -m
unittest)."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import validation
from validation import ValidationError


class NewAccountTests(unittest.TestCase):
    """Tests for choosing a username and password when registering."""

    taken = {"admin", "patient1", "mhwp1"}

    def ask(self, function, typed, *args):
        """Call an ask_ function with the given answers typed in; return
        its result and what it printed."""
        output = io.StringIO()
        with patch("builtins.input", side_effect=typed), \
                redirect_stdout(output):
            result = function(*args)
        return result, output.getvalue()

    def test_username_accepted_in_lower_case(self):
        self.assertEqual(validation.check_username(" Alex99 ", self.taken),
                         "alex99")

    def test_username_length_checked(self):
        for name in ("ab", "a" * 21):
            with self.assertRaises(ValidationError):
                validation.check_username(name, self.taken)

    def test_username_must_start_with_a_letter_and_be_plain(self):
        for name in ("9lives", "alex_1", "alex smith", "élodie"):
            with self.assertRaises(ValidationError):
                validation.check_username(name, self.taken)

    def test_taken_username_refused_in_any_case(self):
        with self.assertRaises(ValidationError):
            validation.check_username("Patient1", self.taken)

    def test_ask_username_asks_again_then_accepts(self):
        result, output = self.ask(validation.ask_username,
                                  ["patient1", "newpatient"], "Username: ",
                                  self.taken)
        self.assertEqual(result, "newpatient")
        self.assertIn("already taken", output)

    def test_ask_username_zero_goes_back(self):
        result, _ = self.ask(validation.ask_username, ["0"], "Username: ",
                             self.taken)
        self.assertIsNone(result)

    def test_short_password_refused(self):
        with self.assertRaises(ValidationError):
            validation.check_new_password("abc")
        validation.check_new_password("abcd")

    def test_password_must_be_typed_the_same_twice(self):
        result, output = self.ask(validation.ask_new_password,
                                  ["abc", "secret1", "secret2", "secret1",
                                   "secret1"])
        self.assertEqual(result, "secret1")
        self.assertIn("at least 4 characters", output)
        self.assertIn("do not match", output)

    def test_password_zero_goes_back(self):
        result, _ = self.ask(validation.ask_new_password, ["0"])
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
