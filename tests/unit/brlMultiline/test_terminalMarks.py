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

	def test_anInputLineWithNothingAboveItInItsBoxReadsAsWrittenAfter(self):
		before = ["history", "> hello", "status"]
		after = ["history", "you said hello", "Hi there.", "> ", "status"]
		self.assertEqual(terminalMarks.compare(before, 1, after), (Change.WRITTEN_AFTER, 2))

	def test_aMenuIsChangedInPlace(self):
		before = ["Pick one:", "> red", "  blue"]
		self.assertEqual(terminalMarks.compare(before, 1, ["Pick one:", "  red", "> blue"]), (Change.CHANGED_IN_PLACE, None))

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
		self.assertIs(self.shell.pane.settle([f"log {number}" for number in range(500)] + [PROMPT]), Outcome.NOT_FOUND)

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
		pane.keepCopy(["Pick one:", "> red", "  blue"], 1)
		pane.enterPressed()
		self.assertIs(pane.settle(["Pick one:", "  red", "> blue"]), Outcome.NOT_FOUND)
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
		self.assertIs(placed.mark.kind, MarkKind.INPUT)

	def test_leavingAFullScreenProgramIsNotFound(self):
		pane = Pane()
		pane.keepCopy([f"~ line {number}" for number in range(29)] + [":q"], 29)
		pane.enterPressed()
		self.assertIs(pane.settle(["PS C:\\code> vim notes.txt", PROMPT]), Outcome.NOT_FOUND)

	def test_anEnterInsideAFullScreenProgramMakesNoMark(self):
		# The alternate screen keeps its size, so an Enter there never makes the text grow.
		pane = Pane()
		screen = ["first", "second", "~", "~", "-- INSERT --"]
		pane.keepCopy(screen, 1)
		pane.enterPressed()
		self.assertIs(pane.settle(["first", "second", "", "~", "-- INSERT --"]), Outcome.WAITING)
		self.assertEqual(pane.marks, [])


if __name__ == "__main__":
	unittest.main()
