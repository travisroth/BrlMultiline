# BrlMultiline: marks made at an Enter in a terminal, and finding them again.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""What an Enter in a terminal did, the marks it leaves, and finding them in the text again.

NVDA free: everything here works on lists of lines. See docs/design/terminal-plan.md, decisions 3
and 5 to 8.
"""

from __future__ import annotations

import bisect
import enum
import re
from collections import Counter
from dataclasses import dataclass

COPY_ABOVE = 60
"""How many lines above the caret a copy holds, besides the caret's line and everything below it."""

MAX_MARKS = 100
"""The most marks a pane keeps, oldest dropped first."""

CONTEXT_LINES = 4
"""How many lines above the start of its output a mark keeps, to be found by."""

CONTEXT_WITH_TEXT = 2
"""How many of those lines must have text; more are kept, up to `MAX_CONTEXT_LINES`, until they do."""

MAX_CONTEXT_LINES = 10

ENTER_KEYS = frozenset({"enter", "numpadenter"})
SUBMITTING_SCRIPTS = frozenset({"script_flush_queuedChars"})
"""The commands an Enter in a terminal may have and still be a submission: NVDA's own, which sends
the key on. See decision 3."""

_PROMPT_PREFIX = r"(?:\([^()\s]+\) |\[[^\[\]\s]+\]: )*"

PROMPT_SHAPES = tuple(
	re.compile(_PROMPT_PREFIX + shape)
	for shape in (
		r"PS [^>]*>(?: |$)",
		r"[A-Za-z]:\\[^>]*>",
		r"[\w.-]+@[\w.-]+:[^$#]*[$#](?: |$)",
	)
)
"""PowerShell's `PS <path>> `, cmd's `<drive>:\\<path>>` and bash's `<user>@<host>:<path>$ `, each
after any number of the prefixes an environment or a remote session puts in front: conda's or a
virtual environment's `(base) `, and PowerShell remoting's `[server]: `."""


class Change(enum.Enum):
	"""What changed between a copy taken before an Enter and the same lines once output settled."""

	UNCHANGED = "unchanged"
	WRITTEN_AFTER = "written after the anchor"
	INSERTED_ABOVE = "inserted above the caret's region"
	CHANGED_IN_PLACE = "changed in place"
	BELOW_ONLY = "only below the caret"


class Outcome(enum.Enum):
	"""What the latest Enter in a pane came to, as the commands report it."""

	NONE = "none"
	WAITING = "still waiting"
	MARKED = "marked"
	NOT_FOUND = "not found"


class MarkKind(enum.Enum):
	COMMAND = "command"
	"""Made where the Enter's line starts with a prompt. Only these are moved between."""
	INPUT = "input"
	"""Made for any other Enter that wrote output, such as answering a question."""


@dataclass(frozen=True)
class Copy:
	"""The lines around a terminal's caret, taken while it was still."""

	lines: tuple[str, ...]
	anchor: int
	"""The index in `lines` of the caret's line."""


@dataclass(frozen=True)
class Mark:
	"""Where an Enter's output started, kept as the lines above it."""

	sequence: int
	"""Counts up from 1 in each pane; 0 for a command found by its prompt alone."""
	kind: MarkKind
	context: tuple[str, ...]
	"""The lines just above where the output starts."""
	promptOffset: int
	"""Where the Enter's line is, relative to the start of the output: -1 at a shell, where the
	output follows it; 0 where the output starts by showing the reader's input again."""
	hasOutput: bool


@dataclass(frozen=True)
class Placed:
	"""A mark found in the terminal's lines as they are now."""

	mark: Mark
	outputAt: int
	promptAt: int


def splitLines(text: str) -> list[str]:
	"""Split a terminal's text into lines without their trailing spaces.

	Windows Terminal pads every row to the window's width except the one where its text ends. Line
	ends are counted the same way everywhere, so that a line's index found from the text before a
	position agrees with its index in the whole text.

	:param text: the terminal's text as NVDA reads it.
	:return: its lines, one more than the line ends in it.
	"""
	return [line.rstrip() for line in re.split(r"\r\n|\r|\n", text)]


def rawLines(text: str) -> list[str]:
	""":return: the lines `splitLines` makes of a terminal's text, with their padding left on."""
	return re.split(r"\r\n|\r|\n", text)


