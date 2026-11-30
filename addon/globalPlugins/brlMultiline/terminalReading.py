# BrlMultiline: reading a terminal by its structure.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""The overlay class every terminal is given, and its commands.

See docs/design/terminal-plan.md, decisions 1 and 2.
"""

from __future__ import annotations

import addonHandler
import textInfos
import ui
from logHandler import log
from NVDAObjects import NVDAObject
from scriptHandler import script

from . import SCRIPT_CATEGORY, terminalCopy

addonHandler.initTranslation()


def isTerminalClassList(clsList) -> bool:
	""":return: whether an object about to be built from these classes is a terminal.

	Judged as `reviewHold.isTerminal` judges a built object: NVDA's `Terminal` behaviour, or a class
	that gives the terminal role.
	"""
	try:
		from NVDAObjects.behaviors import Terminal
	except ImportError:
		Terminal = None
	try:
		import controlTypes

		terminalRole = controlTypes.Role.TERMINAL
	except Exception:
		terminalRole = None
	for cls in clsList:
		if Terminal is not None and isinstance(cls, type) and issubclass(cls, Terminal):
			return True
		if terminalRole is not None and getattr(cls, "role", None) == terminalRole:
			return True
	return False


def openCopy(obj) -> None:
	"""Open a terminal's text in browse mode, or say why it cannot be.

	:param obj: the terminal.
	"""
	try:
		text = obj.makeTextInfo(textInfos.POSITION_ALL).text
	except Exception:
		log.debugWarning("BrlMultiline: could not read the terminal's text", exc_info=True)
		# Translators: reported when the terminal's text could not be read to open it in browse mode.
		ui.message(_("Could not read the terminal"))
		return
	lines = terminalCopy.textLines(text)
	if not lines:
		# Translators: reported when asked to open a terminal's text in browse mode and it has none.
		ui.message(_("The terminal is empty"))
		return
	if terminalCopy.isScreenOnly(getattr(obj, "TextInfo", None)):
		# Translators: the title of the window showing a terminal's text when only what is on its
		# screen can be read, as in PuTTY and older consoles.
		title = _("Terminal screen")
	else:
		# Translators: the title of the window showing a terminal's text, its scrollback included.
		title = _("Terminal text")
	ui.browseableMessage(terminalCopy.buildHtml(lines), title=title, isHtml=True)


class TerminalReading(NVDAObject):
	"""Given to every terminal: Windows Terminal in either mode, the console and PuTTY."""

	@script(
		# Translators: input help message for a command.
		description=_(
			"Terminal: Open the terminal's text in browse mode, where it does not move as output arrives",
		),
		category=SCRIPT_CATEGORY,
		gestures=["kb:NVDA+alt+b"],
	)
	def script_openTerminalCopy(self, gesture):
		openCopy(self)
