# BrlMultiline: reading a terminal by its structure.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""The overlay class every terminal is given, and its commands.

Watches a terminal's caret and output to mark where each Enter's output starts, and moves the
review cursor to those marks or opens them in browse mode. Each pane's marks and timers are kept
in `terminalPanes`. See docs/design/terminal-plan.md, decisions 1 to 9.
"""

from __future__ import annotations

import addonHandler
import api
import controlTypes
import speech
import textInfos
import ui
from logHandler import log
from NVDAObjects import NVDAObject
from scriptHandler import getLastScriptRepeatCount, script

from . import (
	SCRIPT_CATEGORY,
	flowQuickNav,
	reviewHold,
	terminalCopy,
	terminalLayout,
	terminalMarks,
	terminalPanes,
)

addonHandler.initTranslation()

CARET_SETTLE_MS = 300
"""How long a terminal's caret is still before the lines around it are copied. See decision 4."""

OUTPUT_SETTLE_MS = 800
"""How long nothing has arrived before an Enter's output is judged."""

OUTPUT_GIVE_UP_MS = 15000
"""How long after an Enter its output is judged even though it is still arriving."""

JUMP_ITEM_TYPE = "terminalMark"
"""What a jump to a mark is noted as for the band; see `flowQuickNav.GROUNDING_TYPES`."""


def stop() -> None:
	"""Stop every timer and forget every pane, and the output a hold noted, as the add-on stops."""
	terminalPanes.reset()
	terminalLayout.stop()
	reviewHold.forgetOutput()


def isTerminalClassList(clsList) -> bool:
	""":return: whether an object about to be built from these classes is a terminal.

	Judged as `reviewHold.isTerminal` judges a built object: NVDA's `Terminal` behaviour, or a class
	that gives the terminal role.
	"""
	try:
		from NVDAObjects.behaviors import Terminal
	except ImportError:
		Terminal = None
	try:
		terminalRole = controlTypes.Role.TERMINAL
	except Exception:
		terminalRole = None
	for cls in clsList:
		if Terminal is not None and isinstance(cls, type) and issubclass(cls, Terminal):
			return True
		if terminalRole is not None and getattr(cls, "role", None) == terminalRole:
			return True
	return False


def openCopy(obj) -> None:
	"""Open a terminal's text in browse mode, with a heading for each command, or say why it cannot be.

	:param obj: the terminal.
	"""
	try:
		_raw, lines = readSettled(obj)
	except Exception:
		log.debugWarning("BrlMultiline: could not read the terminal's text", exc_info=True)
		# Translators: reported when the terminal's text could not be read to open it in browse mode.
		ui.message(_("Could not read the terminal"))
		return
	lines = terminalMarks.withoutTrailingBlanks(lines)
	if not lines:
		# Translators: reported when asked to open a terminal's text in browse mode and it has none.
		ui.message(_("The terminal is empty"))
		return
	try:
		headings = terminalCopy.commandHeadings(terminalPanes.paneOf(obj).commands(lines))
	except Exception:
		log.debugWarning("BrlMultiline: could not find a terminal's commands", exc_info=True)
		headings = {}
	if terminalCopy.isScreenOnly(getattr(obj, "TextInfo", None)):
		# Translators: the title of the window showing a terminal's text when only what is on its
		# screen can be read, as in PuTTY and older consoles.
		title = _("Terminal screen")
	else:
		# Translators: the title of the window showing a terminal's text, its scrollback included.
		title = _("Terminal text")
	ui.browseableMessage(terminalCopy.buildHtml(lines, headings), title=title, isHtml=True)


# Reading.


def copyAroundCaret(obj) -> tuple[list[str], int]:
	""":return: the lines from `terminalMarks.COPY_ABOVE` above the caret's line to the end, and the
	index of the caret's line in them."""
	caret = obj.makeTextInfo(textInfos.POSITION_CARET)
	caret.collapse()
	start = caret.copy()
	start.expand(textInfos.UNIT_LINE)
	start.collapse()
	caretLine = start.copy()
	start.move(textInfos.UNIT_LINE, -terminalMarks.COPY_ABOVE)
	above = start.copy()
	above.setEndPoint(caretLine, "endToStart")
	window = start.copy()
	window.setEndPoint(obj.makeTextInfo(textInfos.POSITION_LAST), "endToEnd")
	# Counted in the text, not by the line unit, since the two differ where a row wraps.
	return terminalMarks.splitLines(window.text), len(terminalMarks.splitLines(above.text)) - 1


