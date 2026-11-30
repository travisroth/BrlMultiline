# BrlMultiline: phase 0 probe for reading a terminal by its structure.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""Console probe: what an Enter in a terminal does, and what the add-on could tell from it.

Phase 0 of `docs/design/terminal-plan.md`. It records, for every Enter in a terminal, the
gestures NVDA saw and the key it delivered; a copy of the lines around the caret from before the
Enter and from once the output settled, and which of the plan's four kinds of change (decision 5)
lies between them; and the output events that came in between: NVDA's diff, `_reportNewLines`,
and Windows Terminal's notifications in either mode. It also times reading the buffer, checks
whether a text range survives the buffer filling up, and watches how late NVDA's main thread
runs while output arrives.

It records no terminal text and no typed keys by default: event kinds, times, counts, lengths and
whether lines matched. Lines are compared by hashes held in memory. `start(logText=True)` adds
the lines a classification found, for a run made with made-up content only.

It is not part of the add-on and is not packaged. It is imported from the NVDA Python console
(NVDA+control+z). It moves no cursor and changes nothing NVDA speaks: every wrapped method calls
the one it wraps with the same arguments, and its gesture handler lets every gesture through.

Run it like this, one line at a time::

	import sys; sys.path.insert(0, r"C:\\code\\BrlMultiline\\spikes")
	import importlib, terminalProbe as probe; importlib.reload(probe)
	probe.start()

Close the console. Call `probe.mark` from the console before each scenario, so the report is
divided by them. The acceptance run of the plan::

	probe.mark("wt diffing, dynamic on: silent command")       # e.g. cd .
	probe.mark("wt diffing, dynamic on: prints only 7")        # e.g. echo 7
	probe.mark("wt diffing, dynamic on: two identical commands")
	probe.mark("wt diffing, dynamic on: output while reviewing")  # a loop printing once a second
	probe.mark("wt diffing, dynamic on: git --no-pager log")
	probe.mark("wt diffing, dynamic on: paged git log, then q")
	probe.mark("wt diffing, dynamic on: Claude Code, one message")
	probe.mark("menu: PowerShell menu completion")          # Set-PSReadLineKeyHandler Tab MenuComplete
	probe.mark("menu: git add -p, answer y and n")
	probe.mark("menu: Claude Code choice menu")
	probe.mark("full screen: vim, edit and :q")
	probe.mark("enter: numpad Enter")
	probe.mark("enter: Monarch braille Enter")

Then the same in notification mode, and with "Report dynamic content changes" off (NVDA+5), each
under its own marks. Also conhost (a PowerShell window outside Windows Terminal) and PuTTY, if
they can be reached.

To time reading the buffer, run this, close the console and put focus in the terminal within five
seconds. NVDA says the result when it is done. Run it once at a short buffer, once after printing
about 10,000 lines, and once inside vim, where the buffer should shrink to a screen::

	probe.timeBuffer()

To see whether a text range survives, put the caret on a line of output, then::

	probe.keepRange()          # after five seconds, keeps the caret's line in the focused terminal
	probe.checkRanges()        # after five seconds, says whether each kept range holds the same text

Check after printing enough to fill the buffer, after resizing the window, and after running and
quitting `less`.

To see how rows and lines differ and whether moving to a line lands on it, put focus in a
terminal with plenty of output, some of it in long lines that wrap, within five seconds of::

	probe.moves()

To save a session's last lines for the tests, padding kept, in a session of made-up commands only,
since it writes terminal text::

	probe.sample(r"C:\\code\\BrlMultiline\\spikes\\terminalProbeOut\\sample1.txt")

To find a menu's highlight shown only by colour, with the menu open, put focus back in the
terminal within five seconds of each, arrowing in the menu between them::

	probe.colours()

Then::

	probe.report()            # to the log and the clipboard
	probe.report(r"C:\\code\\BrlMultiline\\spikes\\terminalProbeOut\\run1.txt")
	probe.stop()

`stop` is safe to call at any point and safe to call twice.

What each question in the plan looks like when answered:

- One submission, one candidate, one Enter delivered (phase 0, item 1): under an "enter" record,
  one `candidate` line, and one `delivered` line, `passed through` or `sent`.
- What the anchor is (item 2): the `anchor` lines of a classification, with "line hash matches
  the before copy" yes or no, and how old the before copy was at the Enter.
- What output events came (item 3): the counts under "events since the Enter".
- Ranges (item 4): `checkRanges` records, and each classification's "by range" beside its
  "by content": the first follows a range kept from before the Enter, the second finds the copy
  in the whole text by its lines.
- Costs (item 5): `timeBuffer` records, each copy's "read ms", and "main thread late" records.
- Alternate screen (item 6): the line count `timeBuffer` gives inside vim, and a classification's
  window sizes.
- Decision 5 (item 7): each classification's `kind`, found by content.
- Alternate screen (item 6) again: each classification's "lines in the terminal".
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from collections import deque
from typing import Any

import api
import textInfos
from logHandler import log

VERSION = 6
"""Said by `start` and `report`, so a run shows which copy of the probe made it."""

