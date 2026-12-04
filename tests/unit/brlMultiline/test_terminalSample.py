# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Commands and moves on the last lines of a real Windows Terminal session.

Taken with `probe.sample` from spikes/terminalProbe.py, with the user, host and session id
replaced. It has a conda prompt, a WSL bash session, Claude Code in screen reader mode and git.
Each line is padded to the window's 120 cells, as Windows Terminal gives it, except the last.
"""

import unittest

from ._stubs import installStubs

installStubs()

# First, for the stand-ins it sets up for NVDA's object classes.
from .test_terminalReading import TerminalPositions, TextTerminal  # noqa: E402, I001

from brlMultiline import terminalMarks, terminalPanes, terminalReading  # noqa: E402
from brlMultiline.terminalMarks import Outcome, Pane  # noqa: E402

SESSION = r"""(1/1) Stage addition [y,n,q,a,d,e,p,?]? q

(base) PS C:\code\BrlMultiline> vi testmenu.txt
vi : The term 'vi' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the
spelling of the name, or if a path was included, verify that the path is correct and try again.
At line:1 char:1
+ vi testmenu.txt
+ ~~
    + CategoryInfo          : ObjectNotFound: (vi:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException

(base) PS C:\code\BrlMultiline> vim testmenu.txt
vim : The term 'vim' is not recognized as the name of a cmdlet, function, script file, or operable program. Check the
spelling of the name, or if a path was included, verify that the path is correct and try again.
At line:1 char:1
+ vim testmenu.txt
+ ~~~
    + CategoryInfo          : ObjectNotFound: (vim:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException

(base) PS C:\code\BrlMultiline> wsl
To run a command as administrator (user "root"), use "sudo <command>".
See "man sudo_root" for details.

user@host:/mnt/c/code/BrlMultiline$ vi testmenu.txt
user@host:/mnt/c/code/BrlMultiline$ vi testmenu.txt
user@host:/mnt/c/code/BrlMultiline$ exit
logout
(base) PS C:\code\BrlMultiline>
(base) PS C:\code\BrlMultiline>
(base) PS C:\code\BrlMultiline>
(base) PS C:\code\BrlMultiline>
(base) PS C:\code\BrlMultiline> claude
[Screen Reader Mode: on via settings]
Claude Code v2.1.332
Opus 5.5 · API Usage Billing
C:\code\BrlMultiline
you: /login
Login interrupted
auto mode on (shift+tab to cycle)
Not logged in · run /login
$\u00a0 exit
Resume this session with:
claude --resume 00000000-0000-0000-0000-000000000000
(base) PS C:\code\BrlMultiline>
(base) PS C:\code\BrlMultiline> git status
On branch master
Your branch is ahead of 'origin/master' by 4 commits.
  (use "git push" to publish your local commits)

Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
        modified:   readme.md

no changes added to commit (use "git add" and/or "git commit -a")
(base) PS C:\code\BrlMultiline>""".replace("\\u00a0", "\u00a0")

WIDTH = 120
LINES = SESSION.split("\n")


def promptLine(command: str) -> int:
	return LINES.index(f"(base) PS C:\\code\\BrlMultiline> {command}")


class TestTheSessionsCommands(unittest.TestCase):
	def test_theCondaPromptIsAPrompt(self):
		self.assertEqual(terminalMarks.promptEnd(LINES[promptLine("git status")]), len("(base) PS C:\\code\\BrlMultiline> "))

	def test_otherPrefixesAreAllowed(self):
		for line in ("(.venv) user@host:~$ ls", "[server01]: PS C:\\> dir", "(base) (dev) PS C:\\> dir"):
			self.assertIsNotNone(terminalMarks.promptEnd(line), line)

	def test_claudeCodesInputLineIsNotAShellPrompt(self):
		self.assertIsNone(terminalMarks.promptEnd(LINES[LINES.index("$\u00a0 exit")]))

	def test_everyCommandRunIsFound(self):
		bash = [index for index, line in enumerate(LINES) if line.startswith("user@host")]
		expected = sorted(
			[promptLine(command) for command in ("vi testmenu.txt", "vim testmenu.txt", "wsl", "claude", "git status")]
			+ bash,
		)
		self.assertEqual([placed.promptAt for placed in terminalMarks.promptCommands(LINES)], expected)

	def test_theLatestOutputWithNoMarksIsGitStatus(self):
		outcome, placed = Pane().latest(LINES)
		self.assertIs(outcome, Outcome.MARKED)
		self.assertEqual(LINES[placed.outputAt], "On branch master")

	def test_nextCommandGoesThroughThemAllInTurn(self):
		pane = Pane()
		index = 0
		visited = []
		while (placed := pane.commandAfter(LINES, index)) is not None:
			visited.append(placed.promptAt)
			index = placed.promptAt
		self.assertEqual(visited, [placed.promptAt for placed in terminalMarks.promptCommands(LINES)])

	def test_previousCommandGoesBackThroughThemAll(self):
		pane = Pane()
		index = len(LINES) - 1
		visited = []
		while (placed := pane.commandBefore(LINES, index)) is not None:
			visited.append(placed.promptAt)
			index = placed.promptAt
		self.assertEqual(visited, [placed.promptAt for placed in reversed(terminalMarks.promptCommands(LINES))])

	def test_anEnterAtTheCondaPromptMakesACommandMark(self):
		pane = Pane()
		lines = [*LINES[:-1], "(base) PS C:\\code\\BrlMultiline> echo 7"]
		pane.keepCopy(lines[-terminalMarks.COPY_ABOVE :], terminalMarks.COPY_ABOVE - 1)
		pane.enterPressed()
		after = [*lines, "7", "(base) PS C:\\code\\BrlMultiline>"]
		self.assertIs(pane.settle(after), Outcome.MARKED)
		self.assertIs(pane.marks[-1].kind, terminalMarks.MarkKind.COMMAND)
		self.assertEqual(pane.commandBefore(after, len(after) - 1).promptAt, len(lines) - 1)


class TestMovingInTheSession(TerminalPositions):
	def setUp(self):
		super().setUp()
		rows = [line.ljust(WIDTH) + "\r\n" for line in LINES[:-1]] + [LINES[-1]]
		self.terminal = TextTerminal(rows)
		self.raw, self.lines = terminalPanes.readAll(self.terminal)

	def test_theTextReadsAsTheSession(self):
		self.assertEqual(self.lines, LINES)
		self.assertEqual(terminalMarks.rowWidth(terminalMarks.rawLines(self.raw)), WIDTH)

	def test_everyCommandsLineIsReached(self):
		for placed in terminalMarks.promptCommands(self.lines):
			info = terminalReading.lineAt(self.terminal, self.raw, self.lines, placed.promptAt)
			self.assertIsNotNone(info, placed.promptAt)
			self.assertEqual(terminalReading.lineIndex(self.terminal, info), placed.promptAt)

	def test_theEmptyPromptsInARowAreToldApart(self):
		empty = [index for index, line in enumerate(LINES) if line == "(base) PS C:\\code\\BrlMultiline>"]
		for index in empty[:4]:
			info = terminalReading.lineAt(self.terminal, self.raw, self.lines, index)
			self.assertEqual(terminalReading.lineIndex(self.terminal, info), index)


if __name__ == "__main__":
	unittest.main()
