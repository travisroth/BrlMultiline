# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for what an Enter in a terminal did, the marks it leaves, and finding them again.

Phase 2 of docs/design/terminal-plan.md. The cases are the ones phase 0 ran on Windows Terminal.
"""

import types
import unittest

from ._stubs import installStubs

installStubs()

from brlMultiline import terminalMarks  # noqa: E402
from brlMultiline.terminalMarks import Change, MarkKind, Outcome, Pane  # noqa: E402

PROMPT = "PS C:\\code>"


class Shell:
	"""A PowerShell session's lines, run one command at a time against a pane."""

	def __init__(self, history=("Windows PowerShell", "Copyright (C) Microsoft Corporation.", "")):
		self.lines = [*history, PROMPT]
		self.pane = Pane()

	def type(self, command: str) -> None:
		self.lines[-1] = f"{PROMPT} {command}" if command else PROMPT

	def copy(self) -> None:
		start = max(0, len(self.lines) - 1 - terminalMarks.COPY_ABOVE)
		self.pane.keepCopy(self.lines[start:], len(self.lines) - 1 - start)

	def run(self, command: str, output=(), prompt=True) -> Outcome:
		"""Type a command, take the copy as the caret rests, press Enter, and let the output settle."""
		self.type(command)
		self.copy()
		self.pane.enterPressed()
		self.lines.extend(output)
		if prompt:
			self.lines.append(PROMPT)
		return self.pane.settle(self.lines)

	def index(self, line: str, occurrence: int = -1) -> int:
		found = [index for index, text in enumerate(self.lines) if text == line]
		return found[occurrence]


class TestLines(unittest.TestCase):
	def test_paddingAndEveryKindOfLineEndAreHandled(self):
		self.assertEqual(terminalMarks.splitLines("a   \r\nb\nc  \rd"), ["a", "b", "c", "d"])

	def test_aTrailingLineEndMakesAnEmptyLast(self):
		# So the index of the line a position is on comes out the same counted from the text before it.
		self.assertEqual(terminalMarks.splitLines("one\r\ntwo\r\n"), ["one", "two", ""])

	def test_theWidthComesFromThePadding(self):
		padded = terminalMarks.rawLines("ab        \r\ncd        \r\n" + "x" * 15 + "     \r\nlast")
		self.assertEqual(terminalMarks.rowWidth(padded), 10)
		self.assertEqual(terminalMarks.rowsOf(padded, 10), [1, 1, 2, 1])
		self.assertEqual(terminalMarks.rowText(padded[2], 10, 1), "xxxxx")

	def test_aWidthSeenOnceIsNotTrusted(self):
		self.assertIsNone(terminalMarks.rowWidth(["abc", "de"]))
		self.assertEqual(terminalMarks.rowsOf(["abc", "de"], None), [1, 1])
		self.assertEqual(terminalMarks.rowText("abc  ", None, 0), "abc")

	def test_firstLineWithTextSkipsBlanksWithinItsEnd(self):
		lines = ["x", "", "", "y", "z"]
		self.assertEqual(terminalMarks.firstLineWithText(lines, 1), 3)
		self.assertEqual(terminalMarks.firstLineWithText(lines, 1, 3), 1)


class TestPrompts(unittest.TestCase):
	def test_theBuiltInShapes(self):
		for line, end in (
			("PS C:\\code> git status", len("PS C:\\code> ")),
			("PS C:\\code>", len("PS C:\\code>")),
			("C:\\Users\\travis>dir", len("C:\\Users\\travis>")),
			("travis@box:~/code$ ls -l", len("travis@box:~/code$ ")),
			("root@box:/etc#", len("root@box:/etc#")),
		):
			self.assertEqual(terminalMarks.promptEnd(line), end, line)

	def test_otherLinesAreNotPrompts(self):
		for line in ("7", "> hello", "Proceed? [y/n]", "  PS C:\\> indented", "$ ls"):
			self.assertIsNone(terminalMarks.promptEnd(line), line)


class KeyboardInputGesture:
	def __init__(self, key="enter", modifiers=(), scriptName=None):
		self.mainKeyName = key
		self.modifiers = set(modifiers)
		self.script = None
		if scriptName is not None:
			self.script = types.SimpleNamespace(__name__=scriptName)


class TestSubmissions(unittest.TestCase):
	def test_enterWithNVDAsOwnCommandOrNoneSubmits(self):
		self.assertTrue(terminalMarks.isSubmission(KeyboardInputGesture(scriptName="script_flush_queuedChars")))
		self.assertTrue(terminalMarks.isSubmission(KeyboardInputGesture()))
		self.assertTrue(terminalMarks.isSubmission(KeyboardInputGesture("numpadEnter", scriptName="script_flush_queuedChars")))

	def test_aReadersOwnBindingOfEnterIsRespected(self):
		self.assertFalse(terminalMarks.isSubmission(KeyboardInputGesture(scriptName="script_myEnter")))

	def test_enterWithAModifierIsNotASubmission(self):
		self.assertFalse(terminalMarks.isSubmission(KeyboardInputGesture(modifiers=[("shift", False)])))

	def test_aBrailleEnterCountsOnlyAsTheKeyNVDASendsForIt(self):
		braille = types.SimpleNamespace(mainKeyName="enter", modifiers=set(), script=None)
		self.assertFalse(terminalMarks.isSubmission(braille))

	def test_otherKeysAreNotSubmissions(self):
		self.assertFalse(terminalMarks.isSubmission(KeyboardInputGesture("a")))


