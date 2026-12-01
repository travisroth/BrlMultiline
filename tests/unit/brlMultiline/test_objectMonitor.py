# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for pinning an object to a segment.

Three claims are made here, and each of them failed on hardware before this was written:

1. A browse mode document is pinned through its tree interceptor, so that the pin covers
   the document rather than the one element the browse mode cursor was in.
2. A pinned segment can be panned from line to line, and doing so moves nothing outside
   the segment — not the caret, not the browse mode cursor, not the focus.
3. A pin re-reads its object, so it shows what the object says now rather than what it
   said when it was pinned, and re-reading does not undo the user's panning.

The stub regions move their object's cursor when panned, exactly as NVDA's do, so that
claim 2 is tested against something that would fail if the pinned regions were not doing
their own bookkeeping.
"""

import time
import unittest

from ._stubs import (
	CONFIG,
	FakeHandler,
	FakeNavigatorObject,
	FakeTreeInterceptor,
	Region,
	installStubs,
	loadPlugin,
	resetPluginState,
	setSpeechOutputMode,
)

installStubs()
plugin = loadPlugin()
GlobalPlugin = plugin.GlobalPlugin

import braille  # noqa: E402

from brlMultiline import flowObjects, patches  # noqa: E402
from brlMultiline.objectMonitor import ObjectMonitor, resolveTarget  # noqa: E402
from brlMultiline.pinnedRegions import (  # noqa: E402
	PinnedCursorManagerRegion,
	PinnedTextInfoRegion,
	pinnedCounterpart,
)

TABLE = [
	["Symbol", "Last", "Change"],
	["AAPL", "182.50", "+1.25"],
	["F", "9.10", "-0.05"],
	["BRK.B", "402.15", "+3.40"],
]

MONARCH_ROWS = 8
MONARCH_COLS = 32
PINNED_SEGMENT = 1
PINNED_KEY = "display.1"


def documentLines():
	""":return: a fresh list of short lines, so that a test mutating one does not leak."""
	return [f"line {index}" for index in range(6)]


class TestResolveTarget(unittest.TestCase):
	"""The substitution NVDA's own `handleGainFocus` makes, and this has to make too."""

	def test_anObjectWithoutAnInterceptorIsUnchanged(self):
		obj = FakeNavigatorObject("a button")
		self.assertIs(resolveTarget(obj), obj)

	def test_aReadyInterceptorIsSubstituted(self):
		interceptor = FakeTreeInterceptor(documentLines())
		obj = FakeNavigatorObject("a page", treeInterceptor=interceptor)
		self.assertIs(resolveTarget(obj), interceptor)

	def test_anInterceptorInPassThroughIsNotSubstituted(self):
		"""Pass through means the user is in a form field, where the object itself reads."""
		interceptor = FakeTreeInterceptor(documentLines(), passThrough=True)
		obj = FakeNavigatorObject("a page", treeInterceptor=interceptor)
		self.assertIs(resolveTarget(obj), obj)

	def test_anInterceptorThatIsNotReadyIsNotSubstituted(self):
		interceptor = FakeTreeInterceptor(documentLines(), isReady=False)
		obj = FakeNavigatorObject("a page", treeInterceptor=interceptor)
		self.assertIs(resolveTarget(obj), obj)


class TestPinnedCounterpart(unittest.TestCase):
	def test_aBrowseModeRegionBecomesACursorManagerPin(self):
		interceptor = FakeTreeInterceptor(documentLines())
		monitor = ObjectMonitor(FakeNavigatorObject("a page", treeInterceptor=interceptor), PINNED_KEY)
		regions = monitor.buildRegions()
		self.assertIsInstance(regions[-1], PinnedCursorManagerRegion)

	def test_anEditableRegionBecomesATextInfoPin(self):
		monitor = ObjectMonitor(FakeNavigatorObject("a document", lines=documentLines()), PINNED_KEY)
		regions = monitor.buildRegions()
		self.assertIsInstance(regions[-1], PinnedTextInfoRegion)

	def test_aRegionWithNoCursorIsLeftAlone(self):
		self.assertIsNone(pinnedCounterpart(Region("a button")))

	def test_everyRegionIsMarkedForItsSegment(self):
		monitor = ObjectMonitor(FakeNavigatorObject("a document", lines=documentLines()), PINNED_KEY)
		for region in monitor.buildRegions():
			self.assertEqual(region.targetSegment, PINNED_KEY)

	def test_thePinAdoptsThePositionItWasMadeAt(self):
		"""Pinning captures where the user was standing, not the top of the document."""
		interceptor = FakeTreeInterceptor(documentLines(), caretIndex=3)
		monitor = ObjectMonitor(FakeNavigatorObject("a page", treeInterceptor=interceptor), PINNED_KEY)
		self.assertEqual(monitor.buildRegions()[-1].rawText, "line 3")

	def test_theNameComesFromTheObjectNotTheInterceptor(self):
		interceptor = FakeTreeInterceptor(documentLines())
		monitor = ObjectMonitor(FakeNavigatorObject("A page title", treeInterceptor=interceptor), PINNED_KEY)
		self.assertEqual(monitor.name, "A page title")


