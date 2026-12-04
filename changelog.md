# Changelog

## 2026.3.4

Added:

- **The flow follows the review cursor.** With braille tethered to review, the flow now reads at
  the review cursor instead of the caret, so NVDA's review commands by line, word and character
  move the band as the arrow keys do in browse mode. Panning and stepping take the review cursor
  with them, and routing moves it to the cell pressed, moving the caret too only where NVDA's
  "move system caret when routing review cursor" setting says so. Where a flow cannot read the
  review cursor, as in screen review, the band's rows show NVDA's own review.

- **Reading a terminal.** Windows Terminal, the console and PuTTY get commands of their own:
  - NVDA+Alt+B opens everything the terminal holds in browse mode, where output arriving does
    not move it. Each command's line is a heading, and so is each turn in a chat program such as
    Claude Code.
  - NVDA+Alt+Shift+B opens the latest output alone.
  - NVDA+Alt+O moves the review cursor to where the latest output starts; pressed twice, to the
    line Enter was pressed on. It says "Still waiting for output", "No output" or "Output not
    found" rather than guess.
  - NVDA+Alt+Page Up and Page Down move between commands, and NVDA+Alt+Shift+O goes from a
    command's line to its output.

  Commands are found by watching Enter, and by the reader's prompt, which is learned after a
  couple of commands where it is not a familiar shape.

- **Your place held in a terminal.** Once you review output, pan or route in a terminal, output
  that keeps arriving no longer pulls the review cursor and the display back to the prompt. Any
  key that is not reading gives the display back. If you tethered braille to review yourself,
  with NVDA+Control+T, typing keeps your place too, and Enter gives it back. This works on a
  single-line display as well.

- **A terminal's layout.** With "Let applications arrange this display" on, a terminal on a
  display of three rows or more shows its output in the rows above and the line you are typing
  on at the bottom, two rows on a display narrower than 40 cells such as a Monarch. While you are
  not reviewing, the output ends just above your prompt, as the screen shows it, so the prompt
  is not shown twice, and a blank line takes one row. When output arrives below a place you are
  holding, the last cell of the input line shows dots 3, 6, 7 and 8. Spread across a Monarch and
  a Focus 80, the output goes on the Monarch and the input line on the Focus 80, whichever holds
  the focus.

- **Rows on one line in list views and worksheets.** "Table: Toggle showing the table's rows on
  one line" now works in list views such as File Explorer's Details view, Outlook's message list
  and classic lists, and on Excel worksheets, not only in browse mode tables. A worksheet's row is
  read in one call and leaves out hidden columns; a row too wide to read whole shows the 64 cells
  around yours, and panning carries on along the row.

- **A cell's formula in Excel's braille line.** A cell that holds a formula shows it after its
  headers, such as "1200 B2 Q1 =SUM(B3:B9)", so it can be checked without the formula bar.

- **App layouts may say their focus part needs rows.** For add-on authors: a focus segment may
  set `"needsRows": True`, and a spread layout tells the app module each display's rows and cells
  in `area.displays`. See the readme.

Changed:

- **Panning out of a table laid out in columns.** Panning at a table's first or last row now
  leaves the table, as the arrow keys do. "Keep panning inside a table laid out in columns" in the
  flow settings keeps the old behaviour.

- **App layouts kept on a one-row display.** With "Spread app layouts across combined displays"
  off, a layout now stays on the display holding the focus even when that display has one row,
  such as a Focus 80 beside a Monarch, and the Monarch keeps your own arrangement. Before, such a
  layout was always split. To keep Teams' history or Outlook's reading pane on the Monarch with
  the focus on the Focus 80, turn spreading on, in the application's profile if you like. The
  command that turns spreading over now takes effect at once, even with no layout up.

- **Flash messages stay on the display you chose for the focus,** with messages set to follow the
  focus, even when an application's layout puts its main part on another display.

- **Faster tables in browse mode.** A table's sampled rows are measured from one snapshot,
  about ten times faster on a watchlist in Chrome, and at most 160 characters of a cell are
  measured, so a huge cell no longer slows a table down.

Fixed:

- **A table row taller than the band** can now be panned through to its end, rather than only
  its first four rows.

- **A column named after a nested table's header,** such as a column headed "Details" named
  "Qty", now takes its own table's header.

- **A header in a column drawn without capital signs** no longer asks for room it does not use,
  which could push another column onto the next page.

- **A cancelled read in a table** shows NVDA's own line for that moment, or leaves you where you
  were when panning, rather than a row of empty cells or a jump to the next row.

- **A key bound to a display that is not connected** no longer scrolls the display holding the
  focus in its place, and a reopened Monarch is no longer reported available before it takes a
  write.

## 2026.3.3

Added:

- **Scroll commands for the display a key is on.** New unassigned commands, "Navigation: Scrolls
  segment 0 of this display forward" and "back", and the same for segment 1 and up, count
  segments from 0 on the display the key is on, whatever else is connected. A key on the second
  display goes on working when the first is unplugged, and a display's own keys can reach each of
  its segments in an app layout. The existing "Scrolls segment 0 forward" commands still count
  across all the combined displays. Tried with the Focus bumper bars and the Monarch pinned.

Changed:

- **Faster tables in Chrome, Edge and Firefox.** A web table is now found once per build or page
  turn rather than once per cell. On a table of 20 by 21 cells in Chrome, showing the table went
  from about 2.5 to 1.3 seconds, and turning a page of columns no longer shows a delay.

Fixed:

- **A pinned table keeps its layout.** A table pinned to a display was read in the general
  settings' columns, ignoring a layout arranged or saved for it. It now uses the layout made for
  that table, and a table with a saved layout is pinned in columns without asking. Tried on the
  Monarch.

- **Symbols on a pinned web page.** On a pinned page, rows other than the reader's own could lose
  a symbol such as the visited link shape a moment after it was drawn, leaving its first letter
  on the display, as the page was re-read. The symbols now stay.

- **A display that is reconnecting.** A Monarch that drops its Bluetooth connection is no longer
  reported as in use. The BrlMultiline displays settings say it is reconnecting, and moving the
  focus to it says the display is not responding. It keeps its rows, and what was on it comes
  back when it reconnects.

## 2026.3.2

Added:

- **The BrlMultiline viewer.** A window for a sighted teacher, colleague or tester, in NVDA's
  Tools menu and on a new unassigned command. Where NVDA's own Braille Viewer shows one row, and
  makes a multi-line display show one row while it is open, this shows every row of every
  display, each display labelled, segment outlines, the text behind each row under its braille,
  flows and pinned objects included, and the pins of a drawing. Resting the mouse on a cell
  routes to it. It opens without taking the focus, can open when NVDA starts, and shows nothing
  while Windows is locked. Its checkboxes are in the tab order. If NVDA's own viewer is opened on
  a display of several rows, the add-on says that it shows one row. Tried in NVDA.

- **Copying the braille on the displays.** A new unassigned command copies what the viewer shows
  to the clipboard, with the viewer open or not: each display's name, each row as Unicode
  braille, and the text behind that row below it. For a blind developer checking what a script
  shows in braille without a braille display.