def lineIndex(obj, position) -> int:
	""":return: the index of the line a position is on, among the terminal's lines."""
	before = obj.makeTextInfo(textInfos.POSITION_FIRST)
	before.setEndPoint(position, "endToStart")
	return len(terminalMarks.splitLines(before.text)) - 1


SEARCH_ROWS = 8
"""How many rows either side of where a move lands are tried, where a row's width was misjudged."""


def _rowSays(info, rows: int) -> str | None:
	""":return: what the row `rows` away from a position says, without padding; None where there is none."""
	row = info.copy()
	if rows and row.move(textInfos.UNIT_LINE, rows) != rows:
		return None
	row.expand(textInfos.UNIT_LINE)
	return terminalMarks.splitLines(row.text)[0]


def lineAt(obj, raw: str, lines: list[str], index: int):
	"""A position at the start of one of the terminal's lines, checked against what it and the row
	above it say.

	The line unit counts rows, so the rows each line takes are worked out from the padding (see
	`terminalMarks.rowWidth`), and the move is made from whichever end of the text is nearer. Where
	it lands on the wrong row, the rows either side are tried. Where the row above does not read as
	expected, as where its characters' widths were misjudged, a row nearby that says the line is
	taken once the text before it shows it is that line.

	:return: the position, or None where the line cannot be reached.
	"""
	padded = terminalMarks.rawLines(raw)
	width = terminalMarks.rowWidth(padded)
	counts = terminalMarks.rowsOf(padded, width)
	row = sum(counts[:index])
	total = sum(counts)
	expected = terminalMarks.rowText(padded[index], width, 0)
	above = terminalMarks.rowText(padded[index - 1], width, counts[index - 1] - 1) if index else None
	nearby: list = []

	def isThere(info) -> bool:
		if _rowSays(info, 0) != expected:
			return False
		if above is None or _rowSays(info, -1) == above:
			return True
		nearby.append(info)
		return False

	starts = []
	try:
		last = obj.makeTextInfo(textInfos.POSITION_LAST)
		last.expand(textInfos.UNIT_LINE)
		last.collapse()
		starts.append((total - 1 - row, last, -1))
	except Exception:
		log.debugWarning("BrlMultiline: could not find a terminal's last row", exc_info=True)
	first = obj.makeTextInfo(textInfos.POSITION_FIRST)
	first.collapse()
	starts.append((row, first, 1))
	starts.sort(key=lambda start: start[0])
	for distance, start, direction in starts:
		try:
			if distance:
				start.move(textInfos.UNIT_LINE, direction * distance)
			for offset in sorted(range(-SEARCH_ROWS, SEARCH_ROWS + 1), key=abs):
				info = start.copy()
				if offset and info.move(textInfos.UNIT_LINE, offset) != offset:
					continue
				if isThere(info):
					return info
		except Exception:
			log.debugWarning("BrlMultiline: could not move to a terminal line", exc_info=True)
	for info in nearby:
		if lineIndex(obj, info) == index:
			return info
	return None


def reviewLine(obj) -> int:
	""":return: the index of the review cursor's line where it is in this terminal, else the caret's."""
	try:
		review = api.getReviewPosition()
		if review is not None and terminalPanes.paneKey(review.obj) == terminalPanes.paneKey(obj):
			return lineIndex(obj, review)
	except Exception:
		log.debugWarning("BrlMultiline: could not find the review cursor in a terminal", exc_info=True)
	return lineIndex(obj, obj.makeTextInfo(textInfos.POSITION_CARET))