class TestCompare(unittest.TestCase):
	def test_shellOutputIsWrittenAfterTheAnchor(self):
		before = ["out", "PS> echo 7"]
		self.assertEqual(terminalMarks.compare(before, 1, [*before, "7", "PS>"]), (Change.WRITTEN_AFTER, 2))

	def test_theAnchorLineMayBeRewritten(self):
		before = ["out", "PS> echo 7 suggestion"]
		self.assertEqual(terminalMarks.compare(before, 1, ["out", "PS> echo 7", "7"]), (Change.WRITTEN_AFTER, 2))

	def test_aProgramWithAnInputBoxInsertsAbove(self):
		before = ["history", "+-----+", "| > hello", "+-----+", "status"]
		after = ["history", "> hello", "Hi there.", "+-----+", "| > ", "+-----+", "status"]
		self.assertEqual(terminalMarks.compare(before, 2, after), (Change.INSERTED_ABOVE, 1))

	def test_withAFooterAChangeFromTheCaretsLineDownIsNeverOutput(self):
		before = ["history", "> hello", "status"]
		after = ["history", "you said hello", "Hi there.", "> ", "status"]
		self.assertEqual(terminalMarks.compare(before, 1, after), (Change.BELOW_ONLY, None))

	def test_aFooterThatGrowsIsNotOutput(self):
		before = ["history", "+-----+", "| > hello", "+-----+", "status"]
		after = [*before, "1 background task"]
		self.assertEqual(terminalMarks.compare(before, 2, after), (Change.BELOW_ONLY, None))

	def test_onlyTheCaretsLineRewrittenIsNotYetOutput(self):
		# A command typed after the copy was taken, which has printed nothing yet.
		self.assertEqual(terminalMarks.compare(["out", "PS>"], 1, ["out", "PS> sleep 5"]), (Change.BELOW_ONLY, None))

	def test_aMenuIsChangedInPlace(self):
		before = ["Pick one:", "> red", "  blue", "Arrows move, Enter chooses"]
		after = ["Pick one:", "  red", "> blue", "Arrows move, Enter chooses"]
		self.assertEqual(terminalMarks.compare(before, 3, after), (Change.CHANGED_IN_PLACE, None))

	def test_aStatusLineChangingIsOnlyBelow(self):
		before = ["out", "> ", "tokens: 10"]
		self.assertEqual(terminalMarks.compare(before, 1, ["out", "> ", "tokens: 12"]), (Change.BELOW_ONLY, None))

	def test_nothingChanged(self):
		self.assertEqual(terminalMarks.compare(["a"], 0, ["a"]), (Change.UNCHANGED, None))


class TestLocate(unittest.TestCase):
	def test_aCopyIsFoundWhereItIs(self):
		lines = ["x", "a", "b", "c", "d"]
		self.assertEqual(terminalMarks.locate(["a", "b", "c"], 2, lines), 1)

	def test_aCopyWhoseTopScrolledOutIsFoundAboveTheStart(self):
		self.assertEqual(terminalMarks.locate(["gone", "b", "c", "d"], 3, ["b", "c", "d", "e"]), -1)

	def test_moreOfTheCopyFollowingWins(self):
		lines = ["a", "b", "x", "a", "b", "c"]
		self.assertEqual(terminalMarks.locate(["a", "b", "c"], 2, lines), 3)

	def test_twoEqualPlacesAreNotAnAnswer(self):
		self.assertIsNone(terminalMarks.locate(["a", "b"], 1, ["a", "b", "a", "b"]))

	def test_aCopyNoLongerThereIsNotFound(self):
		self.assertIsNone(terminalMarks.locate(["a", "b"], 1, ["c", "d"]))