- **Trying the add-on without a braille display.** The combined display, "BrlMultiline: several
  displays as one", with no displays chosen now simulates a Monarch of 8 rows instead of failing,
  and says so. Two simulated displays can be added in the BrlMultiline displays settings, beside
  real ones, and each one's model chosen in NVDA's braille settings: a Monarch of 8 or 10 rows, a
  Focus 80, 40 cells, or a custom size. Flow, segments, pins, drawings and key layers all work on
  them. The keyboard gains a Simulated display layer: the up and down arrows pan, left and right
  are the Monarch's zoom keys, g draws a picture, Shift+g takes it off, and c copies the braille.
  Keyboard layers saved earlier are given it. Tried in NVDA with simulated Monarchs of 8 and 10
  rows.

- **Pinning from a dialog.** One new unassigned command opens a dialog that names the navigator
  object, offers the segments it can be pinned to, pins on Enter, and lists the pins with a
  Release button, so the Monarch needs one key rather than two for every segment. In browse mode
  a pin is named after its page.

- **Pins that make their own room.** The dialog also offers places: above or below the focus, or
  another display in a combination. Pins there share the place equally, or take a size you
  choose, and can be resized, moved and released from the dialog. The flow keeps to the rows
  they leave. Pins can be set aside for now, giving every row back to the focus, and shown again
  where they were. A pin read as a flow keeps its place, down to the row within a wrapped table
  row or list item, through resizes and moves of the focus between displays.

Fixed:

- **Symbols on a pinned object.** On a pinned object of several parts, such as a link on a page,
  a symbol such as the visited link shape could be drawn a few cells along, or not at all,
  leaving its first letter, such as v, on the display. Flows were not affected.

- **The Monarch closing under a write.** Closing the Monarch, as when switching displays or
  quitting NVDA, now waits for a write in progress, so the driver never writes to a closed
  device. On NVDA versions with NVDA's own fix for overlapped I/O, from 2027.1, a retired
  display driver is no longer kept alive.

## 2026.3.1

Fixed:

- **Pinned objects no longer show while Windows is locked.** NVDA clears the braille display as
  Windows locks, but a pinned object, or a segment of an app layout, put its content straight
  back, so a pinned email or chat could be read on the display of a locked machine. A pin whose
  object is below the lock screen now goes blank as Windows locks, is not read while it stays
  locked, and comes back where it was panned to as Windows unlocks.

## 2026.3.0

First version built against NVDA 2026.3, replacing an earlier prototype written for
NVDA 2023.

Added:

- **Letting an application arrange the display.** A new setting, "Let applications arrange this
  display", off by default and settable per profile, allows an application's NVDA add-on to
  arrange the rows no pinned object holds around where the focus is, such as a chat's messages
  above its compose box. The layout follows the focus: it comes up once the focus settles, stays
  while you move inside it, and goes when you leave, with a flow waiting and its place kept. A
  new debug command reports what the focus's application would arrange, and a new unassigned
  command sets app layouts aside until NVDA restarts. With several displays combined, the focus
  stays on the display you put it on. A second setting, "Spread app layouts across combined
  displays", and a command to turn it over, put the focus alone on its display and the rest of
  the layout on another; set in a profile, it chooses for one application. The Teams add-on
  offers a chat layout. Keeping the focus on its display and spreading are both tried on a
  Focus 80 and a Monarch combined, in Teams.

- **Stepping through a chart, with guide lines.** New commands move through a chart one point
  at a time, saying each point in the words a press on it gives, and go to its first and last
  point. On a magnified chart the view turns a page to keep the point on the display. While a
  point is marked, sparse guide lines cross the plot at its value and its position, notching any
  taller bar they pass through. On the Monarch they are in the chart layer: Space with dot 4 and
  dot 1, Space with dots 1 2 3 and dots 4 5 6, u to unmark and l to move the level line.
  Panning lets the mark go, so the next step starts at an edge of what is shown: the first point
  going on, the last going back. A zoom that leaves the marked point off the display moves the
  mark to the nearest point still shown, and says it. Pressing a routing key on a point marks
  it as well as saying it, so the next step goes on from the point you pressed. Stepping from a
  press tested on the Monarch.

- **Excel's own charts, following NVDA's chart navigation.** On an Excel chart, the chart command
  draws that chart from its own definition, with its title and without the dialog: line charts,
  single series column and bar charts, and stock charts, including high, low, close charts as
  price bars without the open tick. Arrowing through the chart's points with NVDA marks the same
  point on the display, and stepping or pressing on the display moves NVDA's place to match.
  NVDA's own chart navigation also says values and changes without arithmetic noise:
  "increased by 3", not "increased by 3.0000000000000004". The clean speech is tested on
  hardware; the drawing and the following are not yet.

- **A drawing takes the whole display when the focus is elsewhere.** With two displays combined
  and the focus on the other one, a chart or picture on the Monarch no longer keeps a braille
  line beside it that showed nothing; it gets every row. A display that also holds the focus
  keeps the line, as before, and the show or hide command still switches it either way. Tested
  on the Monarch.

- **Price charts longer than the display.** Open, high, low, close bars and candlesticks need
  four pins a period, so a 96-pin display holds 24. A longer selection was refused, and the
  refusal was talked over by the focus returning from the chart dialog, so nothing seemed to
  happen. It now opens on the most recent periods, says how many of how many are shown, and
  pans or steps back through the rest. Answers to the chart dialog are now said after the focus
  comes back, and a refused chart is logged. Tested on the Monarch.

- **Rows a combined display's member physically has.** In BrlMultiline displays, a display
  whose driver reports one row can be given the rows it really has. An Orbit Slate 340 on the
  standard HID driver reports 120 cells in one row; set to 3, the combined display uses it as
  3 rows of 40, with writing and routing keys unchanged, so segments and the flow can use its
  rows.

- **Full display scroll for caret.** A new flow setting, off by default. When the caret moves
  past the bottom or top of the display, the new item goes to the opposite edge and the display
  fills with the items beyond it, a display at a time, the way the Monarch's own software
  scrolls a list. Applies in browse mode, editors, lists and trees.

- **Images on web pages are drawn from their own files.** Drawing the picture here now asks the
  browser where an image's file is and loads it, so the picture is at its full size and works
  with the screen curtain on, with no need to copy it from the context menu, which was unreliable
  to reach by routing the mouse and right-clicking. Loading happens in the background, and if the
  file won't load, the picture is copied from the screen as before. Chrome gives the address;
  other browsers are asked a second way, and fall back to the screen if they don't answer. Only
  web and embedded image addresses are loaded, never files or network shares named by a page.
  Needs Pillow.