class MonitorTestCase(unittest.TestCase):
	"""A Monarch divided into eight single row segments, with a document pinned to one."""

	segmentCount = 8

	def setUp(self):
		resetPluginState()
		CONFIG["segmentCount"] = self.segmentCount
		self.handler = FakeHandler(MONARCH_ROWS, MONARCH_COLS)
		self.originalBuffer = object()
		self.handler.mainBuffer = self.handler.buffer = self.originalBuffer
		braille.handler = self.handler
		patches._lastMonitorRefresh = 0.0
		self.plugin = GlobalPlugin()
		self.lines = documentLines()
		self.addCleanup(self.cleanUp)

	def cleanUp(self):
		try:
			if not self.plugin._terminated:
				self.plugin.terminate()
		finally:
			patches.remove()
			patches._lastMonitorRefresh = 0.0
			resetPluginState()

	@property
	def container(self):
		return self.plugin.container

	@property
	def segment(self):
		return self.container.segmentForKey(PINNED_KEY)

	def pinDocument(self, caretIndex=2, **kwargs):
		"""Pin a browse mode document, as the per segment command does.

		:return: the tree interceptor behind it, so a test can check its cursor did not move.
		"""
		import api

		interceptor = FakeTreeInterceptor(self.lines, caretIndex=caretIndex, **kwargs)
		api.getNavigatorObject = lambda: FakeNavigatorObject("a page", treeInterceptor=interceptor)
		self.plugin.startMonitoring(PINNED_SEGMENT)
		return interceptor

	@property
	def pinnedRegion(self):
		return self.segment.regions[-1]

	def pan(self, forward=True):
		self.container.scrollForward(PINNED_SEGMENT) if forward else self.container.scrollBack(PINNED_SEGMENT)


class TestPanningAPin(MonitorTestCase):
	"""The reported defect: a pinned page showed one line and would not pan."""

	def test_theContentIsShownWherePinned(self):
		self.pinDocument(caretIndex=2)
		self.assertEqual(self.pinnedRegion.rawText, "line 2")

	def test_panningForwardMovesToTheNextLine(self):
		self.pinDocument(caretIndex=2)
		self.pan(forward=True)
		self.assertEqual(self.pinnedRegion.rawText, "line 3")

	def test_panningBackMovesToThePreviousLine(self):
		self.pinDocument(caretIndex=2)
		self.pan(forward=False)
		self.assertEqual(self.pinnedRegion.rawText, "line 1")

	def test_panningDoesNotMoveTheBrowseModeCursor(self):
		"""The reason a segment out of focus was forbidden to change lines at all."""
		interceptor = self.pinDocument(caretIndex=2)
		self.pan(forward=True)
		self.pan(forward=True)
		self.assertEqual(interceptor.caretIndex, 2)

	def test_panningWalksTheWholeDocument(self):
		self.pinDocument(caretIndex=0)
		for _ in range(5):
			self.pan(forward=True)
		self.assertEqual(self.pinnedRegion.rawText, "line 5")

	def test_panningStopsAtTheEndOfTheDocument(self):
		self.pinDocument(caretIndex=5)
		self.pan(forward=True)
		self.assertEqual(self.pinnedRegion.rawText, "line 5")

	def test_panningStopsAtTheStartOfTheDocument(self):
		self.pinDocument(caretIndex=0)
		self.pan(forward=False)
		self.assertEqual(self.pinnedRegion.rawText, "line 0")

	def test_standingStillDoesNotWriteToTheDisplay(self):
		self.pinDocument(caretIndex=5)
		before = self.handler.updateCount
		self.pan(forward=True)
		self.assertEqual(self.handler.updateCount, before)

	def test_aLongLineIsPannedWithinBeforeChangingLine(self):
		"""Line changes are the last resort, after the window has run out of its own line."""
		self.lines[2] = "x" * 100
		self.pinDocument(caretIndex=2)
		self.pan(forward=True)
		self.assertEqual(self.pinnedRegion.rawText, "x" * 100)
		self.assertGreater(self.segment.windowStartPos, 0)

	def test_anOrdinaryRegionStillMayNotChangeLine(self):
		"""Unpinned content in a segment out of focus keeps NVDA's caret out of it."""
		from ._stubs import TextInfoRegion

		document = FakeNavigatorObject("a document", lines=self.lines)
		document.caretIndex = 2
		region = TextInfoRegion(document)
		region.update()
		segment = self.container.segmentForKey("display.3")
		segment.append(region)
		self.container.update()
		self.container.scrollForward(3)
		self.assertFalse(hasattr(region, "panned"))
		self.assertEqual(document.caretIndex, 2)


