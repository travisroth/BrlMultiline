# BrlMultiline: the row stream a flow presents.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""Packing blocks into rows, and the window that moves over them.

A flow shows a run of content across several rows. The unit is a block (a reading unit, a
control with its label, a list item), and a block always starts on a new row and never
starts a new window. NVDA's buffer cannot express that, so blocks are rendered separately
and the rows assembled here.

Imports nothing from NVDA, so it can be unit tested alone. `flowRender` makes the
`RenderedBlock` values and `flowSources` finds the blocks.

The window is an anchor and an entry direction, not a page number, so panning is
reversible while the content is unchanged; `replaceBlocks` recovers when it is not. See
"What NVDA's buffer does not give us" and "The window is an anchor, not a page number" in
docs/design/spatial-reading-plan.md.
"""

import dataclasses
import enum
from collections.abc import Iterable, Sequence

# NVDA's "that call was cancelled": once the watchdog decides the core froze, every COM call
# on the main thread raises this. It is not a `COMError` or `OSError`, and must not be read as
# an empty cell.
try:
	from exceptions import CallCancelled
except ImportError:  # Outside NVDA, and on an NVDA old enough not to have it.

	class CallCancelled(Exception):
		"""Stand-in for NVDA's own, so this package imports where NVDA is not."""


BLANK_CELL = 0
"""The cell value of a blank cell, matching NVDA's own use of 0 for an empty cell."""

PENDING_CELL = 0xC0
"""Dots 7 and 8, the mark on a row that stands for content not fetched.

So a budget stop does not feel like the end of the document. NVDA uses the same shape for a
row cut mid word.
"""

PENDING_MARK_CELLS = 3
"""How many cells a pending or failed row spends on saying so."""

SEPARATOR_CELL = 0xC0
"""Dots 7 and 8, drawn the width of the band for a line between two groups.

The shape of `PENDING_CELL`, told apart by running all the way across.
"""

NO_POSITION = -1
"""Marks a cell that came from no position in a block: padding, a gap, a status row.

Routing into such a cell does nothing, rather than reaching the end of the block before it
as NVDA's mapping would.
"""


@dataclasses.dataclass(frozen=True)
class BlockId:
	"""A block's identity, stable across re-rendering but not across editing.

	Compared by equality and never hashed, because a bookmark is whatever the source's
	`TextInfo` produces and need not be hashable.
	"""

	generation: int
	"""The source generation this block was fetched in.

	Bumped when the document is replaced, so an old bookmark never matches a new one.
	"""

	bookmark: object
	"""Whatever the source uses to find this block's start again."""

	unit: str
	"""The reading unit it was fetched with, since the same position read by line and by
	paragraph is not the same block."""


@dataclasses.dataclass(frozen=True)
class RenderKey:
	"""Everything that changes cells without changing content.

	A change invalidates the rendering but not the block's identity, so the anchor survives.
	"""

	numCols: int
	"""Width of the band the block was rendered for."""

	table: str = ""
	"""Name of the output braille table."""

	fillRows: bool = False
	"""Whether rows were filled to the edge rather than wrapped at word boundaries."""

	markCuts: bool = False
	"""Whether a cut row spends a cell on a continuation mark."""

	settings: tuple = ()
	"""Anything else the renderer depends on: formatting configuration, cursor expansion,
	the configuration profile generation. A tuple so that adding one does not change this
	class's shape."""

	indent: int = 0
	"""How many cells of indent this block was drawn with.

	Part of the key, not the identity: the same block at two depths is wrapped differently.
	"""


@dataclasses.dataclass(frozen=True)
class RenderedBlock:
	"""One block, translated and cut into rows, with the map back to where each cell came from.

	`rows` and `positions` are the same shape. A cell in `rows[r][c]` came from
	`positions[r][c]` in the block's own content, or from `NO_POSITION` if it is padding.
	"""

	blockId: BlockId
	rows: tuple[tuple[int, ...], ...]
	"""The cells, one tuple per row. A row may be shorter than the band; it is padded when
	the window is assembled."""

	positions: tuple[tuple[int, ...], ...]
	"""For each cell, the position within the block it came from, or `NO_POSITION`."""

	renderKey: RenderKey
	rowOffset: int = 0
	"""Which row of the block `rows[0]` is.

	A long block is rendered in chunks, and rows are numbered in the whole block so the anchor
	survives a chunk changing.
	"""

	moreRows: bool = False
	"""Whether the block continues past this rendering."""

	rawText: str = ""
	"""The block's text, for logging and for tests. Not used to lay anything out."""

	gapBefore: bool = False
	"""Ask for a blank row before this block.

	Spacing is declared by the source, never produced by packing, and never on a document's
	first block.
	"""

	gapAfter: bool = False
	"""Ask for a blank row after this block."""

	isBlank: bool = False
	"""Whether this block is empty content — a blank line in a document.

	Collapsing a run of these is the source's decision. See `SourceBlock.collapsed`.
	"""

	isDecoration: bool = False
	"""Whether this block is drawn rather than read. See `SourceBlock.isDecoration`."""

	depth: int | None = None
	"""How deep this block sits in a structure, carried through from `SourceBlock.depth`.

	Here so that the band can find the depths of what it is showing without going back to
	the source, which is what the indent baseline is computed from. See `flowIndent`.
	"""

	lineCells: int = 0
	"""How many cells the whole line holds, where lines are unwrapped, and 0 otherwise.

	What stops panning across at the end of the longest line. See
	`FlowRenderer.unwrappedPage`.
	"""

	@property
	def numRows(self) -> int:
		""":return: how many rows this rendering holds, not counting its gaps."""
		return len(self.rows)

	@property
	def endRow(self) -> int:
		""":return: one past the last row of the block this rendering reaches."""
		return self.rowOffset + len(self.rows)

	def holdsRow(self, rowIndex: int) -> bool:
		""":return: whether a row of the block is in this rendering."""
		return self.rowOffset <= rowIndex < self.endRow


