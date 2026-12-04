# BrlMultiline: the layout a terminal offers.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""The layout a terminal offers: the band reads the terminal, and the bottom row its input line.

Offered by `terminalReading.TerminalReading`, which the layout host asks as the focus. See
docs/design/terminal-plan.md, decision 11 and "How phase 5 is built".
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

import api
import textInfos
import wx
from braille.regions.textInfo import TextInfoRegion
from logHandler import log

from . import reviewHold, terminalPanes

if TYPE_CHECKING:
	from .appLayoutHost import AppLayoutHost

LAYOUT_NAME = "terminal"

BAND_ROWS = 2
"""The fewest rows the band is read in."""

NARROW_COLUMNS = 40
"""A display narrower than this gives the input line two rows, since a prompt such as PowerShell's
takes most of one, and keeping the caret in view would scroll the prompt off."""

OUTPUT_BELOW_CELL = 0xE4
"""Dots 3, 6, 7 and 8, the bottom half of the cell: output has arrived below the reader."""

TRAILING_REDRAW_MS = 200
"""How long after the last ask the input line is drawn once more, for a terminal that moves its
caret after it has shown the text. See `redrawInputLine`."""

CARET_DOTS = 0xC0
"""Dots 7 and 8, added to the cell the caret is on. NVDA draws its cursor only in the focus
segment, which in this layout is the band."""


class TerminalHost(Protocol):
	"""What the terminal code uses of the plugin. See docs/design/architecture.md, Module map."""

	appLayouts: AppLayoutHost


def layoutHost() -> AppLayoutHost | None:
	""":return: the plugin's app layout host while the layout up is the terminal's, else None."""
	from . import getPlugin

	plugin: TerminalHost | None = getPlugin()
	host = getattr(plugin, "appLayouts", None) if plugin is not None else None
	if host is None or not host.isUp or host.name != LAYOUT_NAME:
		return None
	return host


def layoutFor(terminal, display) -> dict | None:
	"""The layout for a terminal, in the form the layout host reads.

	:param terminal: the focused terminal.
	:param display: the room offered, an `appLayout.DisplayArea`.
	:return: the layout, or None on a display with too few rows for a band and an input line.
	"""
	split = getattr(display, "displays", ())
	if split:
		# The band takes a display of its own, the taller where the focus display is one row,
		# and the input line the whole of the other, whatever size it asks for.
		(focusRows, focusColumns), (otherRows, otherColumns) = split
		swapped = focusRows == 1 and otherRows > 1
		if (otherRows if swapped else focusRows) < BAND_ROWS:
			return None
		rows = 1
		width = focusColumns if swapped else otherColumns * otherRows
	else:
		rows = inputRows(display.columns)
		if display.rows < BAND_ROWS + rows:
			return None
		width = display.columns * rows
	line = InputLine(terminal, width)
	return {
		"name": LAYOUT_NAME,
		"segments": [
			{"show": "focus", "flow": True, "caretApart": True, "needsRows": True},
			# Asked again, so a layout the host keeps for another pane shows that pane's line.
			{"size": rows, "show": lambda: line},
		],
	}


def inputRows(columns: int) -> int:
	""":return: how many rows the input line takes on a display this many cells wide. See
	`NARROW_COLUMNS`."""
	return 2 if columns < NARROW_COLUMNS else 1


def redrawInputLine(obj) -> None:
	"""The caret or the text moved in a terminal, or a key was typed in it: where its layout is up
	for it, draw the input line again shortly rather than at the next pin tick, and once more after
	the burst.

	Through the host's change scheduler, which folds a burst of keystrokes into one read, 50 ms after
	the first. A terminal may move its caret after it has shown the text, with no event to say so,
	so the line is drawn once more `TRAILING_REDRAW_MS` after the last ask. The pin timer still
	reads it as a fallback.
	"""
	try:
		host = layoutHost()
		if host is None or not _isFocus(obj):
			return
		host.contentChanged()
		_restartTrailing(obj)
	except Exception:
		log.debugWarning("BrlMultiline: could not ask for the input line to be drawn again", exc_info=True)


_trailing = None
"""The timer for drawing the input line once more after a burst, or None."""


def _isFocus(obj) -> bool:
	focus = api.getFocusObject()
	return focus is obj or bool(focus == obj)


def _restartTrailing(obj) -> None:
	global _trailing
	if _trailing is not None:
		_trailing.Stop()
	_trailing = wx.CallLater(TRAILING_REDRAW_MS, _redrawOnceMore, obj)


