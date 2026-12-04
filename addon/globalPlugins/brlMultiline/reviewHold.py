# BrlMultiline: holding the reader's place in a terminal while they review its output.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""Holding the reader's place in a terminal against output while they review it.

A terminal moves its caret for every line of output, and NVDA answers each caret move by taking an
automatic tether back to focus and, with "review cursor follows system caret" on, by moving the
review cursor to the caret. So a reader reviewing output loses their place once a line. The hold
stops both while the reader is reading:

1. A review move the reader makes in a terminal under a review tether starts it: a review
   command, a pan, a routing press. `noteReaderReviewMove` hears these from `handleReviewMove`.
   Whether the flow band, the terminal's layout or NVDA's own line shows the terminal makes no
   difference, so a one row display has the hold too.
2. While it holds, `patches` keeps a caret move in the held terminal from changing the tether or
   moving the review cursor. See `isHolding`.
3. Any gesture that is not reading ends it, so typing, or any other command, gives NVDA its caret
   back. `keepsTheHold` says which are reading. A change of tether to focus ends it too. Where the
   terminal's layout shows the input line apart from the band, or the reader tethered braille to
   review themselves, typing keeps it, and Enter ends it; see `keepsTheHoldWhileTyping`.

The hold is a braille one: under a focus tether NVDA's own behaviour stands, and with braille
off or showing speech it neither starts nor holds; see `isBrailleInUse`.

See docs/design/review-flow-plan.md, decision 8.
"""

from logHandler import log

import api
import wx

from . import bmConfig, flowCursor, terminalMarks

READING_PREFIXES = ("review_", "navigatorObject_", "scroll", "flowPanLines")
"""What a reading command's script is named, without `script_`: NVDA's review and object navigation
commands, and the add-on's own segment scrolling and line panning."""

READING_BRAILLE = frozenset(
	{
		"braille_scrollBack",
		"braille_scrollForward",
		"braille_routeTo",
		"braille_previousLine",
		"braille_nextLine",
		"braille_reportFormatting",
		"braille_toggleTether",
	},
)
"""NVDA's braille commands that read the display. The rest of its braille commands are typing on a
braille keyboard, settings, or `braille_toFocus`, which takes the reader back to the caret. A
change of tether to focus ends the hold by itself."""

TYPING_PREFIXES = ("caret_", "braille_dots", "braille_eraseLastCell", "braille_translate", "braille_toggle")
"""What a typing command's script is named, without `script_`: NVDA's editing keys in a terminal,
and typing on a braille keyboard with its modifier toggles. Reading commands are tested first, so
`braille_toggleTether` is reading."""

TYPING_SCRIPTS = frozenset({"flush_queuedChars"})
"""NVDA's command for the keys a terminal sends on at once, such as Tab and Control+C. Enter has it
too, and is a submission, which ends the hold."""

_held = None
"""The terminal whose review position is held, or None."""

_outputWhileHeld: set = set()
"""The panes, by key, where output has arrived while the hold held the reader's place."""


def isHolding(obj) -> bool:
	""":return: whether the hold is on, over this object. Braille turned off or set to show speech
	ends it, since the tether it keeps is then NVDA's to ignore."""
	held = _held
	if held is None or obj is None:
		return False
	if not isBrailleInUse():
		end()
		return False
	if obj is held:
		return True
	try:
		return bool(obj == held)
	except Exception:
		return False


def held():
	""":return: the terminal being held, or None."""
	return _held


def end() -> None:
	"""End the hold, giving NVDA its caret back, and forget the output that arrived during it."""
	global _held
	if _held is not None:
		log.debug("BrlMultiline: the review hold ends")
	_held = None
	forgetOutput()


def forgetOutput() -> None:
	"""Forget the output that arrived in every pane while held."""
	_outputWhileHeld.clear()


def noteOutput(obj, key) -> None:
	"""Output arrived in a pane: remember it where the hold is holding the reader's place there.

	:param key: the pane's key, from `terminalReading.paneKey`.
	"""
	if isHolding(obj):
		_outputWhileHeld.add(key)


def hasOutputBelow(obj, key) -> bool:
	""":return: whether output has arrived in a pane since the hold began holding the reader's place
	there. Forgotten once the hold has ended."""
	if not isHolding(obj):
		_outputWhileHeld.discard(key)
		return False
	return key in _outputWhileHeld


def noteReaderReviewMove(handler) -> None:
	"""Answer a review move the reader made, holding their place if it is in a terminal.

	A move anywhere else, or one that left braille tethered to focus, ends the hold.

	:param handler: NVDA's braille handler, after it has answered the move.
	"""
	global _held
	if not isBrailleInUse(handler):
		end()
		return
	obj = flowCursor.reviewObject() if flowCursor.isReviewing(handler) else None
	if obj is not None and isTerminal(obj):
		if _held is not None and not isHolding(obj):
			end()
		if _held is None:
			log.debug("BrlMultiline: holding the review position against output")
		_held = obj
	else:
		end()


def isBrailleInUse(handler=None) -> bool:
	""":return: whether braille follows the cursors: on, and not showing speech. NVDA's own
	`handleReviewMove` returns at once otherwise, yet the tether it leaves set still reads as
	review, so the hold asks this rather than the tether alone.

	:param handler: NVDA's braille handler, or None for `braille.handler`.
	"""
	if handler is None:
		import braille

		handler = getattr(braille, "handler", None)
	if handler is not None and not getattr(handler, "enabled", True):
		return False
	return not bmConfig.isSpeechOutputMode()


