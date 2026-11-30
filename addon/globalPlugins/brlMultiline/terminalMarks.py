# BrlMultiline: marks made at an Enter in a terminal, and finding them again.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""What an Enter in a terminal did, the marks it leaves, and finding them in the text again.

NVDA free: everything here works on lists of lines. See docs/design/terminal-plan.md, decisions 3
and 5 to 8, and "How phase 2 is built".
"""

from __future__ import annotations

import enum
import re
import unicodedata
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

SCREEN_LINES = 200
"""The most lines a full screen program's screen is taken to have. Where the copy's top has scrolled
out of text this short, it is a screen scrolling, not a scrollback buffer dropping its oldest lines
to make room for output; see `Pane.settle`."""

FOLLOWING_LINES = 1
"""How many lines of its output a mark keeps, to be told from a quoted copy of the lines above it."""

FOOTER_LINES = 20
"""How many of the lines after its output a mark keeps, from the first."""

FOOTER_SLACK = 3
"""How many more lines than its footer had are searched from the end for it, for a status line that
has grown."""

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

LEARNED_PROMPTS = 20
"""The most prompt shapes learned in a session, the oldest dropped first."""

CONFIRMATIONS = 2
"""How many Enters a prompt must be seen at before its shape is learned."""

MAX_PROMPT = 120
"""The longest line taken for a prompt to learn."""

_VARYING = re.compile(r"(?P<path>~[^\s]*|[A-Za-z]:\\[^\s]*|/[^\s]*)|(?P<group>\([^()]*\)|\[[^\[\]]*\])")
"""The parts of a prompt that change from one command to the next: a path, or a part in brackets
such as a git branch or an environment."""

_PROMPT_ENDINGS = ">$#%:❯»"

_learned: list[re.Pattern] = []

_LINE_END = re.compile(r"\r\n|\r|\n")


class Change(enum.Enum):
	"""What changed between a copy taken before an Enter and the same lines once output settled."""

	UNCHANGED = "unchanged"
	WRITTEN_AFTER = "written after the anchor"
	INSERTED_ABOVE = "inserted above the caret's region"
	CHANGED_IN_PLACE = "changed in place"
	BELOW_ONLY = "only the caret's line and below"


class Outcome(enum.Enum):
	"""What the latest Enter in a pane came to, as the commands report it."""

	NONE = "none"
	WAITING = "still waiting"
	MARKED = "marked"
	NOT_FOUND = "not found"


class MarkKind(enum.Enum):
	COMMAND = "command"
	"""Made where the Enter's line starts with a prompt."""
	TURN = "turn"
	"""Made where the output starts by showing the reader's input again above an input box, as a
	chat program does: a turn in a conversation."""
	INPUT = "input"
	"""Made for any other Enter that wrote output, such as answering a question. Only these are not
	moved between or made headings."""


@dataclass(frozen=True)
class Copy:
	"""The lines around a terminal's caret, taken while it was still."""

	lines: tuple[str, ...]
	anchor: int
	"""The index in `lines` of the caret's line."""
	generation: int = 0
	"""How many Enters the pane had seen when it was taken. A copy older than the Enter before the
	one being judged shows that Enter's line, not this one's, and is not used."""


@dataclass(frozen=True)
class Mark:
	"""Where an Enter's output started, kept as the lines either side of that place."""

	sequence: int
	"""Counts up from 1 in each pane; 0 for a command found by its prompt alone."""
	kind: MarkKind
	context: tuple[str, ...]
	"""The lines just above where the output starts."""
	promptOffset: int
	"""Where the Enter's line is, relative to the start of the output: -1 at a shell, where the
	output follows it; 0 where the output starts by showing the reader's input again."""
	hasOutput: bool
	following: tuple[str, ...] = ()
	"""The first lines of the output, where there was output when the mark was made."""
	footer: tuple[str, ...] = ()
	"""The lines that followed the output when the mark was made: a fresh prompt, or an input box
	and status line. See `outputSpan`."""
	inputAt: int = 0
	"""The index in `footer` of the line the caret was on: the prompt, or the input line."""

	@property
	def isCommand(self) -> bool:
		"""Whether this mark is a command's: made at a prompt, or at a line whose prompt shape was
		learned after the mark was made."""
		if self.kind is MarkKind.COMMAND:
			return True
		return (
			self.kind is MarkKind.INPUT
			and self.promptOffset < 0
			and bool(self.context)
			and isCommandLine(self.context[-1])
		)

	@property
	def isFromPrompt(self) -> bool:
		"""Whether this is a command found by its prompt alone, not an Enter the add-on watched."""
		return self.sequence == 0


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
	return [line.rstrip() for line in _LINE_END.split(text)]