def jumpTo(obj, raw: str, lines: list[str], index: int) -> str:
	"""Move the review cursor to a line as a structural jump: said once, and put at the top of the
	band. See decision 9.

	:return: what happened, for the log.
	"""
	info = lineAt(obj, raw, lines, index)
	if info is None:
		# Translators: reported when the review cursor could not be moved to a line in a terminal.
		ui.message(_("Could not move there"))
		return f"could not reach line {index}"
	flowQuickNav.note(JUMP_ITEM_TYPE)
	if not api.setReviewPosition(info):
		# So the next ordinary move is not taken for this jump.
		flowQuickNav.forget()
		return f"was refused line {index} by NVDA"
	line = info.copy()
	line.expand(textInfos.UNIT_LINE)
	speech.speakTextInfo(line, unit=textInfos.UNIT_LINE, reason=controlTypes.OutputReason.CARET)
	return f"went to line {index}"


# Watching the caret, Enter and output.


def noteCaret(obj) -> None:
	"""The caret moved or the terminal gained focus: copy the lines around it once it is still, and
	draw the input line again."""
	key = terminalPanes.paneKey(obj)
	terminalPanes.restartTimer("copy", obj, CARET_SETTLE_MS, takeCopy, key=key)
	_awaitSettle(obj, key)
	terminalLayout.redrawInputLine(obj)


def takeCopy(obj) -> None:
	"""Copy the lines around the caret, for the next Enter to be compared with."""
	try:
		lines, anchor = copyAroundCaret(obj)
	except Exception:
		log.debugWarning("BrlMultiline: could not copy the lines around a terminal's caret", exc_info=True)
		return
	terminalPanes.paneOf(obj).keepCopy(lines, anchor)


def noteSubmission(obj) -> None:
	"""On the main thread, after an Enter that submits: wait for its output, if it was in a terminal.

	:param obj: the focus when the key was pressed, which is the pane it went to even where the focus
		has moved since.
	"""
	if not isinstance(obj, TerminalReading):
		return
	pane = terminalPanes.paneOf(obj)
	lines = None
	if pane.pending is not None:
		try:
			_, lines = terminalPanes.readAll(obj)
		except Exception:
			log.debugWarning(
				"BrlMultiline: could not read a terminal to judge an earlier Enter",
				exc_info=True,
			)
	pane.enterPressed(lines)
	terminalPanes.restartTimer("settle", obj, OUTPUT_SETTLE_MS, settle)
	terminalPanes.restartTimer("giveUp", obj, OUTPUT_GIVE_UP_MS, settle, True)


OUTPUT_ACTIVITY = "TerminalTextOutput"
"""The activity id Windows Terminal gives the notifications that carry its output, as against
others it raises, such as search results."""


def noteOutput(obj) -> None:
	"""Output arrived: note it for the input line where the reader's place is held, judge the
	waiting Enter once things have stopped changing, and draw the input line again."""
	key = terminalPanes.paneKey(obj)
	reviewHold.noteOutput(obj, key)
	_awaitSettle(obj, key)
	terminalLayout.redrawInputLine(obj)


def _awaitSettle(obj, key=None) -> None:
	"""Judge the waiting Enter once the terminal has stopped changing."""
	if terminalPanes.paneOf(obj, key).pending is not None:
		terminalPanes.restartTimer("settle", obj, OUTPUT_SETTLE_MS, settle, key=key)


def settle(obj, final: bool = False) -> None:
	"""Judge what the waiting Enter did, from the terminal's text now.

	:param final: whether this is the judgement made once the time allowed has passed. See
		`terminalMarks.Pane.settle`.
	"""
	pane = terminalPanes.paneOf(obj)
	if pane.pending is None:
		return
	try:
		_, lines = terminalPanes.readAll(obj)
	except Exception:
		log.debugWarning("BrlMultiline: could not read a terminal to judge an Enter", exc_info=True)
		return
	outcome = pane.settle(lines, final=final)
	if outcome is not terminalMarks.Outcome.WAITING:
		terminalPanes.cancelTimer("settle", obj)
		terminalPanes.cancelTimer("giveUp", obj)
	log.debug(f"BrlMultiline: an Enter in a terminal came to {outcome.value}")


# The commands.