@dataclasses.dataclass(frozen=True)
class SourceBlock:
	"""One block as a source found it, before it has been rendered.

	The region is whatever the source built to read it with; this module never looks inside.
	"""

	blockId: BlockId
	region: object
	gapBefore: bool = False
	gapAfter: bool = False
	isBlank: bool = False
	isControl: bool = False
	"""Whether this block holds a form control the reader stops at and answers.

	Then, in `flowForms`, a blank row follows it and arriving at it shows its label above.
	"""

	isDecoration: bool = False
	"""Whether this block is something drawn between items rather than one of them.

	A menu separator, in practice. Routing on it does nothing. See `flowObjects.isDecoration`.
	"""

	isInteractive: bool = False
	"""Whether this block is being read through the focused editable object.

	Lets the controller swap in the control's region for its live caret, and back on leaving,
	without changing the block's identity.
	"""

	depth: int | None = None
	"""How deep this block sits in the structure it belongs to, or None where it has none.

	One-based, as `positionInfo["level"]` is. Prose never sets it. How it is drawn is
	`flowIndent`'s decision.
	"""

	continuesItem: bool = False
	"""Whether this block carries on an item that began in an earlier block.

	A browse mode line is at most a hundred characters by default, so one long list item is
	several blocks. Every row of the later ones is drawn as a wrapped row of the item rather than
	as its first. See `flowListDepth.continuesItem`.
	"""

	collapsed: int = 1
	"""How many blank blocks this one stands for.

	Blank lines collapse to one row while reading, not while writing. The collapsed block keeps
	the identity of the run's first member.
	"""


class ResultKind(enum.Enum):
	"""What came back from asking a source for a block."""

	BLOCK = "block"
	"""Here it is."""

	END_OF_STREAM = "endOfStream"
	"""There is genuinely no more content this way."""

	DEFERRED = "deferred"
	"""The budget stopped us. More exists, and the resume token says where to carry on."""

	ERROR = "error"
	"""The source failed. Logged, shown as a status row, and not retried in a loop."""


@dataclasses.dataclass(frozen=True)
class FetchResult:
	"""A source's answer, which is not always a block.

	Running out of budget must not look like running out of document.
	"""

	kind: ResultKind
	block: SourceBlock | None = None
	resume: object = None
	"""Where to carry on from, for a deferred result."""

	message: str = ""
	"""Why, for an error, and which end was found for an end of stream.

	Carried for an end of stream too, since a walk can conclude it has finished in several
	ways and each is a different fault.
	"""

	displaced: bool = False
	"""For an error: the block is not where it was read from, because the document moved.

	About all the blocks, since a change earlier in the page moves every offset after it. See
	`FlowController._readAgainWhereTheDocumentMoved`.
	"""

	@classmethod
	def found(cls, block: SourceBlock) -> "FetchResult":
		""":return: a result carrying a block."""
		return cls(kind=ResultKind.BLOCK, block=block)

	@classmethod
	def endOfStream(cls, why: str = "") -> "FetchResult":
		""":return: a result saying there is no more this way.

		:param why: which of the ways of concluding that was taken. See `message`.
		"""
		return cls(kind=ResultKind.END_OF_STREAM, message=why)

	@classmethod
	def deferred(cls, resume: object = None) -> "FetchResult":
		""":return: a result saying the budget ran out."""
		return cls(kind=ResultKind.DEFERRED, resume=resume)

	@classmethod
	def failed(cls, message: str) -> "FetchResult":
		""":return: a result saying the source could not answer."""
		return cls(kind=ResultKind.ERROR, message=message)

	@classmethod
	def moved(cls, message: str) -> "FetchResult":
		""":return: a result saying the document moved under the block. See `displaced`."""
		return cls(kind=ResultKind.ERROR, message=message, displaced=True)

	@property
	def edgeState(self) -> "EdgeState":
		""":return: what this answer says about the edge it was fetched at."""
		return _EDGE_STATE_FOR_RESULT[self.kind]