MAX_EVENTS = 20000
"""The most records kept, oldest dropped first. `report` says when the oldest have been dropped."""

WINDOW_ABOVE = 60
"""How many lines above the caret a copy holds, besides the caret's line and everything below it."""

CARET_SETTLE_MS = 300
"""How long the caret is still before a copy is taken."""

OUTPUT_SETTLE_MS = 800
"""How long nothing has arrived before an Enter's output is taken as settled."""

OUTPUT_GIVE_UP_MS = 15000
"""How long after an Enter a classification is made even though output is still arriving."""

LATE_MS = 100
"""How late a main thread tick must run to be recorded."""

ENTER_KEYS = frozenset({"enter", "numpadenter"})

_events: deque = deque(maxlen=MAX_EVENTS)
_recorded = 0
_installed: dict[str, tuple[Any, str, Any]] = {}
_started = 0.0
_running = False
_logText = False
_salt = b""

_beforeCopy: dict | None = None
"""The latest copy of the lines around a terminal's caret, taken once the caret was still."""
_caretToken = 0
_lastCaretAt = 0.0
_lastKeyAt = 0.0
_pending: dict | None = None
"""The Enter whose output is being waited for: its copy before, and when it was pressed."""
_recentOutput: deque = deque(maxlen=2000)
"""(time, kind) of recent output events and caret moves, so those that come between an Enter and
its candidate on the main thread still count against it."""
_outputToken = 0
_ranges: list[dict] = []


# Recording.


def _now() -> float:
	return time.perf_counter() - _started


def _append(entry: dict) -> None:
	global _recorded
	_recorded += 1
	entry.setdefault("at", _now())
	_events.append(entry)


def mark(label: str) -> None:
	"""Divide the record here, before a scenario."""
	_append({"mark": label})


def _lines(text: str) -> list[str]:
	""":return: a terminal's text as lines without trailing spaces.

	Windows Terminal pads a row with spaces to the window's width, except where its text ends, so
	the caret's own line comes without padding before an Enter and with it after."""
	return [line.rstrip() for line in text.splitlines()]


def _hash(text: str) -> str:
	"""A short hash of a line, salted for this run, so lines are compared without being kept."""
	return hashlib.blake2s(text.encode("utf-8", "replace"), key=_salt, digest_size=6).hexdigest()


def _shown(text: str) -> str:
	return repr(text[:80]) if _logText else f"{len(text)} chars"


# Terminals.


def _addonModule(name: str):
	import importlib

	return importlib.import_module(f"globalPlugins.brlMultiline.{name}")


def _isTerminal(obj) -> bool:
	try:
		return bool(_addonModule("reviewHold").isTerminal(obj))
	except Exception:
		log.debugWarning("terminalProbe: could not ask the add-on whether this is a terminal", exc_info=True)
		return False


def _focusedTerminal():
	try:
		focus = api.getFocusObject()
	except Exception:
		return None
	return focus if focus is not None and _isTerminal(focus) else None


def _paneId(obj) -> str:
	""":return: a short hash of the object's UIA runtime id and window, to tell tabs and panes apart."""
	parts = [str(getattr(obj, "windowHandle", ""))]
	element = getattr(obj, "UIAElement", None)
	if element is not None:
		try:
			parts.append(str(tuple(element.getRuntimeId())))
		except Exception as error:
			parts.append(f"runtime id unreadable ({type(error).__name__})")
	return _hash("|".join(parts))


def _describe(obj) -> str:
	classes = [cls.__name__ for cls in type(obj).__mro__[:4]]
	return f"{' < '.join(classes)}, pane {_paneId(obj)}"


# Copies of the lines around the caret.


def _copyAroundCaret(obj) -> dict | None:
	""":return: the lines from `WINDOW_ABOVE` above the caret to the end, the caret's index in them,
	and a range for where they start, or None where they cannot be read."""
	started = time.perf_counter()
	try:
		caret = obj.makeTextInfo(textInfos.POSITION_CARET)
		caret.collapse()
		start = caret.copy()
		start.expand(textInfos.UNIT_LINE)
		start.collapse()
		caretLine = start.copy()
		moved = start.move(textInfos.UNIT_LINE, -WINDOW_ABOVE)
		above = start.copy()
		above.setEndPoint(caretLine, "endToStart")
		end = obj.makeTextInfo(textInfos.POSITION_LAST)
		window = start.copy()
		window.setEndPoint(end, "endToEnd")
		raw = window.text.splitlines()
		lines = [line.rstrip() for line in raw]
		# Lines in the text and lines by UIA's line unit differ where a row wraps, so the caret's
		# index is counted in the text, and the unit's count kept beside it for the report.
		anchor = len(above.text.splitlines())
	except Exception as error:
		_append({"call": "copy", "failed": f"{type(error).__name__}: {error}"})
		return None
	anchor = min(anchor, max(0, len(lines) - 1))
	return {
		"lines": lines,
		"anchor": anchor,
		"anchor chars as read": len(raw[anchor]) if raw else 0,
		"anchor by line unit": -moved if moved else 0,
		"at buffer start": -(moved or 0) < WINDOW_ABOVE,
		"start": start,
		"at": _now(),
		"ms": round((time.perf_counter() - started) * 1000, 1),
		"pane": _paneId(obj),
	}


