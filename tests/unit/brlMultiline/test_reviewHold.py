# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for holding the reader's place in a terminal against output while they review it.

Phase 4 of docs/design/review-flow-plan.md: a terminal moves its caret for every line of output,
and NVDA answers each by taking an automatic tether back to focus and moving the review cursor to
the caret. While the reader is reviewing, the hold stops both, until they press something that is
not reading.
"""

import sys
import types
import unittest
from unittest import mock

from ._stubs import callAfterQueue, installStubs

installStubs()

from brlMultiline import patches, reviewHold, terminalLayout  # noqa: E402

from .test_reviewTether import BandUnderReview, reviewMode  # noqa: E402


def gestureFor(scriptName):
	"""A gesture whose command is the script of that name, or None for a key with no command."""
	if scriptName is None:
		return types.SimpleNamespace(script=None)

	def script(gesture):
		pass

	script.__name__ = scriptName
	return types.SimpleNamespace(script=script)


class HoldCleared(unittest.TestCase):
	def setUp(self):
		reviewHold.end()
		self.addCleanup(reviewHold.end)


class TestWhatKeepsTheHold(HoldCleared):
	def test_reviewCommandsKeepIt(self):
		for name in ("script_review_previousLine", "script_review_currentLine", "script_review_nextWord"):
			self.assertTrue(reviewHold.keepsTheHold(gestureFor(name)), name)

	def test_brailleCommandsKeepIt(self):
		for name in ("script_braille_scrollForward", "script_braille_scrollBack", "script_braille_routeTo"):
			self.assertTrue(reviewHold.keepsTheHold(gestureFor(name)), name)

	def test_objectNavigationKeepsIt(self):
		self.assertTrue(reviewHold.keepsTheHold(gestureFor("script_navigatorObject_parent")))

	def test_theAddOnsOwnScrollingKeepsIt(self):
		for name in ("script_scrollSegment0Forward", "script_scrollThisDisplaySegment1Back", "script_flowPanLinesRight"):
			self.assertTrue(reviewHold.keepsTheHold(gestureFor(name)), name)

	def test_typingEndsIt(self):
		# A key with no command passes through to the terminal: the reader is writing again.
		self.assertFalse(reviewHold.keepsTheHold(gestureFor(None)))

	def test_otherCommandsEndIt(self):
		self.assertFalse(reviewHold.keepsTheHold(gestureFor("script_dateTime")))

	def test_brailleToFocusEndsIt(self):
		self.assertFalse(reviewHold.keepsTheHold(gestureFor("script_braille_toFocus")))

	def test_typingOnABrailleKeyboardEndsIt(self):
		for name in ("script_braille_dots", "script_braille_enter", "script_braille_eraseLastCell"):
			self.assertFalse(reviewHold.keepsTheHold(gestureFor(name)), name)

	def test_aModifierKeyHeldDownKeepsIt(self):
		# NVDA asks about the NVDA key on its own before the rest of a review chord arrives.
		modifier = types.SimpleNamespace(script=None, isModifier=True)
		self.assertTrue(reviewHold.keepsTheHold(modifier))

	def test_aKeyThatIsNotAModifierStillEndsIt(self):
		self.assertFalse(reviewHold.keepsTheHold(types.SimpleNamespace(script=None, isModifier=False)))

	def test_aGestureWhoseCommandCannotBeFoundEndsIt(self):
		class Broken:
			@property
			def script(self):
				raise RuntimeError("no script")

		self.assertFalse(reviewHold.keepsTheHold(Broken()))


class TestStartingAndEndingTheHold(HoldCleared):
	def setUp(self):
		super().setUp()
		self.terminal = object()
		patches_ = [
			mock.patch.object(reviewHold.flowCursor, "reviewObject", return_value=self.terminal),
			mock.patch.object(reviewHold, "isTerminal", side_effect=lambda obj: obj is self.terminal),
			mock.patch.object(reviewHold.flowCursor, "isReviewing", return_value=True),
		]
		for patch in patches_:
			patch.start()
			self.addCleanup(patch.stop)

	def test_aReviewMoveInATerminalHolds(self):
		reviewHold.noteReaderReviewMove(None)
		self.assertTrue(reviewHold.isHolding(self.terminal))

	def test_aReviewMoveElsewhereDoesNotHold(self):
		reviewHold.noteReaderReviewMove(None)
		with mock.patch.object(reviewHold.flowCursor, "reviewObject", return_value=object()):
			reviewHold.noteReaderReviewMove(None)
		self.assertIsNone(reviewHold.held())

	def test_aTerminalHoldsWithoutTheFlowOrTheLayout(self):
		"""A one row display, alone or with the layout kept off the others: NVDA's own review line
		shows the terminal, and the hold is wanted there all the same."""
		with mock.patch("brlMultiline.getPlugin", return_value=None, create=True):
			reviewHold.noteReaderReviewMove(None)
		self.assertTrue(reviewHold.isHolding(self.terminal))

	def test_brailleTurnedOffDoesNotHold(self):
		"""NVDA's review move returns at once with braille off, and the tether still reads review."""
		reviewHold.noteReaderReviewMove(types.SimpleNamespace(enabled=False))
		self.assertIsNone(reviewHold.held())

	def test_speechOnTheDisplayDoesNotHold(self):
		with mock.patch.object(reviewHold.bmConfig, "isSpeechOutputMode", return_value=True):
			reviewHold.noteReaderReviewMove(None)
		self.assertIsNone(reviewHold.held())

	def test_brailleTurnedOffEndsAHold(self):
		reviewHold.noteReaderReviewMove(None)
		self.assertTrue(reviewHold.isHolding(self.terminal))
		with mock.patch("braille.handler", types.SimpleNamespace(enabled=False), create=True):
			self.assertFalse(reviewHold.isHolding(self.terminal))
		self.assertIsNone(reviewHold.held())

	def test_speechOnTheDisplayEndsAHold(self):
		reviewHold.noteReaderReviewMove(None)
		with mock.patch.object(reviewHold.bmConfig, "isSpeechOutputMode", return_value=True):
			self.assertFalse(reviewHold.isHolding(self.terminal))
		self.assertIsNone(reviewHold.held())

	def test_aReviewMoveLeftOnAFocusTetherDoesNotHold(self):
		reviewHold.noteReaderReviewMove(None)
		with mock.patch.object(reviewHold.flowCursor, "isReviewing", return_value=False):
			reviewHold.noteReaderReviewMove(None)
		self.assertIsNone(reviewHold.held())

	def test_theHoldIsOnlyOverItsTerminal(self):
		reviewHold.noteReaderReviewMove(None)
		self.assertFalse(reviewHold.isHolding(object()))
		self.assertFalse(reviewHold.isHolding(None))

	def test_aModifierKeyDoesNotEndTheHold(self):
		reviewHold.noteReaderReviewMove(None)
		reviewHold.decideExecuteGesture(types.SimpleNamespace(script=None, isModifier=True))
		self.assertTrue(reviewHold.isHolding(self.terminal))

	def test_typingEndsTheHold(self):
		reviewHold.noteReaderReviewMove(None)
		self.assertTrue(reviewHold.decideExecuteGesture(gestureFor(None)))
		self.assertIsNone(reviewHold.held())

	def test_aReviewKeyKeepsTheHold(self):
		reviewHold.noteReaderReviewMove(None)
		self.assertTrue(reviewHold.decideExecuteGesture(gestureFor("script_review_previousLine")))
		self.assertTrue(reviewHold.isHolding(self.terminal))

	def test_theDeciderNeverStopsAGesture(self):
		reviewHold.noteReaderReviewMove(None)
		with mock.patch.object(reviewHold, "keepsTheHold", side_effect=RuntimeError("broken")):
			self.assertTrue(reviewHold.decideExecuteGesture(gestureFor(None)))

	def test_onlyTheReadersReviewMovesAreNoted(self):
		# NVDA's own review moves, the review cursor following the caret among them, come without
		# an automatic tether allowed.
		with (
			mock.patch.dict(patches._originals, {"handleReviewMove": lambda handler, auto: None}),
			mock.patch.object(reviewHold, "noteReaderReviewMove") as noted,
		):
			patches._handleReviewMoveNotingTheReader(object(), shouldAutoTether=False)
			noted.assert_not_called()
			patches._handleReviewMoveNotingTheReader(object(), shouldAutoTether=True)
			noted.assert_called_once()