class RowKind(enum.Enum):
	"""What a row of the stream is."""

	CONTENT = "content"
	"""A row of a block."""

	GAP = "gap"
	"""A blank row a block asked for, before or after itself."""

	BLANK = "blank"
	"""Past the end of the stream. There is genuinely no more content this way."""

	PENDING = "pending"
	"""There is more content, and it has not been fetched.

	Distinct from BLANK on purpose. A budget stop that rendered as blank rows would tell
	the reader, spatially and wrongly, that the document had ended.
	"""


class EdgeState(enum.Enum):
	"""What is known about the stream beyond one end of the cached blocks."""

	OPEN = "open"
	"""There is, or may be, more; it has not been asked for yet."""

	END = "end"
	"""The source said there is no more this way."""

	DEFERRED = "deferred"
	"""The source ran out of budget. More exists and can be resumed."""

	ERROR = "error"
	"""The source failed. Not retried in a loop."""


_EDGE_STATE_FOR_RESULT = {
	ResultKind.BLOCK: EdgeState.OPEN,
	ResultKind.END_OF_STREAM: EdgeState.END,
	ResultKind.DEFERRED: EdgeState.DEFERRED,
	ResultKind.ERROR: EdgeState.ERROR,
}
"""What each kind of answer says about the end of the stream it was fetched at."""


class Edge(enum.Enum):
	"""Which end of the stream something concerns."""

	BEFORE = "before"
	AFTER = "after"


class Entry(enum.Enum):
	"""Which edge of the window the anchor names."""

	TOP = "top"
	BOTTOM = "bottom"


@dataclasses.dataclass(frozen=True)
class StreamRow:
	"""One row of the stream, or of the window drawn from it."""

	kind: RowKind
	blockId: BlockId | None = None
	rowIndex: int = 0
	"""Which row of its block this is, for a CONTENT row."""


@dataclasses.dataclass(frozen=True)
class Anchor:
	"""Where the window is, and which of its edges is held fixed."""

	blockId: BlockId
	rowIndex: int
	entry: Entry


def findByIdentityFirst(keys: Sequence, key) -> "int | None":
	"""Where a key is among others, asking whether it is the same object before whether it is equal.

	Comparing two UIA bookmarks is a call into another process, and the same object is nearly
	always what is asked for, so identity is tried first. Equality still answers for a block
	read again.

	:param keys: the keys to look among, in order.
	:param key: the key to find.
	:return: the index of the first match, or None.
	"""
	for index, candidate in enumerate(keys):
		if candidate is key:
			return index
	for index, candidate in enumerate(keys):
		if candidate == key:
			return index
	return None


def isSameBlock(first, second) -> bool:
	""":return: whether two block ids name the same block, by identity first. See
	`findByIdentityFirst`.

	Never raises: False when the comparison fails, as it does once the document has gone, such
	as a closed terminal tab, or when NVDA cancels the call. For drawing and for yes or no
	questions about the window, where an id that cannot be compared names nothing to draw.
	Reading and moving compare directly, so a cancelled call stops them.
	"""
	if first is second:
		return True
	try:
		return bool(first == second)
	except Exception:
		return False


class ByIdentity:
	"""A small store keyed by things that compare but cannot be hashed.

	NVDA's `textInfos.offsets.Offsets` is an unhashable dataclass, so lookup is a linear scan,
	affordable because `FlowWindow.trim` keeps a flow to a couple of dozen blocks.
	"""

	def __init__(self) -> None:
		self._items: list[list] = []

	def _indexOf(self, key) -> "int | None":
		return findByIdentityFirst([item[0] for item in self._items], key)

	def get(self, key, default=None):
		""":return: the value stored under a key, or `default`."""
		index = self._indexOf(key)
		return default if index is None else self._items[index][1]

	def set(self, key, value) -> None:
		"""Store a value under a key, replacing any value already there."""
		index = self._indexOf(key)
		if index is None:
			self._items.append([key, value])
		else:
			self._items[index][1] = value

	def pop(self, key, default=None):
		""":return: the value stored under a key, removing it."""
		index = self._indexOf(key)
		if index is None:
			return default
		return self._items.pop(index)[1]

	def clear(self) -> None:
		"""Forget everything."""
		self._items.clear()

	def values(self) -> list:
		""":return: the values, in the order they were first stored."""
		return [item[1] for item in self._items]

	def __contains__(self, key) -> bool:
		return any(item[0] == key for item in self._items)

	def __len__(self) -> int:
		return len(self._items)