class TestShellCommands(unittest.TestCase):
	def setUp(self):
		self.shell = Shell()

	def test_aCommandsOutputIsMarked(self):
		self.assertIs(self.shell.run("echo 7", ["7"]), Outcome.MARKED)
		outcome, placed = self.shell.pane.latest(self.shell.lines)
		self.assertIs(outcome, Outcome.MARKED)
		self.assertEqual(placed.outputAt, self.shell.index("7"))
		self.assertEqual(placed.promptAt, self.shell.index(f"{PROMPT} echo 7"))
		self.assertIs(placed.mark.kind, MarkKind.COMMAND)
		self.assertTrue(placed.mark.hasOutput)

	def test_aSilentCommandIsMarkedWithNoOutput(self):
		self.shell.run("cd src")
		_, placed = self.shell.pane.latest(self.shell.lines)
		self.assertFalse(placed.mark.hasOutput)
		self.assertEqual(placed.promptAt, self.shell.index(f"{PROMPT} cd src"))

	def test_anEnterAtAnEmptyPromptLeavesTheLatestOutputWhereItWas(self):
		self.shell.run("echo 7", ["7"])
		self.shell.run("")
		self.assertIs(self.shell.pane.outcome, Outcome.MARKED)
		self.assertEqual(len(self.shell.pane.marks), 1)
		_, placed = self.shell.pane.latest(self.shell.lines)
		self.assertEqual(placed.outputAt, self.shell.index("7"))

	def test_nothingYetIsStillWaitingThenMarkedWhenItArrives(self):
		self.shell.type("sleep 5; echo done")
		self.shell.copy()
		self.shell.pane.enterPressed()
		self.assertIs(self.shell.pane.settle(self.shell.lines), Outcome.WAITING)
		self.assertEqual(self.shell.pane.latest(self.shell.lines), (Outcome.WAITING, None))
		self.shell.lines.extend(["done", PROMPT])
		self.assertIs(self.shell.pane.settle(self.shell.lines), Outcome.MARKED)

	def test_anEnterWithNoCopyIsNotFound(self):
		self.shell.pane.enterPressed()
		self.assertEqual(self.shell.pane.latest(self.shell.lines), (Outcome.NOT_FOUND, None))

	def test_noCommandsYet(self):
		self.assertEqual(self.shell.pane.latest(self.shell.lines), (Outcome.NONE, None))

	def test_identicalCommandsAreToldApart(self):
		for _ in range(5):
			self.shell.run("echo 7", ["7"])
		prompts = [index for index, line in enumerate(self.shell.lines) if line == f"{PROMPT} echo 7"]
		commands = self.shell.pane.commands(self.shell.lines)
		self.assertEqual([placed.promptAt for placed in commands], prompts)
		_, placed = self.shell.pane.latest(self.shell.lines)
		self.assertEqual(placed.promptAt, prompts[-1])

	def test_movingBetweenCommands(self):
		self.shell.run("git status", ["On branch master", "nothing to commit"])
		self.shell.run("echo 7", ["7"])
		self.shell.run("dir", ["a.txt", "b.txt"])
		lines = self.shell.lines
		first, second, third = (self.shell.index(f"{PROMPT} {command}") for command in ("git status", "echo 7", "dir"))
		pane = self.shell.pane
		self.assertEqual(pane.commandBefore(lines, len(lines) - 1).promptAt, third)
		self.assertEqual(pane.commandBefore(lines, third).promptAt, second)
		self.assertEqual(pane.commandBefore(lines, second + 1).promptAt, second)
		self.assertIsNone(pane.commandBefore(lines, first))
		self.assertEqual(pane.commandAfter(lines, first).promptAt, second)
		self.assertIsNone(pane.commandAfter(lines, third))
		self.assertEqual(pane.commandAt(lines, second).outputAt, self.shell.index("7"))
		self.assertIsNone(pane.commandAt(lines, second + 1))

	def test_anAnswerToAQuestionIsAnInputMarkNotACommand(self):
		self.shell.run("npm init", ["package name: (code)"], prompt=False)
		self.shell.lines[-1] = "package name: (code) demo"
		self.shell.copy()
		self.shell.pane.enterPressed()
		self.shell.lines.extend(["version: (1.0.0)"])
		self.assertIs(self.shell.pane.settle(self.shell.lines), Outcome.MARKED)
		_, placed = self.shell.pane.latest(self.shell.lines)
		self.assertIs(placed.mark.kind, MarkKind.INPUT)
		self.assertEqual(placed.outputAt, self.shell.index("version: (1.0.0)"))
		self.assertEqual([p.mark.kind for p in self.shell.pane.commands(self.shell.lines)], [MarkKind.COMMAND])

	def test_aFullBufferCirclingStillFindsTheMarks(self):
		self.shell = Shell(history=[f"old {number}" for number in range(200)])
		self.shell.run("echo 7", ["7"])
		self.shell.run("dir", [f"file {number}" for number in range(30)])
		del self.shell.lines[:100]
		_, placed = self.shell.pane.latest(self.shell.lines)
		self.assertEqual(placed.outputAt, self.shell.index("file 0"))
		self.assertEqual(len(self.shell.pane.commands(self.shell.lines)), 2)

	def test_outputLongerThanTheBufferIsNotFound(self):
		self.shell.type("type huge.log")
		self.shell.copy()
		self.shell.pane.enterPressed()
		lines = [f"log {number}" for number in range(500)] + [PROMPT]
		self.assertIs(self.shell.pane.settle(lines), Outcome.WAITING)
		self.assertIs(self.shell.pane.settle(lines, final=True), Outcome.NOT_FOUND)

	def test_aMarkScrolledOutIsSkippedAndTheOthersFound(self):
		self.shell.run("echo 1", ["1", "1b", "1c", "1d", "1e"])
		self.shell.run("echo 2", ["2"])
		del self.shell.lines[: self.shell.index("1") + 1]
		commands = self.shell.pane.commands(self.shell.lines)
		self.assertEqual([placed.promptAt for placed in commands], [self.shell.index(f"{PROMPT} echo 2")])

	def test_marksAreBounded(self):
		for number in range(terminalMarks.MAX_MARKS + 5):
			self.shell.run(f"echo {number}", [str(number)])
		self.assertEqual(len(self.shell.pane.marks), terminalMarks.MAX_MARKS)
		self.assertEqual(self.shell.pane.marks[0].sequence, 6)


class TestEachEnterKeepsItsOwnCopy(unittest.TestCase):
	def setUp(self):
		self.shell = Shell()

	def test_twoCommandsInsideTheCopyWindowAreNotGivenEachOthersOutput(self):
		shell = self.shell
		shell.type("echo 1")
		shell.copy()
		shell.pane.enterPressed()
		shell.lines.extend(["1", f"{PROMPT} echo 2"])
		# The second Enter comes before the caret has been still long enough for a fresh copy.
		shell.pane.enterPressed(shell.lines)
		shell.lines.extend(["2", PROMPT])
		shell.pane.settle(shell.lines, final=True)
		self.assertEqual(shell.pane.latest(shell.lines), (Outcome.NOT_FOUND, None))
		commands = shell.pane.commands(shell.lines)
		self.assertEqual([placed.outputAt for placed in commands], [shell.index("1")])

	def test_aSlowCommandTypedAfterTheCopyWaitsForItsOutput(self):
		shell = self.shell
		shell.copy()
		shell.type("Start-Sleep 20; echo done")
		shell.pane.enterPressed()
		self.assertIs(shell.pane.settle(shell.lines), Outcome.WAITING)
		self.assertIs(shell.pane.settle(shell.lines, final=True), Outcome.WAITING)
		shell.lines.extend(["done", PROMPT])
		self.assertIs(shell.pane.settle(shell.lines), Outcome.MARKED)
		_, placed = shell.pane.latest(shell.lines)
		self.assertEqual(placed.outputAt, shell.index("done"))

	def test_aRedrawIsNotFoundOnlyOnceNothingMoreArrives(self):
		pane = Pane()
		history = ["Welcome to the tool", "", "you: earlier", "Earlier answer.", ""]
		pane.keepCopy([*history, "+-----+", "| > hi", "+-----+"], 6)
		pane.enterPressed()
		redrawn = [*history, "+-----+", "| thinking", "+-----+"]
		self.assertIs(pane.settle(redrawn), Outcome.WAITING)
		replied = [*history, "you: hi", "Hello.", "+-----+", "| > ", "+-----+"]
		self.assertIs(pane.settle(replied), Outcome.MARKED)
		self.assertEqual(pane.latest(replied)[1].outputAt, replied.index("you: hi"))