- **Fixes from a review of the picture features.**
  - A photo copied to the clipboard that is stored sideways, as cameras do, was turned the right
    way up and then squeezed back into its stored shape. It keeps its shape now.
  - Pressing a routing key where two coloured lines are close together could name a blend of
    the two, purple for red beside blue, and drawing only that colour then drew nothing. The
    colour named is now the one of the line nearest the middle of your press.
  - Single lines said there was nothing to draw in a line that differed from its background
    only in colour, such as red on a green of the same brightness. For a picture in colour, it
    now finds lines by how different they are from the background, which leaves drawings in
    black and grey on white exactly as they were.
  - A style that could not be drawn still became the selected style while the old drawing
    stayed on the display, so the next press of the style key skipped ahead. The style now
    changes only when the new drawing is shown.

- **A picture too detailed to read no longer tells you to magnify when you can't.** On a logo
  with small lettering, the display said "magnify to read it" and the zoom key then said there
  was no more detail to show. Now the advice to magnify is given only when a zoom is possible;
  otherwise you are told the picture is too detailed at this size, and, for a picture copied
  from the screen, that drawing it from the clipboard may give more to work with.

- **Pictures magnify as far as their pixels allow.** A picture stopped at eight times its fitted
  size however many pixels it had, because a limit meant for drawings whose dots grow when
  magnified was applied to pictures too, and a picture is redrawn from its pixels at every zoom
  instead. A large picture can now go to sixteen or thirty-two times.

- **A picture can be drawn from the clipboard.** A new command draws an image you have copied,
  with Copy image in a browser, or an image file copied in File Explorer. It works with the
  screen curtain on, nothing on top of the picture on screen gets into it, and the image is used
  at its own size, so there is more to magnify. Transparent parts are drawn as white and photos
  are turned the right way up. It has no key by default. Needs Pillow, and says so without it.

- **Pictures have their colours.** A routing press on a picture names the colour under your
  finger before where it is: the line or shape's colour if you are on one, the background's if
  not. A new command, c on the Monarch's picture layer, then draws only that colour, in any
  style, keeping your place, and pressing it again brings every colour back: one series of a
  chart, the rivers on a map. Outlines now find edges in colour as well as brightness, so a red
  shape on a green of the same brightness has an outline where before there was nothing to
  draw. Needs Pillow.

- **Blank margins are left out of a picture.** Padding around a diagram or a logo in the middle
  of a banner used to take its share of the display; the drawing now starts from what is in the
  picture, with a little room round it, so the content is larger. Positions you hear are still
  across the whole picture.

- **Pictures keep more detail when Pillow is there**, 1.44 megapixels rather than 360,000, which
  is one more doubling of magnification before a pin stands on a single pixel. (That doubling
  depends on the fix above: before it, every picture stopped at eight times.)

- **Pictures can be drawn as single lines.** A fourth picture style, between outlines and
  brightness, that draws each line in a picture once, down its middle. Outlines draw a stroke as
  two lines, one on each side of the ink; a hexagon drawn with a pen is now six sides under the
  finger rather than twelve. Filled shapes are drawn round their outside. Fine lines are kept
  when a picture is shrunk a long way to fit, where before they could average away to nothing.
  It is second on the cycling key, and l draws it directly on the Monarch's picture layer.

- **Pictures are copied and shrunk with Pillow when NVDA has it.** Installed NVDA builds carry
  the Pillow image library, although NVDA itself does not use it. The add-on now uses it for the
  work that touches every pixel: turning a capture grey is about thirty times faster, and a
  large capture is averaged down by area rather than shrunk by Windows during the copy, which
  treated colours oddly. Because Pillow is not part of NVDA's add-on interface, everything still
  works without it, the old way, and the tests run both ways. Earlier notes in this project that
  said Pillow was not in NVDA were wrong and are corrected.

- **One table's headers can be left out of speech.** For the table whose headers are a paragraph
  of help text, without a profile for its site. A new command, pressed in a table, stops speaking
  that table's row and column headers until the page is loaded again; pressing it again speaks
  them. Braille, NVDA's own setting and your profiles are unchanged, and it works with or without
  a flow, on a single-row display too, and in list views, grids and Excel as well as on the web.
  A second command saves it into the table's saved layout, so the table is heard that way every
  visit, and the layout manager can set it to none, row headers only or column headers only. A
  layout saved only for this does not lay the table out in columns.

- **A table's row can be read on one line, cells divided by bars.** For a display of one row,
  where there is no room for columns and NVDA shows one cell at a time. A new command, pressed in
  a browse mode table, puts the whole row the cursor is in on the line — `AAPL | 310.34 | +1.2` —
  whenever you are in that table. The arrow keys move by cell and row as before, panning crosses
  the row and then moves to the next or previous one, and a routing key moves to a cell. A saved
  table layout's columns and order are kept. Pressing it again, or outside a table, stops.

- **Lines can be shown unwrapped, one to a row, for code.** A new flow setting, which a profile can
  hold, draws every line of the document on one row however long it is, so the indents down the
  left of the display stay with their lines. Two commands pan every row across by the display's
  width together, and a line too short for that part goes blank; on the Monarch the zoom keys do
  it, from a layer that comes on by itself while lines are unwrapped. A caret moved to a part of a
  line that is not showing brings the display to it. A third command turns it over for the time
  being, since one file wants both, and that choice lasts until the setting itself changes.

- **Saved table layouts can be managed.** A new command lists every saved layout, the ones for
  the table you are in first, with its name, address, how strictly it matches and when it was last
  used, and can point one at the table you are in, copy it there, rename it, edit its address or
  delete it. Found when a watchlist stopped coming up laid out because the site changed its
  address, and nothing could say which saved layout had been its own. Web layouts now match by
  site and path whatever the query string says, column settings follow a column the site moves,
  every layout lives in the base configuration whatever profile is active, and a layout that does
  not apply says why in the log. Layouts saved before are kept and named the next time their table
  is seen.

- **Line charts are easier to read with several lines.** With three or four lines the first is
  drawn two pins thick. A new key zooms to exactly one pin per point, and any zoom spaces its
  points evenly instead of in uneven gaps. Two keys step through each line alone and the first
  line with each of the others, keeping the zoom and your place. A press now covers about a
  fingertip, two columns and three rows each way, and reads every line inside it at the same
  day, where before it could miss a line a column away.

- **The flow comes back after a profile switch in the same document.** With a profile for VS Code,
  going to NVDA's menu or a settings dialog and back left the band showing only the focused line
  until you switched applications. The switch rebuilds the display, and the flow that was kept
  was never put back on it. A browser without a profile never rebuilt, so it came back at once.
  It now also comes back drawn the way the new profile says, with its indent style and focus mark,
  and is read afresh from the cursor if that profile gives the band a different number of rows.

- **Panning a zoomed chart reaches the last point.** Panned hard right, a chart could stop one
  period short of the end of its data, so a year of prices never showed its last close. It
  depended on how the rounding fell for that many points, and bar and price charts could lose the
  last period the same way.

- **Graphics keys moved into layers, freeing the Monarch's keyboard.** Only show or hide a drawing,
  chart the selection and draw the picture are still bound for good. Magnify, shrink, pan and the
  braille line keep their space with dot 7 and dot 8 chords but only in the graphics layer, which
  comes on with a drawing. New chart and picture layers come on instead of it for those drawings
  and add plain letters: o, v and v with dot 7 on a chart; o for outlines, b for brightness and r
  for reversed on a picture, each style now reachable directly as well as by cycling. Turning the
  chart layer off no longer brings the graphics layer on in its place. Layers you saved before
  this are given the new layers and chords once, keeping everything you changed, and a picture is
  no longer taken for a chart when its layer is chosen.