def rawLines(text: str) -> list[str]:
	""":return: the lines `splitLines` makes of a terminal's text, with their padding left on."""
	return _LINE_END.split(text)


def charCells(char: str) -> int:
	""":return: how many cells a character takes in a terminal: two for a wide one, such as most CJK
	and emoji, none for a combining mark or a joiner, one otherwise."""
	if unicodedata.combining(char) or unicodedata.category(char) in ("Mn", "Me", "Cf"):
		return 0
	return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1


def cells(text: str) -> int:
	""":return: how many cells a stretch of text takes. See `charCells`."""
	return sum(charCells(char) for char in text)


def rowWidth(lines) -> int | None:
	"""The terminal's width in cells, from the padding its rows carry.

	Windows Terminal pads each row to the width, and puts no line end between the rows of a line
	that wraps, so its line unit counts rows where the text counts lines. Rows are measured in
	cells, since a wide character takes two. See "How phase 2 is built" in
	docs/design/terminal-plan.md.

	:param lines: the lines from `rawLines`.
	:return: the commonest width of a line, where it is shared by more than one; else None.
	"""
	widths = Counter(cells(line) for line in lines if line)
	if not widths:
		return None
	width, count = widths.most_common(1)[0]
	return width if count > 1 else None


def splitRows(line: str, width: int | None) -> list[str]:
	"""Split a line into the rows it takes, without their padding.

	A wide character that does not fit at the end of a row starts the next one, as Windows Terminal
	places it.

	:param line: a line from `rawLines`.
	:param width: the terminal's width, or None where it is not known.
	:return: at least one row.
	"""
	if not width:
		return [line.rstrip()]
	rows = []
	current = []
	used = 0
	for char in line:
		size = charCells(char)
		if used + size > width and current:
			rows.append("".join(current))
			current = []
			used = 0
		current.append(char)
		used += size
	rows.append("".join(current))
	rows = [row.rstrip() for row in rows]
	# Padding that filled a row exactly and spilled into a blank one is not a row of its own.
	while len(rows) > 1 and not rows[-1]:
		rows.pop()
	return rows


def rowsOf(lines, width: int | None) -> list[int]:
	""":return: how many rows each line takes; one each where the width is unknown."""
	return [len(splitRows(line, width)) for line in lines]


def rowText(line: str, width: int | None, row: int) -> str:
	""":return: what one row of a line says, without its padding."""
	rows = splitRows(line, width)
	return rows[row] if 0 <= row < len(rows) else ""


def withoutTrailingBlanks(lines) -> list[str]:
	""":return: the lines without the blank lines after the last line with text."""
	lines = list(lines)
	while lines and not lines[-1]:
		lines.pop()
	return lines


def promptEnd(line: str) -> int | None:
	""":return: where a line's prompt ends, or None where it does not start with a prompt shape."""
	for shape in (*PROMPT_SHAPES, *_learned):
		match = shape.match(line)
		if match is not None:
			return match.end()
	return None


def isCommandLine(line: str) -> bool:
	""":return: whether a line is a prompt with a command typed after it."""
	end = promptEnd(line)
	return end is not None and bool(line[end:].strip())


def shapeOf(prompt: str) -> re.Pattern | None:
	"""A prompt's shape: its text, with each path and each part in brackets standing for any.

	:param prompt: a line taken to be a prompt with nothing typed after it.
	:return: the shape, matching the prompt at the start of a line; or None where the line is empty
		or too long to be a prompt.
	"""
	prompt = prompt.rstrip()
	if not prompt.strip() or len(prompt) > MAX_PROMPT:
		return None
	pieces = []
	position = 0
	for match in _VARYING.finditer(prompt):
		pieces.append(re.escape(prompt[position : match.start()]))
		if match.group("path") is not None:
			path = match.group().rstrip(_PROMPT_ENDINGS)
			pieces.append(".*?")
			position = match.start() + len(path)
		else:
			pieces.append(re.escape(match.group()[0]) + ".*?" + re.escape(match.group()[-1]))
			position = match.end()
	pieces.append(re.escape(prompt[position:]))
	return re.compile("".join(pieces) + r"(?=\s|$)")