class TestRefreshingAPin(MonitorTestCase):
	"""A pin is re-read on a timer, because nothing else will tell it that it changed."""

	def test_aChangeInTheObjectReachesTheDisplay(self):
		self.pinDocument(caretIndex=2)
		self.lines[2] = "changed"
		self.plugin.refreshMonitors()
		self.assertEqual(self.pinnedRegion.rawText, "changed")

	def test_anUnchangedRefreshWritesNothing(self):
		self.pinDocument(caretIndex=2)
		before = self.handler.updateCount
		self.plugin.refreshMonitors()
		self.plugin.refreshMonitors()
		self.assertEqual(self.handler.updateCount, before)

	def test_aRefreshKeepsThePannedLine(self):
		"""The regression rebuilding the regions on every refresh would cause."""
		self.pinDocument(caretIndex=2)
		self.pan(forward=True)
		self.lines[0] = "something else entirely"
		self.plugin.refreshMonitors()
		self.assertEqual(self.pinnedRegion.rawText, "line 3")

	def test_aRefreshKeepsTheWindowPosition(self):
		self.lines[2] = "x" * 100
		self.pinDocument(caretIndex=2)
		self.pan(forward=True)
		panned = self.segment.windowStartPos
		self.assertGreater(panned, 0)
		self.lines[2] = "y" * 100
		self.plugin.refreshMonitors()
		self.assertEqual(self.segment.windowStartPos, panned)

	def test_aFreshPinIsShownFromItsStart(self):
		self.lines[2] = "x" * 100
		self.pinDocument(caretIndex=2)
		self.assertEqual(self.segment.windowStartPos, 0)

	def test_aRefreshDrawsNothingWhileTheDisplayShowsSpeech(self):
		self.pinDocument(caretIndex=2)
		setSpeechOutputMode(True)
		self.container.regions = [Region("spoken text")]
		self.lines[2] = "changed"
		self.plugin.refreshMonitors()
		self.assertEqual(self.segment.regions, [])


class TestRefreshTimer(MonitorTestCase):
	"""`patches` drives the refresh from the core cycle, which is far too fast to obey."""

	def setUp(self):
		super().setUp()
		self.refreshes = 0
		self.waiting = False
		self.plugin.refreshMonitorsInTurn = self.countRefresh
		patches._lastMonitorRefresh = 0.0
		patches._monitorsUnfinished = False
		patches._monitorsRefreshedAt = 0.0

	def tearDown(self):
		patches._lastMonitorRefresh = 0.0
		patches._monitorsUnfinished = False
		patches._monitorsRefreshedAt = 0.0
		super().tearDown()

	def countRefresh(self, allowance=0.0):
		self.refreshes += 1
		return self.waiting

	def pinAndCount(self):
		"""Pin, then start counting: pinning draws the pin, which is not a tick."""
		self.pinDocument()
		self.refreshes = 0

	def test_theFirstTickRefreshes(self):
		self.pinAndCount()
		patches._refreshPinnedObjects()
		self.assertEqual(self.refreshes, 1)

	def test_aSecondTickStraightAfterIsSkipped(self):
		self.pinAndCount()
		patches._refreshPinnedObjects()
		patches._refreshPinnedObjects()
		self.assertEqual(self.refreshes, 1)

	def test_nothingIsReadWhenNothingIsPinned(self):
		patches._refreshPinnedObjects()
		self.assertEqual(self.refreshes, 0)

	def test_aCycleCarryingTheReadersKeystrokeIsLeftToIt(self):
		"""The one thing a pin must not do is read on the cycle the reader is typing on."""
		self.pinAndCount()
		# The pins are current, so there is nothing here that outweighs the keystroke.
		patches._monitorsRefreshedAt = time.monotonic()
		patches._refreshPinnedObjects(busy=True)
		self.assertEqual(self.refreshes, 0)
		patches._refreshPinnedObjects()
		self.assertEqual(self.refreshes, 1)

	def test_butTypingDoesNotPausePinsForever(self):
		"""A pinned clock that stopped for as long as somebody typed would fail exactly when
		it is being relied on. See `patches.MONITOR_QUIET_AGE`."""
		self.pinAndCount()
		patches._monitorsRefreshedAt = time.monotonic() - patches.MONITOR_QUIET_AGE
		patches._refreshPinnedObjects(busy=True)
		self.assertEqual(self.refreshes, 1)

	def test_aSliceThatRanOutIsFinishedOnTheNextCycle(self):
		"""Rather than after another whole interval, which would refresh the pins at the end
		of the rotation at a fraction of the rate of the ones at the start."""
		self.pinAndCount()
		self.waiting = True
		patches._refreshPinnedObjects()
		self.assertEqual(self.refreshes, 1)
		patches._refreshPinnedObjects()
		self.assertEqual(self.refreshes, 2)