def rowWidth(lines) -> int | None:
	"""The terminal's width in cells, from the padding its rows carry.

	Windows Terminal pads each row to the width, and puts no line end between the rows of a line
	that wraps, so its line unit counts rows where the text counts lines. See "How phase 2 is
	built" in docs/design/terminal-plan.md.

	:param lines: the lines from `rawLines`.
	:return: the commonest length of a line, where it is shared by more than one; else None.
	"""
	lengths = Counter(len(line) for line in lines if line)
	if not lengths:
		return None
	width, count = lengths.most_common(1)[0]
	return width if count > 1 else None


def rowsOf(lines, width: int | None) -> list[int]:
	""":return: how many rows each line takes, by its padded length; one each where the width is unknown."""
	if not width:
		return [1] * len(lines)
	return [max(1, -(-len(line) // width)) for line in lines]


def rowText(line: str, width: int | None, row: int) -> str:
	""":return: what one row of a line says, without its padding."""
	if not width:
		return line.rstrip() if row == 0 else ""
	return line[row * width : (row + 1) * width].rstrip()


def withoutTrailingBlanks(lines) -> list[str]:
	""":return: the lines without the blank lines after the last line with text."""
	lines = list(lines)
	while lines and not lines[-1]:
		lines.pop()
	return lines


def promptEnd(line: str) -> int | None:
	""":return: where a line's prompt ends, or None where it does not start with a prompt shape."""
	for shape in PROMPT_SHAPES:
		match = shape.match(line)
		if match is not None:
			return match.end()
	return None


def isSubmission(gesture) -> bool:
	"""Whether a gesture is an Enter that submits what was typed in a terminal. See decision 3.

	Only the keyboard gesture counts: a braille Enter arrives as the braille gesture and then the
	keyboard Enter NVDA emulates for it, which is the one that counts.

	:param gesture: the gesture NVDA is about to execute.
	"""
	if type(gesture).__name__ != "KeyboardInputGesture":
		return False
	name = getattr(gesture, "mainKeyName", None)
	if not isinstance(name, str) or name.lower() not in ENTER_KEYS or getattr(gesture, "modifiers", None):
		return False
	script = gesture.script
	return script is None or getattr(script, "__name__", "") in SUBMITTING_SCRIPTS


def compare(before, anchor: int, after) -> tuple[Change, int | None]:
	"""Which of decision 5's changes lies between two readings of the same stretch of lines.

	:param before: the lines before the Enter.
	:param anchor: the index in `before` of the caret's line at the Enter.
	:param after: the lines from the same start, once the output settled.
	:return: the change, and the index in `after` where its output starts, or None.
	"""
	common = 0
	for old, new in zip(before, after):
		if old != new:
			break
		common += 1
	grew = len(after) > len(before)
	# Only the lines above the anchor must be the same: the Enter may rewrite its own line.
	if list(after) == list(before):
		return Change.UNCHANGED, None
	if common >= anchor and grew:
		return Change.WRITTEN_AFTER, anchor + 1
	if common > anchor:
		return Change.BELOW_ONLY, None
	if grew:
		return Change.INSERTED_ABOVE, common
	return Change.CHANGED_IN_PLACE, None


def locate(before, anchor: int, lines, probe: int = 3) -> int | None:
	"""Where a copy's first line is now, judged by how much of the copy follows the place found.

	It searches for a few of the copy's lines above the anchor, starting at the first with text,
	so blank lines do not match everywhere and the lines an Enter changes are not searched for.
	Where those lines are gone, scrolled out of the buffer, it tries the lines below them. Where
	they appear more than once, the place where more of the copy follows wins.

	:param before: the copy's lines.
	:param anchor: the index in `before` of the caret's line.
	:param lines: the terminal's lines now.
	:param probe: how many lines are searched for.
	:return: the index in `lines` the copy's first line is at, which is negative where its top has
		scrolled out; or None where it is not found or two places match equally.
	"""
	for offset in range(min(anchor, len(before) - 1) + 1):
		if not before[offset]:
			continue
		wanted = list(before[offset : offset + max(1, min(probe, anchor - offset))])
		scores = []
		for index in range(len(lines) - len(wanted) + 1):
			if lines[index] != wanted[0] or list(lines[index : index + len(wanted)]) != wanted:
				continue
			run = 0
			for old, new in zip(before[offset:], lines[index:]):
				if old != new:
					break
				run += 1
			scores.append((run, index - offset))
		if not scores:
			continue
		scores.sort(reverse=True)
		if len(scores) > 1 and scores[0][0] == scores[1][0]:
			return None
		return scores[0][1]
	return None


def promptCommands(lines) -> list[Placed]:
	"""The commands that can be seen by their prompt alone, such as those run before the add-on was
	watching. See decision 8.

	A line that starts with a prompt shape and has a command after it counts where another prompt
	follows it, which says the command was submitted; the line being typed on does not.

	:param lines: all the terminal's lines.
	:return: each as a mark with sequence 0, its output on the next line, oldest first.
	"""
	prompts = [index for index, line in enumerate(lines) if promptEnd(line) is not None]
	found = []
	for index, following in zip(prompts, prompts[1:]):
		line = lines[index]
		end = promptEnd(line)
		if end is None or not line[end:].strip():
			continue
		hasOutput = any(lines[index + 1 : following])
		mark = Mark(0, MarkKind.COMMAND, (), -1, hasOutput)
		found.append(Placed(mark, index + 1, index))
	return found


def firstLineWithText(lines, start: int, end: int | None = None) -> int:
	""":return: the first line from `start` with text, before `end`; or `start` where there is none."""
	stop = len(lines) if end is None else min(end, len(lines))
	for index in range(start, stop):
		if lines[index]:
			return index
	return start


class Pane:
	"""One terminal pane's copy, the Enter waiting for its output, and its marks."""

	def __init__(self):
		self.copy: Copy | None = None
		self.pending: Copy | None = None
		"""The copy taken before the Enter whose output is being waited for."""
		self.outcome = Outcome.NONE
		self.marks: list[Mark] = []
		self._outcomeBefore = Outcome.NONE
		self._sequence = 0

	def keepCopy(self, lines, anchor: int) -> None:
		"""Keep the lines around the caret, for the next Enter to be compared with.

		:param lines: the lines from `COPY_ABOVE` above the caret's line to the end.
		:param anchor: the index of the caret's line in them.
		"""
		lines = withoutTrailingBlanks(lines)
		if not lines:
			self.copy = None
			return
		self.copy = Copy(tuple(lines), min(max(0, anchor), len(lines) - 1))

	def enterPressed(self) -> None:
		"""Start waiting for an Enter's output, compared with the latest copy."""
		if self.pending is None:
			self._outcomeBefore = self.outcome
		self.pending = self.copy
		self.outcome = Outcome.WAITING if self.copy is not None else Outcome.NOT_FOUND

	def settle(self, lines) -> Outcome:
		"""Judge what the waiting Enter did, from the terminal's lines now, and mark it if it wrote output.

		:param lines: all the terminal's lines.
		:return: the outcome, which stays `WAITING` while nothing outside the caret's footer changed.
		"""
		copy = self.pending
		if copy is None:
			return self.outcome
		lines = withoutTrailingBlanks(lines)
		at = locate(copy.lines, copy.anchor, lines)
		if at is None:
			return self._finish(Outcome.NOT_FOUND)
		lost = max(0, -at)
		anchor = copy.anchor - lost
		if anchor < 0:
			return self._finish(Outcome.NOT_FOUND)
		before = copy.lines[lost:]
		offset = max(0, at)
		change, start = compare(before, anchor, lines[offset:])
		if change in (Change.UNCHANGED, Change.BELOW_ONLY):
			return self.outcome
		if change is Change.CHANGED_IN_PLACE or start is None:
			return self._finish(Outcome.NOT_FOUND)
		outputAt = offset + start
		if change is Change.WRITTEN_AFTER:
			enterLine = lines[outputAt - 1]
			end = promptEnd(enterLine)
			if end is not None and not enterLine[end:].strip():
				# An Enter at an empty prompt, which leaves the latest output where it was.
				self.pending = None
				self.outcome = self._outcomeBefore
				return self.outcome
			footer = len(before) - anchor - 1
			body = lines[outputAt : len(lines) - footer] if footer else lines[outputAt:]
			if body and promptEnd(body[-1]) is not None:
				body = body[:-1]
			kind = MarkKind.COMMAND if end is not None else MarkKind.INPUT
			mark = self._makeMark(lines, outputAt, kind, -1, any(body))
		else:
			mark = self._makeMark(lines, outputAt, MarkKind.INPUT, 0, True)
		if mark is None:
			return self._finish(Outcome.NOT_FOUND)
		self.marks.append(mark)
		del self.marks[:-MAX_MARKS]
		return self._finish(Outcome.MARKED)

	def _finish(self, outcome: Outcome) -> Outcome:
		self.pending = None
		self.outcome = outcome
		return outcome

	def _makeMark(
		self,
		lines,
		outputAt: int,
		kind: MarkKind,
		promptOffset: int,
		hasOutput: bool,
	) -> Mark | None:
		count = CONTEXT_LINES
		while (
			count < MAX_CONTEXT_LINES
			and sum(1 for line in lines[max(0, outputAt - count) : outputAt] if line) < CONTEXT_WITH_TEXT
		):
			count += 1
		context = tuple(lines[max(0, outputAt - count) : outputAt])
		if not any(context):
			return None
		self._sequence += 1
		return Mark(self._sequence, kind, context, promptOffset, hasOutput)

	def placeAll(self, lines) -> list[Placed]:
		"""Find every mark in the terminal's lines now. See decision 7.

		The newest is looked for first; each older one is looked for above where the newer was found,
		nearest it first, which tells apart identical commands run one after another. A mark not found
		is left out and the others are still looked for.

		:param lines: all the terminal's lines.
		:return: the marks found, oldest first.
		"""
		where: dict[str, list[int]] = {}
		for index, line in enumerate(lines):
			if line:
				where.setdefault(line, []).append(index)
		placed: list[Placed] = []
		bound = len(lines) + 1
		for mark in reversed(self.marks):
			outputAt = self._find(mark, lines, where, bound)
			if outputAt is None:
				continue
			placed.append(Placed(mark, outputAt, outputAt + mark.promptOffset))
			bound = outputAt
		placed.reverse()
		return placed

	@staticmethod
	def _find(mark: Mark, lines, where: dict[str, list[int]], bound: int) -> int | None:
		""":return: the start of a mark's output nearest above `bound`, or None."""
		size = len(mark.context)
		key = next(((offset, line) for offset, line in enumerate(mark.context) if line), None)
		if key is None:
			return None
		offset, line = key
		candidates = where.get(line, [])
		# The context ends just above the output, so its keyed line is at `outputAt - size + offset`.
		limit = bisect.bisect_left(candidates, bound - size + offset)
		for index in reversed(candidates[:limit]):
			start = index - offset
			if start < 0:
				continue
			if tuple(lines[start : start + size]) == mark.context:
				return start + size
		return None

	def everything(self, lines) -> list[Placed]:
		""":return: the marks found, and the commands found by their prompt alone where no mark is,
		in the order of their lines."""
		placed = self.placeAll(lines)
		taken = {item.promptAt for item in placed}
		placed.extend(item for item in promptCommands(lines) if item.promptAt not in taken)
		placed.sort(key=lambda item: item.promptAt)
		return placed

	def latest(self, lines) -> tuple[Outcome, Placed | None]:
		"""What "go to the start of the latest output" finds.

		:param lines: all the terminal's lines.
		:return: `WAITING` or `NOT_FOUND` with nothing; or `MARKED` with the newest mark, found, or
			`NOT_FOUND` where it could not be. Where no Enter has been marked, `MARKED` with the last
			command found by its prompt, or `NONE` where there is none.
		"""
		if self.outcome in (Outcome.WAITING, Outcome.NOT_FOUND):
			return self.outcome, None
		if not self.marks:
			found = promptCommands(lines)
			return (Outcome.MARKED, found[-1]) if found else (Outcome.NONE, None)
		newest = self.marks[-1]
		for placed in reversed(self.placeAll(lines)):
			if placed.mark is newest:
				return Outcome.MARKED, placed
			break
		return Outcome.NOT_FOUND, None

	def commands(self, lines) -> list[Placed]:
		""":return: the commands, marked or found by their prompt, oldest first."""
		return [placed for placed in self.everything(lines) if placed.mark.kind is MarkKind.COMMAND]

	def commandBefore(self, lines, index: int) -> Placed | None:
		""":return: the nearest command whose prompt line is above line `index`."""
		found = [placed for placed in self.commands(lines) if placed.promptAt < index]
		return found[-1] if found else None

	def commandAfter(self, lines, index: int) -> Placed | None:
		""":return: the nearest command whose prompt line is below line `index`."""
		return next((placed for placed in self.commands(lines) if placed.promptAt > index), None)

	def commandAt(self, lines, index: int) -> Placed | None:
		""":return: the command whose prompt line is line `index`."""
		return next((placed for placed in self.commands(lines) if placed.promptAt == index), None)