- **Layered keys, experimental.** A key on a display or the keyboard can mean something else
  while a layer is on, per display and independently: the Monarch's left d-pad pans a drawing
  with its graphics layer on and reads again when it is off, and the Focus 80 is not affected. A
  key a layer does not use does what it always does. The layer key turns on the layer for what is
  on the display. The Monarch and the keyboard ship with a reading layer and a graphics layer,
  and a layered keys dialog, modelled on Input Gestures, edits them. The Monarch's graphics layer
  comes on by itself with a drawing, and a table layer moves by cell from the Monarch's d-pad.

- **The Monarch's two d-pads can be bound separately, and its zoom keys have names.** NVDA
  names a key by what it is and not by where it is, so both pads arrived as `dpadUp` and could
  only ever do the same thing. The Monarch driver now adds `leftDpadUp`, `rightDpadUp` and the
  rest, and `zoomIn` and `zoomOut` for the keys NVDA called `brailleUsage544` and
  `brailleUsage545`. NVDA's own names are still offered after them, so every existing binding
  keeps working and both pads stay the arrow keys until you bind one.

- **Pictures from the screen, drawn on the pins.** Point at something — on a web page, the
  graphic NVDA just told you about — and press the key: its rectangle is copied off the screen
  and comes back as outlines or as a silhouette. Not restricted to things NVDA calls a graphic,
  since a diagram in a canvas, a map and a chart published as a picture all report roles that
  say nothing, and a reader who has pointed at something has said what they want more clearly
  than a role would. Good for line art, logos, diagrams and maps; adequate for high contrast
  photographs; poor for everything else, and it says so rather than being tuned forever.

- **A picture is drawn from what is in it, not to a fixed density.** The amount of the panel a
  picture may raise is a ceiling now rather than a target, so a drawing with one shape in it
  comes back as that shape instead of having its outline widened until the panel was a sixth
  full. Outlines are thinned to a single pin and grown back along themselves so that a contour
  is never broken, the margin beside a letterboxed picture is never examined and so can never
  be drawn, and a zoom into a part of a picture that holds only background says so instead of
  filling the panel with texture.

- **Magnifying goes one step further.** The zoom used to stop exactly where a pin stood on a
  single captured pixel. A pin is a small thing to read a shape with, so it now goes one step
  past that: no new detail appears, because there is none left in the capture, but the shape
  under your hand gets bigger.

- **Contours are not taken to pieces to fit the panel.** Where a picture holds more edge than
  the pins can carry, the detector asks for fewer edges rather than deleting parts of the ones
  it found — a line that stops and starts again says something about the picture that is not
  true. A picture too dense for that to work says so and suggests magnifying.

- **Changing the style keeps your place.** Switching between outlines and brightness used to
  put you back at the whole picture, which is the opposite of useful when the reason to switch
  is to feel the same part drawn both ways.

- **Giving the drawing the whole panel is all or nothing.** If the figure will not draw at the
  new size, the braille line stays where it was rather than the display reporting one thing
  and showing another.

- **A zoom that will not happen says why.** Pressing zoom and hearing the same sentence back
  is indistinguishable from a key that is not wired up. A refused zoom now names the reason —
  the magnification ladder has run out, the drawing is already as large as the pins can show,
  or there is no more detail in it — and for a picture it adds how many screen pixels were
  captured, which is the thing that actually limits how far a small toolbar can be magnified.

- **Wide pictures are measured properly.** A toolbar or a menu bar is far wider than it is
  tall, and the yardstick a picture is judged against was collapsing on the short side for
  anything that shape — so the check that tells a part of a picture with something in it from
  a part with only background was silently doing nothing on most of what a reader points at.

- **Zooming through an empty part of a picture works.** The middle of an outlined shape has
  nothing in it, and zoom keeps what is under your hand under your hand, so zooming into a
  hexagon lands on nothing. That part of the picture is now drawn as what it is — blank — and
  the display says "only background here" on the zoom and on every pan that stays in it, so
  you can carry on panning until an edge arrives. Only a window may be blank this way; a
  capture with nothing in it at all is still refused outright.

- **One key cycles outlines, brightness, and brightness reversed.** None of the three can be
  chosen in advance — the same picture drawn two ways is two entirely different panels — so the
  answer is a key to press rather than a question nobody could answer. It re-draws the pixels
  already captured rather than copying the screen again, so a page scrolling underneath you
  does not silently become the picture you are reading.

- **How much of the panel a picture raises is decided by the hand, not by the pixels.** A fixed
  threshold raises everything on a high contrast logo and nothing on a soft photograph, and a
  reader cannot tell those two failures apart: both are a panel that says nothing. So the cut is
  taken wherever it leaves a readable fraction of the pins raised, whatever the picture's
  contrast. Which side of a silhouette is the subject is worked out rather than assumed, so a
  white logo on a dark header comes out as the logo and not as a hole.

- **A picture zoomed in is composed again from its pixels rather than magnified.** The capture
  is kept at its own resolution, so a quarter of a picture is that quarter reduced from its own
  pixels — genuinely more detail, as far as the capture goes and no further. It is the first
  drawing with an up and a down: a chart refits its value axis to whatever it is showing, so it
  never has anything above or below the panel, while half a photograph is still half a
  photograph.

- **A chart no longer takes a column of prices for a column of dates.** Excel stores a date as
  a serial number, so the way a date is told from data is that the cell shows something other
  than the number it holds — which is also true of every number the sheet has formatted. A
  first column shown as "$1,000", or as a percentage, or rounded to two decimals, was therefore
  read as labels and dropped out of the chart. A formatted number is still a number; a date is
  what does not read as a number at all.

- **A spreadsheet is asked whether the first row of a selection names the columns**, where it
  is in a structured table and can answer. Nothing in the values can: a table headed
  "Metric, 2025, 2026" over "Sales, 10, 20" is cell for cell the same shape as a table of years
  and figures, and guessed wrong it charts 2025 and 2026 as data points. For a plain range the
  guessing is unchanged.

- **A line that fills the band exactly no longer skips the row after it.** Every reading unit
  NVDA hands over ends with a space it adds on purpose, in case the caret is at the end of the
  line. It is a cell like any other, so a link whose text filled all thirty-two cells needed
  thirty-three, and the wrap gave that one blank cell a row to itself — an eighth of a Monarch
  spent on nothing, reading as a line skipped between two links as though the first were
  continuing. That row is now dropped, unless the caret is actually parked on it, which is the
  case the space was added for.

