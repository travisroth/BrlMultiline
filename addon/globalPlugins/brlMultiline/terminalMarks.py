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

TOP_LINES = 3
"""How many of the terminal's first lines a mark keeps, to tell whether any were dropped since."""

ENDING_LINES = 3
"""How many of the terminal's last lines a mark keeps, to check a place found after lines were
dropped. See `Mark.ending`."""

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
"""The most prompt shapes a pane learns, the oldest dropped first."""

CONFIRMATIONS = 2
"""How many Enters a prompt must be seen at before its shape is learned."""

MAX_PROMPT = 120
"""The longest line taken for a prompt to learn."""

_VARYING = re.compile(r"(?P<path>~[^\s]*|[A-Za-z]:\\[^\s]*|/[^\s]*)|(?P<group>\([^()]*\)|\[[^\[\]]*\])")
"""The parts of a prompt that change from one command to the next: a path, or a part in brackets
such as a git branch or an environment."""

_PROMPT_ENDINGS = ">$#%:❯»"

_ANY_PATH = r"(?:~|/|[A-Za-z]:\\)\S*?"
"""What a path in a learned prompt may be: one, not any text, so the shape stays distinctive."""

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
	length: int = 0
	"""How many lines the output had when the mark was made. Its end is looked for after them, so a
	line of its own that looks like its footer, such as a printed prompt, does not end it."""
	at: int | None = None
	"""The line the output started on when the mark was made, or None for no limit. A terminal's
	lines are added below and dropped from the top, so the mark is never found below it."""
	top: tuple[str, ...] = ()
	"""The terminal's first lines when the mark was made. While they are its first lines still,
	none have been dropped since, and `at` is where the mark is."""
	ending: tuple[str, ...] = ()
	"""The terminal's last lines when the mark was made, the last its prompt then, which may have
	been typed on since. A place found after an unknown number of lines were dropped is the
	mark's only where these lie as far above their old place as it does above `at`."""
	size: int = 0
	"""How many lines the terminal had when the mark was made."""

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


def promptEnd(line: str, shapes=PROMPT_SHAPES) -> int | None:
	""":return: where a line's prompt ends, or None where it does not start with a prompt shape.

	:param shapes: the shapes to try: a pane's, from `Pane.shapes`, or the built-in ones.
	"""
	for shape in shapes:
		match = shape.match(line)
		if match is not None:
			return match.end()
	return None


def isCommandLine(line: str, shapes=PROMPT_SHAPES) -> bool:
	""":return: whether a line is a prompt with a command typed after it."""
	end = promptEnd(line, shapes)
	return end is not None and bool(line[end:].strip())


def shapeOf(prompt: str) -> re.Pattern | None:
	"""A prompt's shape: its text, with each path standing for any path and each part in brackets
	for any text in the same brackets.

	:param prompt: a line taken to be a prompt with nothing typed after it.
	:return: the shape, matching the prompt at the start of a line; or None where the line is empty,
		too long to be a prompt, or has no text of its own outside its paths and brackets, which would
		match the start of almost any line.
	"""
	prompt = prompt.rstrip()
	if not prompt.strip() or len(prompt) > MAX_PROMPT:
		return None
	pieces = []
	fixed = []
	position = 0
	for match in _VARYING.finditer(prompt):
		fixed.append(prompt[position : match.start()])
		pieces.append(re.escape(prompt[position : match.start()]))
		if match.group("path") is not None:
			path = match.group().rstrip(_PROMPT_ENDINGS)
			pieces.append(_ANY_PATH)
			position = match.start() + len(path)
		else:
			bracket = match.group()
			pieces.append(re.escape(bracket[0]) + f"[^{re.escape(bracket[-1])}]*" + re.escape(bracket[-1]))
			position = match.end()
	fixed.append(prompt[position:])
	pieces.append(re.escape(prompt[position:]))
	if not "".join(fixed).strip():
		return None
	return re.compile("".join(pieces) + r"(?=\s|$)")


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


