# BrlMultiline: the terminal panes known, their marks and their timers.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""The terminal panes known, each with its marks and its timers, kept across focus changes.

A pane is told apart by its UIA runtime id, and carried on where the terminal gives it a new one.
At most `MAX_PANES` are kept. See docs/design/terminal-plan.md, decision 7 and "How phase 3 is
built".
"""

from __future__ import annotations

from collections import OrderedDict

import textInfos
import wx
from logHandler import log

from . import terminalMarks

MAX_PANES = 20
"""The most panes whose marks are kept, the least recently used dropped first."""

_panes: OrderedDict = OrderedDict()
_paneObjects: dict = {}
"""The object each pane in `_panes` was last seen as, by its key."""
_timers: dict = {}
"""Each pane's running timers, by their name and the pane's key."""


def readAll(obj) -> tuple[str, list[str]]:
	""":return: a terminal's whole text, and its lines by `terminalMarks.splitLines`."""
	raw = obj.makeTextInfo(textInfos.POSITION_ALL).text
	return raw, terminalMarks.splitLines(raw)


def paneKey(obj):
	""":return: what tells one terminal pane from another: its UIA runtime id where it has one, since
	tabs and panes share a window, else its window."""
	element = getattr(obj, "UIAElement", None)
	if element is not None:
		try:
			return ("uia", tuple(element.getRuntimeId()))
		except Exception:
			log.debugWarning("BrlMultiline: could not read a terminal's runtime id", exc_info=True)
	return ("window", getattr(obj, "windowHandle", None))


def paneOf(obj, key=None) -> terminalMarks.Pane:
	""":return: the pane's marks, made the first time it is asked for, or carried on from a pane
	known by another key where `adoptPane` finds it is the same.

	:param key: the pane's key where the caller has it. See `restartTimer`.
	"""
	key = paneKey(obj) if key is None else key
	pane = _panes.pop(key, None)
	if pane is None:
		pane = adoptPane(obj, key) or terminalMarks.Pane()
	_panes[key] = pane
	_paneObjects[key] = obj
	while len(_panes) > MAX_PANES:
		dropped, _pane = _panes.popitem(last=False)
		_forgetPane(dropped)
	return pane


def _forgetPane(key) -> None:
	"""Drop what is kept for a pane besides its marks: its object and its timers."""
	_paneObjects.pop(key, None)
	for timerKey in [timerKey for timerKey in _timers if timerKey[1] == key]:
		_timers.pop(timerKey).Stop()


def isGone(obj) -> bool:
	""":return: whether a terminal's UIA element no longer answers, as when the terminal has replaced
	it; False where it answers, or where it has none to ask."""
	element = getattr(obj, "UIAElement", None)
	if element is None:
		return False
	try:
		element.CurrentProcessId
	except Exception:
		return True
	return False


def adoptPane(obj, key) -> terminalMarks.Pane | None:
	"""A known pane in the same window that this one is, where the terminal has replaced its element
	and given it a new runtime id; it is moved to the new key.

	It is that pane only where its old element no longer answers, so two panes alive at once are
	never taken for one, and where its newest mark is found in this pane's text. See
	docs/design/terminal-plan.md, "How phase 3 is built".

	:return: the pane, or None where there is none.
	"""
	window = getattr(obj, "windowHandle", None)
	candidates = [
		other
		for other, pane in reversed(_panes.items())
		if other != key
		and pane.marks
		and getattr(_paneObjects.get(other), "windowHandle", None) == window
		and isGone(_paneObjects.get(other))
	]
	if not candidates:
		return None
	try:
		_, lines = readAll(obj)
	except Exception:
		log.debugWarning("BrlMultiline: could not read a terminal to recognise its pane", exc_info=True)
		return None
	for other in candidates:
		pane = _panes[other]
		if pane.isNewestFound(lines):
			del _panes[other]
			_forgetPane(other)
			log.debug(f"BrlMultiline: a terminal pane known as {other} is now {key}")
			return pane
	return None


def isDebugLogging() -> bool:
	""":return: whether NVDA logs at debug level, where what the terminal code does is written."""
	isEnabledFor = getattr(log, "isEnabledFor", None)
	return isEnabledFor is None or isEnabledFor(log.DEBUG)


def describePane(obj) -> str:
	""":return: what is known of a pane, for the log: its marks and how many are found, never its text."""
	pane = paneOf(obj)
	try:
		_, lines = readAll(obj)
		found = str(len(pane.placeAll(lines)))
	except Exception:
		found = "unknown"
	return f"pane {paneKey(obj)}, {len(pane.marks)} marks, {found} found, latest output {pane.outcome.value}"


def notePaneFocus(obj) -> None:
	"""Log, at debug level, which pane gained focus and what is known of it."""
	if not isDebugLogging():
		return
	known = paneKey(obj) in _panes
	description = describePane(obj)
	log.debug(f"BrlMultiline: a terminal gained focus, {'known' if known else 'new'}; {description}")


def reset() -> None:
	"""Stop every timer and forget every pane."""
	for timer in _timers.values():
		try:
			timer.Stop()
		except Exception:
			log.debugWarning("BrlMultiline: could not stop a terminal timer", exc_info=True)
	_timers.clear()
	_panes.clear()
	_paneObjects.clear()


def restartTimer(name: str, obj, milliseconds: int, function, *args, key=None) -> None:
	"""Start one of a pane's timers again, so each pane's copy and Enter are timed apart.

	:param key: the pane's key where the caller has it, since asking UIA for it is a call.
	"""
	pane = paneKey(obj) if key is None else key
	cancelTimer(name, obj, pane)
	timerKey = (name, pane)
	cell: list = []
	cell.append(wx.CallLater(milliseconds, _fire, timerKey, cell, function, obj, *args))
	_timers[timerKey] = cell[0]


def _fire(timerKey, cell: list, function, obj, *args) -> None:
	"""Run a pane's timer, forgetting it first unless a newer one has taken its place."""
	if _timers.get(timerKey) is cell[0]:
		del _timers[timerKey]
	function(obj, *args)


def cancelTimer(name: str, obj, key=None) -> None:
	"""Stop one of a pane's timers, if it is running."""
	timer = _timers.pop((name, paneKey(obj) if key is None else key), None)
	if timer is not None:
		timer.Stop()