def _redrawOnceMore(obj) -> None:
	"""Draw the input line once more after a burst, where it is still the terminal's and the focus."""
	global _trailing
	_trailing = None
	try:
		host = layoutHost()
		if host is not None and _isFocus(obj):
			host.contentChanged()
	except Exception:
		log.debugWarning("BrlMultiline: could not draw the input line once more", exc_info=True)


def stop() -> None:
	"""Stop the drawing still to come after a burst."""
	global _trailing
	if _trailing is not None:
		_trailing.Stop()
		_trailing = None


class InputLine:
	"""A terminal's input line, the line its caret is on, shown in a segment of its own.

	Everything else is the terminal's, so the segment routes and reads as the terminal does.
	"""

	def __init__(self, terminal, width: int) -> None:
		"""
		:param width: the cells of the input line's segment, across all its rows, as planned. The
			segment it is drawn in answers instead where it can; see `InputLineRegion.cells`.
		"""
		self.terminal = terminal
		self.width = width

	def __getattr__(self, name):
		if name == "terminal":
			raise AttributeError(name)
		return getattr(self.terminal, name)

	@property
	def rootNVDAObject(self):
		"""The terminal, which NVDA's lock screen guard checks for anything not an NVDA object."""
		return self.terminal

	def __eq__(self, other) -> bool:
		if not isinstance(other, InputLine):
			return NotImplemented
		if other.terminal is self.terminal:
			return True
		try:
			return bool(other.terminal == self.terminal)
		except Exception:
			return False

	def __hash__(self) -> int:
		return id(self.terminal)

	def brlMultilineRegions(self) -> list:
		""":return: the region for the input line. See `objectMonitor.OWN_REGIONS_METHOD`."""
		return [InputLineRegion(self.terminal, self.width)]


class InputLineRegion(TextInfoRegion):
	"""The line a terminal's caret is on, read again at every refresh, so it follows the caret.

	Always a line, whatever the reader's reading unit, since a terminal may make its whole buffer
	one paragraph. The caret's cell has `CARET_DOTS`. A cell at the end of the row says output has
	arrived below the reader while the review hold keeps their place; see
	`reviewHold.hasOutputBelow`. That
	cell and the blanks before it do not route.
	"""

	def __init__(self, obj, width: int) -> None:
		super().__init__(obj)
		self.width = width
		self.markAt: int | None = None
		"""The first cell added for the mark, or None without one."""

	def _getReadingUnit(self):
		return textInfos.UNIT_LINE

	def update(self) -> None:
		super().update()
		self.markAt = None
		caret = self.brailleCursorPos
		if caret is not None and 0 <= caret < len(self.brailleCells):
			self.brailleCells = list(self.brailleCells)
			self.brailleCells[caret] |= CARET_DOTS
		try:
			below = reviewHold.hasOutputBelow(self.obj, terminalPanes.paneKey(self.obj))
		except Exception:
			log.debugWarning("BrlMultiline: could not tell whether output is below the reader", exc_info=True)
			below = False
		if below:
			self.markAt = len(self.brailleCells)
			self.brailleCells, self.brailleToRawPos = withMarkAtEnd(
				list(self.brailleCells),
				list(self.brailleToRawPos),
				self.cells(),
				len(self.rawText),
			)

	def cells(self) -> int:
		""":return: the cells of the segment the line is drawn in, across all its rows, or the
		planned `width` where that segment cannot be found."""
		try:
			import braille

			segment = braille.handler.mainBuffer.segmentForKey(self.targetSegment)
			return segment.rect.numRows * segment.rect.numCols
		except Exception:
			return self.width

	def routesAt(self, braillePos: int) -> bool:
		""":return: whether a press on a cell goes anywhere. See `monitorRouting.ROUTES_AT_METHOD`."""
		return self.markAt is None or braillePos < self.markAt


def withMarkAtEnd(cells: list, toRaw: list, width: int, rawLength: int) -> tuple[list, list]:
	"""Put `OUTPUT_BELOW_CELL` in the row's last cell, or after the text where the text fills it.

	:param cells: the region's braille cells.
	:param toRaw: the raw text position of each cell.
	:param width: the row's cells.
	:param rawLength: the length of the region's raw text.
	:return: the cells and positions with the mark and the blanks before it added.
	"""
	at = max(width - 1, len(cells) + 1)
	added = at + 1 - len(cells)
	last = max(0, rawLength - 1)
	return [*cells, *([0] * (added - 1)), OUTPUT_BELOW_CELL], [*toRaw, *([last] * added)]