def _rereadFrom(obj, copy: dict) -> dict | None:
	""":return: the lines from where an earlier copy started to the end, as they are now."""
	started = time.perf_counter()
	try:
		window = copy["start"].copy()
		window.setEndPoint(obj.makeTextInfo(textInfos.POSITION_LAST), "endToEnd")
		lines = _lines(window.text)
	except Exception as error:
		_append({"call": "reread", "failed": f"{type(error).__name__}: {error}"})
		return None
	return {"lines": lines, "ms": round((time.perf_counter() - started) * 1000, 1)}


def classify(before: list[str], anchor: int, after: list[str]) -> dict:
	"""Which of decision 5's changes lies between two copies of the same stretch of lines.

	NVDA free, so it can be tried on made-up lines.

	:param before: the lines before the Enter.
	:param anchor: the index in `before` of the caret's line at the Enter.
	:param after: the lines from the same start, once the output settled.
	:return: the kind of change, the index in `after` where its output would start, or None, and
		the counts it was judged on.
	"""
	common = 0
	for old, new in zip(before, after):
		if old != new:
			break
		common += 1
	grew = len(after) > len(before)
	footer = len(before) - anchor - 1
	result: dict[str, Any] = {
		"lines before": len(before),
		"lines after": len(after),
		"anchor index": anchor,
		"footer lines": footer,
		"blank footer lines": sum(1 for line in before[anchor + 1 :] if not line.strip()),
		"same from the top": common,
		"grew": grew,
	}
	# The anchor's own line may be rewritten by the Enter, as PowerShell's line editor does when it
	# takes away a suggestion shown after the caret; only the lines above it must be the same.
	if after == before:
		kind, start = "unchanged", None
	elif common >= anchor and grew:
		kind, start = "written after the anchor", anchor + 1
	elif common > anchor:
		kind, start = "only below the caret", None
	elif grew:
		kind, start = "inserted above the caret's region", common
	else:
		kind, start = "changed in place", None
	result["anchor line rewritten"] = "yes" if common == anchor and len(after) > anchor else "no"
	result["kind"] = kind
	result["output starts at"] = start
	# Below the anchor, at a shell prompt, are the output and then the fresh prompt.
	result["new lines after the anchor"] = len(after) - anchor - 1 - footer if start == anchor + 1 else None
	return result


def _summary(result: dict) -> str:
	return (
		f"{result['kind']}, output at {result['output starts at']}, "
		f"{result['lines before']} lines then {result['lines after']}, "
		f"{result['same from the top']} the same from the top"
	)


def locate(before: list[str], anchor: int, lines: list[str], probe: int = 3) -> dict:
	"""Where a copy's lines are now, judged by how much of the copy follows the place found.

	NVDA free. It searches for a few of the copy's lines above the anchor, starting at the copy's
	first line with text, so blank lines do not match everywhere and the lines an Enter changes
	are not searched for. Where those lines are gone, scrolled out of the buffer, it tries the
	lines below them, down to the anchor. Where they appear more than once, the place where more
	of the copy follows wins, which tells an earlier run of an identical command from this one.

	:param before: the copy.
	:param anchor: the index in `before` of the caret's line at the Enter.
	:param lines: the terminal's lines now.
	:param probe: how many lines are searched for.
	:return: "at", the index in `lines` the copy's first line is at, or None where it is not
		found or two places match equally; "places", how many places were considered; "matched",
		how many lines of the copy followed; "dropped", how many of the copy's lines from the top
		had to be passed over to find it.
	"""
	for offset in range(min(anchor, len(before) - 1) + 1):
		if not before[offset].strip():
			continue
		count = max(1, min(probe, anchor - offset))
		wanted = before[offset : offset + count]
		scores = []
		for index in range(len(lines) - len(wanted) + 1):
			if lines[index : index + len(wanted)] != wanted:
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
		ambiguous = len(scores) > 1 and scores[0][0] == scores[1][0]
		return {
			"at": None if ambiguous else scores[0][1],
			"places": len(scores),
			"matched": scores[0][0],
			"dropped": offset,
		}
	return {"at": None, "places": 0, "matched": 0, "dropped": None}


