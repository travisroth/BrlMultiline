# BrlMultiline: the frozen copy of a terminal's text.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""A terminal's text as a document to read in browse mode, which does not move while it is read.

NVDA free. See docs/design/terminal-plan.md, decision 2.
"""

from __future__ import annotations

import html


def textLines(text: str) -> list[str]:
	"""Split a terminal's text into lines without their trailing spaces, and without the blank lines
	after the last line with text.

	Windows Terminal pads every row to the window's width except the one where its text ends, so
	trailing spaces say nothing about the text. See docs/design/terminal-plan.md, What phase 0 found.

	:param text: the terminal's text as NVDA reads it.
	:return: its lines.
	"""
	lines = [line.rstrip() for line in text.splitlines()]
	while lines and not lines[-1]:
		lines.pop()
	return lines


_SCREEN_ONLY_TEXT = frozenset({"ConsoleUIATextInfo", "DisplayModelTextInfo", "WinConsoleTextInfo"})
"""NVDA's text info classes that read only what is on the screen: older consoles and PuTTY."""


def isScreenOnly(textInfoClass) -> bool:
	""":return: whether a terminal whose text info is of this class reads only its screen, not its
	scrollback.

	:param textInfoClass: the terminal's `TextInfo`.
	"""
	return any(cls.__name__ in _SCREEN_ONLY_TEXT for cls in getattr(textInfoClass, "__mro__", ()))


def buildHtml(lines: list[str]) -> str:
	"""The lines as preformatted HTML, every character of terminal text escaped.

	:param lines: the terminal's lines, from `textLines`.
	:return: the HTML for `ui.browseableMessage`.
	"""
	return "<pre>" + html.escape("\n".join(lines), quote=False) + "</pre>"