- **Roles and states drawn as shapes rather than written as words**, on a display that raises
  pins one at a time. NVDA writes `btn` before a button's name, `cbo` before a combo box and
  three cells of braille patterns for a checked box, because a braille line has nothing else to
  spend. The cell one letter sits in is three pin columns by four, so a shape drawn in those
  twelve pins says the same thing in one cell — and the two cells it gives back go to the line,
  so more of the object's own name fits on a row. The shape sits where the word was, a routing
  key on it reaches the same place, and turning it off brings the words straight back.

  It applies to everything the display shows, not only to a flow: a menu bar in File Explorer
  is full of buttons and never goes near browse mode. It also does not care which side of the
  name NVDA puts the word on, which differs between browse mode and an ordinary window.

  Twenty-six symbols, sixty-five cells given back between them. Buttons, toggle and radio
  buttons, edit and password fields, combo boxes, lists, menu items, tables, graphics, progress
  bars, separators, submenu markers, links, visited links, headings at the first three levels,
  and the checked, half checked and pressed states with their absences. The words NVDA writes
  for these are read out of NVDA at run time rather than written down here, so a reader running
  it in another language gets the shapes over their own abbreviations.

  Off by default: the words are a notation you already know and the shapes are this add-on's
  own. There is an unbound command that draws the whole vocabulary with the braille each shape
  replaces beside it, for learning them.

- Divides a braille display into independent segments, each with its own content and its
  own scrolling. Segments are groups of whole rows on a multi row display, and column
  slices on a single row display.
- Per display configuration: whether to divide the display at all, segment count or
  explicit segment sizes, and which segment follows the focus.
- A switch, per display, for turning the configured layout off and on without disturbing
  it, as a setting and as a command. While it is off the display behaves as it does without
  the add-on, and objects cannot be pinned. A view or panel activated by code is unaffected,
  since that is a claim about what the display is being used for rather than a preference.
- Reversed panning keys, stored per display. NVDA has no such setting of its own.
- A command that moves the focus onto another of several displays driven as one: a toggle
  when there are two, and a list to choose from when there are more. It keeps how far down
  its display the focus segment was, and stores the answer in the profile in force. A pinned
  object sitting where the focus is going trades places with it rather than being released,
  since pressing a key to move the focus is a decision about the focus and not about the
  pin. The segment the focus is leaving counts as somewhere to put it even when the flow
  band has claimed it, since the band follows the focus and gives those rows back, and a pin
  carried onto a segment the rebuilding dissolves is re-homed rather than released. Where
  there is nowhere to put what is displaced, or more than one thing is, the reader chooses
  what to keep or cancels the move. What became of a carried pin is reported after the move
  rather than promised before it, including when it lands somewhere with too few rows to
  read it as a flow — which a run of objects no longer needs, since one row of a chat, a
  list or a menu is one message, one item, one entry, with panning moving to the next. A
  document or a table still needs two.
- Per segment panning commands, unbound by default.
- Pinning the navigator object to a segment, so it stays visible while the focus moves. A
  pin survives a layout change as long as its segment does. A pinned segment can be panned
  line by line through the object, and does so without moving the caret, the browse mode
  cursor or the focus. A browse mode document is pinned through its tree interceptor, so a
  pinned web page covers the page rather than the one element the cursor was in. Pins are
  re-read several times a second, so a pinned status line or clock keeps up, and re-reading
  neither moves the reading position nor disturbs the window the user panned to.

- Reading a document as a flow, on a band of the display: a heading followed by what comes
  after it, a paragraph running on across the rows, panning that moves a whole display's
  worth and is reversible, and a cursor move within what is shown moving nothing. Tabbing
  to something already on the display leaves the display where it is; only a jump by
  structure rehomes it. In browse mode, a control's prompt is placed above it, a field is
  separated from the next prompt, and the real edit control owns the active row so its
  caret and typed value stay live without losing the page around it. Standalone editable
  documents such as Notepad can use the same flow through a separate opt-in setting. Long
  edits keep the caret visible even beyond the renderer's 64-row working chunk. A multi line
  edit you are writing in is read as a document of its own, so the lines around the one you
  are on are on the display; leaving it gives the page back. Such an edit is cut into
  paragraphs rather than into wrapped lines, which is now a setting of its own — on by
  default, and worth turning off to try an editor that reads oddly. Every block is rendered
  by the same unit it was cut by, a wrapped paragraph whole rather than its first line; a
  line that transiently swallowed its successor stops truncating the edit once it reads
  cleanly again; and the reading allowance funds the full re-read a keystroke costs, so
  typing no longer fills the band with the marker meaning there is more unread. A walked
  block whose unit does not start where the walk landed is refused in both directions while
  writing, and a re-read that cannot restore the band's old top row reaches back for
  context above the caret instead of pinning the typed line to the top row. Editors NVDA
  knows are editable but whose roles and states do not say so — Windows 11 Notepad — are
  recognised by NVDA's own behaviour class, and an editable document counts as multi line
  without the state. The band's top row is only trusted when it is not the caret's own
  block, so a rich editor's transient merged answer at a return cannot become the window
  the reader is put back to; and a keystroke into an edit earns a settle pass a moment
  later, so a reader who pauses right after pressing return is not the one who has to
  supply the re-read that heals the display. Quick navigation keys all move
  the display: structural ones ground, and everything else brings what you jumped to into
  view. Off until it is turned on, per display and per configuration profile. Experimental.
- Reading a list, a menu, a tree or a combo box's choices the same way: the items around
  the one you are on, rather than that one alone. It never moves your selection — panning
  reads past where you are, and the cursor stays on the item the arrow keys will act on. A
  routing key does what a click would: it invokes a menu item, chooses a tab, and moves the
  focus to a list or tree item without selecting it. A menu's separators are drawn as a line
  of dots 7 and 8 rather than read out as unavailable commands. Off until it is turned on,
  separately from browse mode. Experimental.

- Tables in columns, with the layout remembered against the table. A command lays the table
  you are in out across the display, another moves through the pages of a wide one, and the
  first column can be repeated on every page so you know whose row you are reading. The page
  you turn to stays while the cell your cursor is in is on it, and the display comes back to
  your cursor when it moves somewhere the page does not show. What each
  column is called is taken from the table itself and can be held on a row above the band.
  Two more commands remember the layout for this table and forget it again: a remembered
  table comes up laid out with no keystroke at all, and turning the columns off leaves the
  memory alone until you come back to it. What is remembered is that this table is read in
  columns; which columns fit and how wide they are is worked out afresh for the display you
  are on. Web pages, File
  Explorer's Details view and Outlook's message list are all read this way.

- The columns of a table can be arranged, from the band or from a dialog. On the band: hide the
  column you are in, cycle it between wrapped, cut keeping the start and cut keeping the end,
  and give the table back as it comes. In the dialog: the columns as a checked list view to
  reorder, where the tick on a line is whether that column is drawn, a name
  of your own for any of them, a floor and a ceiling on its width, which end of its heading
  survives, whether it is drawn without braille capital signs — `AAPL` is six cells in a six
  dot table and `aapl` is four, which on a seven cell column decides whether the value fits —
  where a page of columns begins, and which column is repeated on every page — with
  "the first column shown" as its own answer, since that is what a table does when you have
  named none. Every per-column question also has an option meaning "I have not
  decided", which says both where its answer comes from and what that currently is: the
  cutting follows the "cut table cells that are too long" setting (or this table's own saved
  record, when it has one), and the heading's end follows nothing at all and is called a
  default, since there is no setting for it. What you arrange is what the remember command writes down, and
  the box that remembers it is a state rather than a button: unticking it on a table you had
  remembered deletes what was saved. The dialog opens on NVDA's event loop rather than inside
  the command, which is what stopped NVDA responding the first time it was opened.

