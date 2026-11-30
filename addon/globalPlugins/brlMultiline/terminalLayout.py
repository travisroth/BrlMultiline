# BrlMultiline: the layout a terminal offers.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""The layout a terminal offers: the band reads the terminal, and the bottom row its input line.

Offered by `terminalReading.TerminalReading`, which the layout host asks as the focus. See
docs/design/terminal-plan.md, decision 11 and "How phase 5 is built".
"""

from __future__ import annotations

from braille.regions.textInfo import TextInfoRegion
from logHandler import log

LAYOUT_NAME = "terminal"

MIN_ROWS = 3
"""The fewest rows the layout is offered on: two for the band, one for the input line."""

OUTPUT_BELOW_CELL = 0xE4
"""Dots 3, 6, 7 and 8, the bottom half of the cell: output has arrived below the reader."""

_outputWhileHeld: set = set()
"""The panes, by key, where output has arrived while the review hold held the reader's place."""


def layoutFor(terminal, display) -> dict | None:
	"""The layout for a terminal, in the form the layout host reads.

	:param terminal: the focused terminal.
	:param display: the room offered, an `appLayout.DisplayArea`.
	:return: the layout, or None on a display with too few rows for a band and an input line.
	"""
	if display.rows < MIN_ROWS:
		return None
	return {
		"name": LAYOUT_NAME,
		"segments": [
			{"show": "focus", "flow": True},
			{"size": 1, "show": InputLine(terminal, display.columns)},
		],
	}


def noteOutput(obj, key) -> None:
	"""Output arrived in a pane: remember it where the review hold is holding the reader's place.

	:param key: the pane's key, from `terminalReading.paneKey`.
	"""
	from . import reviewHold

	if reviewHold.isHolding(obj):
		_outputWhileHeld.add(key)


def forget(key=None) -> None:
	"""Forget output that arrived while held, for one pane, or for all where None."""
	if key is None:
		_outputWhileHeld.clear()
	else:
		_outputWhileHeld.discard(key)


def hasOutputBelow(obj, key) -> bool:
	""":return: whether output has arrived in a pane since the review hold began holding the reader's
	place there. Forgotten once the hold has ended."""
	from . import reviewHold

	if not reviewHold.isHolding(obj):
		_outputWhileHeld.discard(key)
		return False
	return key in _outputWhileHeld


class InputLine:
	"""A terminal's input line, the line its caret is on, shown in a segment of its own.

	Everything else is the terminal's, so the segment routes and reads as the terminal does.
	"""

	def __init__(self, terminal, width: int) -> None:
		self.terminal = terminal
		self.width = width

	def __getattr__(self, name):
		if name == "terminal":
			raise AttributeError(name)
		return getattr(self.terminal, name)

	def brlMultilineRegions(self) -> list:
		""":return: the region for the input line. See `objectMonitor.OWN_REGIONS_METHOD`."""
		return [InputLineRegion(self.terminal, self.width)]


class InputLineRegion(TextInfoRegion):
	"""The line a terminal's caret is on, read again at every refresh, so it follows the caret.

	A cell at the end of the row says output has arrived below the reader while the review hold
	keeps their place. See `hasOutputBelow`.
	"""

	def __init__(self, obj, width: int) -> None:
		super().__init__(obj)
		self.width = width

	def update(self) -> None:
		super().update()
		try:
			from .terminalReading import paneKey

			below = hasOutputBelow(self.obj, paneKey(self.obj))
		except Exception:
			log.debugWarning("BrlMultiline: could not tell whether output is below the reader", exc_info=True)
			below = False
		if below:
			self.brailleCells, self.brailleToRawPos = withMarkAtEnd(
				list(self.brailleCells),
				list(self.brailleToRawPos),
				self.width,
				len(self.rawText),
			)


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