class TestAPinTallEnoughToFlow(MonitorTestCase):
	"""A pin is a document, a run of objects or a table just as much as the focus is, and the
	display the focus is not on is now where pins live — so there is room to mean it.

	Two segments of four rows, rather than the eight of one row the tests above use, because
	one row is the case that cannot show a flow at all."""

	segmentCount = 2

	def setUp(self):
		# Two segments, so the last of them is the one the focus follows by default and a pin
		# there would be refused. The focus goes to the first and the pin to the second.
		super().setUp()
		CONFIG["focusSegment"] = 0
		self.plugin.rebuildBuffer()

	def test_itIsReadAsAFlow(self):
		self.pinDocument()
		self.assertIsNotNone(self.plugin._monitors[PINNED_KEY].controller)

	def test_theSegmentDrawsFromIt(self):
		self.pinDocument()
		self.assertIs(self.segment.controller, self.plugin._monitors[PINNED_KEY].controller)

	def held(self, monitor):
		""":return: what the pin's flow is holding, line by line.

		Read off the blocks rather than off `describeRows`, because a document flow lays out
		with `fillRows` off and the stub buffer cannot wrap at word boundaries: it returns no
		row offsets, so every drawn row comes back empty. That is a gap in the fixture and not
		in the renderer — hardware wraps these rows correctly — but it means the *drawn* text
		of a document flow cannot be asserted here.
		"""
		return [
			monitor.controller.blocks.get(block.blockId).region.rawText
			for block in monitor.controller.window.blocks
		]

	def test_itShowsMoreThanOneLineOfTheDocument(self):
		"""Which is the whole of what a flow buys here: the region path shows the line the pin
		was made on and nothing else."""
		self.pinDocument(caretIndex=0)
		held = self.held(self.plugin._monitors[PINNED_KEY])
		self.assertIn("line 0", held)
		self.assertIn("line 1", held)

	def test_itKeepsUpWithTheDocument(self):
		self.pinDocument(caretIndex=0)
		monitor = self.plugin._monitors[PINNED_KEY]
		self.lines[1] = "changed"
		monitor.refresh()
		self.assertIn("changed", self.held(monitor))

	def test_anUnchangedPinIsNotWritten(self):
		"""The same bargain the region path makes: a pin that is not changing costs a read
		and no display traffic."""
		self.pinDocument()
		monitor = self.plugin._monitors[PINNED_KEY]
		written = []
		original = self.segment.refresh
		self.segment.refresh = lambda *a, **k: (written.append(1), original(*a, **k))[1]
		self.addCleanup(setattr, self.segment, "refresh", original)
		monitor.refresh()
		self.assertEqual(written, [])

	def asked(self):
		"""Record what the tick asks the flow for, instead of letting it ask the document.

		Panned to the end of the document first, because the tail watch is gated on the
		reader being able to feel the last row that has been read, and a pin made in the
		middle of a page is not.
		"""
		monitor = self.plugin._monitors[PINNED_KEY]
		while monitor.controller.panForward():
			pass
		calls = []
		monitor.controller.reconsiderEnd = lambda **kwargs: calls.append(kwargs) or False
		return monitor, calls

	def test_theTickAsksWhetherToScrollNewContentIn(self):
		"""The reader's setting, per display and per profile, reaches the flow through here."""
		self.pinDocument(caretIndex=0)
		monitor, calls = self.asked()
		monitor.refresh()
		self.assertEqual(calls, [{"scrollIntoView": True}])

	def test_andCarriesTheAnswerWhenItIsOff(self):
		CONFIG["flowScrollToNewContent"] = False
		self.pinDocument(caretIndex=0)
		monitor, calls = self.asked()
		monitor.refresh()
		self.assertEqual(calls, [{"scrollIntoView": False}])

	def test_theReadingPositionSurvivesARead(self):
		"""Panning is the reader's, and a re-read must not undo it."""
		self.pinDocument(caretIndex=0)
		monitor = self.plugin._monitors[PINNED_KEY]
		monitor.controller.panForward()
		anchor = monitor.controller.window.anchor
		self.lines[1] = "changed"
		monitor.refresh()
		self.assertEqual(monitor.controller.window.anchor.blockId, anchor.blockId)

	def test_itIsCountedLikeAnyOtherPin(self):
		self.pinDocument()
		monitor = self.plugin._monitors[PINNED_KEY]
		monitor.refresh()
		self.assertGreater(monitor.counts[0], 0)

	def test_unpinningLetsTheSegmentGo(self):
		"""A segment left drawing from a flow nothing owns any more would keep showing it."""
		self.pinDocument()
		self.plugin.stopMonitoring(PINNED_SEGMENT)
		self.assertIsNone(self.segment.controller)

	def test_theReadersCursorIsNotMoved(self):
		"""A pin shows something the reader is not working in, so nothing it does may move
		them: the flow is built without permission to write a position back."""
		interceptor = self.pinDocument(caretIndex=2)
		before = interceptor.caretIndex
		monitor = self.plugin._monitors[PINNED_KEY]
		monitor.controller.panForward()
		monitor.refresh()
		self.assertEqual(interceptor.caretIndex, before)