def _classifyByContent(obj, before: dict) -> dict:
	"""Find the copy in the whole text by its content, and classify from there."""
	entry: dict[str, Any] = {}
	started = time.perf_counter()
	try:
		raw = obj.makeTextInfo(textInfos.POSITION_ALL).text.splitlines()
		lines = [line.rstrip() for line in raw]
	except Exception as error:
		return {"by content": f"could not read: {type(error).__name__}: {error}"}
	entry["read all ms"] = round((time.perf_counter() - started) * 1000, 1)
	entry["lines in the terminal"] = len(lines)
	started = time.perf_counter()
	found = locate(before["lines"], before["anchor"], lines)
	entry["locate ms"] = round((time.perf_counter() - started) * 1000, 1)
	entry["places considered"] = found["places"]
	entry["lines matched"] = found["matched"]
	entry["copy lines passed over"] = found["dropped"]
	at = found["at"]
	if at is None:
		entry["by content"] = "not found" if not found["places"] else "ambiguous"
		return entry
	entry["copy found at line"] = at
	lost = max(0, -at)
	copy = before["lines"][lost:]
	anchor = before["anchor"] - lost
	after = lines[max(0, at) :]
	result = classify(copy, anchor, after)
	entry["by content"] = _summary(result)
	entry["kind"] = result["kind"]
	entry["anchor line rewritten"] = result["anchor line rewritten"]
	entry["new lines after the anchor"] = result["new lines after the anchor"]
	entry["footer lines"] = result["footer lines"]
	entry["blank footer lines"] = result["blank footer lines"]
	start = result["output starts at"]
	if _logText and start is not None and start < len(after):
		entry["first output line"] = repr(after[start][:80])
	anchorBefore = copy[anchor] if 0 <= anchor < len(copy) else ""
	anchorAfter = after[anchor] if 0 <= anchor < len(after) else None
	entry["anchor line unchanged"] = "yes" if anchorAfter == anchorBefore else "no"
	# As read, before trailing spaces are taken off, to show the padding `_lines` allows for.
	entry["anchor chars as read, before and after"] = (
		before["anchor chars as read"],
		len(raw[at + anchor + lost]) if 0 <= at + anchor + lost < len(raw) else None,
	)
	return entry


# Caret, key and output events.


def _noteCaret(obj) -> None:
	"""A caret moved in some object: take a fresh copy once a terminal's caret has been still."""
	global _caretToken
	global _lastCaretAt
	if not _running or obj is None or not _isTerminal(obj):
		return
	_lastCaretAt = time.perf_counter()
	_recentOutput.append((_lastCaretAt, "caret move"))
	_caretToken += 1
	_later(CARET_SETTLE_MS, _caretSettled, _caretToken)
	if _pending is not None:
		_outputArrived()


def _caretSettled(token: int) -> None:
	global _beforeCopy
	# Taken while an Enter waits too: the next Enter may come before this one's output settles,
	# and it needs a copy from after this one. The waiting Enter keeps its own.
	if not _running or token != _caretToken:
		return
	obj = _focusedTerminal()
	if obj is None:
		return
	copy = _copyAroundCaret(obj)
	if copy is not None:
		_beforeCopy = copy


def _noteOutput(kind: str, detail: dict) -> None:
	"""Count an output event against the Enter waiting for its output."""
	_append({"call": kind, **detail})
	_recentOutput.append((time.perf_counter(), kind))
	if _pending is not None:
		_outputArrived()


def _outputArrived() -> None:
	global _outputToken
	_outputToken += 1
	_later(OUTPUT_SETTLE_MS, _outputSettled, _outputToken)


def _outputSettled(token: int) -> None:
	if token == _outputToken:
		_classifyPending("settled")


def _giveUp(enterId: int) -> None:
	if _pending is not None and _pending["id"] == enterId:
		_classifyPending("still arriving after the time allowed")


def _classifyPending(why: str) -> None:
	global _pending
	pending = _pending
	_pending = None
	if pending is None:
		return
	entry: dict[str, Any] = {"call": "classification", "enter": pending["id"], "why": why}
	counts: dict[str, int] = {}
	for when, kind in list(_recentOutput):
		if when >= pending["pressed"]:
			counts[kind] = counts.get(kind, 0) + 1
	entry["events since the Enter"] = counts or "none"
	before = pending["before"]
	obj = _focusedTerminal()
	if before is None:
		entry["result"] = "no copy from before the Enter"
	elif obj is None:
		entry["result"] = "the focus is no longer a terminal"
	else:
		entry["copy lines"] = len(before["lines"])
		entry["anchor index"] = before["anchor"]
		entry["anchor by line unit"] = before["anchor by line unit"]
		entry["copy began at the buffer's start"] = "yes" if before["at buffer start"] else "no"
		after = _rereadFrom(obj, before)
		if after is None:
			entry["by range"] = "could not read again"
		else:
			entry["by range"] = _summary(classify(before["lines"], before["anchor"], after["lines"]))
		entry.update(_classifyByContent(obj, before))
	_append(entry)
	_caretSettled(_caretToken)


# Gestures.


def _isEnter(gesture) -> bool:
	name = getattr(gesture, "mainKeyName", None)
	modifiers = getattr(gesture, "modifiers", None)
	return isinstance(name, str) and name.lower() in ENTER_KEYS and not modifiers


def _scriptName(gesture) -> str:
	try:
		script = gesture.script
	except Exception as error:
		return f"unreadable ({type(error).__name__})"
	return getattr(script, "__name__", "none") if script is not None else "none"


