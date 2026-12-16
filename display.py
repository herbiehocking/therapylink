"""How TherapyLink looks in the terminal: colours, heading rules and boxes.

Colours and line-drawing characters are only used when the output is a
real terminal that can show them. Otherwise (output piped to a file or
another program, NO_COLOR set, or a console that cannot print the line
characters) everything falls back to plain text, so nothing can crash.
"""

import os
import sys

# ANSI codes for each style name
STYLES = {"bold": "1", "red": "31", "green": "32", "yellow": "33",
          "cyan": "36", "bright red": "91", "bright green": "92",
          "bright yellow": "93"}

# The colour for each mood score, from 6 (dark green) to 1 (dark red)
MOOD_STYLES = {6: "green", 5: "bright green", 4: "bright yellow",
               3: "yellow", 2: "bright red", 1: "red"}

LINE_CHARACTERS = "─│╭╮╰╯"


def colours_on():
    """Return True if colours should be used: a real terminal, and the
    standard NO_COLOR setting is not on."""
    return sys.stdout.isatty() and "NO_COLOR" not in os.environ


def lines_on():
    """Return True if line-drawing characters can be printed safely."""
    if not sys.stdout.isatty():
        return False
    try:
        LINE_CHARACTERS.encode(sys.stdout.encoding or "ascii")
    except (UnicodeEncodeError, LookupError):
        return False
    return True


def style(text, *names):
    """Return the text in the given styles (e.g. "bold", "red"), or
    unchanged when colours are off."""
    if not colours_on():
        return text
    codes = ";".join(STYLES[name] for name in names)
    return f"\x1b[{codes}m{text}\x1b[0m"


def heading(title):
    """Return a menu heading: the title with a line under it, or
    '=== title ===' when lines are off."""
    if not lines_on():
        return "\n" + style(f"=== {title} ===", "bold", "cyan")
    rule = "─" * min(len(title), 79)
    return "\n" + style(title, "bold", "cyan") + "\n" + style(rule, "cyan")


def box(lines, colour="cyan"):
    """Return the lines inside a rounded box (or a +-| box when lines are
    off), with the border in the given colour."""
    width = max(len(line) for line in lines)
    if lines_on():
        top, side, bottom = "╭" + "─" * (width + 2) + "╮", "│", \
            "╰" + "─" * (width + 2) + "╯"
    else:
        top = bottom = "+" + "-" * (width + 2) + "+"
        side = "|"
    rows = [style(side, colour) + " " + line.ljust(width) + " "
            + style(side, colour) for line in lines]
    return "\n".join([style(top, colour)] + rows + [style(bottom, colour)])