def promptCommands(lines, before: int | None = None, shapes=PROMPT_SHAPES) -> list[Placed]:
	"""The commands that can be seen by their prompt alone, such as those run before the add-on was
	watching. See decision 8.

	A line that starts with a prompt shape and has a command after it counts where another prompt
	follows it, which says the command was submitted; the line being typed on does not. These are
	guesses: a quoted transcript looks the same.

	:param lines: all the terminal's lines.
	:param before: only lines above this one; all where None.
	:param shapes: the prompt shapes, from `Pane.shapes`.
	:return: each as a mark with sequence 0, its output on the next line, oldest first.
	"""
	stop = len(lines) if before is None else before
	prompts = [index for index, line in enumerate(lines) if promptEnd(line, shapes) is not None]
	size = len(withoutTrailingBlanks(lines))
	found = []
	for index, following in zip(prompts, [*prompts[1:], None]):
		if index >= stop:
			break
		if following is None and before is None:
			break
		line = lines[index]
		end = promptEnd(line, shapes)
		if end is None or not line[end:].strip():
			continue
		outputEnd = min(following, stop) if following is not None else stop
		hasOutput = any(lines[index + 1 : outputEnd])
		footer = tuple(lines[following:size]) if following is not None else ()
		mark = Mark(0, MarkKind.COMMAND, (), -1, hasOutput, footer=footer, length=outputEnd - index - 1)
		found.append(Placed(mark, index + 1, index))
	return found


def firstLineWithText(lines, start: int, end: int | None = None) -> int:
	""":return: the first line from `start` with text, before `end`; or `start` where there is none."""
	stop = len(lines) if end is None else min(end, len(lines))
	for index in range(start, stop):
		if lines[index]:
			return index
	return start


def submittedText(caretLine: str, inputLine: str | None) -> str:
	""":return: what the reader had typed on an input line when they pressed Enter, judged from the
	caret's line before the Enter and the input line once it was emptied; empty where it cannot be
	told."""
	if inputLine is None or not caretLine.startswith(inputLine):
		return ""
	return " ".join(caretLine[len(inputLine) :].split())


def showsMessage(body, typed: str) -> bool:
	""":return: whether output inserted above an input box shows the message the reader sent, which
	makes it a turn in a conversation; a menu or a list drawn there does not. See decision 8."""
	if not typed:
		return False
	return any(" ".join(line.split()).endswith(typed) for line in body)


def findFooter(lines, footer, inputAt: int, start: int) -> int:
	""":return: where a footer is first seen from `start`, judged as `outputSpan` says; the end of the
	lines where it is not seen.

	:param lines: all the terminal's lines, without the blank lines after the last with text.
	:param footer: the footer's lines.
	:param inputAt: the index in `footer` of the input line.
	:param start: the first line it may begin at.
	"""
	above = tuple(footer[:inputAt])
	for index in range(max(0, start), len(lines) - inputAt):
		if tuple(lines[index : index + inputAt]) == above and lines[index + inputAt].startswith(
			footer[inputAt],
		):
			return index
	return len(lines)


