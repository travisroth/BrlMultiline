# BrlMultiline: tests for the app layout host, through the plugin.
# Part of the BrlMultiline add-on for NVDA.
# Copyright (C) 2026 Travis Roth <travis@travisroth.com>
# This file is covered by the GNU General Public License version 2.

"""Tests for the app layout host: its sliced passes, the key it shows, and the flow in a layout.

The clock is simulated. See docs/design/app-layouts-plan.md.
"""

import unittest
from unittest import mock

from . import test_plugin as harness

from brlMultiline import appLayoutHost  # noqa: E402

import api  # noqa: E402


class LayoutCase(harness.PluginTestCase):
	"""A chat application whose layout the host shows, with the plugin around it."""

	def setUp(self):
		super().setUp()
		harness.CONFIG["appLayouts"] = True
		self.messages = harness.FakeNavigatorObject("Messages", role="list")
		self.app = harness.ScriptedAppModule(harness.chatLayout(self.messages))
		self.focus = harness.focusIn(self.app)
		focusPatch = mock.patch.object(api, "getFocusObject", return_value=self.focus)
		focusPatch.start()
		self.addCleanup(focusPatch.stop)
		self.host = self.plugin.appLayouts

	def show(self):
		self.plugin.event_gainFocus(self.focus, lambda: None)
		harness.callLaterQueue.fire()
		self.assertTrue(self.host.isUp)

	def threePanes(self):
		self.app.answer = {
			"name": "three panes",
			"segments": [
				{"size": 1, "show": harness.FakeNavigatorObject(f"Pane {index}")} for index in range(3)
			]
			+ [{"show": "focus"}],
		}
		self.show()


class TestSlicedPasses(LayoutCase):
	"""A change is read in passes sliced to the time allowed, each reading every pane once and ending."""

	def test_oneChangeStopsSchedulingAfterAWholePass(self):
		self.threePanes()
		clock = [1000.0]
		self.host._resolvedAt = clock[0]

		def read(reveal=False):
			clock[0] += 0.04

		for monitor in self.host.liveMonitors().values():
			monitor.refresh = read
		with mock.patch.object(appLayoutHost.time, "monotonic", side_effect=lambda: clock[0]):
			self.plugin.brlMultilineContentChanged(self.app)
			for _cycle in range(6):
				harness.callLaterQueue.fire()
		self.assertIsNone(self.host._changeTimer)

	def test_aSlicedPassReadsEachPaneOnceAndEnds(self):
		self.threePanes()
		clock = [1000.0]
		reads = []
		self.host._resolvedAt = clock[0]

		def read(index):
			reads.append(index)
			clock[0] += 0.04

		for index, monitor in enumerate(self.host.liveMonitors().values()):
			monitor.refresh = lambda reveal=False, index=index: read(index)
		with mock.patch.object(appLayoutHost.time, "monotonic", side_effect=lambda: clock[0]):
			unfinished = [self.plugin.refreshAppLayoutInTurn(0.03) for _ in range(4)]
		self.assertEqual(unfinished[:3], [True, True, False])
		self.assertEqual(reads[:3], [0, 1, 2])

	def test_aSlowLayoutDoesNotStarveTheReadersPins(self):
		self.pin(0, "Clock")
		self.show()
		clock = [1000.0]
		pinReads = []
		self.host._resolvedAt = clock[0]

		def slowLayout(reveal=False):
			clock[0] += 0.04

		self.host.liveMonitors()["appLayout.0"].refresh = slowLayout
		self.plugin._monitors["display.0"].refresh = lambda reveal=False: pinReads.append(True)
		with mock.patch.object(appLayoutHost.time, "monotonic", side_effect=lambda: clock[0]):
			for _cycle in range(5):
				self.plugin.refreshMonitorsInTurn(0.03)
		self.assertTrue(pinReads)


class TestTheKeyShown(LayoutCase):
	"""A key shown is kept as it was, so a key changed on the same object replaces its monitor."""

	def test_aKeyChangedInPlaceReplacesTheMonitor(self):
		self.messages.brlMultilineShowKey = "message A"
		self.app.answer = harness.chatLayout(lambda: self.messages)
		self.show()
		old = self.host.liveMonitors()["appLayout.0"]
		self.messages.brlMultilineShowKey = "message B"
		self.host.resolve()
		self.assertIsNot(self.host.liveMonitors()["appLayout.0"], old)


class TestTheFlowInALayout(LayoutCase):
	"""The flow setting is answered while a layout asking for the flow is up."""

	def mailLayout(self):
		self.app.answer = {
			"name": "mail",
			"segments": [{"size": 3, "show": "focus", "flow": True}, {"show": self.messages}],
		}
		self.show()

	def test_turningTheFlowOnStartsItInTheLayout(self):
		self.mailLayout()
		self.assertIsNone(self.plugin.flowBand)
		self.plugin.script_toggleFlow(None)
		self.assertTrue(harness.bmConfig.isFlowEnabled())
		self.assertIsNotNone(self.plugin.flowBand)
		self.assertIs(self.plugin.flowBand.segment(), self.plugin.container.segmentForKey("appLayout.0"))

	def test_turningTheFlowOffStopsIt(self):
		self.mailLayout()
		self.plugin.script_toggleFlow(None)
		self.plugin.script_toggleFlow(None)
		self.assertFalse(harness.bmConfig.isFlowEnabled())
		self.assertIsNone(self.plugin.flowBand)
		self.assertTrue(self.host.isUp)

	def test_aLayoutNotAskingStillKeepsTheFlowWaiting(self):
		self.show()
		self.plugin.script_toggleFlow(None)
		self.assertIsNone(self.plugin.flowBand)


if __name__ == "__main__":
	unittest.main()