class TestAPinWithNoRoomToFlow(MonitorTestCase):
	"""One row of a *document* is a row. Its shape needs a second one to exist at all, and the
	line NVDA already shows is shown better by the regions."""

	segmentCount = 8

	def test_itReadsThroughRegionsAsItAlwaysHas(self):
		self.pinDocument()
		self.assertIsNone(self.plugin._monitors[PINNED_KEY].controller)

	def test_andTheSegmentHoldsRegions(self):
		self.pinDocument()
		self.assertTrue(self.segment.regions)
		self.assertIsNone(self.segment.controller)


def declaredRun(count):
	""":return: a run of objects that declares itself, the way an application module does.

	`brlMultilineFlowRun` and the two walks beside it, which is the contract an app sets on
	its own overlay class — see `flowObjects.RUN_DECLARATION`.
	"""
	messages = []
	for index in range(count):
		message = FakeNavigatorObject(f"message {index}", role="LISTITEM")
		setattr(message, flowObjects.RUN_DECLARATION, True)
		setattr(
			message,
			flowObjects.RUN_NEXT,
			lambda index=index: messages[index + 1] if index + 1 < len(messages) else None,
		)
		setattr(
			message,
			flowObjects.RUN_PREVIOUS,
			lambda index=index: messages[index - 1] if index else None,
		)
		messages.append(message)
	return messages


class TestARunOnOneRow(MonitorTestCase):
	"""A run has no shape to spread out, so one row of it is one item, and panning is the
	next item. That is a chat monitor on a single row display.

	Reported from hardware: a chat pinned to a Monarch and carried to a Focus 80 by the focus
	command stopped being a flow, fell back to the regions, and showed the list object rather
	than the messages in it — one line that could not be panned at all. The fallback was worse
	than the flow the two row rule was protecting the reader from.
	"""

	segmentCount = 8

	def pinRun(self, count=6):
		"""Pin a run of objects, declared the way an application module declares one."""
		import api

		messages = declaredRun(count)
		api.getNavigatorObject = lambda: messages[0]
		self.plugin.startMonitoring(PINNED_SEGMENT)
		return messages

	def shown(self):
		""":return: the text of the one row, read off the block the window is on.

		Off the block rather than off the drawn cells, for the reason L{TestAPinTallEnoughToFlow.held}
		gives: the stub buffer returns no row offsets, so every drawn row comes back empty here.
		"""
		control = self.plugin._monitors[PINNED_KEY].controller
		return control.blocks.get(control.window.topBlockId()).region.rawText

	def test_itIsReadAsAFlow(self):
		self.pinRun()
		self.assertIsNotNone(self.plugin._monitors[PINNED_KEY].controller)

	def test_theRowIsOneItem(self):
		self.pinRun()
		self.assertTrue(self.shown().startswith("message 0"))

	def test_andPanningIsTheNextItem(self):
		"""What the regions could not do, and what the reader pinned a chat to have."""
		self.pinRun()
		self.assertTrue(self.plugin._monitors[PINNED_KEY].controller.panForward())
		self.assertTrue(self.shown().startswith("message 1"))

	def test_andBackAgain(self):
		self.pinRun()
		control = self.plugin._monitors[PINNED_KEY].controller
		control.panForward()
		self.assertTrue(control.panBack())
		self.assertTrue(self.shown().startswith("message 0"))

	def test_aDocumentOnOneRowStillReadsThroughRegions(self):
		"""The rule that changed is about runs. A document keeps the old one."""
		self.pinDocument()
		self.assertIsNone(self.plugin._monitors[PINNED_KEY].controller)