def isTerminal(obj) -> bool:
	""":return: whether an object is a terminal, by NVDA's `Terminal` behaviour or the terminal role.

	The role, for Windows Terminal read by its notifications, whose overlay class does not have
	the behaviour.
	"""
	try:
		from NVDAObjects.behaviors import Terminal

		if isinstance(obj, Terminal):
			return True
	except ImportError:
		pass
	try:
		import controlTypes

		return getattr(obj, "role", None) == controlTypes.Role.TERMINAL
	except Exception:
		return False


def _isTerminalLayoutUp() -> bool:
	""":return: whether the app layout up is the terminal's."""
	from . import terminalLayout

	return terminalLayout.layoutHost() is not None


def scriptName(gesture) -> str | None:
	""":return: the name of a gesture's command without `script_`, "" where it has none, or None
	where it cannot be found."""
	try:
		script = gesture.script
	except Exception:
		log.debugWarning("BrlMultiline: could not find a gesture's command", exc_info=True)
		return None
	name = getattr(script, "__name__", "") if script is not None else ""
	return name.removeprefix("script_")


def keepsTheHold(gesture) -> bool:
	"""Whether a gesture is the reader reading, which keeps the hold on.

	:param gesture: the gesture NVDA is about to execute.
	:return: whether its command is a reading command, or it is a modifier key held down, which
		has no command until the rest of the chord arrives. Any other gesture with no command,
		such as typing, is not.
	"""
	if getattr(gesture, "isModifier", False):
		return True
	name = scriptName(gesture)
	return bool(name) and (name in READING_BRAILLE or name.startswith(READING_PREFIXES))


def keepsTheHoldWhileTyping(gesture) -> bool:
	"""Whether a gesture is typing a command where the hold stays on for it, in the terminal held,
	the focus: where the terminal's layout is up, showing the input line in a row of its own, or
	where the reader tethered braille to review themselves rather than NVDA doing it automatically.
	The reader can then read output while typing, such as a path to type back in. Enter ends the
	hold, so the new command's output is followed. See docs/design/terminal-plan.md, "How phase 5
	is built" and "The layout with the focus on a Focus 80".

	:param gesture: the gesture NVDA is about to execute.
	"""
	if terminalMarks.isSubmission(gesture) or not _shouldHoldWhileTyping():
		return False
	name = scriptName(gesture)
	if name is None:
		return False
	if not name:
		# A key with no command types itself.
		return hasattr(gesture, "mainKeyName")
	return name in TYPING_SCRIPTS or name.startswith(TYPING_PREFIXES)


def _shouldHoldWhileTyping() -> bool:
	""":return: whether the focus is the terminal held and either the terminal's layout is up or
	braille is tethered to review by the reader; False where that cannot be told, so the hold
	ends as it does in NVDA alone."""
	try:
		if not isHolding(api.getFocusObject()):
			return False
		return _isTerminalLayoutUp() or _isTetheredToReviewByHand()
	except Exception:
		log.debugWarning("BrlMultiline: could not tell whether the terminal's layout is up", exc_info=True)
		return False


def _isTetheredToReviewByHand() -> bool:
	""":return: whether braille is tethered to review as the reader's setting, not automatically."""
	import braille

	handler = getattr(braille, "handler", None)
	return flowCursor.isReviewing(handler) and not getattr(handler, "shouldAutoTether", True)


def decideExecuteGesture(gesture) -> bool:
	"""NVDA's `decide_executeGesture` handler: end the hold on any gesture that is not reading, and
	tell the terminal marks about an Enter that submits.

	Runs in the keyboard hook, so the Enter is only passed on to the main thread. See
	docs/design/terminal-plan.md, decisions 3 and 4.

	:return: True always, since the gesture is never stopped, only noticed.
	"""
	try:
		if terminalMarks.isSubmission(gesture):
			# The focus now, not when the main thread gets to it, which may be another pane.
			wx.CallAfter(_noteSubmission, api.getFocusObject())
	except Exception:
		log.debugWarning("BrlMultiline: could not check a gesture for an Enter", exc_info=True)
	if _held is not None:
		try:
			if not keepsTheHold(gesture) and not keepsTheHoldWhileTyping(gesture):
				end()
		except Exception:
			log.debugWarning("BrlMultiline: could not check a gesture against the review hold", exc_info=True)
	return True


def _noteSubmission(obj) -> None:
	from . import terminalReading

	terminalReading.noteSubmission(obj)


def install() -> None:
	"""Start hearing gestures. Safe to call more than once."""
	try:
		import inputCore
	except ImportError:
		return
	decider = getattr(inputCore, "decide_executeGesture", None)
	if decider is not None:
		decider.register(decideExecuteGesture)


def remove() -> None:
	"""Stop hearing gestures and end the hold."""
	end()
	try:
		import inputCore
	except ImportError:
		return
	decider = getattr(inputCore, "decide_executeGesture", None)
	if decider is not None:
		try:
			decider.unregister(decideExecuteGesture)
		except Exception:
			log.debugWarning("BrlMultiline: could not stop hearing gestures", exc_info=True)