def _decide(gesture=None, **kwargs) -> bool:
	"""NVDA's `decide_executeGesture` handler. Runs in the keyboard hook, so only notes things."""
	global _lastKeyAt
	if not _running:
		return True
	try:
		kind = type(gesture).__name__
		previousKeyAt = _lastKeyAt
		if kind == "KeyboardInputGesture":
			_lastKeyAt = time.perf_counter()
		script = _scriptName(gesture)
		if _isEnter(gesture) or "enter" in script.lower():
			copy = _beforeCopy
			_append(
				{
					"call": "enter",
					"gesture": kind,
					"key": str(getattr(gesture, "mainKeyName", "")),
					"script": script,
					"emulated": "yes" if _emulating else "no",
					"before copy age ms": (
						round((time.perf_counter() - _started - copy["at"]) * 1000)
						if copy is not None
						else "none"
					),
					"keys since the copy": "yes"
					if copy is not None and previousKeyAt - _started > copy["at"]
					else "no",
				},
			)
			if kind == "KeyboardInputGesture" and _isEnter(gesture):
				_later(0, _startWaiting, copy, time.perf_counter())
	except Exception:
		log.debugWarning("terminalProbe: could not note a gesture", exc_info=True)
	return True


_enterCount = 0
_emulating = False


def _startWaiting(copy, pressed: float) -> None:
	"""On the main thread, after the decider: a candidate, if the focus is a terminal."""
	global _pending
	global _enterCount
	obj = _focusedTerminal()
	if obj is None:
		_append({"call": "candidate", "result": "the focus is not a terminal"})
		return
	if _pending is not None:
		_classifyPending("another Enter came first")
	_enterCount += 1
	_pending = {"id": _enterCount, "before": copy, "pressed": pressed}
	_append(
		{
			"call": "candidate",
			"enter": _enterCount,
			"object": _describe(obj),
			"same pane as the copy": "yes" if copy is not None and copy["pane"] == _paneId(obj) else "no",
		},
	)
	_outputArrived()
	_later(OUTPUT_GIVE_UP_MS, _giveUp, _enterCount)


# What is wrapped.


def _wrapMethod(label: str, owner, name: str, before=None, after=None) -> None:
	"""Wrap a method or function, calling `before(args, kwargs)` and `after(result, args, kwargs)`."""
	original = owner.__dict__.get(name) if isinstance(owner, type) else None
	current = getattr(owner, name, None)
	if current is None:
		log.warning(f"terminalProbe: {owner!r} has no {name}, so it is not recorded")
		return

	def wrapper(*args, **kwargs):
		try:
			if before is not None:
				before(args, kwargs)
		except Exception:
			log.debugWarning(f"terminalProbe: could not record {label}", exc_info=True)
		try:
			result = current(*args, **kwargs)
		except BaseException as error:
			try:
				if after is not None:
					after(error, args, kwargs)
			except Exception:
				log.debugWarning(f"terminalProbe: could not finish recording {label}", exc_info=True)
			raise
		try:
			if after is not None:
				after(result, args, kwargs)
		except Exception:
			log.debugWarning(f"terminalProbe: could not finish recording {label}", exc_info=True)
		return result

	wrapper._terminalProbe = True
	wrapper.__name__ = getattr(current, "__name__", name)
	wrapper.__doc__ = getattr(current, "__doc__", None)
	_installed[label] = (owner, name, original if isinstance(owner, type) else current)
	setattr(owner, name, wrapper)


def _install() -> None:
	import braille
	import inputCore
	import keyboardHandler
	from NVDAObjects import behaviors

	handlerClass = type(braille.handler)
	_wrapMethod(
		"handleCaretMove",
		handlerClass,
		"handleCaretMove",
		before=lambda a, k: _noteCaret(a[1] if len(a) > 1 else k.get("obj")),
	)

	def lines(args) -> dict:
		value = args[1] if len(args) > 1 else []
		return {"lines": len(value), "chars": sum(len(line) for line in value)}

	def reported(label):
		def before(args, kwargs):
			if _isTerminal(args[0]):
				_noteOutput(label, lines(args))

		return before

	_wrapMethod(
		"EnhancedTermTypedCharSupport._reportNewLines",
		behaviors.EnhancedTermTypedCharSupport,
		"_reportNewLines",
		before=reported("EnhancedTermTypedCharSupport._reportNewLines"),
	)
	_wrapMethod(
		"LiveText._reportNewLines",
		behaviors.LiveText,
		"_reportNewLines",
		before=reported("LiveText._reportNewLines"),
	)

	def diffed(result, args, kwargs):
		# On NVDA's monitor thread: only counts.
		if isinstance(result, list) and _isTerminal(args[0]):
			_append({"call": "LiveText._calculateNewText", "lines": len(result)})

	_wrapMethod("LiveText._calculateNewText", behaviors.LiveText, "_calculateNewText", after=diffed)

	try:
		from NVDAObjects.UIA import winConsoleUIA
	except ImportError:
		winConsoleUIA = None
	if winConsoleUIA is not None:
		for className in ("_DiffBasedWinTerminalUIA", "_NotificationsBasedWinTerminalUIA"):
			cls = getattr(winConsoleUIA, className, None)
			if cls is None:
				continue

			def notified(args, kwargs, className=className):
				text = kwargs.get("displayString") or ""
				_noteOutput(
					f"{className}.event_UIA_notification",
					{
						"activity": str(kwargs.get("activityId")),
						"kind": str(kwargs.get("notificationKind")),
						"chars": len(text),
						"lines": len(text.splitlines()),
					},
				)

			_wrapMethod(f"{className}.event_UIA_notification", cls, "event_UIA_notification", before=notified)

	def executed(result, args, kwargs):
		gesture = args[1] if len(args) > 1 else kwargs.get("gesture")
		if not _isEnter(gesture):
			return
		if not isinstance(result, inputCore.NoInputGestureAction):
			_append({"call": "executed", "how": "by its script"})
		elif _emulating:
			# emulateGesture sends it next, which `sent` records.
			_append({"call": "executed", "how": "no script, so emulateGesture sends it"})
		else:
			_append({"call": "delivered", "how": "passed through"})

	_wrapMethod("executeGesture", type(inputCore.manager), "executeGesture", after=executed)

	def emulateBefore(args, kwargs):
		global _emulating
		_emulating = True

	def emulateAfter(result, args, kwargs):
		global _emulating
		_emulating = False

	_wrapMethod(
		"emulateGesture",
		type(inputCore.manager),
		"emulateGesture",
		before=emulateBefore,
		after=emulateAfter,
	)

	def sent(args, kwargs):
		if _isEnter(args[0]):
			_append({"call": "delivered", "how": "sent", "emulated": "yes" if _emulating else "no"})

	_wrapMethod("KeyboardInputGesture.send", keyboardHandler.KeyboardInputGesture, "send", before=sent)

	inputCore.decide_executeGesture.register(_decide)