- The cursor stays on the row you are on in a list. The live re-read replaces a row's
  region every couple of seconds, and a fresh region does not know it is the one you are on —
  so the cursor quietly disappeared from File Explorer and from the add-on's own dialogs a
  moment after you arrived. Worst on a flat list, where no indent marker is left to say which
  row is which.

- A list whose items have checkboxes flows like any other list. A list view with checkboxes
  reports every item as a checkbox rather than as a list item — that is Windows' answer, not
  NVDA's, and it is the right one for saying "ticked" — and a run found only by what an object
  calls itself found no run at all: the band showed the one item you were on and panning did
  nothing. What holds an object now answers where its own role does not. Noticed in this
  add-on's own table designer, and it applies to File Explorer's checkbox mode too.

- **The arrow keys read a browse mode table by cell.** Inside a table, up and down move a
  row and keep the column, left and right move a cell and keep the row, and home and end go
  to the first and last cell of the row — the way the same keys read a spreadsheet, and
  without a mode to turn on or a chord to hold down. It happens wherever the cursor is in a
  table, whether or not the table is laid out in columns on the display.

  **Nothing is trapped.** A key is only taken when there is a cell to move to: the down
  arrow on the last row leaves the table, the up arrow on the first row leaves it upwards,
  and the right arrow in the last cell of a row walks on into what follows, all exactly as
  they do on any other page. There is no edge message and nothing to switch off to get out.
  Shift and control with the arrows are untouched, so selecting text and moving by word
  inside a long cell work as they always did. The movement, and what is announced on
  arrival, are NVDA's own — the same ones control+alt+arrow uses — and the arrows are left
  alone entirely if you have turned tables off in NVDA's Document Formatting settings.

- **A filtered worksheet is read as the filter left it.** Panning off the end of a filtered
  block carried on into the rows the filter had taken away, at both ends, because a filter
  hides rows rather than removing them: ask Excel for row 40 of a sheet filtered down to nine
  rows and it hands over row 40 as if nothing were hidden. Excel is now asked which rows it is
  showing — once per reading, in one call — and the band steps between those, so the reading
  ends where the filtered block does. A sheet with no filter costs that one question and is
  walked exactly as before, and a sheet whose answer cannot be had is too, rather than losing
  you the rest of it.

  **And a filter applied while the band is already reading takes its rows off the display.**
  Stepping between the rows on show settles what is fetched from that moment on and says
  nothing about the rows fetched before you filtered: those stayed in the band's cache, were
  re-read by their own row numbers, and were drawn above and below the one row you had
  filtered down to. Every move you make now checks the rows on the band against the rows the
  sheet is showing, and a reading holding one it has stopped showing is made again — with the
  columns measured afresh from rows that are actually on show, and the page of columns you had
  turned to kept. The report says so too, so a band holding a row that is no longer there can
  be told from one that is working.

- **A hidden column is not drawn, counted or named.** Hiding column 5 in Excel took it out of
  what the arrow keys reach and left it in the layout: it had a column of the display, its
  heading sat in the pinned row, and it was counted in "columns five to six of six" — a column
  of braille spent on something you had said once you did not want. Columns Excel is hiding are
  now left out before anything is measured, which is what takes them out of all three. The one
  exception is the column you are standing in, which is kept whatever the sheet says, since a
  column left out has nowhere to put your cursor and nothing for a routing key to reach.

  The rows and the columns come out of the same single question, so a sheet that is both
  filtered and hiding a column costs no more to read than either.

- **An Excel worksheet can be read in columns**, like a web page's table or File Explorer's
  Details view. A sheet is read by coordinate rather than by walking rows, its extent comes
  from Excel's used range, and its row and column numbers are Excel's own. Headers are the
  ones you mark yourself with NVDA's own header commands; a sheet declares none, so row one is
  read as data until you say otherwise. This needs NVDA's default way of reaching Excel: with
  "use UI Automation to access Microsoft Excel spreadsheet controls when available" turned on,
  a cell is left to NVDA's ordinary reading instead.

- **A cell's header is now shown in braille as well as spoken.** Land on a cell in a sheet
  whose header row you have marked and NVDA says "9/4/2026  A2  Date"; in braille the same
  cell was "9/4/2026  A2", and the only way to find out what the column was called was to
  leave the cell and come back. The header now follows the coordinates on the display, where
  speech puts it, and it obeys the same "report table headers" setting speech obeys — rows,
  columns, both or off. Unlike speech it does not go quiet on the next cell of the column:
  braille says where you are standing, not what has just changed. This is NVDA's ordinary one
  line reading of a cell, not the flow, so it applies whether or not the sheet is laid out in
  columns.

- **An error NVDA logs when you close a workbook no longer arrives under this add-on's name.**
  Close a workbook with control+W and NVDA is still holding the cell that had the focus while
  it reports the keystroke — but the workbook is gone, so asking Excel about that cell fails
  and NVDA writes a traceback into the log. The traceback is made entirely of NVDA's own
  frames, and the add-on is not doing anything at that moment; the object named at the top of
  it, though, is one NVDA composed out of this add-on's classes, so it reads exactly like a
  crash in the add-on. A cell whose workbook has closed now says it has nothing to report,
  which is an answer NVDA's own code already expects from it, and the log stays clean.

- The Excel support is an **application module**, so it is loaded only while Excel is running
  and nothing about Excel is asked of any other application. It extends NVDA's own Excel
  module rather than replacing it, so everything NVDA does there goes on happening. A sheet
  whose used range is enormous — Excel counts formatting as use, and never forgets it — is
  left to NVDA's ordinary reading rather than measured, since measuring it would stop the
  display for as long as it took.

- An Excel worksheet is **measured a row at a time rather than a cell at a time**, which is
  the difference between a layout arriving and NVDA stopping while it is worked out. Twenty
  one columns of a small sheet took over ten seconds and then failed; the same reading is now
  one request to Excel per row. What a column is called is asked once for the column instead
  of once for every cell of it, and on a sheet where you have marked no headers it is not
  asked of any cell at all.

- When nothing can be read out of a table, the command **says that** rather than saying it
  could not be laid out in columns. They are different things: one is about the display being
  too narrow for the columns, the other is often a moment that has passed and is worth asking
  for again. Reads that NVDA cancels because it has stopped waiting on an application are no
  longer mistaken for empty cells, which is what turned a slow Excel sheet into a sheet that
  looked blank.

- The log's account of a worksheet that would not lay out now says what each of its columns
  holds and where each heading came from, as it already did for a list. It used to say only
  that there was no row in hand. It also carries the steps the layout was made with — what was
  measured, which columns name themselves, whether a row was spent on a header — which used to
  be written down only when a layout failed outright.