def keyFor(scriptName, key="a"):
	"""A keyboard gesture: a key, with the command NVDA would run for it, or None."""
	gesture = type("KeyboardInputGesture", (), {})()
	gesture.script = gestureFor(scriptName).script
	gesture.mainKeyName = key
	gesture.modifiers = ()
	return gesture


class TestTypingWhileTheInputLineIsApart(HoldCleared):
	"""With the terminal's layout up, the input line has a row of its own, so the reader may type
	a command while reading output in the band. Phase 5 of docs/design/terminal-plan.md."""

	def setUp(self):
		super().setUp()
		self.terminal = object()
		self.host = types.SimpleNamespace(isUp=True, name="terminal")
		plugin = types.SimpleNamespace(appLayouts=self.host)
		patches_ = [
			mock.patch.object(reviewHold.flowCursor, "reviewObject", return_value=self.terminal),
			mock.patch.object(reviewHold, "isTerminal", side_effect=lambda obj: obj is self.terminal),
			mock.patch.object(reviewHold.flowCursor, "isReviewing", return_value=True),
			mock.patch.object(reviewHold.api, "getFocusObject", return_value=self.terminal),
			mock.patch("brlMultiline.getPlugin", return_value=plugin, create=True),
		]
		for patch in patches_:
			patch.start()
			self.addCleanup(patch.stop)
		reviewHold.noteReaderReviewMove(None)

	def press(self, gesture):
		reviewHold.decideExecuteGesture(gesture)
		return reviewHold.isHolding(self.terminal)

	def test_typingKeepsTheHold(self):
		self.assertTrue(self.press(keyFor(None)))
		self.assertTrue(self.press(keyFor("script_caret_backspaceCharacter", "backspace")))
		self.assertTrue(self.press(keyFor("script_caret_moveByCharacter", "leftArrow")))
		self.assertTrue(self.press(keyFor("script_caret_moveByLine", "upArrow")))
		self.assertTrue(self.press(keyFor("script_flush_queuedChars", "tab")))

	def test_typingAsksForTheInputLineOnTheMainThread(self):
		"""Delete moves no caret, and the terminal may raise no event NVDA hears for it."""
		callAfterQueue.discard()
		self.press(keyFor("script_caret_deleteCharacter", "delete"))
		with mock.patch.object(terminalLayout, "redrawInputLine") as redraw:
			self.assertEqual(callAfterQueue.flush(), 1)
		redraw.assert_called_once_with(self.terminal)

	def test_aReadingKeyDoesNotAskForTheInputLine(self):
		callAfterQueue.discard()
		self.press(gestureFor("script_review_previousLine"))
		self.assertEqual(callAfterQueue.pending, [])

	def test_typingWithNoTerminalLayoutUpAsksForNothing(self):
		callAfterQueue.discard()
		self.host.isUp = False
		self.press(keyFor(None))
		self.assertEqual(callAfterQueue.pending, [])

	def test_typingQueuedBeforeTheAddOnStoppedIsDropped(self):
		callAfterQueue.discard()
		self.press(keyFor(None))
		reviewHold.remove()
		self.addCleanup(reviewHold.install)
		with mock.patch.object(terminalLayout, "redrawInputLine") as redraw:
			callAfterQueue.flush()
		redraw.assert_not_called()

	def test_typingOnABrailleKeyboardKeepsTheHold(self):
		self.assertTrue(self.press(gestureFor("script_braille_dots")))
		self.assertTrue(self.press(gestureFor("script_braille_eraseLastCell")))
		self.assertTrue(self.press(gestureFor("script_braille_toggleShift")))

	def test_enterEndsTheHold(self):
		self.assertFalse(self.press(keyFor("script_flush_queuedChars", "enter")))

	def test_otherCommandsStillEndTheHold(self):
		self.assertFalse(self.press(gestureFor("script_reportCurrentFocus")))

	def test_typingEndsTheHoldWithoutTheTerminalsLayout(self):
		self.host.name = "chat"
		self.assertFalse(self.press(keyFor(None)))

	def test_typingEndsTheHoldWhereTheLayoutIsDown(self):
		self.host.isUp = False
		self.assertFalse(self.press(keyFor(None)))

	def test_typingInAnotherPaneEndsTheHold(self):
		with mock.patch.object(reviewHold.api, "getFocusObject", return_value=object()):
			self.assertFalse(self.press(keyFor(None)))

	def tetheredByHand(self, byHand):
		self.host.isUp = False
		handler = types.SimpleNamespace(shouldAutoTether=not byHand)
		patch = mock.patch("braille.handler", handler, create=True)
		patch.start()
		self.addCleanup(patch.stop)

	def test_typingKeepsTheHoldUnderAReviewTetherSetByHand(self):
		"""A one row display with no layout: the reader chose review, so typing keeps their place."""
		self.tetheredByHand(True)
		self.assertTrue(self.press(keyFor(None)))
		self.assertTrue(self.press(keyFor("script_caret_backspaceCharacter", "backspace")))
		self.assertFalse(self.press(keyFor("script_flush_queuedChars", "enter")))

	def test_typingEndsTheHoldUnderAnAutomaticTether(self):
		self.tetheredByHand(False)
		self.assertFalse(self.press(keyFor(None)))