def _uninstall() -> None:
	try:
		import inputCore

		inputCore.decide_executeGesture.unregister(_decide)
	except Exception:
		log.debugWarning("terminalProbe: could not stop hearing gestures", exc_info=True)
	for label, (owner, name, original) in list(_installed.items()):
		current = getattr(owner, name, None) if not isinstance(owner, type) else owner.__dict__.get(name)
		if getattr(current, "_terminalProbe", False):
			if original is None:
				delattr(owner, name)
			else:
				setattr(owner, name, original)
		else:
			log.warning(f"terminalProbe: {label} was replaced by something else; left alone")
		del _installed[label]


# The main thread's lateness.


_tickDue = 0.0
TICK_MS = 50


def _tick() -> None:
	global _tickDue
	if not _running:
		return
	late = (time.perf_counter() - _tickDue) * 1000
	if late >= LATE_MS:
		_append({"call": "main thread late", "ms": round(late)})
	_tickDue = time.perf_counter() + TICK_MS / 1000
	_later(TICK_MS, _tick)


def _later(ms: int, function, *args) -> None:
	import core

	core.callLater(ms, function, *args)


# Starting and stopping.


def start(logText: bool = False) -> None:
	"""Wrap what is recorded and start. Calling it again starts a fresh record.

	:param logText: whether classifications record the first output line. For made-up content only.
	"""
	global _started
	global _recorded
	global _running
	global _logText
	global _salt
	global _tickDue
	global _beforeCopy
	global _pending
	global _enterCount
	stop()
	_events.clear()
	_ranges.clear()
	_recentOutput.clear()
	_recorded = 0
	_enterCount = 0
	_beforeCopy = None
	_pending = None
	_started = time.perf_counter()
	_logText = logText
	_salt = os.urandom(16)
	_install()
	_running = True
	mark(f"probe started{', recording text' if logText else ''}")
	_tickDue = time.perf_counter() + TICK_MS / 1000
	_later(TICK_MS, _tick)
	log.info(f"terminalProbe {VERSION}: recording {', '.join(_installed)}")
	try:
		import ui

		ui.message(f"Terminal probe {VERSION} recording")
	except Exception:
		log.debugWarning("terminalProbe: could not announce the start", exc_info=True)


def stop() -> None:
	"""Put back everything the probe wrapped, where it is still the probe's."""
	global _running
	_running = False
	_uninstall()


# On request.


def _saying(result: str) -> None:
	try:
		import ui

		ui.message(result)
	except Exception:
		log.debugWarning("terminalProbe: could not say a result", exc_info=True)


def timeBuffer(delaySeconds: float = 5.0) -> None:
	"""Time reading the focused terminal's whole text, and moving a range from its start to its end."""
	_later(int(delaySeconds * 1000), _timeBufferNow)


def _timeBufferNow() -> None:
	obj = _focusedTerminal()
	if obj is None:
		_saying("The focus is not a terminal")
		return
	entry: dict[str, Any] = {"call": "timeBuffer", "object": _describe(obj)}
	try:
		started = time.perf_counter()
		text = obj.makeTextInfo(textInfos.POSITION_ALL).text
		entry["read all ms"] = round((time.perf_counter() - started) * 1000, 1)
		lineCount = len(text.splitlines())
		entry["lines"] = lineCount
		entry["chars"] = len(text)
		started = time.perf_counter()
		info = obj.makeTextInfo(textInfos.POSITION_FIRST)
		moved = info.move(textInfos.UNIT_LINE, max(0, lineCount - 1))
		entry["move to the end ms"] = round((time.perf_counter() - started) * 1000, 1)
		entry["moved lines"] = moved
		copy = _copyAroundCaret(obj)
		if copy is not None:
			entry["copy around the caret ms"] = copy["ms"]
			entry["copy lines"] = len(copy["lines"])
	except Exception as error:
		entry["failed"] = f"{type(error).__name__}: {error}"
	_append(entry)
	_saying(
		f"{entry.get('lines', '?')} lines read in {entry.get('read all ms', '?')} ms, "
		f"moved to the end in {entry.get('move to the end ms', '?')} ms",
	)