class TestFootersAndScreens(unittest.TestCase):
	def test_aStatusLineAddedUnderAnInputBoxMakesNoMark(self):
		pane = Pane()
		box = ["Earlier answer.", "+-----+", "| > hello", "+-----+", "esc to interrupt"]
		pane.keepCopy(box, 2)
		pane.enterPressed()
		grown = [*box, "1 background task"]
		self.assertIs(pane.settle(grown), Outcome.WAITING)
		self.assertIs(pane.settle(grown, final=True), Outcome.WAITING)
		self.assertEqual(pane.marks, [])

	def test_aPagerScrollingAScreenMakesNoMark(self):
		# Looks like a full scrollback dropping its oldest line to make room for output; the
		# difference is that the whole text is a screen's worth.
		pane = Pane()
		pane.keepCopy(["line one", "line two", "line three", ":"], 3)
		pane.enterPressed()
		scrolled = ["line two", "line three", "line four", ":"]
		self.assertIs(pane.settle(scrolled), Outcome.WAITING)
		self.assertIs(pane.settle(scrolled, final=True), Outcome.NOT_FOUND)
		self.assertEqual(pane.marks, [])


class TestQuotedCopies(unittest.TestCase):
	def setUp(self):
		self.shell = Shell()
		self.shell.run("git status", ["On branch master", "nothing to commit"])
		self.quote = self.shell.lines[:-1]

	def test_aQuotedCopyBelowTheNewestMarkIsNotJumpedTo(self):
		# Printed by something with no Enter of its own, such as a job in the background.
		shell = self.shell
		shell.lines.extend([*self.quote, "the rest of the notes"])
		_, placed = shell.pane.latest(shell.lines)
		self.assertEqual(placed.promptAt, shell.index(f"{PROMPT} git status", 0))

	def test_aQuotedCopyAboveANewerMarkIsNotAPlaceForTheOlder(self):
		shell = self.shell
		shell.run("type notes.txt", self.quote)
		placed = {placed.mark.sequence: placed for placed in shell.pane.placeAll(shell.lines)}
		self.assertEqual(placed[1].promptAt, shell.index(f"{PROMPT} git status", 0))
		self.assertEqual(placed[2].promptAt, shell.index(f"{PROMPT} type notes.txt"))

	def test_aQuotedPromptBelowTheMarksIsNotACommand(self):
		shell = self.shell
		shell.run("type notes.txt", [f"{PROMPT} rm -r build", "removed"])
		prompts = [placed.promptAt for placed in shell.pane.commands(shell.lines)]
		self.assertNotIn(shell.index(f"{PROMPT} rm -r build"), prompts)

	def test_anIdenticalRunFromBeforeTheMarksIsNotTakenForTheNewest(self):
		"""Scrollback from before NVDA watched this pane: the same command after the same output."""
		run = [f"{PROMPT} git status", "On branch master", "Untracked files:", "        notes.md", ""]
		shell = Shell(history=["Windows PowerShell", *run, *run])
		shell.run("git status", run[1:])
		newest = shell.index(f"{PROMPT} git status")
		self.assertEqual(shell.pane.latest(shell.lines)[1].promptAt, newest)
		shell.run("dir", ["a.txt"])
		placed = [placed.promptAt for placed in shell.pane.placeAll(shell.lines)]
		self.assertEqual(placed, [newest, shell.index(f"{PROMPT} dir")])

	def test_aQuoteThatRollsAboveTheMarkIsNotTakenForIt(self):
		"""A full scrollback drops a line for every line added, so a copy printed later can come to
		lie above where the mark was made. Only the place the terminal's old ending moved up with is
		taken."""
		shell = Shell(history=[f"line {number}" for number in range(20)])
		shell.run("git status", ["On branch master", "nothing to commit"])
		quote = shell.lines[-7:-1]
		shell.lines.extend([*quote, "end of notes"])
		del shell.lines[:12]
		placed = [placed.promptAt for placed in shell.pane.placeAll(shell.lines)]
		self.assertEqual(placed, [shell.index(f"{PROMPT} git status", 0)])

	def test_aQuoteThatRollsOntoTheMarksLineIsNotTakenForIt(self):
		"""Rolled so the later copy lies exactly where the mark was made, with nothing to say how
		many lines were dropped: the copy is not taken, the place the old ending moved up with is."""
		shell = Shell(history=[f"line {number}" for number in range(20)])
		shell.run("git status", ["On branch master", "nothing to commit"])
		madeAt = shell.pane.marks[-1].at
		quote = shell.lines[-7:-1]
		shell.lines.extend([*quote, "end of notes"])
		copyAt = [index for index, line in enumerate(shell.lines) if line == "On branch master"][-1]
		del shell.lines[: copyAt - madeAt]
		self.assertEqual(shell.lines[madeAt], "On branch master")
		placed = [placed.outputAt for placed in shell.pane.placeAll(shell.lines)]
		self.assertEqual(placed, [shell.index("On branch master", 0)])

	def test_aQuoteLeftAloneAfterTheMarkRolledOutIsNotTakenForIt(self):
		"""The output itself was dropped and a later quote is the only match: it is not taken."""
		shell = Shell(history=[f"line {number}" for number in range(20)])
		shell.run("git status", ["On branch master", "nothing to commit"])
		quote = shell.lines[-7:-1]
		shell.lines.extend([*quote, "end of notes"])
		del shell.lines[:24]
		self.assertEqual(shell.lines.count("On branch master"), 1)
		self.assertEqual(shell.pane.placeAll(shell.lines), [])
		self.assertEqual(shell.pane.latest(shell.lines), (Outcome.NOT_FOUND, None))

	def test_aMarkFoundAfterAnUnknownDropMayHaveBeenTypedOnSince(self):
		shell = Shell(history=[f"line {number}" for number in range(20)])
		shell.run("git status", ["On branch master", "nothing to commit"])
		shell.type("git lo")
		del shell.lines[:5]
		placed = [placed.outputAt for placed in shell.pane.placeAll(shell.lines)]
		self.assertEqual(placed, [shell.index("On branch master")])

	def test_aMarkThatRolledAloneIsStillFound(self):
		shell = Shell(history=[f"line {number}" for number in range(20)])
		shell.run("git status", ["On branch master", "nothing to commit"])
		shell.run("dir", ["a.txt"])
		del shell.lines[:5]
		placed = [placed.promptAt for placed in shell.pane.placeAll(shell.lines)]
		self.assertEqual(placed, [shell.index(f"{PROMPT} git status"), shell.index(f"{PROMPT} dir")])

	def test_identicalCommandsWithIdenticalOutputAreStillToldApart(self):
		shell = Shell(history=["Windows PowerShell"])
		for _ in range(6):
			shell.run("echo 7", ["7"])
		prompts = [index for index, line in enumerate(shell.lines) if line == f"{PROMPT} echo 7"]
		self.assertEqual([placed.promptAt for placed in shell.pane.commands(shell.lines)], prompts)


