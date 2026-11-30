# BrlMultiline design documentation

This folder is the durable memory for the BrlMultiline add-on. It exists so that
the project can be picked up again after a long gap, by the author or by an assisting
agent, without re-deriving decisions from the source.

Each plan keeps its own status, and is the authority on it. Where a summary below mentions how
far a plan has got, it is a pointer, and the plan wins where they differ.

Read the files in this order:

1. [port-plan.md](port-plan.md) — what is being built, in what order, and what is done so far.
   Start here.
2. [nvda-api-notes.md](nvda-api-notes.md) — how NVDA's braille subsystem works as of
   NVDA 2026.3, and specifically the things that are easy to get wrong. This is the
   reference that keeps the add-on honest against a moving upstream.
3. [architecture.md](architecture.md) — the design of the add-on itself: segments, the
   container, the compositor, and why they are shaped the way they are.
4. [legacy-inventory.md](legacy-inventory.md) — an audit of the 2023 `brailleMultiline`
   prototype this work supersedes, including the specific defects found in it. Useful
   when deciding whether an old idea is worth revisiting.
5. [virtual-display-plan.md](virtual-display-plan.md) — feasibility findings and the plan
   for driving several physical displays as one, so that a second display can serve as a
   segment. All of it — the driver, its gestures and the add-on's arrangement of a composite
   display — is in daily use on a Monarch and a Focus 80 together, which is the configuration
   the rest of the work assumes. Read it before touching braille display drivers, and keep its
   phase markers current rather than repeating them here.
6. [spatial-reading-plan.md](spatial-reading-plan.md) — the design for presenting a document
   across the rows as one flow rather than a line per segment, and the open questions it
   still has. Every milestone in it is built and unit tested, and milestones 0 to 3 and 5
   to 7 have been confirmed on hardware; read it before touching the flow subsystem.
7. [structured-presentation-plan.md](structured-presentation-plan.md) — the design for
   showing content that has a shape: trees with depth, tables with columns, and the
   recognition step that decides how a particular thing is presented rather than merely
   whether it flows. Trees and tables are built and on hardware, and tables are feature
   complete for now — recognised, laid out in columns, paged, arranged, saved, and applied
   again by themselves. For a display with no band, it also covers a table's row drawn on one
   line, in browse mode, list views and worksheets. Read it before extending `flowObjects.py`,
   `flowRender.py` or `tableRowLine.py`.
8. [tactile-graphics-plan.md](tactile-graphics-plan.md) — feasibility findings and the plan
   for drawing on the Monarch through the HID braille connection the add-on already has.
   Covers what the HID standard does and does not offer, the Monarch's pin geometry, why the
   DotPad's approach is the inverse of the one we need, and the hardware runs that found an
   undocumented 480 byte output report matching the Monarch's pin count exactly. Phases 0 to 4
   are on hardware: the pin report, the drawing API in `pinBuffer.py`, the graphics mode in
   `graphics.py` and `graphicsMode.py`, bar charts from an Excel selection, and the glyph
   phase that draws a role or a state as a shape in an ordinary braille line. The later phases,
   other chart types and images from the screen, each give their status at the head of their
   section. Read it before writing any code that sets dots rather than characters.
9. [monarch-driver-plan.md](monarch-driver-plan.md) — the design of `brlMultilineMonarch`, a
   braille display driver that subclasses NVDA's HID braille driver and drives the Monarch
   through its pin report instead of its cell reports. Gives graphics, a choice of 8 or 10
   line pitch, touch at pin resolution, and Bluetooth that survives a dropout. Built, and
   confirmed on hardware: it opens the device, draws through report 0x21, and routes
   correctly at both pitches. Read it before touching that driver package.
10. [layered-keys-plan.md](layered-keys-plan.md) — the plan for layers of key bindings per
   braille display and for the keyboard, turned on by a key and chosen by what is on the
   display, with an editor modelled on NVDA's Input Gestures dialog. Phases 0 to 3 are built;
   each phase's section says what it built and what has been tried on hardware. Read it
   before adding any command that changes what a key does while something is on.
11. [chart-point-plan.md](chart-point-plan.md) — the plan for stepping through a chart's
   points with keys, and for guide lines that show where the marked point is: a level line
   across the plot at its value and a line up and down at its position. Taken from the
   Dot Pad add-on's trace line and adapted to charts without a drawn value axis. Built, and
   stepping is confirmed on hardware; the guide texture trial is still to do. Read it before
   changing `Drawing`, the chart describers, or `GraphicsMode.render`.