class TestAPinnedRunThatFillsItsBand(MonitorTestCase):
	"""Four messages on a four row segment, which is the case a review found.

	Filling stops when the rows run out, so a run that fills its band exactly is never asked
	what follows its last message. Nothing had then been to the end of it — and following what
	arrives afterwards turns on having been there, because that is what tells a chat that is
	growing from a document that is merely longer than the display. The fifth message arrived
	below the band and stayed there.

	So the pin asks once, as it is made: one call, and what it fetches is thrown away.
	"""

	segmentCount = 2
	segment = 0
	"""The one that does not follow the focus, which with two segments is the first."""

	key = "display.0"

	def pinRun(self, count=4):
		"""Pin a run of the given length, on a segment four rows tall."""
		import api

		messages = declaredRun(count)
		api.getNavigatorObject = lambda: messages[0]
		self.plugin.startMonitoring(self.segment)
		return messages

	def control(self):
		return self.plugin._monitors[self.key].controller

	def test_theBandIsFilledExactly(self):
		self.pinRun(count=4)
		self.assertEqual(len(self.control().window.blocks), 4)

	def test_andTheEndIsSettledWhenThePinIsMade(self):
		self.pinRun(count=4)
		self.assertTrue(self.control().hasBeenToTheEnd)
		self.assertTrue(self.control().isShowingTheTail)

	def test_andWhatArrivesAfterwardsReachesTheBand(self):
		"""The review's scenario end to end: four messages, then a fifth."""
		messages = self.pinRun(count=4)
		extra = FakeNavigatorObject("message 4", role="LISTITEM")
		setattr(extra, flowObjects.RUN_DECLARATION, True)
		setattr(extra, flowObjects.RUN_NEXT, lambda: None)
		setattr(extra, flowObjects.RUN_PREVIOUS, lambda: messages[-1])
		setattr(messages[-1], flowObjects.RUN_NEXT, lambda: extra)
		self.plugin._monitors[self.key].refresh()
		held = [block.blockId.bookmark.name for block in self.control().window.blocks]
		self.assertIn("message 4", held)

	def test_aRunLongerThanTheBandIsNotSaidToHaveEnded(self):
		"""The probe asks; it does not assume. A run that goes on says so by handing over a
		block, and following it is exactly what must not happen on a timer."""
		self.pinRun(count=9)
		self.assertFalse(self.control().hasBeenToTheEnd)