- **A table laid out from its header row keeps its header row.** Asking for the columns while
  the cursor was on the headings themselves left the display with no heading row at all: a
  header cell has no header above it, and its answer was taken for the whole column. On a
  spreadsheet that is where the cursor usually is when you ask.

- **"Expand to computer braille for the word at the cursor" applies to the row you are on,
  and to no other.** NVDA's setting is applied wherever a braille region has a cursor, and
  every row of a flow reads a place of its own — so the band asked for computer braille on
  every one of them, and each line came out with its first word written out uncontracted. The
  cursor was being taken away afterwards, which is one translation too late. Every row but
  yours is now in whatever table and contraction you chose.

- **"No column repeated" is one of the answers in the table designer.** Whether a column is
  drawn again at the left of every page was a setting for all your tables at once, while which
  column it is was decided per table — so a table whose rows should start at the left meant
  turning the repeat off everywhere. It is now the same question, asked once, and answered for
  the table in front of you: the first column shown, none at all, or one you name. Saving the
  arrangement keeps it with that table, and every other table goes on following the setting.

- **A worksheet is read a row at a time everywhere, not only while its columns are being
  measured.** The rows on the display were still built one cell at a time — a coordinate
  lookup and an object built with its overlay classes chosen, per column, per row — and the
  refresh did it again. The cell object behind a value is now fetched only when a routing key
  lands on that one cell.

- **What the columns of a sheet are called is asked once of the sheet** rather than of every
  cell. On a sheet nobody has marked up it costs no reads at all, where it used to build up to
  three cell objects per column before a row you can feel had been read; on a marked one it is
  a single read of the heading row. The record of what you marked is built afresh each time
  rather than read from the one NVDA is keeping, so "this sheet has no headings" is only said
  after a search that reached the end — and a sheet whose record NVDA left half built is mended
  rather than worked around.

- **The column you are standing in is drawn even when it is empty.** On a spreadsheet the
  column beside the data is where you go to write the next one, and an empty column was left
  out of the layout — so your cursor went with it, there was nothing to route into, and a blank
  sheet could not be laid out at all. A list is unchanged: a column of icons that reads as
  nothing still costs no cells.

- **A worksheet that will not say how far it goes is left to NVDA** rather than presented as a
  table one cell bigger than wherever you are standing.

- **A batch read that came back short is read again cell by cell.** Excel's own fetch stops at
  the first cell it cannot reach, and the rest used to be filled in with blanks — so columns
  with values in them measured as columns holding nothing.

- Merged cells read as their content under every column they span, rather than as one value
  and then blanks.

- Rows appearing in a sheet while you sit still — a formula filling down, a query refreshing —
  bring the layout up to date. The check compared columns and never rows, so the new rows could
  not be panned into at all.

- **A layout you save for one workbook stays with it.** Every worksheet of every workbook
  looked alike to the part that remembers layouts, so two workbooks with the same headings were
  each other's saved layout. A sheet is now known by its workbook and its own name, written
  down as a digest as every other identity is.

- When NVDA stops waiting on Excel part way through laying out a table, the command says the
  table could not be *read* — whichever step it happened in, including recognising the sheet
  and naming it, which happen before anything is built. It used to come out as "you are not in
  a table", "no headings", or a row that could not be read, depending on where it landed.

- Arrowing about the empty part of a sheet no longer rebuilds the layout on every keypress. A
  sheet reaches at least as far as the cell you are in, so that the row you are standing in is
  part of the table; what is watched for a table that has actually grown is how far it is
  written in, which only moves when the sheet does.

- **A pinned header row is not also drawn in the table.** Where a sheet's headings are its
  own first row — which is what you mark when you mark a header row — the row held above the
  band and the first row of the flow were the same row, and both were drawn: a doubled heading
  that appeared as soon as you arrowed up onto row one, and stayed. Row one is now served from
  the pinned row alone, and standing on it puts your cursor there. Where a table declares its
  headings somewhere else — two rows down, in a column, anywhere you cannot arrow to — row one
  is data and is still read as data.

- **A table measures the same from either end of it.** The widths were decided from a
  bandful of rows read forward from wherever the cursor was, so asking for the columns from
  the blank row under the data measured two rows — the heading row, and your own empty one.
  Every column came out sized to its heading, every value wrapped, and the same sheet laid
  out from the top came out right. When there is not a bandful ahead the rows behind are read
  instead, which costs nothing extra.

- **An empty cell is somewhere you can be, and somewhere you can route to.** A cell with
  nothing in it draws nothing, and so had no place on the display at all: standing in one gave
  no cursor, and no routing key would take you into one. On the blank row under a sheet's data
  every cell is empty, so the whole row was unreachable and you were left with speech. Each
  column now answers across its whole width on such a row — press under the heading you want
  and you arrive in that column, ready to type.

- **A table's columns scroll one at a time** rather than turning a page at a time. Moving to
  the next column along brings that column on at the right and takes one off at the left,
  instead of replacing every column on the display at once. The command that moves across a
  table still moves a whole display's worth, from wherever the scrolling has left you, and
  what is reported is which columns are showing — "columns 6 to 9 of 21" — rather than a page
  number, since the display can now sit between pages.

- The display follows the caret across the columns in a spreadsheet or a list, as it already
  did on a web page. Moving to a column that is not showing brings it on.

- **A row that wraps onto more than one line arrives whole.** Scrolling down onto a record two
  lines tall used to show its first line and leave the second off the display, so the values
  in the columns that had wrapped were the ones you could not read. Where the whole of it fits
  it is all brought on; where it is taller than the display it is left to panning, as before.
  This is for lists and documents as much as tables.

- **A line is no longer drawn twice at the bottom of a multi-line edit.** Two rows are two
  blocks and two blocks must be two different pieces of the document; a rich editor answering
  during a keystroke can expand the line above the caret over the line the caret is on, so the
  band drew that line once above and once under your fingers. A block whose range runs into the
  block it was walked from is now refused while you are writing, the same way a block that
  reaches backwards already was, and the next reading — a moment later, or your next keystroke
  — draws it properly.

- **The second look after a keystroke can no longer be postponed for ever.** The pass that
  repairs a transiently wrong reading was restarted every time you typed, so steady typing
  pushed it out again and again and it never ran — and steady typing into an editor that
  answers wrongly while you type is exactly when it is needed. Typing still puts the pass off,
  since a pass that lands mid-word reads the very thing it is there to clear, but no longer
  than half a second: you now get one either just after you pause or, in a long burst, at that
  interval. A pass that finds nothing to mend also takes back its own claim on the next one,
  rather than leaving it for some later redraw to spend a band's worth of reading on.

- **The rows above the line you are typing come back on their own.** A keystroke re-reads the
  band from the caret — its own line, then the rows below it, and only then the walk back to
  what you had written above — so on a slow editor the rows above are what the allowance runs
  out during, and they are the ones you lose. On a ten row display that is most of the band:
  the line being typed, a marker saying there is more, and nothing you could read. What could
  not be afforded is now written down and finished by the pass that comes back a moment later,
  on a fresh allowance, without the keystroke waiting for any of it. The band moves once, when
  the rows are all there, rather than creeping up under your fingers a row at a time.

