# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for the frozen copy of a terminal's text, and for giving terminals their overlay class.

Phase 1 of docs/design/terminal-plan.md.
"""

import sys
import types
import unittest
from unittest import mock

from ._stubs import installStubs, loadPlugin

installStubs()
plugin = loadPlugin()

# Other tests may have registered `NVDAObjects` already, for its submodules alone.
_objects = sys.modules.setdefault("NVDAObjects", types.ModuleType("NVDAObjects"))
if not hasattr(_objects, "NVDAObject"):
	_objects.NVDAObject = type("NVDAObject", (), {})  # type: ignore[attr-defined]

from brlMultiline import terminalCopy, terminalReading  # noqa: E402


class TestTextLines(unittest.TestCase):
	def test_paddingIsDropped(self):
		# Windows Terminal pads every row but the last to the window's width.
		self.assertEqual(terminalCopy.textLines("PS C:\\> echo 7   \n7      \nPS C:\\> "), ["PS C:\\> echo 7", "7", "PS C:\\>"])

	def test_blankRowsAfterTheTextAreDropped(self):
		self.assertEqual(terminalCopy.textLines("one\n\ntwo\n   \n\n"), ["one", "", "two"])

	def test_leadingSpacesAndBlankLinesInsideAreKept(self):
		self.assertEqual(terminalCopy.textLines("\n  indented\r\n\r\nend"), ["", "  indented", "", "end"])

	def test_nothingButBlankRowsIsEmpty(self):
		self.assertEqual(terminalCopy.textLines("   \n  \n"), [])


class TestBuildHtml(unittest.TestCase):
	def test_terminalTextCannotMakeMarkup(self):
		page = terminalCopy.buildHtml(["<script>alert(1)</script>", "a & b > c"])
		self.assertEqual(page, "<pre>&lt;script&gt;alert(1)&lt;/script&gt;\na &amp; b &gt; c</pre>")

	def test_quotesAreLeftAsTheyAre(self):
		self.assertEqual(terminalCopy.buildHtml(["say \"hi\" 'there'"]), "<pre>say \"hi\" 'there'</pre>")


class TestScreenOnly(unittest.TestCase):
	def test_theOlderConsolesAndPuttyReadTheirScreen(self):
		for name in ("ConsoleUIATextInfo", "DisplayModelTextInfo", "WinConsoleTextInfo"):
			base = type(name, (), {})
			self.assertTrue(terminalCopy.isScreenOnly(type("Derived", (base,), {})), name)

	def test_windowsTerminalReadsItsScrollback(self):
		self.assertFalse(terminalCopy.isScreenOnly(type("UIATextInfo", (), {})))

	def test_noTextInfoIsNotScreenOnly(self):
		self.assertFalse(terminalCopy.isScreenOnly(None))


class TestOverlayChoice(unittest.TestCase):
	def setUp(self):
		class Terminal:
			pass

		self.Terminal = Terminal
		self.roles = types.SimpleNamespace(TERMINAL=object(), EDITABLETEXT=object())
		for patch in (
			mock.patch.dict(sys.modules, {"NVDAObjects.behaviors": types.SimpleNamespace(Terminal=Terminal)}),
			mock.patch("controlTypes.Role", self.roles),
		):
			patch.start()
			self.addCleanup(patch.stop)

	def test_theTerminalBehaviourIsChosen(self):
		subclass = type("WinConsoleUIA", (self.Terminal,), {})
		self.assertTrue(terminalReading.isTerminalClassList([subclass, object]))

	def test_aClassGivingTheTerminalRoleIsChosen(self):
		# Windows Terminal read by its notifications has the role and not the behaviour.
		notifications = type("_NotificationsBasedWinTerminalUIA", (), {"role": self.roles.TERMINAL})
		self.assertTrue(terminalReading.isTerminalClassList([notifications]))

	def test_anEditIsNotChosen(self):
		edit = type("Edit", (), {"role": self.roles.EDITABLETEXT})
		self.assertFalse(terminalReading.isTerminalClassList([edit, object]))

	def test_aRoleWorkedOutPerObjectIsNotTakenForTheTerminalRole(self):
		computed = type("UIA", (), {"role": property(lambda self: self.roles.TERMINAL)})
		self.assertFalse(terminalReading.isTerminalClassList([computed]))

	def test_thePluginPutsTheOverlayFirstForATerminal(self):
		terminal = type("WinConsoleUIA", (self.Terminal,), {})
		clsList = [terminal, object]
		plugin.GlobalPlugin.chooseNVDAObjectOverlayClasses(None, None, clsList)
		self.assertEqual(clsList, [terminalReading.TerminalReading, terminal, object])

	def test_thePluginLeavesOtherObjectsAlone(self):
		clsList = [type("Edit", (), {"role": self.roles.EDITABLETEXT}), object]
		before = list(clsList)
		plugin.GlobalPlugin.chooseNVDAObjectOverlayClasses(None, None, clsList)
		self.assertEqual(clsList, before)


class FakeTerminal:
	def __init__(self, text=None, textInfoClass=None, error=None):
		self.text = text
		self.error = error
		self.TextInfo = textInfoClass

	def makeTextInfo(self, position):
		if self.error is not None:
			raise self.error
		return types.SimpleNamespace(text=self.text)


class TestOpenCopy(unittest.TestCase):
	def setUp(self):
		self.opened = []
		self.said = []
		for patch in (
			mock.patch("textInfos.POSITION_ALL", "all", create=True),
			mock.patch.object(terminalReading.ui, "message", side_effect=self.said.append),
			mock.patch.object(
				terminalReading.ui,
				"browseableMessage",
				side_effect=lambda message, **kwargs: self.opened.append((message, kwargs)),
				create=True,
			),
		):
			patch.start()
			self.addCleanup(patch.stop)

	def test_theScrollbackOpensAsEscapedHtml(self):
		terminalReading.openCopy(FakeTerminal("PS C:\\> echo <b>   \n<b>\n\n", type("UIATextInfo", (), {})))
		self.assertEqual(len(self.opened), 1)
		message, kwargs = self.opened[0]
		self.assertEqual(message, "<pre>PS C:\\&gt; echo &lt;b&gt;\n&lt;b&gt;</pre>")
		self.assertTrue(kwargs["isHtml"])
		self.assertEqual(kwargs["title"], "Terminal text")
		self.assertNotIn("sanitizeHtmlFunc", kwargs)

	def test_aScreenOnlyTerminalSaysSoInTheTitle(self):
		screen = type("Derived", (type("DisplayModelTextInfo", (), {}),), {})
		terminalReading.openCopy(FakeTerminal("login as: ", screen))
		self.assertEqual(self.opened[0][1]["title"], "Terminal screen")

	def test_anEmptyTerminalIsSaidNotOpened(self):
		terminalReading.openCopy(FakeTerminal("   \n\n"))
		self.assertEqual(self.opened, [])
		self.assertEqual(self.said, ["The terminal is empty"])

	def test_aFailedReadIsSaidNotOpened(self):
		terminalReading.openCopy(FakeTerminal(error=RuntimeError("COM")))
		self.assertEqual(self.opened, [])
		self.assertEqual(self.said, ["Could not read the terminal"])


class TestTheCommand(unittest.TestCase):
	def test_itIsInInputGesturesWithADefaultKey(self):
		function = terminalReading.TerminalReading.script_openTerminalCopy
		self.assertTrue(function.__doc__)
		self.assertEqual(function.category, terminalReading.SCRIPT_CATEGORY)
		self.assertEqual(function.gestures, ["kb:NVDA+alt+b"])


if __name__ == "__main__":
	unittest.main()