def keepRange(delaySeconds: float = 5.0) -> None:
	"""Keep the focused terminal's caret line as a range, for `checkRanges`."""
	_later(int(delaySeconds * 1000), _keepRangeNow)


def _keepRangeNow() -> None:
	obj = _focusedTerminal()
	if obj is None:
		_saying("The focus is not a terminal")
		return
	try:
		line = obj.makeTextInfo(textInfos.POSITION_CARET)
		line.expand(textInfos.UNIT_LINE)
		text = line.text
	except Exception as error:
		_append({"call": "keepRange", "failed": f"{type(error).__name__}: {error}"})
		_saying("Could not keep the line")
		return
	_ranges.append({"range": line, "hash": _hash(text), "chars": len(text), "obj": obj})
	_append({"call": "keepRange", "number": len(_ranges), "line": _shown(text)})
	_saying(f"Kept range {len(_ranges)}")


def checkRanges(delaySeconds: float = 5.0) -> None:
	"""Say, for each kept range, whether it still holds the text it was kept with."""
	_later(int(delaySeconds * 1000), _checkRangesNow)


def _checkRangesNow() -> None:
	held = 0
	for number, kept in enumerate(_ranges, start=1):
		entry: dict[str, Any] = {"call": "checkRange", "number": number}
		try:
			text = kept["range"].text
			entry["same text"] = "yes" if _hash(text) == kept["hash"] else "no"
			entry["chars now"] = len(text)
			held += entry["same text"] == "yes"
		except Exception as error:
			entry["failed"] = f"{type(error).__name__}: {error}"
		_append(entry)
	_saying(f"{held} of {len(_ranges)} ranges hold the same text")


def colours(rows: int = 30, delaySeconds: float = 5.0) -> None:
	"""Record the colours and weight of the caret's row and the rows above it, to find a highlight
	shown only by formatting, as a menu's chosen item may be. Records no text.

	Run it once, arrow in the menu, and run it again: the rows whose values changed between the two
	are the highlight.

	:param rows: how many rows above the caret's.
	"""
	_later(int(delaySeconds * 1000), _coloursNow, rows)


def _attributes(rangeObj) -> str:
	import UIAHandler

	mixed = UIAHandler.handler.ReservedMixedAttributeValue if UIAHandler.handler else None
	values = []
	for name, attribute in (
		("back", UIAHandler.UIA_BackgroundColorAttributeId),
		("fore", UIAHandler.UIA_ForegroundColorAttributeId),
		("weight", UIAHandler.UIA_FontWeightAttributeId),
	):
		try:
			value = rangeObj.GetAttributeValue(attribute)
			values.append(f"{name} {'mixed' if value is mixed or value == mixed else value}")
		except Exception as error:
			values.append(f"{name} unreadable ({type(error).__name__})")
	return ", ".join(values)


def _coloursNow(rows: int) -> None:
	obj = _focusedTerminal()
	if obj is None:
		_saying("The focus is not a terminal")
		return
	entry: dict[str, Any] = {"call": "colours", "object": _describe(obj)}
	try:
		caret = obj.makeTextInfo(textInfos.POSITION_CARET)
		caret.expand(textInfos.UNIT_LINE)
		caret.collapse()
		for offset in range(0, -rows - 1, -1):
			row = caret.copy()
			if offset and row.move(textInfos.UNIT_LINE, offset) != offset:
				break
			row.expand(textInfos.UNIT_LINE)
			first = row.copy()
			first.collapse()
			first.expand(textInfos.UNIT_CHARACTER)
			text = row.text
			entry[f"row {offset}"] = (
				f"{len(text.rstrip())} chars; row: {_attributes(row._rangeObj)}; "
				f"first character: {_attributes(first._rangeObj)}"
			)
	except Exception as error:
		entry["failed"] = f"{type(error).__name__}: {error}"
	_append(entry)
	_saying("Colours recorded" if "failed" not in entry else "Recording colours failed")


def moves(delaySeconds: float = 5.0) -> None:
	"""Measure how the focused terminal's rows and lines differ, and whether each way of moving to a
	line lands on it. Records lengths, counts and yes or no, never text."""
	_later(int(delaySeconds * 1000), _movesNow)


def _landsOn(obj, info, lines: list[str], index: int) -> str:
	try:
		return "yes" if _addonModule("terminalReading").lineIndex(obj, info) == index else "no"
	except Exception as error:
		return f"unreadable ({type(error).__name__})"


