"""Tests for display.py (run with: python -m unittest)."""

import io
import os
import unittest
from datetime import date, timedelta
from unittest.mock import patch

import re

import display
import records


class FakeTerminal(io.StringIO):
    """An output stream that says it is a terminal with a given
    encoding."""

    def __init__(self, encoding):
        super().__init__()
        self._encoding = encoding

    @property
    def encoding(self):
        return self._encoding

    def isatty(self):
        return True


class DisplayTests(unittest.TestCase):
    """Tests for colours, headings and boxes, and their plain fallbacks."""

    def test_plain_text_when_output_is_not_a_terminal(self):
        # the unit tests' output is not a terminal, so nothing is styled
        self.assertEqual(display.style("hi", "red"), "hi")
        self.assertEqual(display.heading("Menu"), "\n=== Menu ===")
        self.assertEqual(display.box(["a", "bcd"]),
                         "+-----+\n| a   |\n| bcd |\n+-----+")
        self.assertEqual(display.banner("a", "b", 7),
                         display.box(["a b"], width=7))
        self.assertEqual(display.rule(5), "")

    def test_lines_need_a_terminal_that_can_print_them(self):
        with patch("sys.stdout", FakeTerminal("utf-8")):
            self.assertTrue(display.lines_on())
        with patch("sys.stdout", FakeTerminal("ascii")):
            self.assertFalse(display.lines_on())

    def test_no_color_turns_colours_off(self):
        with patch("sys.stdout", FakeTerminal("utf-8")), \
                patch.dict("os.environ", {"NO_COLOR": "1"}):
            self.assertEqual(display.style("hi", "red"), "hi")

    def test_styled_heading_and_box_in_a_terminal(self):
        with patch("sys.stdout", FakeTerminal("utf-8")), \
                patch.dict("os.environ", clear=True):
            self.assertEqual(display.style("hi", "bold", "red"),
                             "\x1b[1;31mhi\x1b[0m")
            title = display.heading("Menu")
            self.assertIn("\x1b[1;36mMenu\x1b[0m", title)
            self.assertIn("────", title)
            self.assertTrue(display.heading("Menu", 20).endswith(
                "─" * 20 + "\x1b[0m"))
            lines = display.banner("Hi", "there", 14).splitlines()
            self.assertEqual(lines[0], "\x1b[36m╭────────────╮\x1b[0m")
            self.assertIn("\x1b[1mHi\x1b[0m there  ", lines[1])
            self.assertEqual(lines[2], "\x1b[36m╰────────────╯\x1b[0m")
            self.assertIn("╭" + "─" * 28 + "╮",
                          display.box(["hello"], width=30))
            box = display.box(["hello"])
            self.assertIn("╭───────╮", box)
            self.assertIn("╰───────╯", box)

    def test_coloured_mood_chart_lines_up_like_the_plain_one(self):
        today = date.today()
        entries = [{"date": (today - timedelta(days=n)).isoformat(),
                    "score": score} for n, score in ((1, 6), (2, 1))]
        plain = records.mood_chart(entries, today)
        with patch("sys.stdout", FakeTerminal("utf-8")), \
                patch.dict("os.environ", clear=True):
            coloured = records.mood_chart(entries, today)
        self.assertIn("\x1b[32m######", coloured)
        self.assertEqual(re.sub(r"\x1b\[[0-9;]*m", "", coloured), plain)

    def test_terminal_width_leaves_the_last_column_free(self):
        with patch("shutil.get_terminal_size",
                   return_value=os.terminal_size((100, 24))):
            self.assertEqual(display.terminal_width(), 99)


if __name__ == "__main__":
    unittest.main(verbosity=2)