class TestAPinnedTableInColumns(MonitorTestCase):
	"""A pinned table read in reading order is a pinned table read the way NVDA already reads
	it. What the reader pinned it for is the shape, and the shape is the columns."""

	segmentCount = 2

	def setUp(self):
		super().setUp()
		CONFIG["focusSegment"] = 0
		self.plugin.rebuildBuffer()

	def pinTable(self, wantsColumns=True):
		""":return: the monitor on a table, laid out in columns or not."""
		import api

		from ._stubs import FakeTableDocument

		document = FakeTableDocument(
			[list(line) for line in TABLE],
			row=2,
			col=1,
			lines=[" ".join(line) for line in TABLE],
		)
		api.getNavigatorObject = lambda: FakeNavigatorObject("a page", treeInterceptor=document)
		self.plugin.startMonitoring(PINNED_SEGMENT)
		monitor = self.plugin._monitors[PINNED_KEY]
		monitor.wantsColumns = wantsColumns
		monitor.refresh()
		return monitor, document

	def test_aPinnedTableCanBeReadInColumns(self):
		monitor, _document = self.pinTable()
		plan = getattr(monitor.controller.renderer, "columnPlan", None)
		self.assertIsNotNone(plan)
		self.assertFalse(plan.isEmpty)

	def test_withoutAskingItReadsInOrder(self):
		"""Which is what the reader met: the table flowed down the row rather than across."""
		monitor, _document = self.pinTable(wantsColumns=False)
		plan = getattr(monitor.controller.renderer, "columnPlan", None)
		self.assertTrue(plan is None or plan.isEmpty)

	def test_changingYourMindRebuildsIt(self):
		monitor, _document = self.pinTable(wantsColumns=False)
		monitor.wantsColumns = True
		monitor.refresh()
		self.assertFalse(monitor.controller.renderer.columnPlan.isEmpty)

	def test_aRowIsOneBlock(self):
		"""The difference the reader can feel: a row of the table is a row of the band, not
		one cell per line down the display."""
		monitor, _document = self.pinTable()
		block = monitor.controller.window.blocks[0]
		held = monitor.controller.blocks.get(block.blockId)
		self.assertGreater(len(held.region.cells), 1)

	def test_somethingThatIsNotATableFallsBackToReadingOrder(self):
		"""What the reader asked for was this table in columns, and a table that will not lay
		out is still worth reading in order."""
		self.pinDocument()
		monitor = self.plugin._monitors[PINNED_KEY]
		monitor.wantsColumns = True
		monitor.refresh()
		self.assertIsNotNone(monitor.controller)

	def _atATable(self):
		""":return: an object standing in a table, as the navigator object."""
		import api

		from ._stubs import FakeTableDocument

		document = FakeTableDocument([list(line) for line in TABLE], row=2, col=1)
		obj = FakeNavigatorObject("a page", treeInterceptor=document)
		api.getNavigatorObject = lambda: obj
		return obj

	def test_pinningATableAlreadyInColumnsPinsItInColumns(self):
		"""The reader turned it on and then pinned, and the layout was lost."""
		from brlMultiline.flowTableSource import tableAt

		obj = self._atATable()
		self.plugin.tableRequest.wanted = tableAt(obj).key
		self.plugin.startMonitoring(PINNED_SEGMENT)
		self.assertTrue(self.plugin._monitors[PINNED_KEY].wantsColumns)

	def test_itDoesNotGoThroughTheBand(self):
		"""The band is where this used to be asked, and a one row display has none — which is
		the one arrangement the whole thing was built for: ask on the Focus, pin on the
		Monarch, read it there."""
		from brlMultiline.flowTableSource import tableAt

		obj = self._atATable()
		self.plugin.flowBand = None
		self.plugin.tableRequest.wanted = tableAt(obj).key
		self.plugin.startMonitoring(PINNED_SEGMENT)
		self.assertTrue(self.plugin._monitors[PINNED_KEY].wantsColumns)

	def test_pinningOneThatIsNotPinsItInOrder(self):
		self._atATable()
		self.plugin.tableRequest.wanted = None
		self.plugin.startMonitoring(PINNED_SEGMENT)
		self.assertFalse(self.plugin._monitors[PINNED_KEY].wantsColumns)

	def test_aRequestAboutAnotherTableIsNotThisOne(self):
		self._atATable()
		self.plugin.tableRequest.wanted = ("some other document", 7)
		self.plugin.startMonitoring(PINNED_SEGMENT)
		self.assertFalse(self.plugin._monitors[PINNED_KEY].wantsColumns)


class TestAPinnedTableKeepingUp(MonitorTestCase):
	"""The pin re-reads the rows in its window. Its header is outside that window, and its
	shape is a question the band asks of the reader's position — which for a pin is somewhere
	else entirely, because being somewhere else is what a pin is for."""

	segmentCount = 2

	def setUp(self):
		super().setUp()
		CONFIG["focusSegment"] = 0
		self.plugin.rebuildBuffer()

	def pinTable(self, rows=None):
		import api

		from ._stubs import FakeTableDocument

		document = FakeTableDocument([list(line) for line in (rows or TABLE)], row=2, col=1)
		api.getNavigatorObject = lambda: FakeNavigatorObject("a page", treeInterceptor=document)
		self.plugin.startMonitoring(PINNED_SEGMENT)
		monitor = self.plugin._monitors[PINNED_KEY]
		monitor.wantsColumns = True
		monitor.refresh()
		return monitor, document

	def test_aRenamedHeaderReachesThePinnedRow(self):
		monitor, document = self.pinTable()
		self.assertIn("Symbol", monitor.controller.describeRows()[0])
		document.rows[0][0] = "Asset"
		monitor.refresh()
		self.assertIn("Asset", monitor.controller.describeRows()[0])

	def test_aTableThatGainsAColumnIsBuiltAgain(self):
		monitor, document = self.pinTable()
		before = monitor.controller.renderer.columnPlan
		for line in document.rows:
			line.append("new")
		monitor.refresh()
		self.assertIsNot(monitor.controller.renderer.columnPlan, before)
		self.assertEqual(len(monitor.controller.renderer.columnPlan.columns), len(before.columns) + 1)

	def test_aTableThatDidNotChangeIsNotBuiltAgain(self):
		"""Asked on every refresh tick, so it must be cheap and it must be quiet."""
		monitor, _document = self.pinTable()
		plan = monitor.controller.renderer.columnPlan
		monitor.refresh()
		self.assertIs(monitor.controller.renderer.columnPlan, plan)