def outputSpan(lines, placed: Placed, everything: list[Placed], shapes=PROMPT_SHAPES) -> tuple[int, int]:
	"""Where a command's output is in the terminal's lines now.

	It starts at its first line with text. It ends at the next command or mark, or else where its
	footer is first seen after the lines the output had when it was marked: the footer's lines down
	to the input line as they were, and the input line as it was or with typing after it. The lines
	below the input line, such as a status line, may have changed. A footer not seen has been
	replaced, as by a question a program asks in place of its input box, and the output runs to the
	end. With no footer, a prompt line at the end, past those lines, is left out. Blank lines at the
	end are left out too; nothing else is, so a line of output that looks like a prompt is kept.

	:param lines: all the terminal's lines.
	:param placed: the command or mark, from `everything`.
	:param everything: every command and mark, from `Pane.everything`.
	:param shapes: the prompt shapes, from `Pane.shapes`.
	:return: the index of its first line and of the line after its last; equal where it has none.
	"""
	lines = withoutTrailingBlanks(lines)
	recorded = min(len(lines), placed.outputAt + placed.mark.length)
	later = next((item.promptAt for item in everything if item.promptAt > placed.promptAt), None)
	footer = placed.mark.footer
	if later is not None:
		end = later
	elif footer:
		end = findFooter(lines, footer, placed.mark.inputAt, recorded)
	else:
		end = len(lines)
		if end - 1 >= max(recorded, placed.outputAt) and promptEnd(lines[end - 1], shapes) is not None:
			end -= 1
	end = min(end, len(lines))
	start = firstLineWithText(lines, placed.outputAt, end)
	while end > start and not lines[end - 1]:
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
		self.learned: list[re.Pattern] = []
		"""The prompt shapes learned in this pane, from the Enters pressed at them."""

	@property
	def shapes(self) -> tuple[re.Pattern, ...]:
		""":return: the prompt shapes this pane counts: the built-in ones and those it learned."""
		return (*PROMPT_SHAPES, *self.learned)

	def isCommand(self, mark: Mark) -> bool:
		""":return: whether a mark is a command's: made at a prompt, or at a line whose prompt shape was
		learned after the mark was made, its context's last line being the line Enter was pressed on."""
		if mark.kind is MarkKind.COMMAND:
			return True
		return (
			mark.kind is MarkKind.INPUT
			and mark.promptOffset < 0
			and bool(mark.context)
			and isCommandLine(mark.context[-1], self.shapes)
		)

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
			end = promptEnd(enterLine, self.shapes)
			if end is not None and not enterLine[end:].strip():
				# An Enter at an empty prompt, which leaves the latest output where it was.
				self.pending = None
				self.outcome = self._outcomeBefore
				return self.outcome
			body = lines[outputAt:]
			if body and (
				promptEnd(body[-1], self.shapes) is not None
				or (end is None and self._considerPrompt(enterLine, body[-1]))
			):
				body = body[:-1]
			kind = MarkKind.COMMAND if end is not None else MarkKind.INPUT
			mark = self._makeMark(lines, outputAt, kind, -1, body, lines[outputAt + len(body) :], 0)
		else:
			inserted = len(lines) - offset - len(before)
			footer = lines[outputAt + inserted :]
			inputAt = anchor - start
			# On the first line with text, so its heading and the line moved to say something.
			first = firstLineWithText(lines, outputAt, outputAt + inserted)
			body = lines[first : outputAt + inserted]
			outputAt = first
			typed = submittedText(before[anchor], footer[inputAt] if inputAt < len(footer) else None)
			kind = MarkKind.TURN if showsMessage(body, typed) else MarkKind.INPUT
			mark = self._makeMark(lines, outputAt, kind, 0, body, footer, inputAt)
		if mark is None:
			return self._finish(Outcome.NOT_FOUND)
		self.marks.append(mark)
		del self.marks[:-MAX_MARKS]
		return self._finish(Outcome.MARKED)

	def _considerPrompt(self, enterLine: str, last: str) -> bool:
		"""Learn the reader's prompt where no shape matched the line Enter was pressed on.

		The last line once the output has settled is likely the fresh prompt. It is taken for one
		where its shape matches the start of the line Enter was pressed on, and its shape is learned
		once that has held at `CONFIRMATIONS` Enters, so a line of output, or a command typed before
		the output settled, is not learned.

		:return: whether the last line is taken for the fresh prompt.
		"""
		shape = shapeOf(last)
		if shape is None or shape.match(enterLine) is None:
			return False
		self._promptsSeen[shape.pattern] += 1
		if self._promptsSeen[shape.pattern] >= CONFIRMATIONS and all(
			known.pattern != shape.pattern for known in self.learned
		):
			self.learned.append(shape)
			del self.learned[:-LEARNED_PROMPTS]
		return True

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
		return Mark(
			self._sequence,
			kind,
			context,
			promptOffset,
			hasOutput,
			following,
			footer,
			inputAt,
			len(body),
			outputAt,
			tuple(lines[:TOP_LINES]),
			tuple(lines[-ENDING_LINES:]),
			len(lines),
		)

	def placeAll(self, lines) -> list[Placed]:
		"""Find every mark in the terminal's lines now. See decision 7.

		A mark is where its lines above and its first lines of output both match. The newest is looked
		for first, and each older one above where the newer was found, nearest it first, which tells
		apart identical commands run one after another. A mark is never found below `Mark.at`, less
		the lines a newer mark shows were dropped from the top since, so a copy printed later, such
		as a transcript quoting it, is not taken for it. Where the place is exactly there, it is
		taken, even with identical runs above, which are older, but only where it is known how
		many lines were dropped: none, by `Mark.top`, or as many as a newer mark found shows.
		Otherwise a later copy may have come to lie anywhere above, so a place is taken only where
		the terminal's ending when the mark was made lies as far up as the place does, and only
		where one place does. A mark not found is left out and the others are still looked for.

		:param lines: all the terminal's lines.
		:return: the marks found, oldest first.
		"""
		where: dict[str, list[int]] = {}
		for index, line in enumerate(lines):
			if line:
				where.setdefault(line, []).append(index)
		places: dict[tuple, list[int]] = {}
		placed: list[Placed] = []
		bound = len(lines) + 1
		dropped = 0
		isDropMeasured = False
		for mark in reversed(self.marks):
			evidence = (mark.context, mark.following)
			if evidence not in places:
				places[evidence] = self._places(mark, lines, where)
			ceiling = None if mark.at is None else mark.at - dropped
			limit = bound if ceiling is None else min(bound, ceiling + 1)
			candidates = [outputAt for outputAt in places[evidence] if outputAt < limit]
			if not candidates:
				continue
			if ceiling is not None and not (isDropMeasured or self._isUnshifted(mark, lines)):
				# Lines were dropped, and nothing says how many: a place is the mark's only where
				# the terminal's old ending moved up with it.
				candidates = [outputAt for outputAt in candidates if self._isShiftedTo(mark, lines, outputAt)]
				if len(candidates) != 1:
					continue
			elif ceiling is not None and len(candidates) > 1 and candidates[-1] != ceiling:
				continue
			outputAt = candidates[-1]
			placed.append(Placed(mark, outputAt, outputAt + mark.promptOffset))
			bound = outputAt
			if mark.at is not None:
				dropped = mark.at - outputAt
				isDropMeasured = True
		placed.reverse()
		return placed

	@staticmethod
	def _isUnshifted(mark: Mark, lines) -> bool:
		""":return: whether the terminal still starts with the lines it started with when the mark
		was made, some of them with text, so none have been dropped since."""
		return any(mark.top) and tuple(lines[: len(mark.top)]) == mark.top

	@staticmethod
	def _isShiftedTo(mark: Mark, lines, outputAt: int) -> bool:
		""":return: whether the terminal's ending when the mark was made lies as far above its old
		place as `outputAt` does above `Mark.at`, its prompt perhaps typed on since."""
		if not mark.ending or mark.at is None:
			return False
		end = mark.size - (mark.at - outputAt)
		start = end - len(mark.ending)
		if start < 0 or end > len(lines):
			return False
		*before, prompt = mark.ending
		now = lines[start:end]
		return tuple(now[:-1]) == tuple(before) and now[-1].startswith(prompt)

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
			now = lines[outputAt : outputAt + len(mark.following)]
			# A line still being written when the mark was made has grown since.
			if len(now) != len(mark.following) or not all(
				line.startswith(old) for old, line in zip(mark.following, now)
			):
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
		placed.extend(promptCommands(lines, before=limit, shapes=self.shapes))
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
			found = promptCommands(lines, shapes=self.shapes)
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
			if placed.mark.kind is MarkKind.TURN or self.isCommand(placed.mark)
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