class TestWideCharacters(unittest.TestCase):
	def test_cellsCountWideCharactersTwiceAndMarksNotAtAll(self):
		self.assertEqual(terminalMarks.cells("ab"), 2)
		self.assertEqual(terminalMarks.cells("漢字"), 4)
		self.assertEqual(terminalMarks.cells("é"), 1)
		self.assertEqual(terminalMarks.cells("\U0001f600"), 2)

	def test_aLineOfWideCharactersIsSplitIntoRowsByCells(self):
		line = "漢" * 7 + " " * 6
		self.assertEqual(terminalMarks.splitRows(line, 10), ["漢" * 5, "漢" * 2])
		self.assertEqual(terminalMarks.rowsOf([line], 10), [2])

	def test_aWideCharacterThatDoesNotFitStartsTheNextRow(self):
		self.assertEqual(terminalMarks.splitRows("abcdefghi漢x", 10), ["abcdefghi", "漢x"])

	def test_theWidthIsFoundFromRowsWithWideCharacters(self):
		rows = ["漢字" + " " * 6, "abc" + " " * 7, "last"]
		self.assertEqual(terminalMarks.rowWidth(rows), 10)


class TestCommandsFromBeforeWatching(unittest.TestCase):
	"""A terminal already open when the add-on started watching, which has no marks."""

	def setUp(self):
		self.lines = [
			"Windows PowerShell",
			f"{PROMPT} git status",
			"On branch master",
			"",
			f"{PROMPT} cd src",
			f"{PROMPT}",
			f"{PROMPT} echo 7",
			"7",
			f"{PROMPT} dir",
		]

	def test_commandsAreFoundByTheirPrompt(self):
		found = terminalMarks.promptCommands(self.lines)
		self.assertEqual([placed.promptAt for placed in found], [1, 4, 6])
		self.assertEqual([placed.mark.hasOutput for placed in found], [True, False, True])
		self.assertEqual([placed.outputAt for placed in found], [2, 5, 7])

	def test_theLineBeingTypedOnIsNotACommandYet(self):
		self.assertNotIn(8, [placed.promptAt for placed in terminalMarks.promptCommands(self.lines)])

	def test_theLatestOutputIsTheLastCommandFound(self):
		outcome, placed = Pane().latest(self.lines)
		self.assertIs(outcome, Outcome.MARKED)
		self.assertEqual(placed.outputAt, 7)

	def test_movingBetweenThem(self):
		pane = Pane()
		self.assertEqual(pane.commandBefore(self.lines, 8).promptAt, 6)
		self.assertEqual(pane.commandAfter(self.lines, 1).promptAt, 4)

	def test_marksAndPromptsTogetherAreNotCountedTwice(self):
		shell = Shell(history=self.lines[:-1])
		shell.run("echo 8", ["8"])
		commands = shell.pane.commands(shell.lines)
		self.assertEqual([placed.promptAt for placed in commands], [1, 4, 6, shell.index(f"{PROMPT} echo 8")])
		self.assertEqual(commands[-1].mark.sequence, 1)

	def test_noPromptsAtAllIsNoCommands(self):
		self.assertEqual(Pane().latest(["just text", "more"]), (Outcome.NONE, None))


