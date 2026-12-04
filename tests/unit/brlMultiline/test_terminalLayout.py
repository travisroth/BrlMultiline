# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for the layout a terminal offers: the band, and the input line below it.

Phase 5 of docs/design/terminal-plan.md, decision 11.
"""

import sys
import types
import unittest
from unittest import mock

from ._stubs import callLaterQueue, installStubs

installStubs()

# The terminal overlay's stand-ins, NVDAObjects among them, come with its tests.
from .test_terminalReading import terminalReading  # noqa: E402, I001

from brlMultiline import appLayout, objectMonitor, reviewHold, terminalLayout, terminalPanes  # noqa: E402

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
		self.assertIs(inputLine.show().terminal, terminal)
		self.assertTrue(band.caretApart)
		# Spread with the focus on a Focus 80, the band takes the Monarch and the input line the Focus.
		self.assertTrue(band.needsRows)

	def test_tooFewRowsForABandAndAnInputLineIsNoLayout(self):
		terminal = FakeTerminal([""], 0)
		self.assertIsNone(terminalLayout.layoutFor(terminal, Area(rows=2, columns=40)))
		self.assertIsNone(terminalLayout.layoutFor(terminal, Area(rows=1, columns=80)))

	def test_aNarrowDisplayGivesTheInputLineTwoRows(self):
		"""A Monarch's 32 cells hold PowerShell's prompt with little room to type after it."""
		terminal = FakeTerminal([""], 0)
		layout = appLayout.parseLayout(terminalLayout.layoutFor(terminal, Area(rows=8, columns=32)))
		inputLine = layout.segments[1]
		self.assertEqual(inputLine.size, 2)
		self.assertEqual(inputLine.show().width, 64)
		self.assertIsNone(terminalLayout.layoutFor(terminal, Area(rows=3, columns=32)))
		self.assertIsNotNone(terminalLayout.layoutFor(terminal, Area(rows=4, columns=32)))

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


class TestTheLayoutSplitAcrossDisplays(unittest.TestCase):
	"""Spread across a Monarch and a Focus 80: the input line takes a display of its own."""

	def layout(self, displays):
		rows = sum(each[0] for each in displays)
		columns = min(each[1] for each in displays)
		area = appLayout.DisplayArea(rows=rows, columns=columns, displays=displays)
		return terminalLayout.layoutFor(FakeTerminal([""], 0), area)

	def test_withTheFocusOnTheFocus80TheInputLineIsItsWholeRow(self):
		layout = appLayout.parseLayout(self.layout(((1, 80), (8, 32))))
		self.assertEqual(layout.segments[1].show().width, 80)

	def test_twoMonarchRowsAreEnoughForTheBand(self):
		self.assertIsNotNone(self.layout(((1, 80), (2, 32))))

	def test_oneRowEachIsNot(self):
		self.assertIsNone(self.layout(((1, 80), (1, 80))))

	def test_withTheFocusOnTheMonarchTheInputLineIsTheWholeFocus80(self):
		layout = appLayout.parseLayout(self.layout(((8, 32), (1, 80))))
		self.assertEqual(layout.segments[1].show().width, 80)

	def test_itIsPlacedWhereItWasPlanned(self):
		"""The plan and the placement agree on the input line's display."""
		bands = [appLayout.Band(0, 8, 32), appLayout.Band(8, 1, 80)]
		area = appLayout.SegmentRect(0, 0, 9, 80)
		focus = appLayout.SegmentRect(8, 0, 1, 80)
		offered = appLayout.displayArea(area, bands, focus, spread=True)
		layout = appLayout.parseLayout(terminalLayout.layoutFor(FakeTerminal([""], 0), offered))
		rects = appLayout.placeSegments(layout, area, bands, focus, spread=True)
		self.assertEqual(rects[1].numRows * rects[1].numCols, layout.segments[1].show().width)