class ContentNeeded(Exception):
	"""Raised when an operation needs rows the cache does not have.

	The controller fetches more and tries again, so nothing is read ahead of need.
	"""

	def __init__(self, edge: Edge, rows: int) -> None:
		"""
		:param edge: which end more content is needed at.
		:param rows: how many rows short the window is at that end.
		"""
		super().__init__(f"{rows} more rows needed {edge.value} the cached blocks")
		self.edge = edge
		self.rows = rows


class FlowWindow:
	"""A run of blocks, and the window of rows shown from them.

	The blocks held are a contiguous run of the source's content in reading order, with a
	margin either side of what the window shows. The window itself is an anchor and an
	entry direction; every operation either moves the anchor or reports that it cannot
	without more content.
	"""

	def __init__(self, numRows: int) -> None:
		"""
		:param numRows: how many rows the band shows at once.
		:raises ValueError: if `numRows` is not positive.
		"""
		if numRows < 1:
			raise ValueError(f"A flow needs at least one row, got {numRows}")
		self.numRows = numRows
		self.blocks: list[RenderedBlock] = []
		"""The cached blocks, in reading order."""

		self.anchor: Anchor | None = None
		self.edges: dict[Edge, EdgeState] = {Edge.BEFORE: EdgeState.OPEN, Edge.AFTER: EdgeState.OPEN}
		self.stopAt: BlockId | None = None
		"""A block shown elsewhere, whose rows and every row after it are blank, or None. Set
		while the band ends above the caret's line; see `FlowController._endAboveTheCaret`."""

	# Cache maintenance.

	def setEdge(self, edge: Edge, state: EdgeState) -> None:
		"""Record what the source said about one end of the stream."""
		self.edges[edge] = state

	def blockIndex(self, blockId: BlockId) -> int:
		"""
		:param blockId: the block to find.
		:return: its index among the cached blocks.
		:raises LookupError: if it is not cached.
		"""
		index = findByIdentityFirst([block.blockId for block in self.blocks], blockId)
		if index is None:
			raise LookupError(f"No cached block {blockId}")
		return index

	def hasBlock(self, blockId: BlockId) -> bool:
		""":return: whether this block is cached."""
		try:
			self.blockIndex(blockId)
		except LookupError:
			return False
		return True

	def appendBlock(self, block: RenderedBlock) -> None:
		"""Add a block after the ones cached, and reopen that edge."""
		self.blocks.append(block)
		self.edges[Edge.AFTER] = EdgeState.OPEN

	def prependBlock(self, block: RenderedBlock) -> None:
		"""Add a block before the ones cached, and reopen that edge."""
		self.blocks.insert(0, block)
		self.edges[Edge.BEFORE] = EdgeState.OPEN

	def replaceBlock(self, block: RenderedBlock) -> None:
		"""Swap a cached block for a freshly rendered one of the same identity.

		For the cursor's block, the one re-read on the core cycle.

		:param block: the new rendering.
		:raises LookupError: if no block of that identity is cached.
		"""
		index = self.blockIndex(block.blockId)
		self.blocks[index] = block
		self._clampAnchor()

	def replaceBlocks(self, blocks: Iterable[RenderedBlock]) -> bool:
		"""Replace every cached block, recovering the anchor against what survived.

		Recovery, in order:

		1. The anchored block is still there: keep it, clamping the row index.
		2. It is gone: take its surviving successor for a top anchor and its predecessor
			for a bottom anchor, so the window keeps growing the way the reader was going.
		3. Nothing survives: report failure, so the caller re-enters at the live cursor
			rather than silently choosing some other block.

		:param blocks: the new blocks, in reading order.
		:return: whether the anchor survived. False means the caller must re-enter.
		"""
		previous = [block.blockId for block in self.blocks]
		self.blocks = list(blocks)
		if self.anchor is None:
			return False
		if self.hasBlock(self.anchor.blockId):
			self._clampAnchor()
			return True
		return self._recoverAnchor(previous)

	def trim(self, marginRows: int) -> None:
		"""Drop cached blocks further than `marginRows` from the window.

		:param marginRows: how many rows outside the window to keep.
		"""
		if self.anchor is None:
			return
		rows = self.streamRows()
		try:
			start, end = self._bounds(rows)
		except LookupError:
			return
		keepStart = max(0, start - marginRows)
		keepEnd = min(len(rows), end + marginRows)
		indices = {self._blockIndexOfRow(rows, position) for position in range(keepStart, keepEnd)}
		indices.discard(None)
		if not indices:
			return
		first, last = min(indices), max(indices)
		# Anything dropped means the stream continues past what is now held, whatever the
		# source last said about its ends.
		if first > 0:
			self.edges[Edge.BEFORE] = EdgeState.OPEN
		if last < len(self.blocks) - 1:
			self.edges[Edge.AFTER] = EdgeState.OPEN
		# Sliced rather than filtered, so the cache stays one contiguous run.
		self.blocks = self.blocks[first : last + 1]

	# The stream.

	def streamRows(self) -> list[StreamRow]:
		"""Pack the cached blocks into rows.

		A block starts on a new row. Gaps are the blocks' declared spacing.

		:return: one entry per row of the cached run, in reading order.
		"""
		rows: list[StreamRow] = []
		for block in self.blocks:
			if block.gapBefore:
				rows.append(StreamRow(kind=RowKind.GAP, blockId=block.blockId, rowIndex=-1))
			for index in range(block.numRows):
				rows.append(
					StreamRow(kind=RowKind.CONTENT, blockId=block.blockId, rowIndex=block.rowOffset + index),
				)
			if block.gapAfter:
				rows.append(StreamRow(kind=RowKind.GAP, blockId=block.blockId, rowIndex=block.numRows))
		return rows

	def _blockIndexOfRow(self, rows: Sequence[StreamRow], position: int) -> int | None:
		""":return: the index among cached blocks of the block owning a stream row."""
		row = rows[position]
		if row.blockId is None:
			return None
		try:
			return self.blockIndex(row.blockId)
		except LookupError:
			return None

	def _anchorPosition(self, rows: Sequence[StreamRow]) -> int:
		"""
		:return: the index in `rows` of the row the anchor names.
		:raises LookupError: if the anchor is unset or its row is not in the stream.
		"""
		if self.anchor is None:
			raise LookupError("The flow has no anchor")
		anchorId = self.anchor.blockId
		# By identity first, which is nearly always the answer. See `findByIdentityFirst`.
		for position, row in enumerate(rows):
			if (
				row.kind is RowKind.CONTENT
				and row.blockId is anchorId
				and row.rowIndex == self.anchor.rowIndex
			):
				return position
		for position, row in enumerate(rows):
			if (
				row.kind is RowKind.CONTENT
				and row.rowIndex == self.anchor.rowIndex
				and row.blockId == anchorId
			):
				return position
		raise LookupError(f"Anchor row {self.anchor.rowIndex} of {self.anchor.blockId} is not in the stream")

	def _bounds(self, rows: Sequence[StreamRow]) -> tuple[int, int]:
		"""Work out which stream rows the window covers.

		May run past either end of `rows`. Only the start is clamped, and only when the source
		says nothing is above, since blank rows above content are never right.

		:return: start and end positions in `rows`, end exclusive.
		"""
		position = self._anchorPosition(rows)
		if self.anchor is not None and self.anchor.entry is Entry.BOTTOM:
			end = position + 1
			start = end - self.numRows
		else:
			start = position
			end = start + self.numRows
		if start < 0 and self.edges[Edge.BEFORE] is EdgeState.END:
			shift = -start
			start += shift
			end += shift
		return start, end

	def shortfall(self, edge: Edge) -> int:
		"""How many rows the window is missing at one end.

		:param edge: which end to measure.
		:return: the number of rows that would have to be fetched to fill the window there.
			Zero if the window is full at that end, or if the source has said the stream
			ends there.
		"""
		rows = self.streamRows()
		try:
			start, end = self._bounds(rows)
		except LookupError:
			return 0
		if edge is Edge.BEFORE:
			missing = -start
		else:
			missing = end - len(rows)
		if missing <= 0 or self.edges[edge] is EdgeState.END:
			return 0
		return missing

	def rowsAbove(self) -> int:
		"""How many stream rows sit above the top row of the window.

		For context above, such as a control's label, which `shortfall` cannot answer.

		:return: the number of cached rows above the window, zero if it starts at the top of
			what has been read.
		"""
		rows = self.streamRows()
		try:
			start, _end = self._bounds(rows)
		except LookupError:
			return 0
		return max(0, start)

	def rowsBelow(self) -> int:
		"""How many stream rows sit below the bottom row of the window.

		The mirror of `rowsAbove`.

		:return: the number of cached rows below the window, zero when its bottom row is the
			last one read.
		"""
		rows = self.streamRows()
		try:
			_start, end = self._bounds(rows)
		except LookupError:
			return 0
		return max(0, len(rows) - end)

	def visibleRows(self) -> list[StreamRow]:
		"""The rows the display should show.

		Always `numRows` long. Rows past the end of the stream are BLANK where the source
		said the stream ends and PENDING where it did not, so that running out of budget
		never reads as running out of document.

		:return: the window's rows, top first.
		:raises LookupError: if the flow has no usable anchor.
		"""
		rows = self.streamRows()
		start, end = self._bounds(rows)
		visible: list[StreamRow] = []
		for position in range(start, end):
			if 0 <= position < len(rows):
				visible.append(rows[position])
				continue
			edge = Edge.BEFORE if position < 0 else Edge.AFTER
			kind = RowKind.BLANK if self.edges[edge] is EdgeState.END else RowKind.PENDING
			visible.append(StreamRow(kind=kind))
		stop = self._stopRow(visible)
		if stop is not None:
			visible[stop:] = [StreamRow(kind=RowKind.BLANK)] * (len(visible) - stop)
		return visible

	def _stopRow(self, visible: Sequence[StreamRow]) -> int | None:
		""":return: the index of the first row of the `stopAt` block among `visible`, or None.

		None too when the ids cannot be compared; see `isSameBlock`.
		"""
		if self.stopAt is None:
			return None
		content = [(index, row.blockId) for index, row in enumerate(visible) if row.kind is RowKind.CONTENT]
		for index, blockId in content:
			if blockId is self.stopAt:
				return index
		return next((index for index, blockId in content if isSameBlock(blockId, self.stopAt)), None)

	# Where the window is.

	def isVisible(self, blockId: BlockId, rowIndex: int | None = None) -> bool:
		"""Whether a block, or one row of it, is on the display.

		Asked first when the cursor moves: if yes, the window does not move.

		:param blockId: the block to look for.
		:param rowIndex: a particular row of it, or None for any part of it.
		:return: whether it is within the window.
		"""
		try:
			visible = self.visibleRows()
		except LookupError:
			return False
		for row in visible:
			if row.kind is not RowKind.CONTENT or not isSameBlock(row.blockId, blockId):
				continue
			if rowIndex is None or row.rowIndex == rowIndex:
				return True
		return False

	def topBlockId(self) -> BlockId | None:
		"""The block owning the topmost content row.

		Where the cursor goes after a pan.

		:return: the block, or None if the window holds no content.
		"""
		try:
			visible = self.visibleRows()
		except LookupError:
			return None
		for row in visible:
			if row.kind is RowKind.CONTENT:
				return row.blockId
		return None

	def bottomBlockId(self) -> BlockId | None:
		""":return: the block owning the lowest content row, or None."""
		try:
			visible = self.visibleRows()
		except LookupError:
			return None
		for row in reversed(visible):
			if row.kind is RowKind.CONTENT:
				return row.blockId
		return None

	# Moving.

	def enterAt(self, blockId: BlockId, rowIndex: int = 0, contextRows: int = 0) -> None:
		"""Place the window afresh, with the given row at the top.

		Used on arrival: a focus change, a jump, or a recovery that found nothing to hold
		on to.

		:param blockId: the block to enter at.
		:param rowIndex: which of its rows to put at the top.
		:param contextRows: how many rows of what precedes it to show above instead. A
			plain document asks for none, so the block sits at the top and the display
			fills downward; a control asks for enough to show its label.
		:raises LookupError: if the block is not cached.
		"""
		self.blockIndex(blockId)
		self.anchor = Anchor(blockId=blockId, rowIndex=rowIndex, entry=Entry.TOP)
		self._clampAnchor()
		if contextRows <= 0:
			return
		rows = self.streamRows()
		position = self._anchorPosition(rows) - contextRows
		if position < 0:
			return
		row = rows[position]
		if row.kind is RowKind.CONTENT and row.blockId is not None:
			self.anchor = Anchor(blockId=row.blockId, rowIndex=row.rowIndex, entry=Entry.TOP)

	def panForward(self) -> bool:
		"""Move the window on by a whole display.

		The row after the current bottom row becomes the new top row.

		:return: whether the window moved. False means the stream has ended below.
		:raises ContentNeeded: if the rows to move onto have not been fetched.
		"""
		rows = self.streamRows()
		_, end = self._bounds(rows)
		position = self._nextContent(rows, end, forward=True)
		if position is None:
			if self.edges[Edge.AFTER] is EdgeState.END:
				return False
			raise ContentNeeded(Edge.AFTER, max(1, end - len(rows) + 1))
		return self._anchorTo(rows[position], Entry.TOP)

	def panBack(self) -> bool:
		"""Move the window back by a whole display.

		The row before the current top row becomes the new bottom row, the inverse of
		`panForward`.

		:return: whether the window moved. False means the stream has ended above.
		:raises ContentNeeded: if the rows to move onto have not been fetched.
		"""
		rows = self.streamRows()
		start, _ = self._bounds(rows)
		position = self._nextContent(rows, start - 1, forward=False)
		if position is None:
			if self.edges[Edge.BEFORE] is EdgeState.END:
				return False
			raise ContentNeeded(Edge.BEFORE, max(1, 1 - start))
		return self._anchorTo(rows[position], Entry.BOTTOM)

	def ensureVisible(
		self,
		blockId: BlockId,
		rowIndex: int = 0,
		forward: bool = True,
		fullDisplay: bool = False,
	) -> bool:
		"""Bring a row onto the display by the smallest movement that does so.

		Already there, nothing moves; otherwise it comes on at the nearer edge. With
		`fullDisplay` it comes on at the far edge, so what lies beyond it fills the display.

		:param blockId: the block to show.
		:param rowIndex: which of its rows must be visible.
		:param forward: the direction the reader is moving. A tiebreak only, for a row the
			stream cannot place.
		:param fullDisplay: whether to fill the display beyond the row rather than move by
			the least. See `bmConfig.shouldScrollCaretByDisplay`.
		:return: whether the window moved.
		:raises LookupError: if the block is not cached.
		"""
		self.blockIndex(blockId)
		if self.isVisible(blockId, rowIndex):
			return False
		entry = self._entryFor(blockId, rowIndex, forward)
		if fullDisplay:
			entry = Entry.BOTTOM if entry is Entry.TOP else Entry.TOP
		self.anchor = Anchor(blockId=blockId, rowIndex=rowIndex, entry=entry)
		self._clampAnchor()
		return True

	def _entryFor(self, blockId: BlockId, rowIndex: int, forward: bool) -> Entry:
		"""Which edge of the display to bring a row on at.

		Answered from where the row is in the stream, not from the direction a caller guesses.

		:param blockId: the block being shown.
		:param rowIndex: which of its rows must be visible.
		:param forward: the direction the reader is moving, used only when the row cannot
			be found in the stream at all.
		:return: the edge to anchor at.
		"""
		guess = Entry.BOTTOM if forward else Entry.TOP
		rows = self.streamRows()
		try:
			position = self._positionOfRow(rows, blockId, rowIndex)
			start, end = self._bounds(rows)
		except LookupError:
			return guess
		if position < start:
			return Entry.TOP
		if position >= end:
			return Entry.BOTTOM
		# Neither before the window nor after it, and `isVisible` has already said it is not
		# on it: a gap row, or a row the two accounts of the window disagree about. Nothing
		# has been established, so the caller's guess stands.
		return guess

	def _positionOfRow(self, rows: Sequence[StreamRow], blockId: BlockId, rowIndex: int) -> int:
		"""Where one row of one block sits in the stream.

		:param rows: the stream, from `streamRows`.
		:param blockId: the block wanted.
		:param rowIndex: which of its rows, counted within the whole block. A block held as
			chunks may not be holding that row, so its first row answers instead: which side
			of the window the block is on is the same either way.
		:return: the position in `rows`.
		:raises LookupError: if the block has no content row in the stream.
		"""
		first = None
		for position, row in enumerate(rows):
			if row.kind is not RowKind.CONTENT or row.blockId != blockId:
				continue
			if row.rowIndex == rowIndex:
				return position
			if first is None:
				first = position
		if first is None:
			raise LookupError(f"Row {rowIndex} of {blockId} is not in the stream")
		return first

	def stepBlock(self, forward: bool, fromBlockId: BlockId | None = None) -> BlockId | None:
		"""The block one step from the one the cursor is in, for the line commands.

		NVDA's line commands act on `regions[-1]`, which in a flow is the bottom block, so a
		flow routes them by identity instead.

		:param forward: True for the next block, False for the previous.
		:param fromBlockId: the block to step from. Defaults to the anchored one, which is
			the top of the window and is only the right answer when the cursor happens to
			be there — so a caller that knows where the cursor is should say.
		:return: the neighbouring block's identity, or None if it is not cached.
		"""
		if fromBlockId is None:
			fromBlockId = self.anchor.blockId if self.anchor is not None else None
		if fromBlockId is None:
			return None
		try:
			index = self.blockIndex(fromBlockId)
		except LookupError:
			return None
		index += 1 if forward else -1
		if not 0 <= index < len(self.blocks):
			return None
		return self.blocks[index].blockId

	def _nextContent(self, rows: Sequence[StreamRow], position: int, forward: bool) -> int | None:
		"""Find the nearest row that can hold an anchor.

		A gap is not one; anchoring to it would let a pan report moving while showing the same
		thing.

		:param rows: the stream.
		:param position: where to start looking.
		:param forward: which way to look.
		:return: the position of the nearest content row, or None if there is none that way.
		"""
		step = 1 if forward else -1
		while 0 <= position < len(rows):
			if rows[position].kind is RowKind.CONTENT:
				return position
			position += step
		return None

	def _anchorTo(self, row: StreamRow, entry: Entry) -> bool:
		"""Anchor the window to a stream row, skipping rows that cannot hold an anchor.

		See `_nextContent`.

		:return: whether an anchor was set.
		"""
		if row.kind is RowKind.CONTENT and row.blockId is not None:
			self.anchor = Anchor(blockId=row.blockId, rowIndex=row.rowIndex, entry=entry)
			return True
		if row.blockId is None:
			return False
		block = self.blocks[self.blockIndex(row.blockId)]
		rowIndex = block.rowOffset if entry is Entry.TOP else block.endRow - 1
		self.anchor = Anchor(blockId=row.blockId, rowIndex=rowIndex, entry=entry)
		return True

	def _clampAnchor(self) -> None:
		"""Pull the anchor's row index back inside its block, after a re-render shrank it."""
		if self.anchor is None:
			return
		try:
			block = self.blocks[self.blockIndex(self.anchor.blockId)]
		except LookupError:
			return
		last = max(block.rowOffset, block.endRow - 1)
		if self.anchor.rowIndex > last:
			self.anchor = dataclasses.replace(self.anchor, rowIndex=last)
		elif self.anchor.rowIndex < block.rowOffset:
			self.anchor = dataclasses.replace(self.anchor, rowIndex=block.rowOffset)

	def _recoverAnchor(self, previous: Sequence[BlockId]) -> bool:
		"""Find something to hold on to after the anchored block went away.

		:param previous: the block identities in the order they were in before.
		:return: whether a new anchor was found.
		"""
		if self.anchor is None:
			return False
		try:
			was = list(previous).index(self.anchor.blockId)
		except ValueError:
			return False
		forward = self.anchor.entry is Entry.TOP
		candidates = previous[was + 1 :] if forward else list(reversed(previous[:was]))
		for blockId in candidates:
			if not self.hasBlock(blockId):
				continue
			block = self.blocks[self.blockIndex(blockId)]
			rowIndex = block.rowOffset if forward else max(block.rowOffset, block.endRow - 1)
			self.anchor = Anchor(blockId=blockId, rowIndex=rowIndex, entry=self.anchor.entry)
			return True
		return False

	def __repr__(self) -> str:
		return f"<FlowWindow {self.numRows} rows, {len(self.blocks)} blocks, anchor {self.anchor}>"