def learnPrompt(shape: re.Pattern) -> bool:
	"""Count a prompt shape from now on, for the rest of the session.

	:return: whether it was new.
	"""
	if any(known.pattern == shape.pattern for known in _learned):
		return False
	_learned.append(shape)
	del _learned[:-LEARNED_PROMPTS]
	return True


def forgetLearnedPrompts() -> None:
	"""Forget every prompt shape learned, as the add-on stops."""
	_learned.clear()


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

	Where the lines above the caret's are the same, output counts as written after the caret's line
	only where nothing was below it: with a footer, such as a status line or the bottom of an input
	box, a change there is never output, even where it makes the text grow.

	:param before: the lines before the Enter.
	:param anchor: the index in `before` of the caret's line at the Enter.
	:param after: the lines from the same start, once the output settled.
	:return: the change, and the index in `after` where its output starts, or None.
	"""
	if list(after) == list(before):
		return Change.UNCHANGED, None
	common = 0
	for old, new in zip(before, after):
		if old != new:
			break
		common += 1
	grew = len(after) > len(before)
	footer = len(before) - anchor - 1
	# The Enter may rewrite its own line, so only the lines above it must be the same.
	if common >= anchor:
		if footer <= 0 and grew:
			return Change.WRITTEN_AFTER, anchor + 1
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


def promptCommands(lines, before: int | None = None) -> list[Placed]:
	"""The commands that can be seen by their prompt alone, such as those run before the add-on was
	watching. See decision 8.

	A line that starts with a prompt shape and has a command after it counts where another prompt
	follows it, which says the command was submitted; the line being typed on does not. These are
	guesses: a quoted transcript looks the same.

	:param lines: all the terminal's lines.
	:param before: only lines above this one; all where None.
	:return: each as a mark with sequence 0, its output on the next line, oldest first.
	"""
	stop = len(lines) if before is None else before
	prompts = [index for index, line in enumerate(lines) if promptEnd(line) is not None]
	size = len(withoutTrailingBlanks(lines))
	found = []
	for index, following in zip(prompts, [*prompts[1:], None]):
		if index >= stop:
			break
		if following is None and before is None:
			break
		line = lines[index]
		end = promptEnd(line)
		if end is None or not line[end:].strip():
			continue
		hasOutput = any(lines[index + 1 : min(following, stop) if following is not None else stop])
		footer = tuple(lines[following:size]) if following is not None else ()
		mark = Mark(0, MarkKind.COMMAND, (), -1, hasOutput, footer=footer)
		found.append(Placed(mark, index + 1, index))
	return found


def firstLineWithText(lines, start: int, end: int | None = None) -> int:
	""":return: the first line from `start` with text, before `end`; or `start` where there is none."""
	stop = len(lines) if end is None else min(end, len(lines))
	for index in range(start, stop):
		if lines[index]:
			return index
	return start


def isEmptyPrompt(line: str) -> bool:
	""":return: whether a line is a prompt with nothing typed after it."""
	end = promptEnd(line)
	return end is not None and not line[end:].strip()


def findFooter(lines, footer, inputAt: int, start: int) -> int:
	""":return: where a footer begins in the last lines, judged as `outputSpan` says; the end of the
	lines where it is not there.

	:param lines: all the terminal's lines, without the blank lines after the last with text.
	:param footer: the footer's lines.
	:param inputAt: the index in `footer` of the input line.
	:param start: the first line it may begin at.
	"""
	above = footer[:inputAt]
	for index in range(len(lines) - inputAt - 1, max(start, len(lines) - len(footer) - FOOTER_SLACK) - 1, -1):
		if tuple(lines[index : index + inputAt]) == above and lines[index + inputAt].startswith(
			footer[inputAt],
		):
			return index
	return len(lines)


def outputSpan(lines, placed: Placed, everything: list[Placed]) -> tuple[int, int]:
	"""Where a command's output is in the terminal's lines now.

	It starts at its first line with text and ends at the next command or mark. The last one ends
	where its footer is seen again near the end: its lines down to the input line as they were, and
	the input line as it was or with typing after it. The lines below the input line, such as a
	status line, may have changed. A footer not seen again has been replaced, as by a question a
	program asks in place of its input box, and the output runs to the end. With no footer, a prompt being typed on at the end is left out. Blank lines and empty
	prompts at the end are left out too.

	:param lines: all the terminal's lines.
	:param placed: the command or mark, from `everything`.
	:param everything: every command and mark, from `Pane.everything`.
	:return: the index of its first line and of the line after its last; equal where it has none.
	"""
	lines = withoutTrailingBlanks(lines)
	later = next((item.promptAt for item in everything if item.promptAt > placed.promptAt), None)
	footer = placed.mark.footer
	if later is not None:
		end = later
	elif footer:
		end = findFooter(lines, footer, placed.mark.inputAt, placed.outputAt)
	else:
		end = len(lines)
		if end > placed.outputAt and promptEnd(lines[end - 1]) is not None:
			end -= 1
	end = min(end, len(lines))
	start = firstLineWithText(lines, placed.outputAt, end)
	while end > start and (not lines[end - 1] or isEmptyPrompt(lines[end - 1])):
		end -= 1
	return start, max(start, end)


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
		self._submissions = 0
		self._promptsSeen: Counter = Counter()

	def keepCopy(self, lines, anchor: int) -> None:
		"""Keep the lines around the caret, for the next Enter to be compared with.

		:param lines: the lines from `COPY_ABOVE` above the caret's line to the end.
		:param anchor: the index of the caret's line in them.
		"""
		lines = withoutTrailingBlanks(lines)
		if not lines:
			self.copy = None
			return
		self.copy = Copy(tuple(lines), min(max(0, anchor), len(lines) - 1), self._submissions)

	def enterPressed(self, lines=None) -> None:
		"""Start waiting for an Enter's output, compared with the latest copy.

		An Enter still waiting is judged first, on the lines as they are, so each keeps its own copy.
		The latest copy is used only where it was taken after the Enter before this one; an older one
		shows that Enter's line, and this one is not found rather than given its output.

		:param lines: all the terminal's lines now, to judge an Enter still waiting; where None, that
			Enter is dropped.
		"""
		if self.pending is not None and lines is not None:
			self.settle(lines, final=True)
		if self.pending is None:
			self._outcomeBefore = self.outcome
		self._submissions += 1
		copy = self.copy
		if copy is None or copy.generation < self._submissions - 1:
			self.pending = None
			self.outcome = Outcome.NOT_FOUND
			return
		self.pending = copy
		self.outcome = Outcome.WAITING

	def settle(self, lines, final: bool = False) -> Outcome:
		"""Judge what the waiting Enter did, from the terminal's lines now, and mark it if it wrote output.

		Until `final`, a change that is not output, or a copy that cannot be found, keeps the Enter
		waiting, since a slow command may not have printed yet. Then a redraw, or a copy that cannot
		be found, is not found; a change below the caret still waits, for output that may come.

		:param lines: all the terminal's lines.
		:param final: whether this is the last judgement made without more output arriving.
		:return: the outcome.
		"""
		copy = self.pending
		if copy is None:
			return self.outcome
		lines = withoutTrailingBlanks(lines)
		at = locate(copy.lines, copy.anchor, lines)
		lost = max(0, -at) if at is not None else 0
		anchor = copy.anchor - lost
		if at is None or anchor < 0 or (lost and len(lines) <= SCREEN_LINES):
			return self._finish(Outcome.NOT_FOUND) if final else self.outcome
		before = copy.lines[lost:]
		offset = max(0, at)
		change, start = compare(before, anchor, lines[offset:])
		if change in (Change.UNCHANGED, Change.BELOW_ONLY):
			return self.outcome
		if change is Change.CHANGED_IN_PLACE or start is None:
			return self._finish(Outcome.NOT_FOUND) if final else self.outcome
		outputAt = offset + start
		if change is Change.WRITTEN_AFTER:
			enterLine = lines[outputAt - 1]
			end = promptEnd(enterLine)
			if end is not None and not enterLine[end:].strip():
				# An Enter at an empty prompt, which leaves the latest output where it was.
				self.pending = None
				self.outcome = self._outcomeBefore
				return self.outcome
			body = lines[outputAt:]
			if body and promptEnd(body[-1]) is not None:
				body = body[:-1]
			kind = MarkKind.COMMAND if end is not None else MarkKind.INPUT
			mark = self._makeMark(lines, outputAt, kind, -1, body, lines[outputAt + len(body) :], 0)
			if end is None:
				self._considerPrompt(enterLine, lines)
		else:
			inserted = len(lines) - offset - len(before)
			footer = lines[outputAt + inserted :]
			# On the turn's first line with text, so its heading and the line moved to say something.
			first = firstLineWithText(lines, outputAt, outputAt + inserted)
			body = lines[first : outputAt + inserted]
			outputAt = first
			mark = self._makeMark(lines, outputAt, MarkKind.TURN, 0, body, footer, anchor - start)
		if mark is None:
			return self._finish(Outcome.NOT_FOUND)
		self.marks.append(mark)
		del self.marks[:-MAX_MARKS]
		return self._finish(Outcome.MARKED)

	def _considerPrompt(self, enterLine: str, lines) -> None:
		"""Learn the reader's prompt where no shape matched the line Enter was pressed on.

		The last line with text once the output has settled is likely the fresh prompt. Its shape is
		learned once it has also matched the start of the lines `CONFIRMATIONS` Enters were pressed
		on, so a line of output, or a command typed before the output settled, is not taken for one.
		"""
		last = next((line for line in reversed(lines) if line), "")
		shape = shapeOf(last)
		if shape is None or shape.match(enterLine) is None:
			return
		self._promptsSeen[shape.pattern] += 1
		if self._promptsSeen[shape.pattern] >= CONFIRMATIONS:
			learnPrompt(shape)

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
		body,
		footer,
		inputAt: int,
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
		hasOutput = any(body)
		following = tuple(body[:FOLLOWING_LINES]) if hasOutput else ()
		self._sequence += 1
		footer = tuple(footer[:FOOTER_LINES])
		inputAt = min(max(0, inputAt), max(0, len(footer) - 1))
		return Mark(self._sequence, kind, context, promptOffset, hasOutput, following, footer, inputAt)

	def placeAll(self, lines) -> list[Placed]:
		"""Find every mark in the terminal's lines now. See decision 7.

		A mark is where its lines above and its first lines of output both match. The newest is looked
		for first, and each older one above where the newer was found, nearest it first, which tells
		apart identical commands run one after another. Where more places match than there are marks
		that look the same, such as where a transcript quotes them, those marks are not found rather
		than guessed at. A mark not found is left out and the others are still looked for.

		:param lines: all the terminal's lines.
		:return: the marks found, oldest first.
		"""
		where: dict[str, list[int]] = {}
		for index, line in enumerate(lines):
			if line:
				where.setdefault(line, []).append(index)
		places: dict[tuple, list[int]] = {}
		alike = Counter((mark.context, mark.following) for mark in self.marks)
		placed: list[Placed] = []
		bound = len(lines) + 1
		for mark in reversed(self.marks):
			evidence = (mark.context, mark.following)
			if evidence not in places:
				places[evidence] = self._places(mark, lines, where)
			alike[evidence] -= 1
			candidates = [outputAt for outputAt in places[evidence] if outputAt < bound]
			if not candidates or len(candidates) > alike[evidence] + 1:
				continue
			outputAt = candidates[-1]
			placed.append(Placed(mark, outputAt, outputAt + mark.promptOffset))
			bound = outputAt
		placed.reverse()
		return placed

	@staticmethod
	def _places(mark: Mark, lines, where: dict[str, list[int]]) -> list[int]:
		""":return: every start of output where a mark's lines either side match, in order."""
		size = len(mark.context)
		key = next(((offset, line) for offset, line in enumerate(mark.context) if line), None)
		if key is None:
			return []
		offset, line = key
		found = []
		for index in where.get(line, []):
			start = index - offset
			outputAt = start + size
			if start < 0 or tuple(lines[start:outputAt]) != mark.context:
				continue
			if tuple(lines[outputAt : outputAt + len(mark.following)]) != mark.following:
				continue
			found.append(outputAt)
		return found

	def everything(self, lines) -> list[Placed]:
		"""The marks found, and above the oldest of them the commands found by their prompt alone.

		Below the oldest mark every Enter was watched, so a prompt there with no mark is a quoted one or
		one whose output was not found, and is not offered as a command.

		:return: in the order of their lines.
		"""
		placed = self.placeAll(lines)
		limit = placed[0].promptAt if placed else None
		placed.extend(promptCommands(lines, before=limit) if placed else promptCommands(lines))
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

	def isNewestFound(self, lines) -> bool:
		""":return: whether the newest mark is found in these lines."""
		if not self.marks:
			return False
		placed = self.placeAll(lines)
		return bool(placed) and placed[-1].mark is self.marks[-1]

	def commands(self, lines) -> list[Placed]:
		""":return: the commands, marked or found by their prompt, and the chat turns, oldest first."""
		return [
			placed
			for placed in self.everything(lines)
			if placed.mark.kind is MarkKind.TURN or placed.mark.isCommand
		]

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