class TestDrawingTheInputLineAgain(unittest.TestCase):
	"""A keystroke asks for the input line at once, not at the next pin tick."""

	def setUp(self):
		self.terminal = object()
		self.host = mock.Mock(isUp=True)
		self.host.name = "terminal"
		patches_ = [
			mock.patch("brlMultiline.getPlugin", return_value=types.SimpleNamespace(appLayouts=self.host), create=True),
			mock.patch.object(terminalLayout.api, "getFocusObject", return_value=self.terminal),
		]
		for patch in patches_:
			patch.start()
			self.addCleanup(patch.stop)
		callLaterQueue.pending.clear()
		self.addCleanup(terminalLayout.stop)

	def test_theTerminalsLayoutIsToldTheFocusChanged(self):
		terminalLayout.redrawInputLine(self.terminal)
		self.host.contentChanged.assert_called_once_with()

	def test_anotherLayoutIsNot(self):
		self.host.name = "chat"
		terminalLayout.redrawInputLine(self.terminal)
		self.host.contentChanged.assert_not_called()

	def test_aTerminalNotTheFocusIsNot(self):
		terminalLayout.redrawInputLine(object())
		self.host.contentChanged.assert_not_called()

	def test_noLayoutUpIsNot(self):
		self.host.isUp = False
		terminalLayout.redrawInputLine(self.terminal)
		self.host.contentChanged.assert_not_called()

	def test_theLineIsDrawnOnceMoreAfterTheBurst(self):
		"""For a caret the terminal moves after it has shown the text, with no event to say so."""
		terminalLayout.redrawInputLine(self.terminal)
		terminalLayout.redrawInputLine(self.terminal)
		(trailing,) = callLaterQueue.pending
		self.assertEqual(trailing.milliseconds, terminalLayout.TRAILING_REDRAW_MS)
		self.assertEqual(self.host.contentChanged.call_count, 2)
		callLaterQueue.fire()
		self.assertEqual(self.host.contentChanged.call_count, 3)
		self.assertEqual(callLaterQueue.pending, [])

	def test_theLineIsNotDrawnOnceMoreForAPaneNoLongerTheFocus(self):
		terminalLayout.redrawInputLine(self.terminal)
		with mock.patch.object(terminalLayout.api, "getFocusObject", return_value=object()):
			callLaterQueue.fire()
		self.host.contentChanged.assert_called_once_with()

	def test_theLineIsNotDrawnOnceMoreForAnotherLayout(self):
		terminalLayout.redrawInputLine(self.terminal)
		self.host.name = "chat"
		callLaterQueue.fire()
		self.host.contentChanged.assert_called_once_with()

	def test_stoppingDropsTheDrawingStillToCome(self):
		terminalLayout.redrawInputLine(self.terminal)
		(trailing,) = callLaterQueue.pending
		terminalLayout.stop()
		self.assertTrue(trailing.stopped)