def assembleCells(window: FlowWindow, numCols: int) -> list[int]:
	"""Lay the window's rows out as one flat list of cells, as the hardware wants them.

	Each row is padded to the full width, so the next block starts on the next row.

	:param window: the window to draw.
	:param numCols: the width of the band.
	:return: `window.numRows * numCols` cells, row major.
	"""
	cells: list[int] = []
	for row in window.visibleRows():
		cells.extend(_rowCells(window, row, numCols))
	return cells


def cellSource(
	window: FlowWindow,
	numCols: int,
	position: int,
	rows: "Sequence[StreamRow] | None" = None,
) -> tuple[BlockId, int] | None:
	"""Work out what a cell of the window came from, for cursor routing.

	:param window: the window that was drawn.
	:param numCols: the width of the band.
	:param position: a flat row major position within the window.
	:return: the block and the position within it, or None if the cell is padding, a gap,
		a blank or a status marker. Routing into any of those must do nothing.
	:param rows: the window's visible rows, for a caller asking of every cell in turn, so
		they are worked out once.
	"""
	if rows is None:
		rows = window.visibleRows()
	rowIndex, col = divmod(position, numCols)
	if not 0 <= rowIndex < len(rows):
		return None
	row = rows[rowIndex]
	if row.kind is not RowKind.CONTENT or row.blockId is None:
		return None
	block = window.blocks[window.blockIndex(row.blockId)]
	if not block.holdsRow(row.rowIndex):
		return None
	positions = block.positions[row.rowIndex - block.rowOffset]
	if col >= len(positions):
		return None
	where = positions[col]
	if where == NO_POSITION:
		return None
	return row.blockId, where


