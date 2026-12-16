"""How TherapyLink looks in the terminal: colours, heading rules and boxes.

Colours and line-drawing characters are only used when the output is a
real terminal that can show them. Otherwise (output piped to a file or
another program, NO_COLOR set, or a console that cannot print the line
characters) everything falls back to plain text, so nothing can crash.
"""

import os
import re
import shutil
import sys

# ANSI codes for each style name
STYLES = {"bold": "1", "italic": "3", "red": "31", "green": "32",
          "yellow": "33", "cyan": "36", "bright red": "91",
          "bright green": "92", "bright yellow": "93", "grey": "90",
          "light grey": "37"}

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


def terminal_width():
    """Return the terminal's width less one column (writing in the last
    column makes some consoles wrap), or 79 if it cannot be found."""
    return shutil.get_terminal_size((80, 24)).columns - 1


def heading(title, width=None):
    """Return a menu heading: the title with a line under it as wide as
    the terminal (or width, if given), or '=== title ===' when lines are
    off."""
    if not lines_on():
        return "\n" + style(f"=== {title} ===", "bold", "cyan")
    return "\n" + style(title, "bold", "cyan") + "\n" + rule(
        width or terminal_width())


def subheading(title):
    """Return a sub-heading: the title in bold, or '--- title ---' when
    lines are off."""
    if not lines_on():
        return f"\n--- {title} ---"
    return "\n" + style(title, "bold")


def rule(width):
    """Return a line of the given width, or '' when lines are off."""
    return style("─" * width, "cyan") if lines_on() else ""


def banner(title, text, width):
    """Return the title (in bold) and text on one line, in a rounded box of
    the given width (or a +-| box when lines are off)."""
    plain = f"{title} {text}"
    if not lines_on():
        return box([plain], width=width)
    gap = " " * (width - 4 - len(plain))
    side = style("│", "cyan")
    return "\n".join([style("╭" + "─" * (width - 2) + "╮", "cyan"),
                      f"{side} {style(title, 'bold')} {text}{gap} {side}",
                      style("╰" + "─" * (width - 2) + "╯", "cyan")])


def visible_length(text):
    """Return how many characters of text show on screen (colour codes
    take no space)."""
    return len(re.sub(r"\x1b\[[0-9;]*m", "", text))


def box(lines, colour="cyan", width=None):
    """Return the lines inside a rounded box (or a +-| box when lines are
    off), with the border in the given colour; width stretches the box to
    that many characters. Lines may contain colours."""
    width = max(max(visible_length(line) for line in lines),
                (width or 0) - 4)
    if lines_on():
        top, side, bottom = "╭" + "─" * (width + 2) + "╮", "│", \
            "╰" + "─" * (width + 2) + "╯"
    else:
        top = bottom = "+" + "-" * (width + 2) + "+"
        side = "|"
    rows = [style(side, colour) + " " + line
            + " " * (width - visible_length(line)) + " "
            + style(side, colour) for line in lines]
    return "\n".join([style(top, colour)] + rows + [style(bottom, colour)])