class TestTheInputLine(unittest.TestCase):
	def setUp(self):
		reviewHold.forgetOutput()
		self.addCleanup(reviewHold.forgetOutput)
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
		reviewHold.noteOutput(self.terminal, "pane")
		with mock.patch.object(terminalPanes, "paneKey", return_value="pane"):
			region = self.region(width=20)
		self.assertEqual(len(region.brailleCells), 20)
		self.assertEqual(region.brailleCells[-1], terminalLayout.OUTPUT_BELOW_CELL)
		self.assertEqual(region.brailleCells[len(region.rawText) : -1], [0] * (19 - len(region.rawText)))
		self.assertEqual(len(region.brailleToRawPos), len(region.brailleCells))

	def test_theMarkIsAtTheEndOfTheSegmentItIsDrawnIn(self):
		"""Planned as two rows of a Monarch, placed as the whole of a Focus 80."""
		self.holding = True
		reviewHold.noteOutput(self.terminal, "pane")
		segment = types.SimpleNamespace(rect=types.SimpleNamespace(numRows=1, numCols=80))
		buffer = types.SimpleNamespace(segmentForKey=lambda key: segment if key == "appLayout.1" else None)
		monitor = objectMonitor.ObjectMonitor(terminalLayout.InputLine(self.terminal, 64), "appLayout.1")
		with (
			mock.patch.object(terminalPanes, "paneKey", return_value="pane"),
			mock.patch("braille.handler", types.SimpleNamespace(mainBuffer=buffer), create=True),
		):
			(region,) = monitor.buildRegions()
		self.assertEqual(len(region.brailleCells), 80)
		self.assertEqual(region.brailleCells[-1], terminalLayout.OUTPUT_BELOW_CELL)

	def test_noMarkWithoutOutputOrWithoutTheHold(self):
		with mock.patch.object(terminalPanes, "paneKey", return_value="pane"):
			self.holding = True
			self.assertNotIn(terminalLayout.OUTPUT_BELOW_CELL, self.region().brailleCells)
			self.holding = False
			reviewHold.noteOutput(self.terminal, "pane")
			self.assertNotIn(terminalLayout.OUTPUT_BELOW_CELL, self.region().brailleCells)

	def test_theMarkGoesWithTheHold(self):
		self.holding = True
		reviewHold.noteOutput(self.terminal, "pane")
		self.holding = False
		self.assertFalse(reviewHold.hasOutputBelow(self.terminal, "pane"))
		self.holding = True
		self.assertFalse(reviewHold.hasOutputBelow(self.terminal, "pane"))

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
			self.assertTrue(reviewHold.hasOutputBelow(terminal, terminalPanes.paneKey(terminal)))

	def test_onlyWindowsTerminalsOutputNotificationsAreOutput(self):
		terminal = object.__new__(terminalReading.TerminalReading)
		terminal.windowHandle = 9
		key = terminalPanes.paneKey(terminal)
		with mock.patch.object(reviewHold, "isHolding", return_value=True):
			terminal.event_UIA_notification(displayString="3 results", activityId="SearchResults")
			self.assertFalse(reviewHold.hasOutputBelow(terminal, key))
			terminal.event_UIA_notification(displayString="done", activityId="TerminalTextOutput")
			self.assertTrue(reviewHold.hasOutputBelow(terminal, key))

	def test_stoppingForgetsIt(self):
		terminal = object.__new__(terminalReading.TerminalReading)
		terminal.windowHandle = 9
		with mock.patch.object(reviewHold, "isHolding", return_value=True):
			terminalReading.noteOutput(terminal)
			terminalReading.stop()
			self.assertFalse(reviewHold.hasOutputBelow(terminal, terminalPanes.paneKey(terminal)))


class TestTheBandAboveTheInputLine(unittest.TestCase):
	"""The band ends above the caret's line while it follows the caret, not the review cursor."""

	def band(self, apart=True, reviewing=False):
		from brlMultiline.flowBand import FlowBand

		band = object.__new__(FlowBand)
		band.plugin = types.SimpleNamespace(appLayouts=types.SimpleNamespace(isCaretApart=lambda: apart))
		control = types.SimpleNamespace(source=types.SimpleNamespace(isFollowingReview=lambda: reviewing))
		return band, control

	def test_followingTheCaretUnderTheLayout(self):
		band, control = self.band()
		self.assertTrue(band.isCaretApart(control))

	def test_notWhileReadingAtTheReviewCursorElsewhere(self):
		from brlMultiline import flowCursor

		band, control = self.band(reviewing=True)
		with mock.patch.object(flowCursor, "isReviewOnCaretLine", return_value=False):
			self.assertFalse(band.isCaretApart(control))

	def test_butWhereTheReviewCursorFollowedTheCaret(self):
		"""After Enter, braille is still tethered to review, which NVDA moved to the new prompt."""
		from brlMultiline import flowCursor

		band, control = self.band(reviewing=True)
		with mock.patch.object(flowCursor, "isReviewOnCaretLine", return_value=True):
			self.assertTrue(band.isCaretApart(control))

	def test_theReviewCursorOnTheCaretsLine(self):
		from brlMultiline import flowCursor

		class Line:
			def __init__(self, start):
				self.obj = terminal
				self.start = start

			def copy(self):
				return Line(self.start)

			def expand(self, unit):
				pass

			def compareEndPoints(self, other, which):
				return self.start - other.start

		terminal = types.SimpleNamespace(makeTextInfo=lambda position: Line(5))
		with mock.patch.object(flowCursor, "reviewPosition", return_value=Line(5)):
			self.assertTrue(flowCursor.isReviewOnCaretLine(terminal))
		with mock.patch.object(flowCursor, "reviewPosition", return_value=Line(2)):
			self.assertFalse(flowCursor.isReviewOnCaretLine(terminal))
		self.assertFalse(flowCursor.isReviewOnCaretLine(types.SimpleNamespace()))

	def test_notWithoutTheLayout(self):
		band, control = self.band(apart=False)
		self.assertFalse(band.isCaretApart(control))