class TestRedrawsAndFooters(unittest.TestCase):
	def test_aMenuRedrawnMakesNoMarkAndIsNotFound(self):
		pane = Pane()
		pane.keepCopy(["Pick one:", "> red", "  blue", "Arrows move, Enter chooses"], 3)
		pane.enterPressed()
		after = ["Pick one:", "  red", "> blue", "Arrows move, Enter chooses"]
		self.assertIs(pane.settle(after), Outcome.WAITING)
		self.assertIs(pane.settle(after, final=True), Outcome.NOT_FOUND)
		self.assertEqual(pane.marks, [])

	def test_aStatusLineChangingKeepsWaiting(self):
		pane = Pane()
		pane.keepCopy(["out", "> hello", "tokens: 10"], 1)
		pane.enterPressed()
		self.assertIs(pane.settle(["out", "> hello", "tokens: 11"]), Outcome.WAITING)

	def test_aProgramWithAnInputBoxMarksWhereItShowsTheInputAgain(self):
		pane = Pane()
		history = ["Welcome to the tool", "", "> earlier", "Earlier answer."]
		box = ["+-----+", "| > hello", "+-----+", "status: ready"]
		pane.keepCopy([*history, "", *box], 6)
		pane.enterPressed()
		after = [*history, "", "you: hello", "Hi there.", "", "+-----+", "| > ", "+-----+", "status: ready"]
		self.assertIs(pane.settle(after), Outcome.MARKED)
		_, placed = pane.latest(after)
		self.assertEqual(placed.outputAt, after.index("you: hello"))
		self.assertEqual(placed.promptAt, placed.outputAt)
		self.assertIs(placed.mark.kind, MarkKind.TURN)

	def test_leavingAFullScreenProgramIsNotFound(self):
		pane = Pane()
		pane.keepCopy([f"~ line {number}" for number in range(29)] + [":q"], 29)
		pane.enterPressed()
		self.assertIs(pane.settle(["PS C:\\code> vim notes.txt", PROMPT], final=True), Outcome.NOT_FOUND)

	def test_anEnterInsideAFullScreenProgramMakesNoMark(self):
		# The alternate screen keeps its size, so an Enter there never makes the text grow.
		pane = Pane()
		screen = ["first", "second", "~", "~", "-- INSERT --"]
		pane.keepCopy(screen, 1)
		pane.enterPressed()
		self.assertIs(pane.settle(["first", "second", "", "~", "-- INSERT --"]), Outcome.WAITING)
		self.assertEqual(pane.marks, [])


class Chat:
	"""A chat program: turns above a rule, an input line and a status line."""

	def __init__(self):
		self.pane = Pane()
		self.lines = ["Welcome", "", "Tips for getting started", "Run /help for help."]
		self.footer = ["-----", "$", "? for shortcuts"]

	def send(self, message: str, reply) -> Outcome:
		"""Type a message, press Enter, and let the turn, a blank line first, appear above the rule."""
		self.pane.keepCopy([*self.lines, "-----", f"$ {message}", "? for shortcuts"], len(self.lines) + 1)
		self.pane.enterPressed()
		self.lines += ["", f"you: {message}", *reply]
		return self.pane.settle(self.screen())

	def screen(self):
		return [*self.lines, *self.footer]


class TestChatTurns(unittest.TestCase):
	"""An Enter whose output shows the reader's input again above an input box. Open question 7."""

	def test_aTurnIsMarkedOnTheReadersMessagePastTheBlankLineBeforeIt(self):
		chat = Chat()
		self.assertIs(chat.send("hello", ["Hi there."]), Outcome.MARKED)
		_, placed = chat.pane.latest(chat.screen())
		self.assertIs(placed.mark.kind, MarkKind.TURN)
		self.assertEqual(chat.screen()[placed.promptAt], "you: hello")

	def test_turnsAreMovedBetweenAsCommandsAre(self):
		chat = Chat()
		chat.send("hello", ["Hi there."])
		chat.send("and again", ["Again."])
		screen = chat.screen()
		turns = chat.pane.commands(screen)
		self.assertEqual([screen[placed.promptAt] for placed in turns], ["you: hello", "you: and again"])
		self.assertEqual(chat.pane.commandBefore(screen, len(screen) - 1).promptAt, screen.index("you: and again"))
		self.assertEqual(chat.pane.commandAfter(screen, 0).promptAt, screen.index("you: hello"))

	def test_aTurnsOutputIsItsMessageAndReply(self):
		chat = Chat()
		chat.send("hello", ["Hi there."])
		chat.send("and again", ["", "Again."])
		screen = chat.screen()
		first, second = chat.pane.everything(screen)
		self.assertEqual(span(chat.pane, screen, first), ["you: hello", "Hi there."])
		self.assertEqual(span(chat.pane, screen), ["you: and again", "", "Again."])

	def test_anAnswerToAQuestionIsStillNotATurn(self):
		# Written after the line Enter was pressed on, with no input box: `npm init`'s questions.
		pane = Pane()
		pane.keepCopy(["package name: (code) demo"], 0)
		pane.enterPressed()
		pane.settle(["package name: (code) demo", "version: (1.0.0)"])
		self.assertIs(pane.marks[-1].kind, MarkKind.INPUT)
		self.assertEqual(pane.commands(["package name: (code) demo", "version: (1.0.0)"]), [])


def span(pane, lines, placed=None):
	""":return: the lines of the latest output, or of `placed`'s."""
	if placed is None:
		placed = pane.latest(lines)[1]
	start, end = terminalMarks.outputSpan(lines, placed, pane.everything(lines))
	return lines[start:end]


