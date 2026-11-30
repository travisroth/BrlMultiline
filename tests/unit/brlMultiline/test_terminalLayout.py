# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for the layout a terminal offers: the band, and the input line below it.

Phase 5 of docs/design/terminal-plan.md, decision 11.
"""

import types
import unittest
from unittest import mock

from ._stubs import installStubs

installStubs()

# The terminal overlay's stand-ins, NVDAObjects among them, come with its tests.
from .test_terminalReading import terminalReading  # noqa: E402, I001

from brlMultiline import appLayout, objectMonitor, reviewHold, terminalLayout  # noqa: E402

Area = appLayout.DisplayArea


class FakeTerminal:
	"""A terminal whose caret is on one of its lines, as the stub text region reads it."""

	name = "Terminal"
	role = "terminal"
	windowHandle = 7

	def __init__(self, lines, caretIndex):
		self.lines = lines
		self.caretIndex = caretIndex


class TestTheLayout(unittest.TestCase):
	def test_theBandReadsTheTerminalAndTheBottomRowItsInputLine(self):
		terminal = FakeTerminal(["PS C:\\code> dir"], 0)
		layout = appLayout.parseLayout(terminalLayout.layoutFor(terminal, Area(rows=10, columns=40)))
		self.assertEqual(layout.name, "terminal")
		band, inputLine = layout.segments
		self.assertTrue(band.isFocus)
		self.assertTrue(band.flow)
		self.assertIsNone(band.size)
		self.assertEqual(inputLine.size, 1)
		self.assertIs(inputLine.show.terminal, terminal)

	def test_tooFewRowsForABandAndAnInputLineIsNoLayout(self):
		terminal = FakeTerminal([""], 0)
		self.assertIsNone(terminalLayout.layoutFor(terminal, Area(rows=2, columns=40)))
		self.assertIsNone(terminalLayout.layoutFor(terminal, Area(rows=1, columns=80)))

	def test_theTerminalOffersItAsTheFocus(self):
		terminal = object.__new__(terminalReading.TerminalReading)
		answer = terminal.brlMultilineLayout(terminal, Area(rows=10, columns=40))
		self.assertEqual(answer["name"], "terminal")
		self.assertIs(appLayout.layoutProvider(terminal, object()), terminal)

	def test_theInputLineIsTheTerminalForEverythingElse(self):
		terminal = FakeTerminal([""], 0)
		inputLine = terminalLayout.InputLine(terminal, 40)
		self.assertEqual(inputLine.name, "Terminal")
		self.assertEqual(inputLine.windowHandle, 7)


class TestTheInputLine(unittest.TestCase):
	def setUp(self):
		terminalLayout.forget()
		self.addCleanup(terminalLayout.forget)
		self.terminal = FakeTerminal(["PS C:\\code> git log", "commit 1", "PS C:\\code> ec"], 2)
		self.holding = False
		patch = mock.patch.object(reviewHold, "isHolding", side_effect=lambda obj: self.holding)
		patch.start()
		self.addCleanup(patch.stop)

	def region(self, width=20):
		(region,) = terminalLayout.InputLine(self.terminal, width).brlMultilineRegions()
		region.update()
		return region

	def test_itShowsTheCaretsLineAndFollowsIt(self):
		region = self.region()
		self.assertEqual(region.rawText, "PS C:\\code> ec")
		self.terminal.lines.append("PS C:\\code>")
		self.terminal.caretIndex = 3
		region.update()
		self.assertEqual(region.rawText, "PS C:\\code>")

	def test_aMonitorShowsTheInputLinesOwnRegionAndNeverAsAFlow(self):
		monitor = objectMonitor.ObjectMonitor(terminalLayout.InputLine(self.terminal, 20), "appLayout.1")
		(region,) = monitor.buildRegions()
		self.assertIsInstance(region, terminalLayout.InputLineRegion)
		self.assertEqual(region.targetSegment, "appLayout.1")
		segment = types.SimpleNamespace(rect=types.SimpleNamespace(numRows=4, numCols=20), attach=None)
		self.assertFalse(monitor._asAFlow(segment))

	def test_outputBelowTheHeldReaderMarksTheRowsLastCell(self):
		self.holding = True
		terminalLayout.noteOutput(self.terminal, "pane")
		with mock.patch.object(terminalReading, "paneKey", return_value="pane"):
			region = self.region(width=20)
		self.assertEqual(len(region.brailleCells), 20)
		self.assertEqual(region.brailleCells[-1], terminalLayout.OUTPUT_BELOW_CELL)
		self.assertEqual(region.brailleCells[len(region.rawText) : -1], [0] * (19 - len(region.rawText)))
		self.assertEqual(len(region.brailleToRawPos), len(region.brailleCells))

	def test_noMarkWithoutOutputOrWithoutTheHold(self):
		with mock.patch.object(terminalReading, "paneKey", return_value="pane"):
			self.holding = True
			self.assertNotIn(terminalLayout.OUTPUT_BELOW_CELL, self.region().brailleCells)
			self.holding = False
			terminalLayout.noteOutput(self.terminal, "pane")
			self.assertNotIn(terminalLayout.OUTPUT_BELOW_CELL, self.region().brailleCells)

	def test_theMarkGoesWithTheHold(self):
		self.holding = True
		terminalLayout.noteOutput(self.terminal, "pane")
		self.holding = False
		self.assertFalse(terminalLayout.hasOutputBelow(self.terminal, "pane"))
		self.holding = True
		self.assertFalse(terminalLayout.hasOutputBelow(self.terminal, "pane"))

	def test_aLineFillingTheRowHasTheMarkAfterABlank(self):
		cells, toRaw = terminalLayout.withMarkAtEnd([1] * 20, list(range(20)), 20, 20)
		self.assertEqual(cells, [1] * 20 + [0, terminalLayout.OUTPUT_BELOW_CELL])
		self.assertEqual(toRaw[-2:], [19, 19])


class TestReadingNotesOutputForTheInputLine(unittest.TestCase):
	def setUp(self):
		terminalReading.stop()
		self.addCleanup(terminalReading.stop)

	def test_outputWhileTheReadersPlaceIsHeldIsNoted(self):
		terminal = object.__new__(terminalReading.TerminalReading)
		terminal.windowHandle = 9
		with mock.patch.object(reviewHold, "isHolding", return_value=True):
			terminalReading.noteOutput(terminal)
			self.assertTrue(terminalLayout.hasOutputBelow(terminal, terminalReading.paneKey(terminal)))

	def test_stoppingForgetsIt(self):
		terminal = object.__new__(terminalReading.TerminalReading)
		terminal.windowHandle = 9
		with mock.patch.object(reviewHold, "isHolding", return_value=True):
			terminalReading.noteOutput(terminal)
			terminalReading.stop()
			self.assertFalse(terminalLayout.hasOutputBelow(terminal, terminalReading.paneKey(terminal)))


if __name__ == "__main__":
	unittest.main()