def _movesNow() -> None:
	obj = _focusedTerminal()
	if obj is None:
		_saying("The focus is not a terminal")
		return
	marks = _addonModule("terminalMarks")
	reading = _addonModule("terminalReading")
	entry: dict[str, Any] = {"call": "moves", "object": _describe(obj)}
	try:
		raw = obj.makeTextInfo(textInfos.POSITION_ALL).text
		padded = marks.rawLines(raw)
		lines = marks.splitLines(raw)
		width = marks.rowWidth(padded)
		counts = marks.rowsOf(padded, width)
		lengths: dict[int, int] = {}
		for line in padded:
			lengths[len(line)] = lengths.get(len(line), 0) + 1
		entry["text lines"] = len(lines)
		entry["commonest lengths"] = sorted(lengths.items(), key=lambda item: -item[1])[:5]
		entry["width found"] = width
		entry["lines longer than the width"] = sum(1 for count in counts if count > 1)
		entry["rows worked out"] = sum(counts)
		first = obj.makeTextInfo(textInfos.POSITION_FIRST)
		first.collapse()
		entry["rows by the line unit"] = first.move(textInfos.UNIT_LINE, 10 * len(lines) + 1000) + 1
		entry["caret line by text"] = reading.lineIndex(obj, obj.makeTextInfo(textInfos.POSITION_CARET))
		starts = [0, *(match.end() for match in re.finditer(r"\r\n|\r|\n", raw))]
		withText = [index for index, line in enumerate(lines) if line]
		targets = (
			sorted(
				{
					withText[-1],
					withText[max(0, len(withText) - 5)],
					withText[max(0, len(withText) - 30)],
					withText[len(withText) // 2],
					withText[0],
				},
			)
			if withText
			else []
		)
		for index in targets:
			result: dict[str, Any] = {}
			info = obj.makeTextInfo(textInfos.POSITION_FIRST)
			info.collapse()
			info.move(textInfos.UNIT_LINE, index)
			result["by text line count from the start"] = _landsOn(obj, info, lines, index)
			info = obj.makeTextInfo(textInfos.POSITION_FIRST)
			info.collapse()
			info.move(textInfos.UNIT_LINE, sum(counts[:index]))
			result["by worked out rows from the start"] = _landsOn(obj, info, lines, index)
			info = obj.makeTextInfo(textInfos.POSITION_FIRST)
			info.collapse()
			info.move(textInfos.UNIT_CHARACTER, starts[index])
			result["by characters from the start"] = _landsOn(obj, info, lines, index)
			started = time.perf_counter()
			found = reading.lineAt(obj, raw, lines, index)
			result["the add-on's lineAt"] = (
				"not found" if found is None else _landsOn(obj, found, lines, index)
			)
			result["lineAt ms"] = round((time.perf_counter() - started) * 1000, 1)
			entry[f"line {index} of {len(lines)}, {counts[index]} rows"] = result
	except Exception as error:
		entry["failed"] = f"{type(error).__name__}: {error}"
	_append(entry)
	_saying("Moves measured" if "failed" not in entry else "Measuring moves failed")


def sample(path: str, count: int = 200) -> None:
	"""Save the focused terminal's last lines, padding and line ends kept, to build tests from.

	This writes terminal text. Use it only in a session of made-up commands. It waits five seconds
	for the focus to be put back in the terminal.

	:param path: the file to write, under spikes/terminalProbeOut, which git ignores.
	:param count: how many lines from the end.
	"""
	_later(5000, _sampleNow, path, count)


def _sampleNow(path: str, count: int) -> None:
	obj = _focusedTerminal()
	if obj is None:
		_saying("The focus is not a terminal")
		return
	raw = obj.makeTextInfo(textInfos.POSITION_ALL).text
	padded = _addonModule("terminalMarks").rawLines(raw)
	os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
	with open(path, "w", encoding="utf-8") as file:
		file.write(
			f"# {len(padded)} lines in the terminal; the last {min(count, len(padded))} follow, one repr per line\n",
		)
		for line in padded[-count:]:
			file.write(repr(line) + "\n")
	_saying(f"Saved {min(count, len(padded))} lines")


# The report.


def report(path: str | None = None) -> str:
	"""Write the record to the log and the clipboard, and to a file if a path is given.

	:param path: a file to write the report to as well; its folder is made if missing.
	:return: the report.
	"""
	dropped = _recorded - len(_events)
	lines = [f"terminalProbe {VERSION} report, {len(_events)} records"]
	if dropped:
		lines.append(f"The oldest {dropped} records were dropped; at most {MAX_EVENTS} are kept.")
	for event in list(_events):
		at = f"{event['at']:8.2f}s"
		if "mark" in event:
			lines.append("")
			lines.append(f"{at} == {event['mark']}")
			continue
		lines.append(f"{at} {event.get('call', '?')}")
		for key, value in event.items():
			if key in ("at", "call"):
				continue
			lines.append(f"{' ' * 12}{key}: {value}")
	text = "\n".join(lines)
	log.info(text)
	try:
		api.copyToClip(text)
	except Exception:
		log.debugWarning("terminalProbe: could not copy the report", exc_info=True)
	if path:
		os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
		with open(path, "w", encoding="utf-8") as file:
			file.write(text)
	return text
