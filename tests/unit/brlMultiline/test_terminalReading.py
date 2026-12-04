# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for the terminal overlay class: the frozen copy, watching for Enter, and the jumps.

Phases 1 and 2 of docs/design/terminal-plan.md. What an Enter did is tested in test_terminalMarks.
"""

import sys
import types
import unicodedata
import unittest
from unittest import mock

from ._stubs import installStubs, loadPlugin

installStubs()
plugin = loadPlugin()

# Other tests may have registered `NVDAObjects` already, for its submodules alone.
_objects = sys.modules.setdefault("NVDAObjects", types.ModuleType("NVDAObjects"))
if not hasattr(_objects, "NVDAObject"):
	_objects.NVDAObject = type("NVDAObject", (), {})  # type: ignore[attr-defined]

from brlMultiline import reviewHold, terminalCopy, terminalMarks, terminalPanes, terminalReading  # noqa: E402

from ._stubs import callAfterQueue, callLaterQueue  # noqa: E402


class TestTextLines(unittest.TestCase):
	def test_paddingIsDropped(self):
		# Windows Terminal pads every row but the last to the window's width.
		self.assertEqual(terminalCopy.textLines("PS C:\\> echo 7   \n7      \nPS C:\\> "), ["PS C:\\> echo 7", "7", "PS C:\\>"])

	def test_blankRowsAfterTheTextAreDropped(self):
		self.assertEqual(terminalCopy.textLines("one\n\ntwo\n   \n\n"), ["one", "", "two"])

	def test_leadingSpacesAndBlankLinesInsideAreKept(self):
		self.assertEqual(terminalCopy.textLines("\n  indented\r\n\r\nend"), ["", "  indented", "", "end"])

	def test_nothingButBlankRowsIsEmpty(self):
		self.assertEqual(terminalCopy.textLines("   \n  \n"), [])


class TestBuildHtml(unittest.TestCase):
	def test_terminalTextCannotMakeMarkup(self):
		page = terminalCopy.buildHtml(["<script>alert(1)</script>", "a & b > c"])
		self.assertEqual(page, "<pre>&lt;script&gt;alert(1)&lt;/script&gt;\na &amp; b &gt; c</pre>")

	def test_quotesAreLeftAsTheyAre(self):
		self.assertEqual(terminalCopy.buildHtml(["say \"hi\" 'there'"]), "<pre>say \"hi\" 'there'</pre>")

	def test_headingsSplitThePreformattedText(self):
		page = terminalCopy.buildHtml(["intro", "PS> echo <7>", "7", "PS> cls"], {1: 2, 3: 3})
		self.assertEqual(page, "<pre>intro</pre><h2>PS&gt; echo &lt;7&gt;</h2><pre>7</pre><h3>PS&gt; cls</h3>")

	def test_aHeadingOnTheFirstLineHasNothingBeforeIt(self):
		self.assertEqual(terminalCopy.buildHtml(["PS> dir", "a"], {0: 2}), "<h2>PS&gt; dir</h2><pre>a</pre>")

	def test_aHeadingPastTheLinesIsLeftOut(self):
		self.assertEqual(terminalCopy.buildHtml(["a"], {5: 2}), "<pre>a</pre>")

	def test_theOutputAloneIsUnderItsCommand(self):
		self.assertEqual(terminalCopy.buildOutputHtml("PS> echo 7", ["7"]), "<h1>PS&gt; echo 7</h1><pre>7</pre>")
		self.assertEqual(terminalCopy.buildOutputHtml(None, ["you: hi", "Hello."]), "<pre>you: hi\nHello.</pre>")

	def test_watchedCommandsAreStrongerHeadingsThanOnesFoundByTheirPrompt(self):
		watched = terminalMarks.Mark(1, terminalMarks.MarkKind.COMMAND, ("a",), -1, True)
		guessed = terminalMarks.Mark(0, terminalMarks.MarkKind.COMMAND, (), -1, True)
		headings = terminalCopy.commandHeadings(
			[terminalMarks.Placed(guessed, 2, 1), terminalMarks.Placed(watched, 6, 5)],
		)
		self.assertEqual(headings, {1: terminalCopy.FROM_PROMPT_LEVEL, 5: terminalCopy.MARKED_LEVEL})

	def test_aChatTurnIsAHeadingAsAWatchedCommandIs(self):
		turn = terminalMarks.Mark(2, terminalMarks.MarkKind.TURN, ("a",), 0, True)
		headings = terminalCopy.commandHeadings([terminalMarks.Placed(turn, 4, 4)])
		self.assertEqual(headings, {4: terminalCopy.MARKED_LEVEL})


class TestScreenOnly(unittest.TestCase):
	def test_theOlderConsolesAndPuttyReadTheirScreen(self):
		for name in ("ConsoleUIATextInfo", "DisplayModelTextInfo", "WinConsoleTextInfo"):
			base = type(name, (), {})
			self.assertTrue(terminalCopy.isScreenOnly(type("Derived", (base,), {})), name)

	def test_windowsTerminalReadsItsScrollback(self):
		self.assertFalse(terminalCopy.isScreenOnly(type("UIATextInfo", (), {})))

	def test_noTextInfoIsNotScreenOnly(self):
		self.assertFalse(terminalCopy.isScreenOnly(None))


class TestOverlayChoice(unittest.TestCase):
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

	def test_theTerminalBehaviourIsChosen(self):
		subclass = type("WinConsoleUIA", (self.Terminal,), {})
		self.assertTrue(terminalReading.isTerminalClassList([subclass, object]))

	def test_aClassGivingTheTerminalRoleIsChosen(self):
		# Windows Terminal read by its notifications has the role and not the behaviour.
		notifications = type("_NotificationsBasedWinTerminalUIA", (), {"role": self.roles.TERMINAL})
		self.assertTrue(terminalReading.isTerminalClassList([notifications]))

	def test_anEditIsNotChosen(self):
		edit = type("Edit", (), {"role": self.roles.EDITABLETEXT})
		self.assertFalse(terminalReading.isTerminalClassList([edit, object]))

	def test_aRoleWorkedOutPerObjectIsNotTakenForTheTerminalRole(self):
		computed = type("UIA", (), {"role": property(lambda self: self.roles.TERMINAL)})
		self.assertFalse(terminalReading.isTerminalClassList([computed]))

	def test_thePluginPutsTheOverlayFirstForATerminal(self):
		terminal = type("WinConsoleUIA", (self.Terminal,), {})
		clsList = [terminal, object]
		plugin.GlobalPlugin.chooseNVDAObjectOverlayClasses(None, None, clsList)
		self.assertEqual(clsList, [terminalReading.TerminalReading, terminal, object])

	def test_thePluginLeavesOtherObjectsAlone(self):
		clsList = [type("Edit", (), {"role": self.roles.EDITABLETEXT}), object]
		before = list(clsList)
		plugin.GlobalPlugin.chooseNVDAObjectOverlayClasses(None, None, clsList)
		self.assertEqual(clsList, before)


class FakeTerminal:
	def __init__(self, text=None, textInfoClass=None, error=None):
		self.text = text
		self.error = error
		self.TextInfo = textInfoClass

	def makeTextInfo(self, position):
		if self.error is not None:
			raise self.error
		return types.SimpleNamespace(text=self.text)


class TestOpenCopy(unittest.TestCase):
	def setUp(self):
		self.opened = []
		self.said = []
		for patch in (
			mock.patch("textInfos.POSITION_ALL", "all", create=True),
			mock.patch.object(terminalReading.ui, "message", side_effect=self.said.append),
			mock.patch.object(
				terminalReading.ui,
				"browseableMessage",
				side_effect=lambda message, **kwargs: self.opened.append((message, kwargs)),
				create=True,
			),
		):
			patch.start()
			self.addCleanup(patch.stop)
		terminalReading.stop()
		self.addCleanup(terminalReading.stop)

	def test_commandsFoundByTheirPromptAreHeadings(self):
		terminalReading.openCopy(FakeTerminal("PS C:\\> echo 7   \n7\nPS C:\\> dir\n"))
		self.assertEqual(self.opened[0][0], "<h3>PS C:\\&gt; echo 7</h3><pre>7\nPS C:\\&gt; dir</pre>")

	def test_theScrollbackOpensAsEscapedHtml(self):
		terminalReading.openCopy(FakeTerminal("PS C:\\> echo <b>   \n<b>\n\n", type("UIATextInfo", (), {})))
		self.assertEqual(len(self.opened), 1)
		message, kwargs = self.opened[0]
		self.assertEqual(message, "<pre>PS C:\\&gt; echo &lt;b&gt;\n&lt;b&gt;</pre>")
		self.assertTrue(kwargs["isHtml"])
		self.assertEqual(kwargs["title"], "Terminal text")
		self.assertNotIn("sanitizeHtmlFunc", kwargs)

	def test_aScreenOnlyTerminalSaysSoInTheTitle(self):
		screen = type("Derived", (type("DisplayModelTextInfo", (), {}),), {})
		terminalReading.openCopy(FakeTerminal("login as: ", screen))
		self.assertEqual(self.opened[0][1]["title"], "Terminal screen")

	def test_anEmptyTerminalIsSaidNotOpened(self):
		terminalReading.openCopy(FakeTerminal("   \n\n"))
		self.assertEqual(self.opened, [])
		self.assertEqual(self.said, ["The terminal is empty"])

	def test_aFailedReadIsSaidNotOpened(self):
		terminalReading.openCopy(FakeTerminal(error=RuntimeError("COM")))
		self.assertEqual(self.opened, [])
		self.assertEqual(self.said, ["Could not read the terminal"])


class TestTheCommands(unittest.TestCase):
	def test_theyAreInInputGesturesWithDefaultKeys(self):
		for name, gesture in (
			("script_openTerminalCopy", "kb:NVDA+alt+b"),
			("script_openTerminalLatestOutput", "kb:NVDA+alt+shift+b"),
			("script_terminalLatestOutput", "kb:NVDA+alt+o"),
			("script_terminalPreviousCommand", "kb:NVDA+alt+pageUp"),
			("script_terminalNextCommand", "kb:NVDA+alt+pageDown"),
			("script_terminalThisOutput", "kb:NVDA+alt+shift+o"),
		):
			function = getattr(terminalReading.TerminalReading, name)
			self.assertTrue(function.__doc__, name)
			self.assertEqual(function.category, terminalReading.SCRIPT_CATEGORY, name)
			self.assertEqual(function.gestures, [gesture], name)


class FakeInfo:
	"""A position in a terminal's text: offsets into it, moved by rows or by characters.

	The line unit stops at `TextTerminal.rows`, which differ from the text's lines where a row wraps.
	"""

	def __init__(self, terminal, start, end=None):
		self.terminal = terminal
		self.start = start
		self.end = start if end is None else end

	@property
	def text(self):
		return self.terminal.raw[self.start : self.end]

	def copy(self):
		return FakeInfo(self.terminal, self.start, self.end)

	def collapse(self, end=False):
		if end:
			self.start = self.end
		else:
			self.end = self.start

	def _row(self):
		return max(index for index, row in enumerate(self.terminal.rows) if row <= self.start)

	def move(self, unit, count):
		if unit == "character":
			self.start = self.end = min(self.start + count, len(self.terminal.raw))
		else:
			rows = self.terminal.rows
			here = self._row()
			there = min(max(0, here + count), len(rows) - 1)
			self.start = self.end = rows[there]
			return there - here
		return count

	def expand(self, unit):
		rows = self.terminal.rows
		here = self._row()
		self.start = rows[here]
		self.end = rows[here + 1] if here + 1 < len(rows) else len(self.terminal.raw)

	def setEndPoint(self, other, which):
		self.end = other.start if which == "endToStart" else other.end


class TextTerminal:
	"""A terminal NVDA can make positions in, its text given row by row.

	See `windowsTerminal` for rows as Windows Terminal gives them.
	"""

	def __init__(self, rows):
		self.raw = "".join(rows)
		self.rows = []
		offset = 0
		for row in rows:
			self.rows.append(offset)
			offset += len(row)
		self.windowHandle = 1

	def makeTextInfo(self, position):
		if position == "first":
			return FakeInfo(self, 0)
		if position == "last":
			return FakeInfo(self, len(self.raw))
		return FakeInfo(self, 0, len(self.raw))


def cellsOf(char):
	"""Cells as a terminal lays a character out: two for wide, such as CJK and most emoji, none for
	an accent drawn on the letter before it, one otherwise."""
	if unicodedata.combining(char):
		return 0
	return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1


def windowsTerminal(lines, width=20):
	"""A terminal whose rows are as Windows Terminal gives them: each padded to the width in cells
	but the last, and a line end only after the last row of a line, none between the rows of one
	that wraps. A wide character that does not fit at the end of a row starts the next."""
	rows = []
	for number, line in enumerate(lines):
		chunks = [[]]
		used = 0
		for char in line:
			if used + cellsOf(char) > width:
				chunks.append([])
				used = 0
			chunks[-1].append(char)
			used += cellsOf(char)
		for count, chunk in enumerate(chunks):
			text = "".join(chunk)
			isEnd = count == len(chunks) - 1
			if number == len(lines) - 1 and isEnd:
				rows.append(text)
			else:
				padding = " " * (width - sum(cellsOf(char) for char in text))
				rows.append(text + padding + ("\r\n" if isEnd else ""))
	return TextTerminal(rows)


class TerminalPositions(unittest.TestCase):
	def setUp(self):
		for name, value in (
			("POSITION_ALL", "all"),
			("POSITION_FIRST", "first"),
			("POSITION_CARET", "caret"),
			("POSITION_LAST", "last"),
			("UNIT_CHARACTER", "character"),
			("UNIT_LINE", "line"),
		):
			patch = mock.patch(f"textInfos.{name}", value, create=True)
			patch.start()
			self.addCleanup(patch.stop)


PROMPT = "PS C:\\code>"


class TestFindingLines(TerminalPositions):
	def setUp(self):
		super().setUp()
		history = []
		for number in range(150):
			history.append(f"{PROMPT} echo {number}")
			# Every few commands print a line long enough to wrap onto a second and third row.
			history.append((f"{number} " + "word " * (12 if number % 7 == 0 else 1)).rstrip())
		self.lines = [*history, f"{PROMPT} git status", "On branch master", "", PROMPT, PROMPT]
		self.terminal = windowsTerminal(self.lines)
		self.raw, self.read = terminalPanes.readAll(self.terminal)

	def landsOn(self, index):
		info = terminalReading.lineAt(self.terminal, self.raw, self.read, index)
		self.assertIsNotNone(info, index)
		self.assertEqual(terminalReading.lineIndex(self.terminal, info), index)

	def test_theTextHasOneLineForEachLineThoughSomeWrap(self):
		self.assertEqual(self.read, self.lines)
		self.assertGreater(len(self.terminal.rows), len(self.lines))

	def test_linesNearTheEndAreReachedPastWrappedRows(self):
		for index in (len(self.lines) - 1, len(self.lines) - 4, len(self.lines) - 5, len(self.lines) - 30):
			self.landsOn(index)

	def test_linesNearTheStartAreReached(self):
		for index in (0, 1, 2, 15):
			self.landsOn(index)

	def test_aLineInTheMiddleIsReachedThoughManyRowsWrapOnEitherSide(self):
		self.landsOn(len(self.lines) // 2)

	def test_anEmptyPromptIsToldFromTheOneBelowIt(self):
		self.landsOn(len(self.lines) - 2)

	def test_aLineBelowWideCharactersThatWrapIsReached(self):
		lines = [f"{PROMPT} echo {number}" for number in range(40)]
		lines += [f"{PROMPT} type notes.txt", "漢字の行 " * 4, "plain output", PROMPT]
		terminal = windowsTerminal(lines)
		raw, read = terminalPanes.readAll(terminal)
		index = lines.index("plain output")
		info = terminalReading.lineAt(terminal, raw, read, index)
		self.assertIsNotNone(info)
		self.assertEqual(terminalReading.lineIndex(terminal, info), index)

	def test_aLineBelowCombiningMarksAndEmojiIsReached(self):
		lines = [f"{PROMPT} echo {number}" for number in range(40)]
		lines += ["café \U0001f600 " * 4, "plain output", PROMPT]
		terminal = windowsTerminal(lines)
		raw, read = terminalPanes.readAll(terminal)
		index = lines.index("plain output")
		info = terminalReading.lineAt(terminal, raw, read, index)
		self.assertIsNotNone(info)
		self.assertEqual(terminalReading.lineIndex(terminal, info), index)

	def test_aLineWhoseWidthIsUnknownIsStillFoundNearby(self):
		terminal = TextTerminal(["a\r\n", "b\r\n", "c"])
		raw, lines = terminalPanes.readAll(terminal)
		info = terminalReading.lineAt(terminal, raw, lines, 1)
		self.assertEqual(info.start, raw.index("b"))


class TestJumping(TerminalPositions):
	def setUp(self):
		super().setUp()
		terminalReading.flowQuickNav.forget()
		self.addCleanup(terminalReading.flowQuickNav.forget)
		self.reviewed = []
		self.spoken = []

		def review(info):
			self.reviewed.append(info.start)
			return True

		for patch in (
			mock.patch.object(terminalReading.api, "setReviewPosition", side_effect=review, create=True),
			mock.patch.object(
				terminalReading.speech,
				"speakTextInfo",
				side_effect=lambda info, **kwargs: self.spoken.append(info.text),
			),
		):
			patch.start()
			self.addCleanup(patch.stop)

	def test_aJumpMovesReviewSaysTheLineOnceAndGroundsTheBand(self):
		terminal = TextTerminal(["PS> echo 7\r\n", "7\r\n", "PS>"])
		raw, lines = terminalPanes.readAll(terminal)
		terminalReading.jumpTo(terminal, raw, lines, 1)
		self.assertEqual(self.reviewed, [raw.index("\n7") + 1])
		self.assertEqual(self.spoken, ["7\r\n"])
		self.assertIs(terminalReading.flowQuickNav.take(), True)

	def test_aJumpNVDARefusesLeavesNoJumpForTheNextMove(self):
		terminal = TextTerminal(["PS> echo 7\r\n", "7\r\n", "PS>"])
		raw, lines = terminalPanes.readAll(terminal)
		with mock.patch.object(terminalReading.api, "setReviewPosition", return_value=False, create=True):
			terminalReading.jumpTo(terminal, raw, lines, 1)
		self.assertEqual(self.spoken, [])
		self.assertIsNone(terminalReading.flowQuickNav.take())

	def test_theMovingCommandsSpeakInSpeechOnDemand(self):
		for name in (
			"script_terminalLatestOutput",
			"script_terminalPreviousCommand",
			"script_terminalNextCommand",
			"script_terminalThisOutput",
		):
			self.assertTrue(getattr(terminalReading.TerminalReading, name).speakOnDemand, name)


KeyboardInputGesture = type("KeyboardInputGesture", (), {"mainKeyName": "enter", "modifiers": (), "script": None})


class TestWatching(TerminalPositions):
	def setUp(self):
		super().setUp()
		callLaterQueue.pending.clear()
		callAfterQueue.discard()
		terminalReading.stop()
		self.addCleanup(terminalReading.stop)
		self.terminal = object.__new__(terminalReading.TerminalReading)
		self.terminal.windowHandle = 7
		self.other = object.__new__(terminalReading.TerminalReading)
		self.other.windowHandle = 8
		self.text = ["PS C:\\code> echo 7"]
		self.otherText = ["PS C:\\other> echo 8"]
		self.said = []
		self.jumps = []
		for patch in (
			mock.patch.object(
				terminalPanes,
				"readAll",
				side_effect=lambda obj: ("", list(self.text if obj is self.terminal else self.otherText)),
			),
			mock.patch.object(terminalReading.api, "getFocusObject", return_value=self.terminal),
			mock.patch.object(terminalReading.ui, "message", side_effect=self.said.append),
			mock.patch.object(
				terminalReading,
				"jumpTo",
				side_effect=lambda obj, raw, lines, index: self.jumps.append(index),
			),
		):
			patch.start()
			self.addCleanup(patch.stop)
		self.pane = terminalPanes.paneOf(self.terminal)

	def test_anEnterInTheHookIsPassedToTheMainThread(self):
		reviewHold.decideExecuteGesture(KeyboardInputGesture())
		self.assertEqual(len(callAfterQueue.pending), 1)
		reviewHold.decideExecuteGesture(types.SimpleNamespace(script=None))
		self.assertEqual(len(callAfterQueue.pending), 1)

	def test_anEnterQueuedBeforeShutdownLeavesNothingBehind(self):
		reviewHold.decideExecuteGesture(KeyboardInputGesture())
		terminalReading.stop()
		reviewHold.remove()
		self.addCleanup(reviewHold.install)
		callAfterQueue.flush()
		self.assertEqual(dict(terminalPanes._panes), {})
		self.assertEqual(terminalPanes._timers, {})
		self.assertEqual(callLaterQueue.pending, [])

	def test_anEnterIsJudgedOnceOutputSettles(self):
		self.pane.keepCopy(self.text, 0)
		terminalReading.noteSubmission(self.terminal)
		self.assertIs(self.pane.outcome, terminalMarks.Outcome.WAITING)
		self.text += ["7", "PS C:\\code>"]
		terminalReading.noteOutput(self.terminal)
		callLaterQueue.fire()
		self.assertIs(self.pane.outcome, terminalMarks.Outcome.MARKED)
		self.assertEqual(callLaterQueue.pending, [])

	def test_anEnterOutsideATerminalIsIgnored(self):
		terminalReading.noteSubmission(object())
		self.assertEqual(callLaterQueue.pending, [])

	def test_anEnterGoesToThePaneItWasPressedInThoughTheFocusMovedOn(self):
		self.pane.keepCopy(self.text, 0)
		reviewHold.decideExecuteGesture(KeyboardInputGesture())
		with mock.patch.object(terminalReading.api, "getFocusObject", return_value=self.other):
			callAfterQueue.flush()
		self.assertIs(self.pane.outcome, terminalMarks.Outcome.WAITING)
		self.assertIs(terminalPanes.paneOf(self.other).outcome, terminalMarks.Outcome.NONE)

	def test_anEnterInEachOfTwoPanesIsTimedAndJudgedApart(self):
		other = terminalPanes.paneOf(self.other)
		self.pane.keepCopy(self.text, 0)
		other.keepCopy(self.otherText, 0)
		terminalReading.noteSubmission(self.terminal)
		terminalReading.noteSubmission(self.other)
		self.text += ["7", "PS C:\\code>"]
		self.otherText += ["8", "PS C:\\other>"]
		callLaterQueue.fire()
		self.assertIs(self.pane.outcome, terminalMarks.Outcome.MARKED)
		self.assertIs(other.outcome, terminalMarks.Outcome.MARKED)

	def test_aSecondEnterJudgesTheFirstOnTheLinesAsTheyAre(self):
		self.pane.keepCopy(self.text, 0)
		terminalReading.noteSubmission(self.terminal)
		self.text += ["7", "PS C:\\code> echo 9"]
		terminalReading.noteSubmission(self.terminal)
		self.assertEqual([mark.following for mark in self.pane.marks], [("7",)])
		self.assertIs(self.pane.outcome, terminalMarks.Outcome.NOT_FOUND)

	def test_goingToTheLatestOutput(self):
		terminalReading.goToLatestOutput(self.terminal)
		self.assertEqual(self.said, ["No commands yet"])
		self.pane.keepCopy(self.text, 0)
		self.pane.enterPressed()
		terminalReading.goToLatestOutput(self.terminal)
		self.assertEqual(self.said[-1], "Still waiting for output")
		self.text += ["", "7", "PS C:\\code>"]
		terminalReading.goToLatestOutput(self.terminal)
		# Past the blank line the command printed first.
		self.assertEqual(self.jumps, [2])
		with mock.patch.object(terminalReading, "getLastScriptRepeatCount", return_value=1):
			terminalReading.goToLatestOutput(self.terminal)
		self.assertEqual(self.jumps, [2, 0])

	def test_aSilentCommandHasNoOutput(self):
		self.pane.keepCopy(self.text, 0)
		self.pane.enterPressed()
		self.text += ["PS C:\\code>"]
		terminalReading.goToLatestOutput(self.terminal)
		self.assertEqual(self.said, ["No output"])
		self.assertEqual(self.jumps, [])

	def test_aCommandsOwnOutputFromItsLine(self):
		self.pane.keepCopy(self.text, 0)
		self.pane.enterPressed()
		self.text += ["7", "PS C:\\code>"]
		with mock.patch.object(terminalReading, "reviewLine", return_value=0):
			terminalReading.goToThisOutput(self.terminal)
		self.assertEqual(self.jumps, [1])
		with mock.patch.object(terminalReading, "reviewLine", return_value=1):
			terminalReading.goToThisOutput(self.terminal)
		self.assertEqual(self.said, ["Not on a command"])

	def openLatest(self):
		opened = []
		with mock.patch.object(
			terminalReading.ui,
			"browseableMessage",
			side_effect=lambda message, **kwargs: opened.append((message, kwargs["title"])),
			create=True,
		):
			terminalReading.openLatestOutput(self.terminal)
		return opened

	def test_openingTheLatestOutputAlone(self):
		self.assertEqual(self.openLatest(), [])
		self.assertEqual(self.said, ["No commands yet"])
		self.pane.keepCopy(self.text, 0)
		self.pane.enterPressed()
		self.assertEqual(self.openLatest(), [])
		self.assertEqual(self.said[-1], "Still waiting for output")
		self.text += ["", "7", "<8>", "PS C:\\code> ec"]
		self.assertEqual(
			self.openLatest(),
			[("<h1>PS C:\\code&gt; echo 7</h1><pre>7\n&lt;8&gt;</pre>", "Latest output")],
		)

	def test_aSilentCommandIsSaidNotOpened(self):
		self.pane.keepCopy(self.text, 0)
		self.pane.enterPressed()
		self.text += ["PS C:\\code>"]
		self.assertEqual(self.openLatest(), [])
		self.assertEqual(self.said, ["No output"])

	def test_theCopyHasAHeadingForAWatchedCommand(self):
		self.pane.keepCopy(self.text, 0)
		self.pane.enterPressed()
		self.text += ["7", "PS C:\\code>"]
		opened = []
		with mock.patch.object(
			terminalReading.ui,
			"browseableMessage",
			side_effect=lambda message, **kwargs: opened.append(message),
			create=True,
		):
			terminalReading.openCopy(self.terminal)
		self.assertEqual(opened, ["<h2>PS C:\\code&gt; echo 7</h2><pre>7\nPS C:\\code&gt;</pre>"])


class TestPanesAcrossSwitches(unittest.TestCase):
	"""Switching to another window and back, where the terminal may give its pane a new runtime id."""

	def setUp(self):
		terminalReading.stop()
		self.addCleanup(terminalReading.stop)
		self.texts = {}
		patch = mock.patch.object(
			terminalPanes,
			"readAll",
			side_effect=lambda obj: ("", list(self.texts[id(obj)])),
		)
		patch.start()
		self.addCleanup(patch.stop)
		self.lines = ["Welcome", "PS C:\\code> echo 7"]
		self.first = self.pane((1, 2), self.lines)
		pane = terminalPanes.paneOf(self.first)
		pane.keepCopy(self.lines, 1)
		pane.enterPressed()
		self.lines += ["7", "PS C:\\code>"]
		pane.settle(self.lines)
		self.marked = pane

	def pane(self, runtimeId, lines, window=7):
		obj = object.__new__(terminalReading.TerminalReading)
		obj.windowHandle = window
		obj.UIAElement = types.SimpleNamespace(getRuntimeId=lambda: runtimeId, CurrentProcessId=4)
		self.texts[id(obj)] = lines
		return obj

	def replace(self, obj):
		"""Make an element no longer answer, as UIA's does once the terminal has replaced it."""
		runtimeId = obj.UIAElement.getRuntimeId()

		class Gone:
			def getRuntimeId(self):
				return runtimeId

			@property
			def CurrentProcessId(self):  # noqa: N802 - UIA's own spelling.
				raise RuntimeError("element not available")

		obj.UIAElement = Gone()

	def test_aPaneWhoseElementWasReplacedCarriesOnWithItsMarks(self):
		self.replace(self.first)
		again = self.pane((3, 4), self.lines)
		self.assertIs(terminalPanes.paneOf(again), self.marked)
		self.assertEqual(len(self.marked.marks), 1)
		self.assertNotIn(terminalPanes.paneKey(self.first), terminalPanes._panes)

	def test_twoLivePanesShowingTheSameTextStayApart(self):
		other = self.pane((3, 4), self.lines)
		self.assertIsNot(terminalPanes.paneOf(other), self.marked)
		self.assertIs(terminalPanes.paneOf(self.first), self.marked)
		self.assertIsNot(terminalPanes.paneOf(other), self.marked)

	def test_aFiredTimerIsForgotten(self):
		callLaterQueue.pending.clear()
		terminalReading.noteCaret(self.first)
		self.assertEqual(len(terminalPanes._timers), 1)
		with mock.patch.object(terminalReading, "copyAroundCaret", return_value=(self.lines, 3)):
			callLaterQueue.fire()
		self.assertEqual(terminalPanes._timers, {})

	def test_aWaitingCommandKeepsItsTimeoutWhenItsPaneGetsANewId(self):
		callLaterQueue.pending.clear()
		terminalReading.noteSubmission(self.first)
		old = {timer.args[0][0]: timer for timer in callLaterQueue.pending}
		self.assertEqual(set(old), {"settle", "giveUp"})
		self.replace(self.first)
		again = self.pane((3, 4), self.lines)
		self.assertIs(terminalPanes.paneOf(again), self.marked)
		self.assertTrue(all(timer.stopped for timer in old.values()))
		key = terminalPanes.paneKey(again)
		self.assertEqual(set(terminalPanes._timers), {("settle", key), ("giveUp", key)})
		for timer in callLaterQueue.pending:
			name = timer.args[0][0]
			self.assertLessEqual(timer.milliseconds, old[name].milliseconds)
			self.assertGreater(timer.milliseconds, old[name].milliseconds - 1000)
			self.assertIs(timer.args[3], again)

	def test_aCaretMoveAsksUIAForThePaneOnce(self):
		"""Each ask is a call into Windows Terminal, on every keystroke."""
		calls = []
		self.first.UIAElement = types.SimpleNamespace(
			getRuntimeId=lambda: calls.append(1) or (1, 2),
			CurrentProcessId=4,
		)
		with mock.patch.object(terminalReading.terminalLayout, "redrawInputLine"):
			terminalReading.noteCaret(self.first)
		self.assertEqual(len(calls), 1)

	def test_caretTextAndOutputEachAskForTheInputLine(self):
		with mock.patch.object(terminalReading.terminalLayout, "redrawInputLine") as redraw:
			terminalReading.noteCaret(self.first)
			terminalReading.noteOutput(self.first)
			self.first.event_textChange()
		self.assertEqual([call.args[0] for call in redraw.call_args_list], [self.first] * 3)

	def test_aPaneDroppedFromTheCacheTakesItsTimersWithIt(self):
		callLaterQueue.pending.clear()
		terminalReading.noteCaret(self.first)
		timer = callLaterQueue.pending[-1]
		for number in range(terminalPanes.MAX_PANES):
			terminalPanes.paneOf(self.pane((10, number), ["x"], window=20 + number))
		self.assertNotIn(terminalPanes.paneKey(self.first), terminalPanes._panes)
		self.assertEqual(terminalPanes._timers, {})
		self.assertTrue(timer.stopped)

	def test_aPaneShowingOtherTextIsNew(self):
		other = self.pane((3, 4), ["PS C:\\other> dir", "file.txt", "PS C:\\other>"])
		self.assertIsNot(terminalPanes.paneOf(other), self.marked)
		self.assertIs(terminalPanes.paneOf(self.first), self.marked)

	def test_aPaneInAnotherWindowIsNewThoughItShowsTheSame(self):
		other = self.pane((3, 4), self.lines, window=9)
		self.assertIsNot(terminalPanes.paneOf(other), self.marked)

	def test_aKnownIdIsNotReadAgain(self):
		terminalPanes.readAll.reset_mock()
		terminalPanes.paneOf(self.first)
		terminalPanes.readAll.assert_not_called()

	def test_focusIsLoggedWithoutTheText(self):
		del terminalReading.log.messages[:]
		terminalPanes.notePaneFocus(self.first)
		terminalPanes.notePaneFocus(self.pane((5, 6), ["nothing"], window=9))
		logged = [message for level, message in terminalReading.log.messages if "gained focus" in message]
		self.assertEqual(len(logged), 2)
		self.assertIn("focus, known; pane ('uia', (1, 2)), 1 marks, 1 found, latest output marked", logged[0])
		self.assertIn("focus, new; pane ('uia', (5, 6)), 0 marks, 0 found", logged[1])
		self.assertFalse(any("echo" in message for message in logged))

	def commandLog(self, command, *args):
		del terminalReading.log.messages[:]
		with mock.patch.object(terminalReading.ui, "message"):
			terminalReading._run(command, self.first, *args)
		return [message for level, message in terminalReading.log.messages if "terminal command" in message]

	def test_eachCommandLogsWhatItDidAndThePaneWithoutTheText(self):
		with mock.patch.object(terminalReading, "reviewLine", return_value=0):
			logged = self.commandLog(terminalReading.goToThisOutput)
		self.assertEqual(
			logged,
			[
				"BrlMultiline: terminal command goToThisOutput found no command on line 0; "
				"pane ('uia', (1, 2)), 1 marks, 1 found, latest output marked",
			],
		)
		with mock.patch.object(terminalReading, "jumpTo", return_value="went to line 2"):
			logged = self.commandLog(terminalReading.goToLatestOutput)
		self.assertIn("goToLatestOutput went to line 2;", logged[0])

	def test_aCommandThatFailedLogsItsErrorAlone(self):
		with mock.patch.object(terminalReading, "readSettled", side_effect=RuntimeError("COM")):
			logged = self.commandLog(terminalReading.goToLatestOutput)
		self.assertEqual(logged, ["BrlMultiline: a terminal command failed"])


if __name__ == "__main__":
	unittest.main()