class TestRecognisingTerminals(unittest.TestCase):
	def setUp(self):
		class Terminal:
			pass

		self.Terminal = Terminal
		self.roles = types.SimpleNamespace(TERMINAL=object(), EDITABLETEXT=object())
		for patch in (
			mock.patch.dict(sys.modules, {"NVDAObjects.behaviors": types.SimpleNamespace(Terminal=Terminal)}),
			mock.patch("controlTypes.Role", self.roles),
		):
			patch.start()
			self.addCleanup(patch.stop)

	def test_theTerminalBehaviourIsATerminal(self):
		self.assertTrue(reviewHold.isTerminal(self.Terminal()))

	def test_theTerminalRoleIsATerminal(self):
		# Windows Terminal read by its notifications has the role and not the behaviour.
		self.assertTrue(reviewHold.isTerminal(types.SimpleNamespace(role=self.roles.TERMINAL)))

	def test_anEditIsNotATerminal(self):
		self.assertFalse(reviewHold.isTerminal(types.SimpleNamespace(role=self.roles.EDITABLETEXT)))


class TestHearingGestures(HoldCleared):
	def test_installRegistersWithNVDAsDecider(self):
		decider = mock.Mock()
		with mock.patch.dict(sys.modules, {"inputCore": types.SimpleNamespace(decide_executeGesture=decider)}):
			reviewHold.install()
			decider.register.assert_called_once_with(reviewHold.decideExecuteGesture)
			reviewHold.remove()
			decider.unregister.assert_called_once_with(reviewHold.decideExecuteGesture)


