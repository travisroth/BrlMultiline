# BrlMultiline: the frozen copy of a terminal's text.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""A terminal's text as a document to read in browse mode, which does not move while it is read.

NVDA free. See docs/design/terminal-plan.md, decision 2.
"""

from __future__ import annotations

import html

from . import terminalMarks


def textLines(text: str) -> list[str]:
	"""Split a terminal's text into lines as `terminalMarks.splitLines` does, without the blank lines
	after the last line with text.

	:param text: the terminal's text as NVDA reads it.
	:return: its lines.
	"""
	return terminalMarks.withoutTrailingBlanks(terminalMarks.splitLines(text))


_SCREEN_ONLY_TEXT = frozenset({"ConsoleUIATextInfo", "DisplayModelTextInfo", "WinConsoleTextInfo"})
"""NVDA's text info classes that read only what is on the screen: older consoles and PuTTY."""


def isScreenOnly(textInfoClass) -> bool:
	""":return: whether a terminal whose text info is of this class reads only its screen, not its
	scrollback.

	:param textInfoClass: the terminal's `TextInfo`.
	"""
	return any(cls.__name__ in _SCREEN_ONLY_TEXT for cls in getattr(textInfoClass, "__mro__", ()))


MARKED_LEVEL = 2
"""The heading level of a command whose Enter the add-on watched."""

FROM_PROMPT_LEVEL = 3
"""The heading level of a command found by its prompt alone, a weaker boundary. See decision 8."""


def commandHeadings(commands: list[terminalMarks.Placed]) -> dict[int, int]:
	""":return: the heading level of each command's line, by its index.

	:param commands: the commands, from `terminalMarks.Pane.commands`.
	"""
	return {
		placed.promptAt: FROM_PROMPT_LEVEL if placed.mark.isFromPrompt else MARKED_LEVEL
		for placed in commands
		if placed.promptAt >= 0
	}


def _escape(text: str) -> str:
	return html.escape(text, quote=False)


def buildHtml(lines: list[str], headings: dict[int, int] | None = None) -> str:
	"""The lines as preformatted HTML, every character of terminal text escaped.

	:param lines: the terminal's lines, from `textLines`.
	:param headings: the heading level of each line that is a heading, by its index; the lines
		between them stay preformatted.
	:return: the HTML for `ui.browseableMessage`.
	"""
	headings = headings or {}
	parts = []
	start = 0
	for index in sorted(headings):
		if not start <= index < len(lines):
			continue
		if index > start:
			parts.append("<pre>" + _escape("\n".join(lines[start:index])) + "</pre>")
		level = headings[index]
		parts.append(f"<h{level}>{_escape(lines[index])}</h{level}>")
		start = index + 1
	if start < len(lines) or not parts:
		parts.append("<pre>" + _escape("\n".join(lines[start:])) + "</pre>")
	return "".join(parts)


def buildOutputHtml(heading: str | None, output: list[str]) -> str:
	"""One command's output as HTML, under its command's line where it has one.

	:param heading: the line Enter was pressed on, or None where the output starts with it.
	:param output: the output's lines.
	:return: the HTML for `ui.browseableMessage`.
	"""
	if heading is None:
		return buildHtml(output)
	return buildHtml([heading, *output], {0: 1})