12. [excel-chart-plan.md](excel-chart-plan.md) — the plan for drawing an Excel chart from the
   chart's own definition rather than from selected cells, and for keeping the chart stepper on
   the same point as NVDA's own chart navigation, both ways. Builds on NVDA's Office chart objects
   rather than replacing them. Built, unit tested and working on hardware. Read it before
   changing the chart seam in `appModules/excel.py`.
13. [layout-overview-plan.md](layout-overview-plan.md) — the plan for a picture of a web page's
   or a window's main areas, drawn as labelled boxes in their real positions, found without AI
   from landmarks, structure, link density, position and geometry. The probe in
   `spikes/layoutOverviewProbe.py` has answered its open questions. The overview runs in the
   add-on, for web pages and for windows through UI Automation; "Order of work" says which steps
   are done and which have been tried on hardware. Read it before writing code that reads object
   rectangles from browse mode, or before changing a rule in `layoutRegions.py`.
14. [app-layouts-plan.md](app-layouts-plan.md) — the design for letting an app module arrange
   the free rows of the display around where the focus is, such as a Teams chat history above
   its compose box or an Outlook reading pane beside its message list. Built, with a Teams chat
   layout in that add-on, and tried on a Focus 80 and a Monarch.
   Read it before extending the app module API in the readme's developer section.
15. [pinned-quick-nav-plan.md](pinned-quick-nav-plan.md) — the plan for browse mode's quick
   navigation keys in a pinned document, from the display it is on, without moving the focus or
   the caret. Built, and first released in 2026.3.0.
16. [pin-places-plan.md](pin-places-plan.md) — the plan for pins that make their own room from the
   pinned objects dialog, sharing a place such as the other display and dividing it again as pins
   come and go, so a reader need not set up segments beforehand, and for setting pins aside for
   now. Built, unit tested and working on hardware.
17. [braille-viewer-plan.md](braille-viewer-plan.md) — the plan for a viewer that shows a sighted
   teacher or tester every row, segment, member and pin, since NVDA's Braille Viewer forces one
   row, and for simulated mode, the combined display with no displays configured, which lets a
   tester run the add-on as a Monarch, a Focus 80 or both with no hardware. Built, unit tested and
   tried in NVDA. Read it before touching `pre_writeCells` or the combined display's
   members.
18. [table-snapshot-plan.md](table-snapshot-plan.md) — the plan for measuring a browse mode
   table's columns from one read of the document rather than a read of every cell, walking the
   cell fields NVDA's buffer already has and measuring their text through liblouis as now.
   Built and tried in NVDA, where it measures the watchlist about ten times faster. Read it before changing how `flowTableSource.measure` reads cells.
19. [findings-from-code.md](findings-from-code.md) — hardware reports, review findings and earlier
   designs that were recorded only in code comments until the comments were trimmed, grouped by
   subsystem, each with the commit that holds the original wording. Read it when a rule in the
   code seems stricter than it needs to be.
20. [review-flow-plan.md](review-flow-plan.md) — the plan for a flow that follows NVDA's review
   cursor when braille is tethered to review, as it follows the caret when tethered to focus, for
   reading a terminal's output a line at a time while more arrives. Built, and every phase
   confirmed on the Monarch, including holding the reader's place against output. Read it
   before changing how the flow decides where the reader is.
21. [terminal-plan.md](terminal-plan.md) — the plan for reading a terminal by its structure: a
   browse mode copy of the buffer, going to where the latest command's output starts, and moving
   from command to command, through one overlay class for Windows Terminal, the console and
   PuTTY. Phases 0 to 2 built: the probe, the browse mode copy, and marks with commands to go to
   them. Read review-flow-plan.md first.

## Project background

NVDA's braille support was designed around a single line display. Content is written to
one flat buffer, and the display shows a window onto it, following the focus. On a
multi line display such as the Humanware Monarch, that model wastes the extra rows: NVDA
2026.1 will flow one buffer's text across the rows, but it is still one thing at a time.

This add-on divides the display into independent segments. Each segment holds its own
regions, scrolls on its own, and can be pointed at a different object. The goal is to
present information spatially — a list with several items visible at once, a document
with the lines around the caret visible, a monitored object pinned in place while focus
moves elsewhere.

## Target hardware

Development targets two displays with deliberately different geometry, to keep the
design from over-fitting to either:

1. Humanware Monarch — 8 rows of 32 cells. Segments are groups of whole rows.
2. Freedom Scientific Focus 80 — 1 row of 80 cells. Segments are column slices of that
   single row, which is genuinely useful at 80 cells (two 40 cell working areas).

Note that the Focus 80 cannot be used to simulate the Monarch. See the "Simulating a
multi row display" section of [nvda-api-notes.md](nvda-api-notes.md) for why.