class TestOutputSpans(unittest.TestCase):
	"""Where a command's output ends, for opening it alone. Phase 3."""

	def test_theFreshPromptIsNotOutputThoughTheReaderTypesOnIt(self):
		shell = Shell()
		shell.run("git log", ["", "commit 1", "Author: someone", ""])
		self.assertEqual(span(shell.pane, shell.lines), ["commit 1", "Author: someone"])
		shell.type("git sta")
		self.assertEqual(span(shell.pane, shell.lines), ["commit 1", "Author: someone"])

	def test_anOlderCommandEndsAtTheNextCommand(self):
		shell = Shell()
		shell.run("echo 7", ["7"])
		shell.run("echo 8", ["8"])
		first = shell.pane.everything(shell.lines)[0]
		self.assertEqual(span(shell.pane, shell.lines, first), ["7"])

	def test_emptyPromptsAfterTheOutputAreLeftOut(self):
		shell = Shell()
		shell.run("echo 7", ["7"])
		shell.run("")
		shell.run("")
		self.assertEqual(span(shell.pane, shell.lines), ["7"])

	def test_anInputBoxAndStatusLineStayOutAsTheReplyGrowsAboveThem(self):
		pane = Pane()
		history = ["Welcome to the tool", "", "you: earlier", "Earlier answer."]
		box = ["+-----+", "| > ", "+-----+", "status: ready"]
		pane.keepCopy([*history, "", "+-----+", "| > hello", "+-----+", "status: ready"], 6)
		pane.enterPressed()
		after = [*history, "", "you: hello", "Hi there.", "", *box]
		self.assertIs(pane.settle(after), Outcome.MARKED)
		self.assertEqual(pane.marks[-1].footer, tuple(box))
		self.assertEqual(span(pane, after), ["you: hello", "Hi there."])
		longer = [*history, "", "you: hello", "Hi there.", "More of the answer.", "", *box]
		self.assertEqual(span(pane, longer), ["you: hello", "Hi there.", "More of the answer."])
		typing = [
			*history,
			"",
			"you: hello",
			"Hi there.",
			"",
			"+-----+",
			"| > next",
			"+-----+",
			"status: 12k",
		]
		self.assertEqual(span(pane, typing), ["you: hello", "Hi there."])

	def chat(self):
		"""A chat program: a reply above a rule, an input line and a status line."""
		pane = Pane()
		history = ["Welcome", "", "you: earlier", "Earlier answer.", ""]
		pane.keepCopy([*history, "-----", "$ read the notes", "? for shortcuts"], 6)
		pane.enterPressed()
		after = [*history, "you: read the notes", "Reading them.", "", "-----", "$", "? for shortcuts"]
		self.assertIs(pane.settle(after), Outcome.MARKED)
		self.assertEqual(pane.marks[-1].inputAt, 1)
		return pane, [*history, "you: read the notes", "Reading them.", ""]

	def test_aQuestionAskedInPlaceOfTheInputLineIsKeptWhole(self):
		pane, top = self.chat()
		question = [
			"-----",
			"Allow this read outside the working directories?",
			"1. Yes",
			"2. Yes, and keep allowing them",
			"3. No, and block them",
			"4. No, and ask again next time",
			"Enter 1 to 4",
		]
		self.assertEqual(
			span(pane, [*top, *question]), ["you: read the notes", "Reading them.", "", *question],
		)

	def test_aStatusLineThatChangedIsStillLeftOut(self):
		pane, top = self.chat()
		changed = [*top, "-----", "$ and the readme", "esc to interrupt", "tokens: 3k"]
		self.assertEqual(span(pane, changed), ["you: read the notes", "Reading them."])

	def test_aLineLikeTheInputLineInTheReplyIsNotTakenForIt(self):
		pane, top = self.chat()
		reply = ["Run this:", "$ npm test"]
		question = ["Run npm test?", "1. Yes", "2. No"]
		self.assertEqual(span(pane, [*top, *reply, *question])[-1], "2. No")

	def test_aCommandFoundByItsPromptEndsAtTheNextPrompt(self):
		lines = [f"{PROMPT} echo 7", "7", "", f"{PROMPT} dir"]
		self.assertEqual(span(Pane(), lines), ["7"])

	def test_aSilentCommandHasNoLines(self):
		shell = Shell()
		shell.run("cd src")
		self.assertEqual(span(shell.pane, shell.lines), [])

	def test_blankRowsAfterTheTextDoNotMoveTheEnd(self):
		shell = Shell()
		shell.run("echo 7", ["7"])
		self.assertEqual(span(shell.pane, [*shell.lines, "", ""]), ["7"])


class TestPromptShapes(unittest.TestCase):
	"""A prompt's shape stands for it as its path and the parts in brackets change. Phase 4."""

	def matches(self, prompt, line):
		shape = terminalMarks.shapeOf(prompt)
		return shape is not None and shape.match(line) is not None

	def test_thePathMayChange(self):
		self.assertTrue(self.matches("me@mac ~/code %", "me@mac ~/code/src % make"))
		self.assertTrue(self.matches("me@box /home/me>", "me@box /tmp> ls"))

	def test_aGitBranchOrEnvironmentMayChange(self):
		self.assertTrue(self.matches("~/code (main) $", "~/code (feature/x) $ git log"))
		self.assertTrue(self.matches("[dev] app>", "[prod] app> deploy"))

	def test_aPromptWithNothingThatChangesIsTakenAsItIs(self):
		self.assertTrue(self.matches(">>>", ">>> print(1)"))
		self.assertTrue(self.matches("❯", "❯ ls"))
		self.assertFalse(self.matches(">>>", ">>>print(1)"))

	def test_otherTextIsNotAPrompt(self):
		self.assertFalse(self.matches("me@mac ~/code %", "Build succeeded in ~/code"))

	def test_anEmptyOrLongLineHasNoShape(self):
		self.assertIsNone(terminalMarks.shapeOf("   "))
		self.assertIsNone(terminalMarks.shapeOf("x" * (terminalMarks.MAX_PROMPT + 1)))


ZSH = "me@mac ~/code %"


class Zsh:
	"""A shell whose prompt no built-in shape matches."""

	def __init__(self, prompt=ZSH):
		self.lines = ["Last login: today", "", prompt]
		self.prompt = prompt
		self.pane = Pane()

	def run(self, command, output=(), prompt=None) -> Outcome:
		prompt = self.prompt if prompt is None else prompt
		self.lines[-1] = f"{self.lines[-1]} {command}" if command else self.lines[-1]
		start = max(0, len(self.lines) - 1 - terminalMarks.COPY_ABOVE)
		self.pane.keepCopy(self.lines[start:], len(self.lines) - 1 - start)
		self.pane.enterPressed()
		self.lines += [*output, prompt]
		return self.pane.settle(self.lines)