class TestReviewOfPhase5(unittest.TestCase):
	"""The review of 88aa34f."""

	def setUp(self):
		reviewHold.forgetOutput()
		self.addCleanup(reviewHold.forgetOutput)
		self.addCleanup(reviewHold.end)
		self.terminal = FakeTerminal(["PS C:\\code> git log", "commit 1", "PS C:\\code> ec"], 2)

	def region(self, width=20):
		(region,) = terminalLayout.InputLine(self.terminal, width).brlMultilineRegions()
		region.update()
		return region

	def test_theLockScreenGuardChecksTheTerminal(self):
		"""NVDA's guard takes anything not an NVDA object as safe unless it names a root object."""

		def guard(obj, shouldLog=True):
			if not isinstance(obj, FakeTerminal):
				obj = getattr(obj, "rootNVDAObject", None)
			return obj is self.terminal

		security = types.ModuleType("utils.security")
		security.objectBelowLockScreenAndWindowsIsLocked = guard
		utils = types.ModuleType("utils")
		utils.security = security
		with mock.patch.dict(sys.modules, {"utils": utils, "utils.security": security}):
			self.assertTrue(objectMonitor.isBelowLockScreen(terminalLayout.InputLine(self.terminal, 20)))

	def test_inputLinesOfOnePaneAreTheSame(self):
		self.assertEqual(terminalLayout.InputLine(self.terminal, 20), terminalLayout.InputLine(self.terminal, 40))
		other = FakeTerminal(["PS C:\\code>"], 0)
		self.assertNotEqual(terminalLayout.InputLine(self.terminal, 20), terminalLayout.InputLine(other, 20))

	def test_theInputLineIsALineWhateverTheReadingUnit(self):
		with mock.patch.object(terminalLayout.TextInfoRegion, "_getReadingUnit", return_value="paragraph"):
			region = self.region()
			self.assertEqual(region._getReadingUnit(), "line")
		self.assertEqual(region.rawText, "PS C:\\code> ec")

	def test_theCaretsCellHasDots7And8(self):
		self.terminal.caretOffset = 3
		region = self.region()
		self.assertEqual(region.brailleCursorPos, 3)
		self.assertEqual(region.brailleCells[3] & terminalLayout.CARET_DOTS, terminalLayout.CARET_DOTS)
		self.assertEqual(region.brailleCells[2] & terminalLayout.CARET_DOTS, 0)

	def test_aCaretMoveIsNotOutput(self):
		terminal = object.__new__(terminalReading.TerminalReading)
		terminal.windowHandle = 9
		self.addCleanup(terminalReading.stop)
		with mock.patch.object(reviewHold, "isHolding", return_value=True):
			terminalReading.noteCaret(terminal)
			self.assertFalse(reviewHold.hasOutputBelow(terminal, terminalPanes.paneKey(terminal)))

	def test_theMarkGoesWhenTheHoldEndsUnasked(self):
		"""No refresh between two holds asks, so ending the hold has to forget."""
		with mock.patch.object(reviewHold, "isHolding", return_value=True):
			reviewHold.noteOutput(self.terminal, "pane")
			reviewHold.end()
			self.assertFalse(reviewHold.hasOutputBelow(self.terminal, "pane"))

	def test_theMarkAndItsBlanksDoNotRoute(self):
		with (
			mock.patch.object(reviewHold, "isHolding", return_value=True),
			mock.patch.object(terminalPanes, "paneKey", return_value="pane"),
		):
			reviewHold.noteOutput(self.terminal, "pane")
			region = self.region()
		from brlMultiline import monitorRouting

		self.assertEqual(region.markAt, len(region.rawText))
		self.assertIsNone(monitorRouting.targetFor(region, len(region.brailleCells) - 1))
		self.assertIsNone(monitorRouting.targetFor(region, region.markAt))
		self.assertIs(monitorRouting.targetFor(region, 2).obj, self.terminal)


if __name__ == "__main__":
	unittest.main()
