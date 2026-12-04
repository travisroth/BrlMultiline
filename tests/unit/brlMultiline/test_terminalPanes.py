# Copyright (C) 2026 Travis Roth
# This file is covered by the GNU General Public License version 2.

"""Tests for the terminal panes known, and their timers."""

import types
import unittest

from ._stubs import installStubs, loadPlugin

installStubs()
plugin = loadPlugin()

from brlMultiline import terminalPanes  # noqa: E402

from ._stubs import callLaterQueue  # noqa: E402


def aPane(runtimeId):
	return types.SimpleNamespace(
		windowHandle=7,
		UIAElement=types.SimpleNamespace(getRuntimeId=lambda: runtimeId, CurrentProcessId=4),
	)


class TestReset(unittest.TestCase):
	def setUp(self):
		terminalPanes.reset()
		self.addCleanup(terminalPanes.reset)
		callLaterQueue.pending.clear()

	def test_resetStopsEveryTimerAndForgetsEveryPane(self):
		first, second = aPane((1, 2)), aPane((3, 4))
		terminalPanes.paneOf(first)
		terminalPanes.restartTimer("copy", first, 300, lambda obj: None)
		terminalPanes.restartTimer("settle", second, 800, lambda obj: None)
		timers = list(callLaterQueue.pending)
		terminalPanes.reset()
		self.assertTrue(all(timer.stopped for timer in timers))
		self.assertEqual(terminalPanes._timers, {})
		self.assertNotIn(terminalPanes.paneKey(first), terminalPanes._panes)

	def test_restartingATimerStopsTheOneItReplaces(self):
		obj = aPane((1, 2))
		terminalPanes.restartTimer("copy", obj, 300, lambda obj: None)
		replaced = callLaterQueue.pending[-1]
		terminalPanes.restartTimer("copy", obj, 300, lambda obj: None)
		self.assertTrue(replaced.stopped)
		self.assertEqual(len(terminalPanes._timers), 1)


if __name__ == "__main__":
	unittest.main()