class TestLearningPrompts(unittest.TestCase):
	"""The reader's own prompt, learned from the Enters pressed at it, in its pane. Phase 4."""

	def setUp(self):
		self.shell = Zsh()

	def promptEnd(self, line):
		return terminalMarks.promptEnd(line, self.shell.pane.shapes)

	def test_oneEnterIsNotEnoughToLearnAPrompt(self):
		self.shell.run("ls", ["notes.txt"])
		self.assertIsNone(self.promptEnd(f"{ZSH} ls"))
		self.assertEqual(self.shell.pane.commands(self.shell.lines), [])

	def test_aPromptSeenAtTwoEntersIsLearnedAndTheirMarksBecomeCommands(self):
		self.shell.run("ls", ["notes.txt"])
		self.shell.run("cd src", prompt="me@mac ~/code/src %")
		self.assertIsNotNone(self.promptEnd("me@mac ~/elsewhere % make"))
		commands = self.shell.pane.commands(self.shell.lines)
		self.assertEqual([self.shell.lines[placed.promptAt] for placed in commands], [f"{ZSH} ls", f"{ZSH} cd src"])

	def test_theFreshPromptIsNotOutputEvenBeforeItIsLearned(self):
		self.shell.run("cd src", prompt="me@mac ~/code/src %")
		self.assertFalse(self.shell.pane.marks[-1].hasOutput)
		self.shell.run("ls", ["notes.txt"], prompt="me@mac ~/code/src %")
		self.assertEqual(span(self.shell.pane, self.shell.lines), ["notes.txt"])

	def test_historyFromBeforeWatchingIsFoundOnceLearned(self):
		history = [f"{ZSH} git status", "On branch main", f"{ZSH} make", "done"]
		self.shell.lines = [*history, ZSH]
		self.shell.run("ls", ["notes.txt"])
		self.shell.run("pwd", ["/Users/me/code"])
		found = [self.shell.lines[placed.promptAt] for placed in self.shell.pane.commands(self.shell.lines)]
		self.assertEqual(found, [f"{ZSH} git status", f"{ZSH} make", f"{ZSH} ls", f"{ZSH} pwd"])

	def test_aQuestionAnsweredOnceIsNotLearned(self):
		pane = Pane()
		pane.keepCopy(["Name: ada"], 0)
		pane.enterPressed()
		pane.settle(["Name: ada", "Hello, ada."])
		pane.keepCopy(["Hello, ada.", "Again? (y/n) y"], 1)
		pane.enterPressed()
		pane.settle(["Hello, ada.", "Again? (y/n) y", "Bye."])
		self.assertEqual(pane.learned, [])

	def test_theBuiltInShapesAreNotLearnedAgain(self):
		shell = Shell()
		shell.run("echo 7", ["7"])
		shell.run("echo 8", ["8"])
		self.assertEqual(shell.pane.learned, [])

	def test_aPromptLearnedInOnePaneIsNotCountedInAnother(self):
		self.shell.run("ls", ["notes.txt"])
		self.shell.run("pwd", ["/Users/me/code"])
		other = Pane()
		self.assertIsNone(terminalMarks.promptEnd(f"{ZSH} ls", other.shapes))
		self.assertEqual(other.commands([f"{ZSH} ls", "notes.txt", ZSH]), [])

	def test_aPromptThatIsOnlyAPathIsNotLearned(self):
		# Its shape would match the first word of almost any line.
		shell = Zsh(prompt="/tmp")
		shell.run("ls", ["a"])
		shell.run("ls", ["b"])
		self.assertEqual(shell.pane.learned, [])
		self.assertIsNone(terminalMarks.promptEnd("Build completed successfully", shell.pane.shapes))


class TestReviewOfPhases3And4(unittest.TestCase):
	"""What a review through 206d809 found, each reproduced with stubs."""

	def test_theLatestOutputEndsAtTheFirstPromptThoughTheNextCommandHasNoMark(self):
		shell = Shell()
		shell.run("echo 7", ["7"])
		# A command whose Enter made no mark, as where its output was not found.
		shell.type("echo 8")
		shell.lines += ["8", PROMPT]
		self.assertEqual(span(shell.pane, shell.lines), ["7"])

	def test_outputThatPrintsAPromptIsKept(self):
		shell = Shell()
		shell.run(r'echo "PS C:\code>"', [PROMPT])
		self.assertEqual(span(shell.pane, shell.lines), [PROMPT])

	def test_aFirstLineStillBeingWrittenIsFoundOnceItHasGrown(self):
		shell = Shell()
		shell.run("build", ["starting"], prompt=False)
		self.assertIs(shell.pane.latest(shell.lines)[0], Outcome.MARKED)
		shell.lines[-1] = "starting ... finished"
		shell.lines.append(PROMPT)
		outcome, placed = shell.pane.latest(shell.lines)
		self.assertIs(outcome, Outcome.MARKED)
		self.assertEqual(shell.lines[placed.outputAt], "starting ... finished")

	def menu(self, typed):
		"""A slash command menu drawn above the input line, with `typed` on it when Enter was pressed."""
		chat = Chat()
		chat.pane.keepCopy([*chat.lines, "-----", f"$ {typed}".rstrip(), "? for shortcuts"], len(chat.lines) + 1)
		chat.pane.enterPressed()
		chat.lines += ["1. /help", "2. /clear"]
		chat.footer = ["-----", f"$ {typed}".rstrip(), "? for shortcuts"]
		self.assertIs(chat.pane.settle(chat.screen()), Outcome.MARKED)
		return chat

	def test_aMenuDrawnAboveTheInputLineIsNotATurn(self):
		chat = self.menu("")
		self.assertIs(chat.pane.marks[-1].kind, MarkKind.INPUT)
		self.assertEqual(chat.pane.commands(chat.screen()), [])

	def test_aMenuMatchingPartOfWhatWasTypedIsNotATurn(self):
		chat = self.menu("/he")
		self.assertIs(chat.pane.marks[-1].kind, MarkKind.INPUT)


if __name__ == "__main__":
	unittest.main()