class TestPagingAPinnedTable(MonitorTestCase):
	"""A pin is put on the other display precisely so that it is not where the reader is
	working, so "the table in front of you" is the wrong answer for it. The answer is the
	table under the hand that pressed, which is the rule the panning keys already follow."""

	segmentCount = 2

	def setUp(self):
		super().setUp()
		CONFIG["focusSegment"] = 0
		self.plugin.rebuildBuffer()

	def pinWideTable(self):
		""":return: the monitor on a table too wide for its segment."""
		import api

		from ._stubs import FakeTableDocument

		header = [f"Col{n}" for n in range(1, 13)]
		body = [[f"r{r}c{c}" for c in range(1, 13)] for r in range(1, 5)]
		document = FakeTableDocument([header, *body], row=2, col=1)
		api.getNavigatorObject = lambda: FakeNavigatorObject("a page", treeInterceptor=document)
		self.plugin.startMonitoring(PINNED_SEGMENT)
		monitor = self.plugin._monitors[PINNED_KEY]
		monitor.wantsColumns = True
		monitor.refresh()
		return monitor

	def test_aPinnedTableIsOneOfTheTablesShowing(self):
		monitor = self.pinWideTable()
		self.assertIn(PINNED_KEY, self.plugin.tablesInColumns())
		self.assertIs(self.plugin.tablesInColumns()[PINNED_KEY], monitor)

	def test_itHasMoreThanOnePageToTurn(self):
		monitor = self.pinWideTable()
		self.assertGreater(monitor.columnPlan().numPages, 1)

	def test_theCommandFindsItWithNoBandAtAll(self):
		monitor = self.pinWideTable()
		self.assertIs(self.plugin.tables.tableToPage(None), monitor)

	def test_turningThePageMovesIt(self):
		monitor = self.pinWideTable()
		before = monitor.columnPlan().page
		self.assertTrue(monitor.turnColumnPage(1))
		self.assertNotEqual(monitor.columnPlan().page, before)

	def test_theNewPagesColumnsAreTheOnesRead(self):
		"""Every cell is a search of the document, and the rows read for the old page hold the
		wrong cells — which is what `useColumnPage` exists to keep together."""
		monitor = self.pinWideTable()
		monitor.turnColumnPage(1)
		shown = [place.column.index for place in monitor.columnPlan().placements()]
		block = monitor.controller.window.blocks[0]
		held = [cell.index for cell in monitor.controller.blocks.get(block.blockId).region.cells]
		self.assertTrue(set(shown) & set(held))

	def test_pastTheLastPageItRefuses(self):
		monitor = self.pinWideTable()
		for _ in range(monitor.columnPlan().numPages):
			monitor.turnColumnPage(1)
		self.assertFalse(monitor.turnColumnPage(1))

	def test_aPinNotShowingATableIsNotOffered(self):
		self.pinDocument()
		self.assertEqual(self.plugin.tablesInColumns(), {})
		self.assertIsNone(self.plugin.tables.tableToPage(None))


class TestAnInputLineInARow(MonitorTestCase):
	"""An object with its own regions keeps its cursor in view, as a terminal's input line needs."""

	def test_typingPastTheRowKeepsTheCaretInView(self):
		from brlMultiline import terminalLayout

		self.pinDocument()
		terminal = FakeNavigatorObject("Terminal", role="terminal")
		terminal.lines = [r"PS C:\code> " + "x" * 10]
		terminal.caretIndex = 0
		terminal.caretOffset = len(terminal.lines[0]) - 1
		monitor = ObjectMonitor(terminalLayout.InputLine(terminal, MONARCH_COLS), PINNED_KEY)
		monitor.refresh(reveal=True)
		terminal.lines[0] += "y" * 40
		terminal.caretOffset = len(terminal.lines[0]) - 1
		monitor.refresh()
		region = self.segment.regions[-1]
		position = self.segment.regionPosToBufferPos(region, region.brailleCursorPos)
		self.assertGreater(self.segment.windowStartPos, 0)
		self.assertLess(position, self.segment.windowEndPos)
		self.assertGreaterEqual(position, self.segment.windowStartPos)

	def test_aCaretMoveAloneIsDrawn(self):
		from brlMultiline import terminalLayout

		self.pinDocument()
		terminal = FakeNavigatorObject("Terminal", role="terminal")
		terminal.lines = [r"PS C:\code> dir"]
		terminal.caretIndex = 0
		terminal.caretOffset = 3
		monitor = ObjectMonitor(terminalLayout.InputLine(terminal, MONARCH_COLS), PINNED_KEY)
		monitor.refresh(reveal=True)
		before = self.handler.updateCount
		terminal.caretOffset = 5
		monitor.refresh()
		self.assertGreater(self.handler.updateCount, before)
		self.assertEqual(self.segment.regions[-1].brailleCursorPos, 5)