def _rowCells(window: FlowWindow, row: StreamRow, numCols: int) -> list[int]:
	""":return: one row's worth of cells, padded to the full width."""
	if _isDecorationRow(window, row):
		return [SEPARATOR_CELL] * numCols
	if row.kind is RowKind.CONTENT and row.blockId is not None:
		try:
			block = window.blocks[window.blockIndex(row.blockId)]
		except LookupError:
			return [BLANK_CELL] * numCols
		if not block.holdsRow(row.rowIndex):
			return [BLANK_CELL] * numCols
		cells = list(block.rows[row.rowIndex - block.rowOffset])[:numCols]
		return cells + [BLANK_CELL] * (numCols - len(cells))
	if row.kind is RowKind.PENDING:
		marks = min(PENDING_MARK_CELLS, numCols)
		return [PENDING_CELL] * marks + [BLANK_CELL] * (numCols - marks)
	return [BLANK_CELL] * numCols


def _isDecorationRow(window: FlowWindow, row: StreamRow) -> bool:
	""":return: whether a row belongs to a block that is drawn rather than read."""
	if row.kind is not RowKind.CONTENT or row.blockId is None:
		return False
	try:
		return bool(window.blocks[window.blockIndex(row.blockId)].isDecoration)
	except LookupError:
		return False