class TestHoldingAgainstOutput(BandUnderReview):
	"""A band reviewing a terminal while its output moves the caret down the page."""

	def setUp(self):
		super().setUp()
		reviewHold.end()
		self.addCleanup(reviewHold.end)
		patch = reviewMode("document")
		patch.start()
		self.addCleanup(patch.stop)
		for patch in (
			mock.patch.object(reviewHold, "isTerminal", return_value=True),
			mock.patch("brlMultiline.getPlugin", return_value=self.plugin, create=True),
		):
			patch.start()
			self.addCleanup(patch.stop)
		self.assertTrue(self._start())
		self._reviewMove(20)
		reviewHold.noteReaderReviewMove(self.handler)
		self.assertTrue(reviewHold.isHolding(self.interceptor))

	def _nvdasCaretMove(self, handler, obj, shouldAutoTether=True):
		"""NVDA's `handleCaretMove`, transcribed: an automatic tether goes back to focus first."""
		if shouldAutoTether:
			self._setTether("focus")
		if handler.tether != "focus":
			return
		handler.handleCaretMove(obj)
		handler._handlePendingUpdate()

	def _nvdasReviewFollow(self, pos):
		"""NVDA's `review.handleCaretMove`, as far as it matters here: the review cursor goes to the caret."""
		self._reviewAt(pos.index)

	def _output(self, line: int) -> None:
		"""A line of output: the caret moves, and NVDA answers it twice."""
		self.interceptor.caretIndex = line
		caret = self.interceptor._position(line)
		caret.obj = self.interceptor
		with mock.patch.dict(
			patches._originals,
			{"handleCaretMove": self._nvdasCaretMove, "reviewHandleCaretMove": self._nvdasReviewFollow},
		):
			patches._handleCaretMoveHoldingReview(self.handler, self.interceptor)
			patches._reviewCaretMoveHoldingReview(caret)

	def test_outputKeepsTheTetherOnReview(self):
		self._output(38)
		self.assertEqual(self.handler.tether, "review")

	def test_outputLeavesTheReviewCursorWhereTheReaderWas(self):
		self._output(38)
		self.assertEqual(self.api.getReviewPosition().index, 20)

	def test_outputLeavesTheBandOnTheReadersLine(self):
		for line in (37, 38, 39):
			self._output(line)
		self.assertEqual(self._activeText(), "line 20")

	def test_theNextReviewKeyCarriesOnFromTheReadersPlace(self):
		self._output(38)
		self._reviewMove(19)
		self.assertEqual(self._activeText(), "line 19")

	def test_typingGivesTheCaretBack(self):
		reviewHold.decideExecuteGesture(gestureFor(None))
		self._output(38)
		self.assertEqual(self.handler.tether, "focus")
		self.assertEqual(self.api.getReviewPosition().index, 38)
		self.assertEqual(self._activeText(), "line 38")

	def test_aManualTetherToFocusEndsTheHold(self):
		self._setTether("focus", auto=False)
		self.assertIsNone(reviewHold.held())

	def test_outputBetweenTheNVDAKeyAndTheRestOfAChordIsHeld(self):
		reviewHold.decideExecuteGesture(types.SimpleNamespace(script=None, isModifier=True))
		self._output(38)
		self.assertEqual(self.handler.tether, "review")
		self.assertEqual(self.api.getReviewPosition().index, 20)

	def test_aReviewKeyUnderAFocusTetherDoesNotHold(self):
		self._setTether("focus", auto=False)
		self._reviewAt(19)
		with mock.patch.dict(patches._originals, {"handleReviewMove": lambda handler, auto: None}):
			patches._handleReviewMoveNotingTheReader(self.handler, shouldAutoTether=True)
		self.assertIsNone(reviewHold.held())
		self._output(38)
		self.assertEqual(self.api.getReviewPosition().index, 38)


if __name__ == "__main__":
	unittest.main()