- In the table designer, a column chosen as the one repeated on every page can no longer be
  a hidden one. Choosing it and then hiding it used to leave the saved layout naming a column
  the display was not repeating.

- A list whose items are grouped reads as one run. Outlook's message list grouped by day
  used to end at each boundary, so panning stopped at the last message of the day; the walk
  now crosses into the next group, and the day heading is a row of its own. A closed group
  shows its heading and nothing under it.

- **Arrowing up in a slow list no longer leaves the display where it was.** Reading back into
  Outlook's grouped inbox needs a step or two into the application, and there a single step can
  take twice as long as a whole keypress is allowed. The band tried to reach back to where you
  had moved, spent the allowance on the reaching, and then had nothing left to draw the band
  it fell back to — so the row you moved to arrived with blank rows under it, and the reading
  only came back when you left the folder and returned. Placing the band around you is now
  given its own allowance, since it is the answer to the key you pressed and the reaching was
  not, and the second look that finishes a band the budget cut short now carries on for as long
  as the document is still answering. It used to stop the moment a fetch changed nothing on the
  display — which is exactly what fetching the rows *above* the window does, those being the
  rows you scroll up into.

- A message row in Outlook's list says what is true of *it*. NVDA builds part of such a row's
  name from whichever message is selected, so rows on the display could carry another
  message's "unread", "replied" or "forwarded". Rows you are not on are now built from their
  own fields instead; the row you are on still says everything NVDA says about it, which is
  where those flags are true.

For add-on authors and component work:

- Panels. Code can claim part of the display, subdivide it as it likes, and hand it back,
  without disturbing the segments it did not claim. `plugin.activatePanel(panel)` and
  `plugin.deactivatePanel(name)`.
- An application can declare that its objects read as a run, so they fill the display the
  way a list does, by setting attributes on its NVDA overlay class: `brlMultilineFlowRun`,
  and optionally `brlMultilineFlowNext`, `brlMultilineFlowPrevious` and
  `brlMultilineFlowAdmits` where the run is not a plain row of siblings. No import of this
  add-on and no dependency on it: an app module that sets them behaves identically when
  BrlMultiline is absent or disabled. A container holding such a run declares itself with
  `brlMultilineFlowRunContainer` and says where to begin with `brlMultilineFlowRunStart`,
  which is what lets an object pinned to a segment be the list rather than one of its
  members. A pinned flow is panned by the command for its segment: its rows come from its
  controller rather than from the buffer's window, so moving the window moved nothing and
  a pinned document, list or table would not scroll. Content that arrives after a run has
  been read to its end — a message in a pinned chat history — is now found: panning forward
  asks the source once more before refusing, and a pin whose reader can feel the last row
  that has been read asks on its own refresh tick. The tail of what has been read rather
  than a declared end, since a band that has just taken an arrival is full and open rather
  than ended, and watching for the end alone stopped watching after the first message. What
  arrives scrolls onto a full display, the oldest row moving off, while the reader is at the
  end of something whose end they have reached before — a setting per display and per
  profile, on by default, so a chat can be followed where a page that rewrites itself is
  not. Panning back into the history stops it and reaching the end again resumes it, and
  content that is merely longer than the band is never followed, so a pinned page cannot
  walk itself through a document on a timer. Editing the row under a caret that has not moved since a
  pan — forward Delete, or an editor rewriting the line — reads the band again when that
  row changed length, since every position below it has shifted; the band stays on the row
  the reader panned to. For controls an author does not own,
  `flowObjects.register` still takes a whole adapter.
- Wrapping and cursor routing behaviour are per segment, so a claimed area can behave
  differently from the display around it. Neither is exposed in the settings dialog.

Fixed, on a news page with a live stock index above its headlines:

- The focused headline was drawn twice in the flow, and the list under it changed and changed
  back as the index updated. Text growing or shrinking earlier in a page moves the position
  of every line after it, and the flow found its lines again by position. When a re-read or
  an arrival finds the page has moved, the band is now read again from the caret, with the
  reader's row kept where it was. A pin, or a band the reader has panned away from, keeps the
  old behaviour of leaving moved lines as they were. Verified on a Monarch on SeekingAlpha.

Fixed, from a performance review of flow editing:

- A letter typed after a pause appeared only once the next one had been typed. The pass
  that re-reads an edit shortly after a keystroke rebuilds the band's blocks, and so
  replaces the region NVDA reaches for at `mainBuffer.regions[-1]` — but a pass that found
  the cells unchanged returned without telling the segment, so NVDA queued the retired
  region, re-read it, and the band was handed a replacement with nothing marked as read.
  Pointing NVDA at the block the band draws is now separate from deciding whether to write
  the display, and happens on every path; a reading queued on a region that is replaced
  before it is acted on moves with the block. The same fault, and the same repair, in the
  live-content pass. A pass also now compares the cursor as well as the cells, so a re-read
  that moved only the caret still redraws.
- One keystroke while writing cost a third more reads of the document than it needed. The
  caret's own line was fetched, read again for its cursor and then read a third time with
  nothing in between; and the band filled downward from the caret before being put back
  under the row the reader had, so on a ten row band half the rows fetched were pushed off
  the bottom before anything drew them. The window is chosen first and filled once, and the
  block is activated before its first translation rather than after it.
- Reading backward out of a day in a grouped list — Outlook's inbox — could land the reader
  short of the previous day's last message with nothing to say so, because the walk to the
  end of a group stopped at five hundred and offered whatever it had reached as the true
  end. The container is asked for its last row first, which is one call whatever the day
  holds, and where nothing can answer the walk says so rather than guessing. The same for
  the last visible row of a tree branch, including behind the grouping some providers put
  between a node and its rows.
- A live re-read of the band ignored its own allowance: the operation was entered and then
  every held block was fetched without a gate between them. Each block is now gated, a pass
  cut short carries on from where it stopped rather than starting again at the top, and a
  block nobody re-read keeps the rendering it already has.
- Reaching the tail of a very long paragraph cut every row in front of it and threw them
  away, on each keystroke. Where every row is the band's width — a narrow band, every table
  cell — the rows are now counted rather than walked. Word wrapping is unchanged, since
  there a row's end really does depend on the row before it.
- Pinned objects were all re-read on whichever core cycle their interval expired on,
  including the cycle carrying the reader's keystroke. A cycle NVDA has an update pending on
  is left to it, up to a maximum staleness, and a cycle that does refresh spends a small
  allowance and rotates fairly between the pins. A changed pin also published its display
  once rather than twice.
- The cost command reported only the second half of an arrival that had to be given a
  second allowance, so a slow reach in front of a placement was invisible in the very
  numbers the budget is judged by.

Verified on a Focus 80 so far: configuration, two segment layouts, focus and caret
tracking, cursor routing, reversed panning, and pinning. Everything else is unverified. See
`docs/design/port-plan.md`.