def _sayOutcome(outcome: terminalMarks.Outcome) -> str:
	if outcome is terminalMarks.Outcome.WAITING:
		# Translators: reported when asked for a terminal's latest output before any has arrived.
		ui.message(_("Still waiting for output"))
	elif outcome is terminalMarks.Outcome.NONE:
		# Translators: reported when asked for a terminal's latest output before any command was run.
		ui.message(_("No commands yet"))
	else:
		# Translators: reported when the start of a terminal's latest output cannot be found, such as
		# after a menu was redrawn or the output scrolled out of the terminal.
		ui.message(_("Output not found"))
	return f"said the latest output is {outcome.value}"


def _sayNoOutput() -> str:
	# Translators: reported when a command in a terminal printed nothing.
	ui.message(_("No output"))
	return "said no output"


def _jumpToOutput(
	obj,
	raw: str,
	lines: list[str],
	placed: terminalMarks.Placed,
	everything: list[terminalMarks.Placed],
) -> str:
	"""Go to the first line with text of a command's output, or say it has none, judged from its lines
	now as `terminalMarks.outputSpan` finds them."""
	start, end = terminalMarks.outputSpan(lines, placed, everything, terminalPanes.paneOf(obj).shapes)
	if not placed.mark.hasOutput or start == end:
		return _sayNoOutput()
	return jumpTo(obj, raw, lines, start)


def readSettled(obj) -> tuple[str, list[str]]:
	"""Judge an Enter still waiting for its output, so a command acts on what is there now.

	:return: the terminal's text and lines, as `terminalPanes.readAll`.
	"""
	if terminalPanes.paneOf(obj).pending is not None:
		settle(obj)
	return terminalPanes.readAll(obj)


def goToLatestOutput(obj) -> str:
	"""Go to where the latest output starts; pressed again, to the line its Enter was pressed on.

	:return: what happened, for the log, as each command here returns.
	"""
	raw, lines = readSettled(obj)
	pane = terminalPanes.paneOf(obj)
	outcome, placed = pane.latest(lines)
	if placed is None:
		return _sayOutcome(outcome)
	if getLastScriptRepeatCount() > 0:
		return jumpTo(obj, raw, lines, placed.promptAt)
	return _jumpToOutput(obj, raw, lines, placed, pane.everything(lines))


def openLatestOutput(obj) -> str:
	"""Open the latest output alone in browse mode, under the line its Enter was pressed on."""
	_raw, lines = readSettled(obj)
	pane = terminalPanes.paneOf(obj)
	outcome, placed = pane.latest(lines)
	if placed is None:
		return _sayOutcome(outcome)
	start, end = terminalMarks.outputSpan(lines, placed, pane.everything(lines), pane.shapes)
	if not placed.mark.hasOutput or start == end:
		return _sayNoOutput()
	heading = lines[placed.promptAt] if 0 <= placed.promptAt < placed.outputAt else None
	ui.browseableMessage(
		terminalCopy.buildOutputHtml(heading, lines[start:end]),
		# Translators: the title of the window showing a terminal's latest output alone.
		title=_("Latest output"),
		isHtml=True,
	)
	return f"opened lines {start} to {end - 1}"


def goToCommand(obj, forward: bool) -> str:
	"""Go to the line of the next or previous command from the review cursor."""
	raw, lines = readSettled(obj)
	index = reviewLine(obj)
	pane = terminalPanes.paneOf(obj)
	placed = pane.commandAfter(lines, index) if forward else pane.commandBefore(lines, index)
	if placed is not None:
		return jumpTo(obj, raw, lines, placed.promptAt)
	if forward:
		# Translators: reported when there is no command below the review cursor in a terminal.
		ui.message(_("No next command"))
		return f"found no command after line {index}"
	# Translators: reported when there is no command above the review cursor in a terminal.
	ui.message(_("No previous command"))
	return f"found no command before line {index}"


def goToThisOutput(obj) -> str:
	"""From a command's line, go to where its output starts."""
	raw, lines = readSettled(obj)
	index = reviewLine(obj)
	pane = terminalPanes.paneOf(obj)
	everything = pane.everything(lines)
	placed = next(
		(placed for placed in everything if pane.isCommand(placed.mark) and placed.promptAt == index),
		None,
	)
	if placed is None:
		# Translators: reported when asked for a command's output while not on a command's line in a
		# terminal.
		ui.message(_("Not on a command"))
		return f"found no command on line {index}"
	return _jumpToOutput(obj, raw, lines, placed, everything)


def _run(command, obj, *args) -> None:
	try:
		result = command(obj, *args)
	except Exception:
		log.debugWarning("BrlMultiline: a terminal command failed", exc_info=True)
		# Translators: reported when a terminal command could not read the terminal.
		ui.message(_("Could not read the terminal"))
		return
	if terminalPanes.isDebugLogging():
		log.debug(
			f"BrlMultiline: terminal command {command.__name__} {result}; {terminalPanes.describePane(obj)}",
		)


class TerminalReading(NVDAObject):
	"""Given to every terminal: Windows Terminal in either mode, the console and PuTTY."""

	@script(
		# Translators: input help message for a command.
		description=_(
			"Terminal: Open the terminal's text in browse mode, where it does not move as output arrives",
		),
		category=SCRIPT_CATEGORY,
		gestures=["kb:NVDA+alt+b"],
	)
	def script_openTerminalCopy(self, gesture):
		openCopy(self)

	@script(
		# Translators: input help message for a command.
		description=_("Terminal: Open the latest output alone in browse mode"),
		category=SCRIPT_CATEGORY,
		gestures=["kb:NVDA+alt+shift+b"],
	)
	def script_openTerminalLatestOutput(self, gesture):
		_run(openLatestOutput, self)

	@script(
		# Translators: input help message for a command.
		description=_(
			"Terminal: Moves the review cursor to where the latest output starts. Pressed twice, to the line Enter was pressed on",
		),
		category=SCRIPT_CATEGORY,
		gestures=["kb:NVDA+alt+o"],
		speakOnDemand=True,
	)
	def script_terminalLatestOutput(self, gesture):
		_run(goToLatestOutput, self)

	@script(
		# Translators: input help message for a command.
		description=_("Terminal: Moves the review cursor to the previous command's line"),
		category=SCRIPT_CATEGORY,
		gestures=["kb:NVDA+alt+pageUp"],
		speakOnDemand=True,
	)
	def script_terminalPreviousCommand(self, gesture):
		_run(goToCommand, self, False)

	@script(
		# Translators: input help message for a command.
		description=_("Terminal: Moves the review cursor to the next command's line"),
		category=SCRIPT_CATEGORY,
		gestures=["kb:NVDA+alt+pageDown"],
		speakOnDemand=True,
	)
	def script_terminalNextCommand(self, gesture):
		_run(goToCommand, self, True)

	@script(
		# Translators: input help message for a command.
		description=_("Terminal: From a command's line, moves the review cursor to where its output starts"),
		category=SCRIPT_CATEGORY,
		gestures=["kb:NVDA+alt+shift+o"],
		speakOnDemand=True,
	)
	def script_terminalThisOutput(self, gesture):
		_run(goToThisOutput, self)

	def brlMultilineLayout(self, focus, display):
		"""The terminal's app layout: see `terminalLayout.layoutFor`."""
		return terminalLayout.layoutFor(self, display)

	def event_gainFocus(self):
		super().event_gainFocus()
		terminalPanes.notePaneFocus(self)
		noteCaret(self)

	def event_caret(self):
		super().event_caret()
		noteCaret(self)

	def event_textChange(self):
		handler = getattr(super(), "event_textChange", None)
		if handler is not None:
			handler()
		# An edit that leaves the caret where it was, such as Delete.
		terminalLayout.redrawInputLine(self)

	def _reportNewLines(self, lines):
		getattr(super(), "_reportNewLines")(lines)
		noteOutput(self)

	def event_UIA_notification(self, **kwargs):
		handler = getattr(super(), "event_UIA_notification", None)
		if handler is not None:
			handler(**kwargs)
		if kwargs.get("activityId") == OUTPUT_ACTIVITY:
			noteOutput(self)
		else:
			_awaitSettle(self)
