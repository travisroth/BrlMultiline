# BrlMultiline

* Author: Travis Roth
* NVDA compatibility: 2026.3 and later.
* Download: [BrlMultiline 2026.3.4](https://github.com/travisroth/BrlMultiline/releases/download/v2026.3.4/BrlMultiline-2026.3.4.nvda-addon)

BrlMultiline is an NVDA add-on for getting more out of a multi-line braille display, or out
of two or more displays used together.

NVDA was designed around single-line displays: it shows one thing at a time, and that thing
follows the focus. NVDA 2026.1 introduced flowing that one thing across the rows of a
multi-line display, but it is still one element. This add-on uses the extra space in several ways:

1. **Reading as a flow.** A web page, a document, a list, or a chat fills the display the way
   a printed page would: a heading with the text that follows it, a paragraph across as many
   rows as it needs, the items around the one you are on. Tables can be laid out in columns.
2. **Showing different things in different places.** A display, or several displays combined,
   can be divided into segments. One segment follows the focus as usual, while another keeps
   something in view, such as a chat or a status line.
3. **Graphics.** There is also an experimental part for displays that can raise individual pins, such as the
Humanware Monarch: tactile charts drawn from a spreadsheet selection, and pictures copied off
the screen.

The add-on works with:

1. A multi-line display such as the Humanware Monarch.
2. A large single-line display such as a Focus 80, which can be split into two 40-cell areas.
3. Two or three displays combined, such as a Monarch with a Focus 80 below it.
4. No braille display at all, by simulating one, for trying the add-on or testing what a script
   shows in braille. See [The BrlMultiline viewer](#the-brlmultiline-viewer).

This is development software. It patches parts of NVDA's braille handling.

### Why I built this

The main goal of this add-on is to give braille readers a multi-line, spatial experience. A
picture is worth a thousand words, and having something real to try may help people imagine
what is possible. I hope it sparks more ideas about how spatial information can make braille
more efficient, more useful, and more pleasant to use.

I started out wanting a prototype that showed what multi-line braille could be like: a list
that shows more than the focused item, a web page that shows more than one link, a heading
with the text after it for context. Tables are where I think multi-line braille can be a real
asset, showing several rows and columns at once. That part took on a life of its own. Even on
a multi-line display, space is at a premium, so the add-on gained ways to lay out a table the
way you want it: show these columns, pan by columns, and keep the headers in view so you know
where you are.

I don't claim any of this is the best way to present information. It is one way. Likewise,
the add-on's code is meant to show what is possible, and may or may not be the best way to
build this into NVDA itself.

Further inspiration and encouragement that I am not the only one with goals like this can be found in the
discussion [Improve Multi-Line Braille Support · nvaccess/nvda · Discussion](https://github.com/nvaccess/nvda/discussions/18462)
 and [Allow NVDA to control multiple braille displays at the same time · Issue #6614 · nvaccess/nvda.](https://github.com/nvaccess/nvda/issues/6614)


## Compatibility Warning

BrlMultiline patches parts of NVDA's core Braille handling. Other popular Braille add-ons including BrailleExtender and Braille Essentials also use the technique. Running these add-ons together has not been tested and is likely to conflict or one add-on override another add-on's work.
If you use one of these add-ons it is recommended to temporarily disable it while running BrlMultiline, or using a separate opy of NVDA such as a portable copy.

## Getting started

Installing the add-on changes nothing by itself. Each feature is off until you turn it on,
and settings are kept per display, so a display you haven't set up behaves the way it always
has.

The settings are in three panels under NVDA menu, Preferences, Settings:

1. **BrlMultiline flow**: reading as a flow.
2. **BrlMultiline displays**: combining two or more displays.
3. **BrlMultiline**: dividing a display into segments, and a few per-display options.

Most commands have no key assigned. You'll find them all in NVDA menu, Preferences, Input
Gestures, in the BrlMultiline category.

### Step 1: Turn on reading as a flow

Flow is the main feature of the add-on and the best place to start.

1. Connect your multi-line display.
2. Optional: create an NVDA configuration profile for your web browser (NVDA menu,
   Configuration profiles), and make sure you are editing it before the next step. Flow
   settings are saved in whichever profile you are editing, so the flow will then turn on and
   off by itself as you move between your browser and other applications.
3. Open NVDA menu, Preferences, Settings, BrlMultiline flow.
4. Check "Read this display as a flowing document."
5. Under "Use it for," Browse mode is already checked. Check "Lists and menus" and "Editable
   text" as well if you want those read as a flow. (These work outside of browse mode.)
6. Press OK and open a web page.
7. Recommended: Define a gesture for the command "Toggle reading the whole display as one flowing document" under BrlMultiline in NVDA's Input Gestures dialog. Any time the Braille feels unfamiliar or uncertain or seems to not be quite right use this command to disable Flow and NVDA's Braille will revert to how it always has been.

The page now fills the display. Here is what to expect:

- Panning moves a full display at a time, and panning back returns you to exactly where you
  were.
- Moving the cursor within what is already on the display does not move the display, so you
  keep your place while you read.
- Quick navigation keys, such as h for the next heading, put what they found on the top row,
  with the page continuing below it.
- In a dialog, or in an application the flow doesn't handle, the display shows the focus the
  same way NVDA normally does. The flow picks up again when you return to a document.
- A flow needs at least two rows. On a single-line display, braille works the way NVDA
  normally shows it, with the flow on or off.

To turn the flow on and off without opening settings, assign a key to "Toggle reading the
whole display as one flowing document" in Input Gestures.

See [Reading as a flow](#reading-as-a-flow) for every setting, and for how tables work.

### Step 2: Two displays, one for reading and one for keeping watch

With two displays connected, you can use them together: read and work on one as usual, and
pin something to the other so it stays in view. A typical setup is a Monarch for reading,
with a single line below it showing a Microsoft Teams chat, so new messages appear there while
you work elsewhere.

**Combine the displays.**

1. Connect both displays.
2. Open NVDA menu, Preferences, Settings, BrlMultiline displays. Add the displays you want and
   put them in order, top first.
3. In NVDA's own Braille settings, choose "BrlMultiline: several displays as one" as the
   braille display.

NVDA now treats the two as one tall display. The keys on both displays work as usual.

**A display with several rows that reports one.** Some multi-line displays tell NVDA they
have a single row. An Orbit Slate 340 on NVDA's standard HID driver reports one row of 120
cells, though it has three rows of 40. In BrlMultiline displays, select it in the list and set
"Rows the selected display physically has" to 3. When you press OK the combined display
reopens with the Slate as 3 rows of 40, so a Focus 80 above it and the Slate below make 4
rows. Segment sizes for the Slate are then counted in rows, routing keys on every row work,
and the flow can use it. The number must divide the display's cells evenly. Leave it at 0 to
use what the display reports. A display used on its own needs to be added to the combined
display, as the only display in the list, for this to apply.

**Choose which display follows the focus.** By default, the focus is shown in the last
segment, which is on the bottom display. With the Monarch on top, that puts the focus on the
single line display. To move it, assign a key to "Moves the focus onto another of the combined braille
displays" and press it; each press moves the focus to the other display.

If the flow is turned on, it goes on whichever display has the focus, and moves with the focus
when you switch displays. A flow needs at least two rows, so when the focus is on a single-line
display like the Focus 80, that display shows braille the way NVDA normally does. Move the
focus back to the Monarch and the flow returns. To keep the flow on the Monarch no matter where
the focus is, choose it in "Display the flow appears on" in the BrlMultiline flow settings.

**Pin something to the other display.**

1. In Input Gestures, under BrlMultiline, assign keys to "Monitoring: Shows the navigator
   object in segment 0 of the second display" and "Monitoring: Stops showing an object in
   segment 0 of the second display." Segments are numbered from 0 on each display. Use the
   "first display" versions instead if the display you want to pin to is on top.
2. Move to what you want to keep in view, such as the chat message list in Teams, this readme in your web browser. NVDA's
   navigator object follows the focus, so moving the focus there is usually enough; object
   navigation works too.
3. Press your pin key.

**Or pin with one key, from a dialog.** A key for every segment's pin and release adds up
quickly, and a display like the Monarch does not have that many to spare. Instead, assign one
key to "Monitoring: Opens a dialog to pin the navigator object to a segment, or release a
pin". Move to what you want to keep in view and press it. The dialog names the object it will
pin, and offers the segments it can go on, such as "Segment 2 (segment 0 of the second
display)". Choose one, or type its number, and press Enter: the dialog closes and the object
is pinned. The same dialog lists what is pinned and where. Select one and press Release to
stop showing it.

**You don't have to set up segments first.** After your own segments, the dialog offers
places, which make room for a pin when you pin it: "Above the focus" and "Below the focus"
take rows from the segment that follows the focus ("Before" and "After" on a one-row display),
and with displays combined, "All of the second display" takes a whole display the focus isn't
on. A segment of yours that is a whole display is offered as that display's place instead, so
it can be shared later. Leave Size at Fill and the pin shares the place: the first takes all of the second display,
a second pinned there gives each half, and releasing one gives its room back. Or choose a size,
such as 3 rows, and the pins left at Fill share what's left. On a one-row display a size is in
cells, and every pin keeps at least a quarter of the row. When a place already holds pins,
"Before or after the pins there" says where the new one goes.
To change a pin later, select it in the list: New size and Resize give it another size, and
Move up and Move down change its order, past the focus too. The flow keeps to the rows the
pins leave it, and stops while they leave it fewer than two; you're told when a pin or a new
size stops it. With displays combined, moving the focus to the other display takes the places
with it: the pins beside the focus go with the focus, and the pins on the display it moves to
trade places with it, sharing their new display equally.

**Set pins aside for now** when you want the whole display for a moment, for the focus, the
flow or an application's layout. Check "Set pins aside for now" in the dialog, or assign a key
to "Monitoring: Sets the pinned objects aside for now, or shows them again". Each display
becomes one segment, and nothing pinned is lost: shown again, every pin is back where it was,
at the size it was. A pin whose object has gone in the meantime, such as a closed window, is
released and you're told so. Pinning something new shows them again first.

What you pinned stays on that display while you go back to work on the other one. To pan it,
use that display's own panning keys, or assign keys to "Navigation: Scrolls segment 0 of the
second display forward" and "back."

To give a display's own keys its own segments, assign them to "Navigation: Scrolls segment 0 of
this display forward" and "back," and the same for segment 1 and up. These count from 0 on the
display the key is on, whatever else is connected, so a key on the second display goes on working
when the first is unplugged. "Navigation: Scrolls segment 0 forward" is different: it counts
across all the combined displays, so segment 0 is the top display's first.
(Note: by default a display's panning keys scroll the first segment on the display. To scroll subsequent segments on a display define gestures to scroll those segments.)
A pinned chat, list, or menu needs only one row: each item is one line, and panning moves to
the next item. That makes a single-line display a good chat monitor. When you are at the end
of a pinned chat, new messages scroll into view as they arrive. If you have panned back to
read earlier messages, nothing moves until you pan to the end again.

For Teams specifically, install the
[Microsoft Teams add-on for NVDA](https://github.com/travisroth/ms-teams). It tells
BrlMultiline how Teams' chat history is put together, so a pinned chat starts at the newest
message and pans message by message. Without it, Teams' chat history cannot be read as a flow.

See [Using two displays at once](#using-two-displays-at-once) for more detail.

### Dividing a single display into segments

You can also divide one display into segments, without a second display. For example, the
bottom row of a Monarch can hold a pinned object while the rest follows the focus, or a Focus
80 can be split into two 40-cell halves. The settings are in NVDA menu, Preferences, Settings,
BrlMultiline. Connect the display you want to set up first: the panel shows which display its
settings apply to, and each display keeps its own.

By default a display is left as one segment.

**Number of segments.** How many pieces to divide the display into. The division is even,
with any remainder going to the earlier segments. On a display with more than one row,
segments are groups of whole rows: a Monarch with 8 rows divided into 4 gives four segments
of 2 rows each. On a single-row display, segments are slices of that row: a Focus 80 divided
into 2 gives two 40-cell halves.

**Segment sizes.** Leave this blank to divide evenly. To make segments of different sizes,
type them separated by commas. The units are rows on a multi-row display and cells on a
single-row display, and the sizes must add up to the whole display. For example, `1, 5, 2`
on a Monarch gives a one-row segment, then a five-row segment, then a two-row segment.

**Segment that follows the focus.** Which segment shows whatever has focus, the way NVDA
normally does. Segments are numbered from 0. Enter -1, the default, for the last segment.

**Segment that flash messages appear in.** Where NVDA's brief messages go, such as the time,
a setting you just changed, or "selected." Enter -1, the default, to show them wherever the
focus is. With displays combined, that is the display you put the focus on, even when an
application's layout shows its main part on another, as a terminal's output goes on a Monarch
while the Focus 80 holds the focus. Choosing a specific segment is most useful with two displays combined, to keep
messages off the display you are reading. While a message is up, the rest of the display goes on
working: a pinned object or an application's layout keeps updating, and the panning keys of a
display the message is not on pan that display. Only the panning keys of the display holding the
message pan the message and keep it up longer.

**Reverse the panning keys on this display.** Swaps the panning keys, so the key that
normally scrolls back scrolls forward instead. Because it is stored per display, you can have
it reversed on a Focus 80, where the left-hand key is more comfortable for moving forward,
and normal on a Monarch. NVDA itself has no such setting.


**Draw roles and states as shapes instead of words.** Off by default, and only offered on a
display that can raise pins one at a time, such as a Monarch. Important: the display driver
has to support tactile drawing, and NVDA's built-in HID Standard driver does not. See
[A display that can draw](#a-display-that-can-draw).

NVDA writes short words in braille to say what something is: `btn` before a button's name,
`cbo` before a combo box, and three cells of braille for a checked box. On a pin display, the
space one braille cell takes up is a grid of three pins by four, and a shape drawn in those
twelve pins can say "button" in one cell instead of three.

With this on, each of those words becomes a shape, and the cells it was using go back to the
line, so more of the object's own name fits on a row. It applies everywhere, from a web page
to the menu bar in File Explorer. The shape sits where the word was, and a routing key on it
does the same thing. Turning the setting off brings the words back. Anything without a shape,
or a display that cannot draw, shows the words as usual.

There are twenty-six shapes: buttons, toggle and radio buttons, edit and password fields,
combo boxes, lists, menu items, tables, graphics, progress bars, separators, submenu markers,
links, visited links, headings at levels one through three, and the checked, half checked,
and pressed states and their opposites. Together they save sixty-five cells. Headings below
level three keep their word, since a shape you rarely meet is harder to recognize than a
word.

It is off by default because the words are a notation you already know, and the shapes are
new. To learn them, assign a key to "Graphics: Show the glyph catalogue" in Input Gestures. It
draws every shape with the braille it replaces beside it, so you can read the shape and then
the word it stands for.

**Let applications arrange this display.** Off by default. When on, an application whose NVDA
add-on supports it may arrange the display around where you are working, such as a chat's
messages above the box you type in. Rows or cells holding an object you pinned are never used:
the application only gets the free rows around the segment that follows the focus. The layout
comes up a moment after the focus arrives somewhere it is offered, stays while you move around
inside it, and goes when you move somewhere without one or leave the application, giving you
your own arrangement back. While it is up, a flow on that display waits with your place kept.
Like every setting here it can be set in a configuration profile, so you can allow it for one
application and nowhere else. The [Teams add-on](https://github.com/travisroth/ms-teams) offers
one: while you type in a chat, the history above and the compose box below. Moving into the
history takes the layout down, so the whole display follows you there. Terminals offer one
too, on a display with three rows or more: the terminal read in the rows above, and on the
bottom row the line you are typing on. On a display narrower than 40 cells, such as a Monarch,
the line you are typing on takes the bottom two rows, so the prompt and what you type fit, and
the layout needs four rows. While you are not reviewing, the rows above end with the output
just above your prompt, as the screen shows it, so the prompt is not shown twice. Once you have
reviewed up into the output, typing a
command keeps your place there, so you can read a path or a name while you type it; Enter, or
any command that is not reading, gives the rows above back to the caret. While you review output
and more arrives below you, the last cell of that line shows dots 3, 6, 7 and 8. Dots 7
and 8 mark where the caret is on it, and it scrolls to keep the caret in view as you
type.

With several displays combined, the focus stays on the display you put it on, and the whole
layout stays on that display while your other displays keep your own arrangement. On a display of
one row, such as a Focus 80, that means a layout that needs rows, such as a terminal's, is not
offered there, and the Focus 80 shows braille as NVDA does. Spread app layouts, below, to use the
other display too.

**Spread app layouts across combined displays.** Off by default. When on, the display holding the
focus shows only the focus, and the rest of the application's layout goes on another display,
even when the focus display has rows to spare. With the focus on a Monarch in Teams, this puts the
compose box on the Monarch and the chat history on a Focus 80. With the focus on the Focus 80, the
focus stays on it and the rest goes on the Monarch, except where the application says the part
that follows the focus needs rows: a terminal then puts its output on the Monarch and the line you
are typing on the Focus 80, as it does with the focus on the Monarch. Set it in a configuration
profile to choose for one application, or use the command below while you are in it.

## Reading as a flow

Traditionally  a braille display shows one thing: the line the cursor is on, or the object with
focus. On a display with several rows, that can leave a heading alone on the top row with the
rest of the display blank, or make a long paragraph pan one line at a time through rows that
could have held all of it.

Reading as a flow presents a document as one continuous piece instead. A heading is followed
by whatever comes after it on the page, a paragraph runs across as many rows as it needs, and
panning moves a full display at a time, so panning back puts you exactly where you were.
Moving the cursor within what is already on the display does not move the display, so you
keep your place while you read. Pressing a quick navigation key, such as `h` for the next
heading, puts what it found at the top, with the document continuing from there.

The settings are in NVDA menu, Preferences, Settings, BrlMultiline flow. They are saved in
the configuration profile you are editing, so you can make a profile for your browser, turn
the flow on there, and leave your normal configuration alone. The flow then turns on and off
as you switch applications, with nothing to press.

### Flow settings

**Read this display as a flowing document.** The main switch. Off by default.

**Use it for.** Which kinds of content are read as a flow.

- *Browse mode*: web pages, and documents NVDA reads like one. On by default once the flow is
  on.
- *Lists and menus*: a list box, a menu, a tree view, or the choices of an open combo box. The
  display shows the items around the one you are on, instead of that one item alone. Off by
  default, because it changes how dialogs read. It never moves your selection: the arrow keys
  still decide where you are. A routing key on the item you are already on does what it
  always did; on any other item, it moves you there without activating it.
- *Editable text*: editors and edit fields outside browse mode, such as Notepad. The lines
  around the caret are laid out the same way as a page, while typing, selecting, and cursor
  routing still go to the real edit control. Off by default, so turning on flow for web
  pages doesn't change how every editor reads.

Everything else is shown by NVDA as usual, in the same rows, so nothing disappears when you
leave a page.

**Display the flow appears on.** Only shown when several displays are combined. A flow has to
stay on one display, and this says which. The automatic choice, "Automatic: the display with
the focus," puts the flow on whichever display the focus is on, and names that display. When
you move the focus to another display, the flow goes with it. Choose a specific display to
keep the flow there instead.

**Rows it uses.** How many rows of that display the flow takes, counted from the top. Leave
it at 0 to use all of them. Giving it four rows of a Monarch leaves the other four for your
segments, so you can read a page as a flow and keep an eye on something else below it.

A flow needs at least two rows. If the display it would go on has only one row, or this is
set to 1, the flow isn't shown, and braille there works the way NVDA normally does. The note
under this setting says when that is the case.

**Start reading afresh from what a quick navigation key found.** On by default. When you press
a quick navigation key that jumps past a section, such as a heading, table, landmark, or
list, what it found goes on the top row with the document continuing below. Turn this off if
you would rather the display keep its current position and simply follow the cursor.

**In a multi-line edit you are typing in, read a paragraph at a time.** On by default. In an
edit box you are writing in, a paragraph is what you typed, and a line is how the box
happened to wrap it. Turn this off to split an edit box by line, following NVDA's own "read
by paragraph" braille setting.

The default was chosen because of one rich editor where asking for the line at the caret
briefly returns a single character after each Enter, while asking for the paragraph always
returns the right text. That may not hold everywhere, so if an editor reads oddly, try turning
this off before reporting it.

**Show every line on one row, unwrapped, and pan across it.** Off by default. Meant for code.
When lines wrap, a long line takes several rows, and the indentation down the left side no
longer lines up. Unwrapped, every line gets exactly one row, and anything past the width of
the display continues to the right. Pan right and every row moves across together, showing
the next part of each line; a line too short to reach that far is blank. Panning stops at the
end of the longest line on the display. Moving the caret to a part of a line that isn't
showing brings the display to it, but if you pan across without moving the caret, the display
stays where you put it.

There is also a command to turn unwrapped lines on or off for the moment without changing the
setting, since one file can hold both code and prose. What the command chose lasts until the
setting itself changes, so opening NVDA's menu and coming back keeps it.

**Full display scroll for caret.** Off by default. Normally, when the caret is on the bottom
row and you arrow down, the display moves by one item: the new item appears on the bottom row
and everything else moves up. With this on, the new item goes to the top row instead and the
items after it fill the rest of the display, so every row is something you have not read yet.
Arrowing up past the top row does the same in reverse: the new item goes to the bottom row with
the items before it above. This is how the Monarch's own software scrolls a list, so it may
feel more familiar if you use that a lot. It applies in browse mode, editors, lists, menus and
trees. Moving to something already on the display never scrolls it.

**Show how deep an item sits with.** For tree views and other controls that report how deeply
their items are nested. Choose two spaces per level (the default), one space per level, or
dots 7 and 8 per level. Depth is shown relative to the shallowest item on the display, so a
deep tree still leaves room for the items themselves.

**Mark the item you are on with dots 3678 at the left of its row.** On by default. The mark is
in the same place on every row, so you can find your item by running a hand down the left
edge instead of reading each row. It is drawn in the item's indent, so it takes no extra
space. An item at the left margin has no indent, so it gets no mark.

**Rows of the display to spread a table's columns across.** How many display rows one table
row may use. The default is 1, which fits the most table rows on the display. Raise it to fit
more columns on a page at readable widths, at the cost of fewer table rows at once.

**Cut table cells that are too long, instead of wrapping them.** Off by default. Off, a table
row grows as tall as its longest cell needs, and every value is shown in full. On, each table
row stays within its rows and long values are cut. Useful for a table you know well, where
the first few characters of a value are enough to recognize it.
Recommended to leave it off here and set this on an individual table basis using the table layout editor.

**Keep panning inside a table laid out in columns.** Off by default. Off, panning forward from
the last row of a table in columns moves the cursor to the line after the table, and panning
back from the first row moves it to the line before, so the page reads on as usual and the
columns go away as they do whenever the cursor leaves the table. On, panning stops at the first
and last rows, and only moving the cursor leaves the table.

**Repeat the first column on every page of a wide table.** A table too wide for the display is
shown one page of columns at a time. With this on, the first column is repeated at the left of
every page, shortened to fit, so you can still tell which row you are on. Choose Always,
Never, or "As set in NVDA's Document Formatting," the default, which follows NVDA's setting for
reporting row headers.

**Keep a table's header row on the display.** With this on, the top row of the display holds
the table's column headers wherever you are in the table. It costs one row. Turn it off on a
short display, or for a table whose first row is not headers. The choices are the same as the
setting above, and the default follows NVDA's setting for reporting column headers.

**Follow a page that changes while you are reading it.** On by default. NVDA refreshes only the
line the cursor is on. This display shows several lines at once, so the rest are read again
when the page reports a change, such as a price on a watchlist, a score, or a status. Only
what is on the display is read again from the dynamic page to optimize API calls and keep the display feeling responsive.

**Also re-read every (seconds).** At 0, the default, the display is updated only when the page
reports a change. Set a number of seconds for a page that changes without reporting it to NVDA for some inaccessible reason. The
display is only rewritten when something actually changed.

**Scroll new content into view while you are at the end.** On by default. For something pinned
to a segment that is still being written, such as a chat, a log, or a build. A new message
scrolls onto a full display and the oldest row moves off. Turn it off and new content waits
below the display until you pan to it.

Two rules always apply. Nothing moves while you have panned back into earlier content, and
reaching the end again resumes following. And something that is merely longer than the
display does not scroll by itself: you have to have reached the end once, so a pinned page
never moves while you are reading it.

### What to expect

- The flow's rows are reserved for as long as the flow is on, and are taken from your segment
  layout. Where there is nothing to read as a flow, such as a dialog, those rows show the
  focus exactly as an undivided display would, and the flow starts again when you reach a
  document.
- Panning moves the browse mode cursor to what is at the top of the display, so speech and
  braille stay together, and the arrow keys continue from what is under your hands.
- The flow follows the review cursor while braille is tethered to review, whether you chose
  that with NVDA+Control+T or NVDA did it when you moved the review cursor. Moving the review
  cursor by line, word or character moves the display as the arrow keys do in browse mode, so
  you can read back through a terminal's output with the lines around it on the display.
  Panning and routing move the review cursor rather than the caret, so the next review command
  carries on from the top of what you panned to, as the arrow keys do in browse mode. Routing
  moves the caret too only if NVDA's "Move system caret when routing review cursor" setting says
  so. A table laid out in columns follows the caret only, so under a review tether it is read
  as lines, and comes back in columns when braille is tethered to focus again. In screen
  review the flow's rows show review exactly as NVDA does.
- In a terminal, once you have moved the review cursor, panned or routed, output that keeps
  arriving no longer pulls the review cursor and the display back to the prompt, as it would in
  NVDA alone. This holds on a single-line display too, whenever braille is tethered to review. Your place is held while you use review, panning, routing and object navigation
  keys, and ends with any other key, such as typing a command, whether on the keyboard or the
  braille keyboard. Braille then returns to the prompt. If you tethered braille to review
  yourself, with NVDA+Control+T, rather than leaving it automatic, typing keeps your place too,
  so you can read a path while you type it, and Enter gives the display back to the prompt.
- A control inside a page is still read as part of that page. When you type into it, the
  row you are on comes from the real edit control, so the caret and the new text stay current,
  while the label and the content after it still come from the page.
- On a form, the page content before a field is shown above it, and a blank row separates a
  field from the next prompt. A field you tab to is shown the way browse mode shows it: its
  name, role, and state.
- A multi-line edit you are writing in, such as a comment box or a message, is read as a
  document of its own, so the lines around the one you are on are on the display and the
  cursor follows what you type. Leaving it brings the page back.
- Every quick navigation key moves the display. A heading, table, landmark, or list puts what
  you jumped to on the top row with the document continuing below it. A field, button, or link
  is brought onto the display without disturbing the rest.
- A pinned list, menu, or chat needs only one row: one row is one item, and panning moves to
  the next. A pinned document or table needs at least two rows, since its layout across rows
  is the point.
- NVDA's **"Expand to computer braille for the word at the cursor"** setting applies only to
  the row your cursor is on. Applied to every row, it would expand the first word of every
  line. All other rows use the braille table you chose.

### Tables in a flow

A table can be laid out in columns on the display. Use "Table: Toggle table columns on or off"
with the cursor in a table.

**Panning.** The panning keys move down and up the table's rows without moving the cursor. A
row taller than the display is panned through a display at a time. From the last row, panning
forward moves the cursor to the line after the table, and from the first row, panning back
moves it to the line before, and the page reads on from there. To have panning stop at the
table's ends instead, turn on "Keep panning inside a table laid out in columns" in the flow
settings. This works in browse mode tables; a worksheet or a list view stays put at its ends.

**Wide tables.** A table too wide for the display is split into pages of columns. "Table: Next
columns" and "Table: Previous columns" move across it without moving the cursor. The page you
turn to stays put while you read down the rows. With the first column repeated at the left of
every page, the cell you are in is still on the display. If you move to a column the current
page doesn't show, the display returns to your cursor.
For the Monarch its recommended to assign these commands to the zoom keys. This is just an example option.

**Arranging columns.** Three commands work on the column your cursor is in, for quick changes
while exploring a table:

1. "Table: Show/Hide the current column" hides the column, or shows it again.
2. "Table: Changes how the column you are in is trimmed when it does not fit" cycles between
   wrapped, cut keeping the start, and cut keeping the end. Cutting from the end is useful for
   a column whose values all begin with the same code or prefix.
3. "Table: Undo custom table layout" restores the table's original layout if an experiment
   goes wrong.

For a table you come back to, "Table: Open table layout designer for the current table" opens
a dialog. The columns are a checked list, where checked means shown, and you can move them up
and down. For each column you can set:

- A name of your own, useful when the table's own heading is unhelpful.
- The fewest and most cells it may use.
- Which end of its heading to keep when the heading is cut.
- Whether a new page of columns starts at it.
- Whether it is drawn without capital signs (see below).

One column can be chosen to repeat on every page. "The first column shown" is one choice, and
is what happens if you choose none. "No column repeated" turns the repeat off for this table
only. Each per-column option also has "follow the table setting," which shows what the table
is currently doing. Check "remember this arrangement" to save it for this table; unchecking it
on a table you had saved deletes the saved layout.

**Columns without capital signs.** In a six-dot braille table, an all-capitals word has a
capitals indicator in front of it, so `AAPL` takes six cells and `aapl` takes four; `BRK.B`
takes eight cells instead of five. In a column sized for stock symbols, that can decide whether
the value fits. It applies to the column's heading as well as its values. Contractions don't
change, and the column is measured the way it is drawn, so the cells saved are cells you get
back. It makes no difference on an eight-dot computer braille table, where a capital is a dot
inside the cell.

**Remembering a layout.** Press "Table: Save table layout" while a table is on the display, and
that table is laid out in columns the next time you are in it, on the same page or in the same
list, including when you arrow out of the table and back in. What is saved is the arrangement.
Which columns fit, and how wide they are, is worked out again for the display you are using, so
one saved layout works on both a Monarch and a DotPad. A column that was empty when you saved
comes back when it has something in it. Turning columns off leaves the saved layout alone;
"Table: Delete saved table layout" removes it.

Tables on web pages are recognized by the page's address together with the names of their
first columns, so a watchlist that is regenerated is still the same table. A list view is
recognized by its application and window, so File Explorer's Details view is one table no
matter which folder is open.

A web page matches by its site and path, ignoring anything after the question mark in its
address, since sites change that part often. A column the site adds or moves is tracked by its
heading, so your choices for it stay with it. Saved layouts are kept in your normal
configuration and apply in every NVDA profile. When a saved layout does not apply, the NVDA log
says why, once: no layout for this address, or none for these headings.

**Managing saved layouts.** "Table: Manage saved table layouts" lists every layout you have
saved, with the ones for the current table first. Each shows its name, where it applies, how
strictly its address matches, how many columns it shows, and when it was last used. Opened from
a table, it says which layout applies there, if any. For the selected layout you can:

- **Use for this table**, which points it at the table you are in. This fixes a layout after a
  site changes its address. If another layout matches this address more closely and would still
  apply, it tells you which one.
- **Also use for this table**, which copies it to the current table and leaves the original.
- Change **Match**: this page with any query, this exact address, or anywhere on this site.
- Uncheck **Only for a table with these headings**, for a site that renames a column.
- Rename it, edit its address, or delete it.

Nothing is saved until you press OK.

**Excel.** An Excel worksheet reads in columns like any other table. The sheet's extent is
whatever Excel considers used, and the row and column numbers are Excel's own. A spreadsheet has
no headings of its own, so the headers shown above the columns are the header row or column you
marked with NVDA's own commands; nothing is shown until you mark one. This uses NVDA's default
way of accessing Excel. If you have turned on "Use UI Automation to access Microsoft Excel
spreadsheet controls when available" in NVDA's Advanced settings, cells are read the ordinary
way instead.

Separately from the flow: on any Excel cell, the header you marked is shown in NVDA's ordinary
braille line, after the cell's coordinates. NVDA speaks this header but does not show it in
braille (an omission in NVDA's Excel app module). It follows NVDA's setting for reporting table
headers in Document Formatting, and stays on the display for every cell in the column rather than
being shown once. A cell that holds a formula shows the formula after the headers, such as
"1200 B2 Q1 =SUM(B3:B9)", so you can check it without moving to the formula bar. A cell holding
a plain value shows no formula.

## Arrow keys in a table

This is off by default, because it changes what NVDA's own arrow keys do. To turn it on, check
"Arrows move by row in browse mode tables" in the BrlMultiline category of NVDA's settings.

Once it is on, inside a browse mode table, such as on a web page or in an email message, the
arrow keys move by table cell:

- Up and down arrow move one row and stay in the same column, so you can read down a column of
  figures without reading every row along the way.
- Left and right arrow move one cell and stay in the same row.
- Home and End move to the first and last cell of the row.

Nothing has to be turned off to leave a table. When there is no cell in the direction you pressed, the key
does what it does anywhere else on the page: down arrow on the last row leaves the table, up
arrow on the first row leaves it upward, and right arrow in the last cell of a row continues
into whatever follows the table. No edge is announced.

This works whether or not the table is laid out in columns on the display.

Shift with the arrow keys still selects, and Control with the arrow keys still moves by word
and by paragraph, so a long cell can still be read a word at a time, and Say All still reads
everything. What you give up is moving line by line within a tall cell with the down arrow.

The movement is NVDA's own, the same as Control+Alt+arrow, so merged cells and NVDA's layout
table setting behave exactly as they do with NVDA's table commands, and what is announced in a
new cell is what NVDA normally announces. If "Tables" is turned off in NVDA's Document
Formatting settings, the arrow keys are left alone entirely.

## A table's rows on one line

On a single-row display, such as a Focus 80, there is no room to lay a table out in columns,
and NVDA shows a table one cell at a time. "Table: Toggle showing the table's rows on one line"
shows the whole row the cursor is in on the line instead, with the cells separated by bars:

    AAPL | 310.34 | +1.2 | 48,201,300

Press it with the cursor in a browse mode table, on an item of a list with columns, such as
File Explorer's Details view or Outlook's message list, or on a cell of an Excel worksheet. From then on, that table reads this way
whenever you are in it; the rest of the page or window reads as usual. Press it again in the table, or
anywhere outside a table, to go back to NVDA's normal line. The command has no key by default;
assign one in Input Gestures, under BrlMultiline, or in a key layer.

- The arrow keys move as described above. Up and down arrow change the row, and the display
  keeps its position along the line, so the column you were reading is still under your
  fingers.
- The line is as long as the row, and the panning keys move across it. Panning past the end of
  a row goes to the first cell of the next row, and panning back past the start goes to the
  last cell of the previous row. From the first or last row, panning continues out of the table.
- The cursor sits at the start of the cell you are in. A routing key over another cell moves you
  there; over the cell you are in, it activates it.
- An empty cell keeps its place between two bars, so you can count columns.
- If you have saved a layout for the table, the line shows the columns the layout shows, in its
  order.

In a list, the keys are the list's own:

- Up and down arrow move to another item, and the display stays on the column you were
  reading.
- NVDA's Control+Alt+Left and Right Arrow move between the columns, and the cursor follows.
- A routing key over another cell moves you to that column. Over the cell you are on, it does
  what pressing Enter on the item would.
- Panning past the end or the start of a row goes to the next or previous item. At the first
  or last item, panning stops.

In an Excel worksheet, the keys are Excel's:

- The arrow keys move between cells as usual. Left and right arrow move the cursor along the
  line, and up and down arrow show the row above or below.
- Hidden columns are left out of the line, and panning passes over hidden rows.
- A routing key over another cell moves you to that cell.
- Panning past the end or the start of a row goes to the next or previous row. At the first
  row, or the last row in use, panning stops.
- With more than one cell selected, the display shows the selection as usual.

## Not speaking a table's headers

Some tables on the web have short, useful headers, and some put a paragraph of help text in
every one. NVDA's "Report table headers" setting applies to every table, so turning it off for
one site means a profile for that site. "Table: Toggles whether the headers of the table at the
cursor are spoken" silences the headers of just the table you are in. Press it again in the same
table to hear them again. The command has no key by default; assign one in Input Gestures, under
BrlMultiline, or in a key layer.

- Only speech changes. Braille shows the headers as before, including a pinned header row or a
  repeated key column, and NVDA's own setting and your profiles are not changed.
- It works with or without reading as a flow, and on a single-row display.
- The rest of the cell is spoken as usual: its content, and its row and column number if you
  have those turned on.
- In browse mode it applies to the table the cursor is in until the page is loaded again. For a
  table that has focus, such as a list view, a grid in focus mode or an Excel worksheet, it lasts
  until NVDA restarts.
- It can only silence headers. If NVDA is set to report no table headers, the command says so.

**Saving it for a table.** "Table: Saves whether the headers of the table at the cursor are
spoken" saves the table's current state into its saved table layout, so it is heard that way
every time you come back, even after the page reloads. Silence the headers with the command
above, then save. To hear them again, press the toggle, then save again. Like the toggle, this
command has no key by default.

- If the table already has a saved layout, only this one setting in it changes.
- If it has none, a layout is saved for the headers alone. That layout does not lay the table out
  in columns when you read as a flow. If you later save the table's columns, the header setting is
  kept.
- In "Table: Manage saved table layouts", the "Headers spoken" choice sets it for any saved
  layout: as NVDA says, none, row headers only, or column headers only. Row headers only and
  column headers only can only narrow what NVDA's own setting reports.
- On a table whose saved layout silences its headers, the toggle speaks them until the page is
  loaded again.
- A saved setting is found from the table the cursor is in. During say all, a table read before
  the cursor reaches it has its headers spoken. In focus mode inside a web page, the saved setting
  does not apply; the toggle still works there.

## Using two displays at once

The add-on can combine two or three braille displays into one, stacked top to bottom, so that
each display becomes its own set of segments. NVDA still sees a single display, so everything
else works as usual, including the keys on both displays. See
[Step 2](#step-2-two-displays-one-for-reading-and-one-for-keeping-watch) in Getting started for
setup.

A Monarch above a Focus 80 makes a display of 9 rows: the Monarch's 8, then the Focus 80 as
the ninth. Each display is divided into segments by its own settings, the same ones it uses on
its own, so there is usually nothing more to set up. To change them, open the BrlMultiline
settings while the combined display is connected, and use the "Segment settings for" box to
choose which display you are changing.

Details:

- The displays don't have to be the same width. The combined display is as wide as the widest
  one, and cells past a narrower display's edge are left blank.
- One display per driver. Two displays of the same make can't be told apart, so only one of each
  can be used.
- No segment spans two displays, so a line of braille never continues from the bottom of one
  display onto the next.
- Each display's panning keys pan that display: the segment following the focus if that display
  has it, otherwise that display's first segment. So the Monarch's keys move what is on the
  Monarch while the Focus 80 keeps following the focus.
- Flash messages follow the focus by default. Set "Segment that flash messages appear in" to keep
  them off the display you are reading. A message changes only the segment it appears in, and a
  display it isn't on is not written to.
- A display that is off when you start is left out, and the others are used. When you turn it on
  or bring it back in range, it joins in the position you chose within a few seconds.
- A display that disconnects is dropped, and the rest carry on. The combined display shrinks to
  what is left, and the focus moves onto a display you still have. Anything pinned to the
  display that left moves to a free segment if there is one. If the only segment left is the one
  following the focus, the pin is released.
- While the combined display is in use, the list in "BrlMultiline displays" shows the status of
  each chosen display: in use, not connected, or not responding.
- NVDA's automatic braille display detection is off while the combined display is selected,
  since the displays have already been chosen.
- Settings that belong to one of the displays, such as dot firmness or a Focus's wiz wheel
  action, appear in NVDA's Braille settings labeled with the display they belong to. Changing
  one changes that display's own setting, so it is still there when you use the display on its
  own.
- A display driver's own commands still work on their default keys, but don't appear in Input
  Gestures while the combined display is in use, so they can't be reassigned there. Only three
  drivers are affected: Alva ("Toggles HID keyboard simulation"), HandyTech ("Toggle braille
  input"), and Eurobraille ("Toggle HID keyboard simulation"). A HandyTech used as part of the
  combined display keeps its braille input toggle on Space with dots 1, 3, and 4; you just can't
  change it. Focus and Monarch displays are not affected.
- The add-on has to be enabled. If it is disabled while the combined display is still selected,
  NVDA writes across the full width of every row, and anything past a narrower display's edge is
  lost.
- The list of combined displays is not part of a configuration profile. It describes your
  hardware, so it is stored once and applies in every profile.

## The BrlMultiline viewer

NVDA's own Braille Viewer, in the Tools menu, shows a sighted person what is on the braille
display, but only one row of it, and while it is open NVDA makes a multi-line display show one
row too. The BrlMultiline viewer is for a teacher, a sighted colleague, or a tester working
beside a braille reader. It shows everything the add-on puts on the displays:

- Every row of every display, with each display's name above its rows. Cells past the edge of a
  narrower display are greyed out.
- An outline around each segment.
- The text behind each row, under its braille, including the rows of a flow, a pinned object
  and a table laid out in columns. With contracted braille the text is usually wider than the
  braille, so the end of a long row's text may be cut off.
- The pins of a drawing, while one is up on a display that can draw.

Open it from NVDA menu, Tools, **BrlMultiline viewer**, or with the command that opens and closes
it. It opens without taking the focus, so what the reader is doing is not disturbed, and it
stays on top of other windows. To reach it from the keyboard, use Alt+Tab. It has two
checkboxes, which Tab moves between:

- **Show the viewer when NVDA starts.**
- **Hover for cell routing.** Resting the mouse pointer on a cell presses that cell's routing key,
  as in NVDA's viewer. It waits as long as NVDA's own viewer is set to wait. On a simulated
  display, resting on a pin of a drawing also touches that pin.

The viewer shows nothing while Windows is locked, and is not offered on secure screens. If NVDA's
own Braille Viewer is opened while a display of several rows is in use, the add-on says once that
it shows one row and points to this viewer.

### Copying what the displays show

The command that copies the braille on the displays puts what the viewer shows on the clipboard,
whether or not the viewer is open. It is meant for a blind developer checking how a script or
an add-on comes out in braille, without a braille display. For each display it copies the
display's name, then each row as Unicode braille characters with the text behind that row on the
line below. A display with a drawing up is copied as braille characters of eight pins each.
Blank cells at the end of a row are left off. With no braille display in use, NVDA's "No
braille" included, it says there is nothing to copy and leaves the clipboard alone.

### Trying the add-on without a braille display

Choose **BrlMultiline: several displays as one** in NVDA's braille display settings, and leave
the list in the **BrlMultiline displays** settings empty. The combined display then simulates a
Monarch of 8 rows by 32 cells, and says so a few seconds after NVDA starts. Everything else works
as it would on the hardware: reading as a flow, segments, pinned objects, drawings and the key
layers. Open the viewer to see the result, or copy it with the copy command.

To simulate more than one display, add **Simulated display 1** and **Simulated display 2** in the
BrlMultiline displays settings, beside or instead of real displays. By default the first is a
Monarch and the second a Focus 80. Each one's model is chosen in NVDA's braille settings, under
**Simulated model**: a Monarch of 8 or 10 rows, a Focus 80, 40 cells on one row, or a custom
size. A simulated Monarch can show drawings.

A simulated display has no keys of its own. The keyboard's **Simulated display** layer stands in
for them; see [Layered keys](#layered-keys). Routing keys are pressed by resting the mouse on a
cell in the viewer, with Hover for cell routing on.

## Drawings and charts

Some braille displays can raise pins one at a time rather than only whole braille cells. On one
of those, this add-on can put a tactile image on the display: a chart drawn from cells you have
selected in a spreadsheet, or a picture copied off the screen. The image and your braille line
share the display, with no separate mode to switch into, and pressing a routing key on the image
tells you what is under your finger.

This is the newest part of the add-on and has had the least testing on hardware. Treat it as
experimental. The sections below describe what it does well and what it doesn't.

### A display that can draw

The add-on includes its own driver for the Humanware Monarch, **"BrlMultiline: Humanware
Monarch (pin mode)"**. Choose it in NVDA's Braille settings to use any of the features in this
section. NVDA's built-in Monarch support writes braille cells, which reach only about half the
display's pins and leave a blank column between each pair of cells. This driver writes the whole
96 by 40 pin surface at once, which is what makes drawing possible.

The driver has other benefits, even if you never draw anything:

- **A choice of braille rows.** A "Braille rows" setting appears with the driver's other
  settings in NVDA's Braille settings: 8 rows with a blank row between them (the default, and
  what the Monarch normally gives you), or 10 rows without. All eight dots are shown either way,
  so the cursor and eight-dot braille read correctly in both.
- **Touch at pin resolution.** The Monarch reports which pin a finger touched, and NVDA
  discards that. This driver keeps it, which lets you point at part of a drawing.
- **Bluetooth that recovers from a dropout**, the same recovery the combined display uses.
- **Separate names for keys.** NVDA calls both of the Monarch's d-pads `dpadUp`, `dpadDown`, and
  so on, and calls its zoom keys `brailleUsage544` and `brailleUsage545`. This driver adds
  `leftDpadUp`, `rightDpadUp`, and so on for the two pads, and `zoomIn` and `zoomOut` for the
  zoom keys. NVDA's names still work, so both pads are still the arrow keys until you assign one
  of them to something else. When you press a pad in Input Gestures, NVDA asks which name to
  use: choose the left or right name to assign that pad alone, or plain `dpadUp` to assign both.

The add-on doesn't check for a Monarch specifically. It asks the braille display driver whether
it can raise individual pins, so another display whose driver offers this would work with no
changes here. Today the add-on's Monarch driver is the only one that does. On a display that
can't draw, these commands say so rather than doing nothing.

### Charting a spreadsheet selection

**Graphics: Chart the selected cells** draws your spreadsheet selection as a tactile chart.
Excel is supported today.

Four kinds of chart can be drawn:

- A **bar chart**: one column of numbers, as bars standing on a baseline.
- A **line chart**: up to four columns over a shared period, each with its own texture: solid,
  dashed, dotted, and dash-dot. The textures are announced in speech instead of drawn as a key,
  since a key would take up a quarter of the drawing. With three or four lines, the first line
  is drawn two pins thick so it stays easy to follow where lines cross.
- **Open, high, low, close bars**: four columns drawn as price bars.
- **Candlesticks**: the same four columns drawn as candlesticks.

A price bar needs four pins, so a 96-pin display holds 24 of them. A price chart with more
periods than that opens on the most recent ones, against the right edge, and says how many it
shows: "23 of 277 shown, right edge." Pan or step back to reach the earlier periods. Shrinking
stops at this view and says so; magnifying works as usual.

**It asks which kind.** Four columns of numbers with dates down the side could be four separate
measurements or one stock's trading prices, and the cells alone don't say which. So a "Which
chart?" dialog offers the kinds that can be drawn from your selection, with your last choice
selected. If only one kind fits, it is drawn without asking.

#### Excel's own charts

**Graphics: Chart the selected cells** also draws an Excel chart, when you are on one. Get onto
the chart the way NVDA already does: select it, or choose it from the Charts list in the
elements list (NVDA+F7). The chart is drawn as its author made it, with its title as its name,
and without the dialog, since the chart already says what kind it is:

- **Line charts** are drawn as line charts, up to four lines. Stacked line charts are drawn
  with each line at its own values, and the name says so.
- **Column and bar charts with one series** are drawn as bar charts. Excel's bar chart, whose
  bars run across the page, is drawn with them standing up, and the name says so.
- **Stock charts** are drawn as price bars. A high, low, close chart's bars have no open tick,
  and a chart with volume is drawn without the volume, which the name says.

Other kinds, and charts that mix kinds or use a second value axis, are refused with NVDA's own
name for the chart type, such as "Scatter charts cannot be drawn yet."

**The display follows NVDA's chart navigation.** While the chart is drawn, arrowing through its
points with NVDA marks the same point on the display, with its guide lines, and turns the page
when the point is off the panel. Nothing extra is spoken; NVDA has just said the point. Moving
to another series with up and down arrow moves the level line to that series.

**And NVDA follows the display.** Stepping with the chart keys, or pressing a routing key on a
point, moves NVDA's place in the chart too, so the next arrow key goes on from that point.

**NVDA's own chart navigation says its numbers cleanly** with the add-on installed. Without it,
NVDA reads a chart's values and the change from one point to the next with the noise of the
computer's arithmetic: "increased by 3.0000000000000004". With it, that is "increased by 3", and a
value is said to at most ten significant digits, so 3 is "3" rather than "3.0". This applies
whether or not the chart is drawn.

A chart is laid out for the space available rather than shrunk to fit, so the whole-chart view
is the natural starting point. Magnifying a chart lays it out again with fewer bars, each wide
enough to identify, rather than enlarging the dots already drawn.

A zoomed line chart spaces its points a whole number of pins apart: one, two, or three. Forty
points spread across 96 pins would sit 2.4 pins apart, and the uneven gaps feel like a wobble,
so the view is widened or narrowed slightly until the spacing is even. The whole-chart view is
never adjusted, since it has to show every point. The chart's name says how points map to pins:
"2.6 points per pin" when some share a column, "1 pin per point" when each has its own.

**Graphics: Zoom a chart to one pin per point** goes straight to the view where every point has
its own pin column, centered on what you are reading. With 250 points on a 96-pin display, that
is 2.6 times, which doubling alone can't reach. Magnify and shrink then go to the doublings on
either side.

**Graphics: Show the next set of lines on a chart** and **Graphics: Show the previous set of
lines on a chart** step through the chart one line at a time, and then, with three or more
lines, the first line paired with each of the others. The zoom and your position are kept, each
line keeps its texture, and the hidden lines still set the scale, so a line shown alone is at
the same height it had with the others.

Pressing a routing key on a line chart reports any line within two columns and three rows of
the press, about the width of a fingertip. Every line in that area is read, nearest first, at
the point under your finger: "Close 96.3, Lower 98.5, day 149." Away from all lines, it reads
the height as a value instead.

If a chart can't be drawn, you are told why: not a spreadsheet, nothing selected, no numbers in
the selection, a value that isn't a number, more bars than the display can hold,
more series than can be told apart, or four columns that aren't prices.

### Drawing a picture off the screen

**Graphics: Draw the picture here** copies whatever NVDA's navigator object is on from the
screen and puts it on the pins. On a web page, that is the graphic NVDA just announced: arrow to
it and press this command.

It works on anything, not just objects NVDA calls a graphic. A diagram in a canvas, a map, a
floor plan, or a chart published as an image may all be worth exploring, and many of them don't
report a useful role.

For an image on a web page, the add-on first asks the browser where the image's file is and
loads that file instead of copying the screen. That gives the image at its full size, so there
is more to magnify, and it works with the screen curtain on. If the file can't be loaded, the
picture is copied from the screen as before, without you having to do anything. That happens
for images a site shows only when you are signed in, since the add-on doesn't have your browser's
sign-in; for kinds of image it can't read, such as SVG; and when there is no network. This needs
the Pillow image library, like the clipboard. Chrome tells NVDA where an image's file is; with
browsers that don't, the screen is copied.

Expect good results for line art, logos, diagrams, and maps; fair results for high-contrast
photos; and poor results for everything else. It draws what is in the picture without deciding
what matters, so a photo of a person in front of a bookcase comes out as a person and a
bookcase.

**Graphics: Change how a picture is drawn** cycles through four styles and announces which one
you are on:

- **Outlines**: the edges in the picture, thinned to one dot. A thick stroke has two edges, an
  outer and an inner, so it shows as a double line.
- **Single lines**: each line in the picture drawn once, down its middle, so a line drawn with a
  thick pen is one line rather than two. Filled shapes are drawn round their outside. Try it
  first on diagrams, maps, charts, and handwriting. Fine lines are kept even when the picture is
  shrunk a long way to fit.
- **Brightness**: the dark parts of the picture raised. This draws the ink itself rather than
  its edges, so try it on a shape whose inside matters.
- **Brightness reversed**: the light parts raised instead. Try it on anything drawn light on
  dark.

There's no way to know ahead of time which style works best for a picture, so try each one.
Changing styles redraws the image already captured rather than copying the screen again, so the
page changing underneath doesn't change the picture you are reading.

Blank margins around a picture are left out, so what is in the picture fills as much of the
display as it can. A picture that is mostly content is drawn whole. Positions you hear when
exploring are still measured across the whole picture.

In outlines, color counts as well as brightness: a red shape on a green background of the same
brightness still has an outline.

If a picture can't be drawn, you are told why: the screen curtain is on, there is nothing there,
it isn't visible on screen, it needs to be scrolled into view, it is too small to be a picture,
or it couldn't be copied from the screen.

### Drawing a picture from the clipboard

**Graphics: Draw the picture on the clipboard** draws an image you have copied, instead of
copying it from the screen. In a browser, open the context menu on an image and choose Copy
image. In File Explorer, copy an image file; if several files are copied, the first that is a
picture is drawn, and it is called by its file name.

This works with the screen curtain on, nothing covering the picture on screen can get into it,
and the image is used at its own size rather than the size it was shown at, so there is more
detail to magnify. For most images on web pages you no longer need it, since **Graphics: Draw
the picture here** loads the image's own file; the clipboard is still useful for images in other
programs, for image files, and for web images the add-on can't load itself. Transparent parts are drawn as white, and photos are turned the right way up.
The styles and everything else work the same as for a picture from the screen.

This command needs the Pillow image library. Installed copies of NVDA include it (checked on
NVDA 2026.2), although it is not an official part of NVDA; if yours does not have it, you are
told so, and drawing from the screen still works.

### Colors in a picture

When you press a routing key on a picture, you hear the color under your finger before its
position, for example "red, 40 across, 60 down". If your finger is on a line or shape, that is
its color; if it is on the background, you hear the background's color.

**Graphics: Draw only the colour last touched on a picture, or all colours again** then redraws
the picture with only that colour, in whichever style you are using. Use it for one line of a
chart, the rivers on a map, or a highlighted route. The drawing is called, for example, "chart,
only red", you stay on the part of the picture you were reading, and pressing the command again
brings every colour back. If the last press was on the background, you are asked to press on a
line or shape instead.

Colors need the Pillow image library, like the clipboard. Without it, a press says only where
you are, and asking for one colour tells you why it can't be done.

### Exploring a drawing

Press the routing key where your finger already is. The display reports which pin you touched,
and the add-on tells you what is there. There is no second command and nothing to hold.

- On a **chart**, it names what is under your finger: which bar and its value, which series at
  which date, or a period's open, high, low, and close.
- On a **picture**, it tells you the colour there and where you are as a percentage across and
  down.
- Anywhere else on an image, it says "raised at" or "blank at" with the position in the drawing,
  counted from its top left corner.

It reports the **nearest raised dot** within about half a braille line, rather than the exact pin
you pressed. A fingertip is much wider than a pin, and a line one dot wide often reads as blank
if the display's idea of the contact point lands a pin to either side. The search distance
follows the magnification: it grows when a drawing is compressed and shrinks as you magnify.

A press outside the image says "outside the picture," so it isn't confused with an empty part
of the drawing.

### Stepping through a chart

You can also move through a chart one point at a time with keys: one bar, one day of a line
chart, or one period of a price chart. Each step says what that point is, in the same words a
press on it gives. Stepping is exact where a fingertip is not, and reaches a point that shares a
pin with its neighbours.

- **Graphics: Next point on a chart** and **Graphics: Previous point on a chart** move one point.
  The first step, with no point marked yet, marks a point without moving past it: the one you
  last pressed a routing key on, otherwise the first point on the display going forward or the
  last going back.
- **Graphics: First point on a chart** and **Graphics: Last point on a chart** go to the ends of
  the whole chart, not just of what is on the display.
- At either end, the point doesn't move or wrap, and you hear "first point" or "last point" on
  its own.

On a magnified chart, when the next point is off the edge, the view turns a whole page: going
right, the point lands at the left with the next stretch of the chart ahead of it, and going
left it lands at the right. Magnifying or zooming to one pin per point keeps the marked point in
the middle, so you can find a point and then magnify around it.

**Guide lines.** While a point is marked, two sparse lines show where it is: a dot every fourth
pin, so they don't feel like data. One runs across the plot at the point's value, and one runs
up and down the plot at its position. Each has two solid pins at both ends, so you can find it
by sweeping down the side of the plot or along its top or bottom. Where the line across passes
through a taller bar, it is cut into the bar as a notch, so running a finger along it tells you
which bars go past the marked one. On a price chart it is at the close.

On a line chart with several lines, the line across follows the first line shown.
**Graphics: Move the level line to the next line of a chart** moves it to the next line and says
that line's value at the marked point.

**Graphics: Unmark the point on a chart** takes the mark and its guide lines off. Pressing a
routing key never marks a point or changes the drawing under your finger; it only sets where the
next step starts. **Graphics: Reports the drawing on the display** includes which point is marked.

### Magnifying and moving

**Graphics: Magnify the drawing** and **Graphics: Shrink the drawing** zoom in and out in
doublings, and **Graphics: Move the drawing view** up, down, left, and right moves the view once
you have zoomed in.

The most zoomed-out view shows **all** of the drawing, compressed as much as needed. That is the
view to start with: the overall shape first, then the detail. Nothing is off the edge in that
view, so moving the view reports that the whole drawing is showing. A drawing smaller than the
display is shown at its own size rather than enlarged, so magnification only happens when you
ask for it.

Above that are five doublings, stopping where one dot of the original would be wider than a
braille cell. A picture can go one step past the point where one pin matches one captured
pixel. No new detail appears, but the shape gets bigger and easier to feel.

When a picture is compressed, **a pin is raised if any dot it covers is raised**. This keeps
thin lines from breaking up or disappearing, at the cost of making busy areas solid. You can
feel that an area is busy, but you can't feel a line that isn't there.

**Your position is given as a percentage of how far you can move**, with 0 at one edge and 100
at the other, and the edges named: "25 across, 51 down," then "left edge, 51 down." A direction
you can't move in is left out.

If a zoom doesn't change anything, you are told why: the most zoomed-out view, no more detail to
show, as large as the pins can show, or this part won't draw. For a picture, it also gives the
size it was captured at. For example, a toolbar that looks wide on screen may be only 160 pixels
wide, already less than two pixels per pin on a 96-pin display.

Two messages may be announced each time you move the view:

- **"Only background here"**: you have zoomed into an empty part of the picture. It is drawn
  blank rather than refused, so you can move across an empty middle to reach the far side.
- **"Too detailed to draw whole; magnify to read it"**: the picture has more edges than the pins
  can show, and what is drawn would feel like an even texture. Zoom in to read it.
- **"Too detailed for the pins at this size; try drawing it from the clipboard"**: the same, but
  you are already zoomed in as far as the picture's pixels allow, so zooming won't help. Small
  text in a logo is the usual cause. A picture copied from the screen is only as large as it was
  shown, so copying the image and using **Graphics: Draw the picture on the clipboard** often
  gives more pixels to work with. If the picture already came from the clipboard, you hear
  "too detailed for the pins, even at the closest zoom" instead.

### The braille line beside it

**Graphics: Show or hide the braille line beside the drawing** decides how much of the display
the image gets. On a Monarch at the default 8 rows, an image is 96 by 35 pins with a braille line
beside it, or 96 by 40 without. The switch keeps your magnification and position.

A drawing keeps the braille line only when that line is your focus braille. With two displays
combined and the focus on the other one, a drawing on the Monarch takes the whole display from
the start, since a line there would show nothing you are reading. On a display doing double
duty, the line is kept.

Giving the image the whole display has a cost on a single display: NVDA's focus is not shown
while the image is up. You are told when this happens, and the same command undoes it.

### While a drawing is up

A drawing takes priority over everything else that wants those rows, including the flow. The
flow steps aside while a drawing is showing and comes back by itself when the drawing is taken
down.

**Graphics: Show or hide a drawing on the display** takes the drawing off, and puts it back.
Pressed with nothing to show, it shows a test pattern sized to the display, which is how to
check that a display can draw at all.

**Graphics: Reports the drawing on the display** tells you what is showing, how far it is
magnified, and where you are in it, without changing anything.

### Limitations of drawings

- An image and your braille line are drawn together on one surface. There is no mode to switch
  into, and the cursor keeps working in the braille line beside the drawing.
- The whole Monarch surface is 3,840 pins, far fewer than the pixels in most pictures, so a
  picture loses most of its detail before anything else is done to it. That is why line art
  works and photos mostly don't.
- **A window in the way can't be detected.** A picture is copied from the screen, so if another
  window was covering it, that window is what gets drawn. If a drawing makes no sense, check
  that nothing is on top of it.
- The screen curtain and a drawing can't both be on, since there is nothing to copy with the
  curtain on.
- Touch precision is based on a small number of tests on hardware, not a calibration. If
  pointing at a bar consistently names the wrong one, please report it.
- No image library is needed. All image processing is done with Pilow when available or in plain Python inside the add-on,
  so there is nothing extra to install.

## The layout of a web page

These commands draw on a display that can raise individual pins, using the same drawing as
[Drawings and charts](#drawings-and-charts), so magnifying and moving work the same way.

Browse mode reads a web page in one line, so you don't learn its shape: whether the navigation
runs across the top or down the left side, where the search field is, or whether the page is in
columns. That matters when someone tells you to "look in the top right", when you test a page's
accessibility, or when you have made a page and want to check it looks the way you meant.

**Overview: Draw the layout of the part of the page on screen** draws the areas of the page you
can see as boxes in their places: the banner, the navigation, the main content, a sidebar, the
search field, the footer, and the areas inside them where there is room. Each box has a short
label inside it, such as nav, main, side, foot or find, and where the box already has room, what
it holds: tabs or sections first, then form fields, then buttons, then links, as in nav 8 lnk
or form 4 edt 1 btn. Each is a number and NVDA's own braille abbreviation for the role, in your
language; with glyphs turned on, on a display that can show them, the role's glyph follows the
number instead, which takes less room still. These go on the label's line, then on the lines
under it, one after another as lines of text are. Where a box has only a narrow strip free, a
number can go on one line and its word on the next. Boxes are not made bigger for them, so small
boxes show fewer or none, and a press always says them all in full.

Tab strips and accordions are areas of their own, labelled tabs and accord: two or more tabs in
a row, or two or more headers that expand stacked one under another. A form with three or more
fields is an area too, labelled form and named by its first heading, since a sign in, a search
or a checkout is often what a page is for. A box too small for its label gets a letter
instead, and the key to the letters on the panel is spoken after the drawing appears and
after each move. Search is always s, and no other area is given s, so you can find the search
field by its letter without asking. Press a routing key inside a box to hear what it is in full, where it is on the
page, and how many links it holds. Press a routing key in the same box again to move there: the
browse mode cursor goes to the start of that area, as if you had moved there by quick navigation.
There is no hurry, and it need not be the same routing key, only the same box; a press in a
different box tells you about that box instead. When the Monarch is also showing the focus, the
drawing comes down so you can read where you landed. When another display shows the focus, such
as a Focus 80 beside the Monarch, the line appears there and the drawing stays up.

**Overview: Draw the layout of the whole page** draws the whole page, top to bottom, one screen
of the page to the height of the panel, and starts at the top. On a Monarch, the panning keys
move down it and back up a whole panel at a time, as they move through text; the left d-pad
moves a quarter of the panel at a time. Shrink the drawing to see the whole page on the panel at
once, squeezed so that only the main areas fit.

The on screen view is not squeezed onto one panel. Braille needs more room than print, so when
everything on the screen will not fit on one panel with room for its labels, the drawing is made
taller, up to three panels, and opens at its top for you to move down with the panning keys, as
with the whole page. That way it shows everything that is really visible, which is what you need
when checking a screenshot. Forms, search, tab strips and accordions are drawn even when they are
deep inside other areas. If some areas still cannot be drawn big enough to find, you are told how
many, and magnifying shows them.

To see what is inside an area, press a routing key in it, then dot 8: the area fills the
drawing, with the areas inside it drawn as boxes, and positions are said within it. Dot 7 goes
back out to the area around it, and on to the whole page or screen. Coming back out, the area you
were in is still the one last pressed, so dot 8 goes straight back in. These are **Overview: Show
what is inside the area last pressed in a page's layout** and **Overview: Go back out to the area
around, in a page's layout**, on dot 8 and dot 7 in the Monarch's graphics layer, the keys that
are enter and backspace when typing braille.

Magnifying either drawing draws that part of the page again, larger, rather than enlarging the
dots, so the labels stay ordinary braille and an area keeps the same key letter in every view.

**Overview: Show the layout of the page as text** shows the same areas as lines of text in a
window, such as "banner: across the top" and "navigation: down the left side", which you can
read in braille or speech. The drawing commands do this too on a display that can't draw.

The areas are worked out from the page itself, without AI: its landmarks first, then search
fields, then plain names in the page's code such as header and footer, then table layouts on
older pages, and finally the gaps between blocks of content. Reading the page takes a moment on
a busy page, and NVDA keeps talking while it does. None of these commands has a key; assign them
in NVDA's Input gestures dialog.

Some things to expect:

- The drawing is not to scale. A banner is a sliver of the screen, so thin areas are stretched
  until their label fits, and the rest share what is left. What is left of something stays left
  of it, and areas that touch on the page touch on the pins.
- Areas found from the gaps between content are named after their first heading, which on a
  shop or news page is often a product or a story rather than what the area is.
- A header that stays at the top of the screen as you scroll is drawn at the top of the on
  screen view, and at its place at the top of the page in the whole page view.
- When there is not room for every area, the smallest unnamed ones are left out of the drawing.
  The text view still lists them.
- On a very long or slow page, you are told if only part of it could be read.
- Only web pages in Chrome and Firefox have been tried.

### The layout of an application window

The same three commands work in any application window, outside a web page in browse mode. They
read the window the focus is in, through UI Automation, and draw its menu bar, toolbars and
ribbon, tab strips, panes, trees, lists, grids, documents and status bar as boxes in their
places, each with what it holds: tabs, items, fields, buttons and links. A pane or group with a
name of its own, such as Folders or a ribbon group like Font, is a box called by that name. The
areas holding the focus are found too. A window does not scroll like a page, so the whole page
command draws the same as the on screen one, and the text command lists the window's areas in a
window titled Window layout.

Pressing a routing key in a box says what it is, and dot 8 and dot 7 drill in and back out as on
a web page. Pressing a routing key in the same box again moves there: the focus goes to the area
if it can take it, as a list, a tree or a document can, or else to the first thing in it that
can, such as a toolbar's first button; an area nothing in can take the focus, such as a status
bar, gets the navigator object instead, and is read. The drawing comes down when the Monarch
also shows the focus, and stays up when the focus is on another display. If the window is no
longer in front, or the area has gone, you are told to read the layout again. Older applications that are reached
through Microsoft Active Accessibility are slow to read, a few seconds for a busy window, and
you are told if only part of the window could be read in the time allowed. It has been tried on
File Explorer, Excel, Outlook, Settings, Notepad and askSam (a very old legacy Windows app).

## Braille symbols and your own substitutions

### Symbol names

liblouis, the braille translator NVDA uses, writes a character its table has no rule for as a
hexadecimal code, such as `'\x2068'` or `'\y1f4ca'`. These codes take many cells and mean
nothing to a reader. BrlMultiline adds six braille tables that fix this. Each is one of NVDA's
own English tables, plus rules for the characters that table leaves undefined:

- English (U.S.) grade 1 and grade 2
- English (U.S.) 6 dot and 8 dot computer braille
- Unified English Braille Code grade 1 and grade 2

Each is listed in NVDA's Braille settings with "with symbol names (BrlMultiline)" after its
name. Choose one as the output table. Your input table stays as it is.

What they do:

- **Invisible characters are dropped.** These are marks that only steer how text is drawn,
  such as the direction marks Discord puts around every name, and the placeholder that
  Chromium-based applications put where an icon or other object sits in the text.
- **Some characters are shown as a familiar character.** Other bullet shapes become the
  table's own bullet, box drawing becomes `+`, `-` and `|`, and other hyphens become the
  hyphen.
- **Everything NVDA's speech has a name for is shown by that name**, between two full cells
  (dots 1 to 8): an emoji such as 💬 reads ⣿speech balloon⣿. The names come from NVDA's own
  symbol and emoji lists, and are contracted in grade 2. A joined emoji, such as a family, a
  skin tone, or a flag, reads as one name.

Anything the stock table already writes is left as it is. UEB, for example, has its own signs
for arrows and check marks, and those are kept.

A table chosen while a configuration profile is active is saved to that profile only. To use
one everywhere, choose it while no profile is active, then save the configuration.

### Your own substitutions

NVDA menu, Preferences, **BrlMultiline braille substitutions** opens a list of your own
changes to braille, in the style of NVDA's speech dictionaries. There is also a command for it
in Input Gestures, with no key assigned. The substitutions are used with the tables above and
with your personal tables (see below).

Each entry finds some text and shows it in one of three ways:

- **Text:** shown as other text, which the table then translates as if you had typed it. For
  example, "has attachment" as "atch". Leave the replacement empty to show nothing at all.
- **Dots:** shown as dots you give, such as `1245-1235`. Separate cells with hyphens, and use
  `0` for a blank cell. Punctuation after the dots is written the way it would be after a
  word.
- **liblouis rules:** one or more rules of your own, one a line, for anything the other two
  can't do. They are put in as you write them, so you need to know liblouis's rule language.

And each entry has these options:

- **Whole word only** (on by default): only where the text is not part of a longer word, so
  "has attachment" does not change "has attachmentss".
- **Match case** (off by default): only with the capitals as you typed them. Off, the text is
  also found in lower case, in capitals, and with each word or only the first letter
  capitalised.
- **Use in all profiles** (on by default): turn it off to tick, in **Only in these profiles**,
  the configuration profiles to use it in. One entry can serve several, such as Outlook and
  Teams, and is used while any of them is active.
- **Use this substitution:** turn an entry off without deleting it.

When you press OK, everything is checked before anything is saved. Each entry has to make
sense, no two may find the same text in a profile they share, and liblouis has to accept the rules
in every BrlMultiline table. If something fails, you are told which entry and why, and nothing
changes until it is fixed. Your braille changes as soon as the list is saved, with no restart.

### Personal tables, for any language

BrlMultiline's own tables are English. If you read another table, such as Spanish or UK braille,
make a personal table from it. In the substitutions dialog, under **Personal tables**, press
**Create personal table** and choose one or more of NVDA's braille tables. Each becomes a table of
its own, such as "Spanish grade 1 (BrlMultiline personal)", which is that NVDA table with your
substitutions in front of it.

NVDA reads which braille tables there are only when it starts, so a new personal table appears
in NVDA's Braille settings after NVDA restarts. When you press OK, you are asked whether to
restart now. Then choose the personal table as your output table. Removing a personal table also
takes effect after a restart; if it was your output table, NVDA goes back to its default.

Only NVDA's own tables can be made personal, not tables from other add-ons. Your personal tables
are kept with your substitutions and made again when BrlMultiline is updated, so an update does
not lose them.

**Where the list is kept.** The list, and your personal tables, are saved as soon as you press OK, in
`brlMultiline\brailleSubstitutions.json` in NVDA's configuration folder, whatever your setting
for saving the configuration on exit. The list it replaces is kept beside it as `.bak`. If
the list is ever damaged, it is set aside under a name of its own, the backup is used instead,
and the dialog tells you.

**How many.** Each entry is checked against every line braille shows, so a very long list
slows braille down. Tens of entries cost nothing you will notice. Hundreds would, especially
entries matching whole words in any capitals.

## Commands

Every command is in the **BrlMultiline** category in NVDA menu, Preferences, Input Gestures.
Most have no key assigned: choose the ones you want and assign keys, ideally on the display
itself. The drawing commands are the exception, and come with keys on the Monarch's keyboard,
as do the terminal commands, on NVDA+Alt and a letter or Page Up and Page Down.

Command names start with what they act on, such as Graphics, Table, Navigation, Monitoring,
Misc, or Debug, so related commands are grouped together. Include the prefix when searching in
Input Gestures.

### General

**Opens the BrlMultiline settings.** Goes straight to the BrlMultiline settings panel.

**Turns the BrlMultiline segment layout on or off.** Turns the division of the display into
segments off and on again, without opening settings.

**Misc: Reports the BrlMultiline segment layout.** Says how many segments there are, which one is
following the focus, and what is on the display. Useful for confirming a layout took effect, and
the first thing to check when the display isn't showing what you expect.

**App layouts: sets them aside for now, or brings them back.** Where you have let applications
arrange the display, turns that off until NVDA restarts, and on again, without opening settings.
Says "App layouts off" or "App layouts on". Where applications are not allowed to arrange the
display, it says so and changes nothing.

**App layouts: spreads them across combined displays, or keeps them on the focus display.** Turns
over the "Spread app layouts across combined displays" setting. It is saved in the configuration
profile in force, so pressing it in Teams, with a Teams profile, chooses for Teams only. A layout
already up is placed again at once. Says "App layouts spread across displays" or "App layouts
kept on the focus display".

**Moves the focus onto another of the combined braille displays.** Only does something when
several displays are combined. With two displays, each press moves the segment that follows the
focus to the other display. With more than two, it opens a list to choose from. It keeps the
focus segment at the same position down its display, so on two displays divided the same way,
pressing it twice puts you back where you started. The choice is saved in the current profile,
so it survives a restart.

If something is pinned where the focus is going, the two trade places: the pinned object moves
to the segment the focus is leaving, and moving the focus back trades them back. You are told
when this happens. If there is nowhere to put the pinned object, or more than one is in the way,
you are asked which to keep, and you can cancel. To keep more pins than there is room for,
divide a display into more segments first.

### The viewer

**Viewer: opens or closes the window showing what is on the braille displays.** Opens the
BrlMultiline viewer, or closes it if it is open. See
[The BrlMultiline viewer](#the-brlmultiline-viewer).

**Viewer: copies the braille on the displays, and the text behind it, to the clipboard.** Says
"Braille copied", or "No braille to copy" when no braille display is in use. See
[Copying what the displays show](#copying-what-the-displays-show). C in the keyboard's Simulated
display layer.

### Panning segments

**Navigation: Scrolls segment N of the first / second / third display forward / back.** Pans a
segment identified by its display and its position on that display, counting from 0. These are
the recommended panning commands: a key assigned to one keeps panning the same segment even if
you change the layout. With one display connected, "the first display" is that display, so
these keep working when you unplug the second one.

**Navigation: Scrolls segment N forward / back.** Pans one segment, numbered across the whole
display. These can reach segments the display-specific commands can't, but the numbering changes
whenever the layout does.

A segment that isn't following the focus is panned within the content it already has. It won't
move to the next or previous line of a document, because that would move the caret, and the
focus with it, in something you are only reading.

### Keeping an object on the display

**Monitoring: Shows the navigator object in segment N of the first / second / third display.**
Pins the current navigator object to a segment identified by its display, so it stays there
while you work elsewhere. Like the panning commands above, a key assigned to one keeps pointing
at the same segment when the layout changes.

**Monitoring: Stops showing an object in segment N of the first / second / third display.**
Unpins and clears that segment.

**Shows the navigator object in segment N.** Pins the current navigator object to a segment
numbered across the whole display. You can't pin an object to the segment that follows the
focus.

**Stops showing an object in segment N.** Unpins and clears that segment. A pin in a place
gives its room back to the others in the place.

**Monitoring: Opens a dialog to pin the navigator object to a segment, or release a pin.** Pins
to one of your segments or to a place that makes room for the pin, and resizes, moves, releases
or sets aside what is pinned. Not assigned to a key by default.

**Monitoring: Sets the pinned objects aside for now, or shows them again.** Each display
becomes one segment until you press it again, when the pins come back as they were. Not
assigned to a key by default.

**A routing key in a pinned object goes there,** as clicking it would, even when it is in
another application. Its window comes forward, and the click is made at the text or item you
pressed, which in most applications also puts the cursor there. The click is made only when
BrlMultiline can confirm it would land on that text or item. If it would land on something
else, because the window is covered, the item is scrolled out of view, or another control is
there, or if the text cannot say where it is on the screen, the object is focused instead and its
cursor put where you pressed. The same goes for the parts of the display
an application arranges, such as the Outlook reading pane beside its message list.

### Moving through a pinned document

A pinned web page or message, including the Outlook reading pane beside its message list, can be
moved through by headings, links and the rest, as browse mode's quick navigation keys do, from the
display it is on. The pin moves and nothing else does: the focus, the cursor and your other
displays stay where they were. What is found is put at the top of the pin and spoken as NVDA
speaks it.

**Pinned document: Moves to the next heading**, and to the previous one, and the same for links,
tables, lists, list items, graphics, form fields, landmarks and block quotes. No keys by default
except in the Monarch's pinned document layer; see [Layered keys](#layered-keys).

**Pinned document: Moves quick navigation to the next pinned document on this display.** With more
than one pinned document on a display, chooses which one the keys move, and says its name.
Otherwise the keys move the one you last panned or pressed a routing key in on that display, or
the first one there.

A pinned list of messages, such as a chat, has nothing to move through this way, and says "Not
supported in this document".

### Reading as a flow

**Toggle reading the whole display as one flowing document.** Turns the flow on or off, and saves
the choice in the current profile. It is the same switch as the one in settings.

**Flow: Toggles showing every line on one row, unwrapped, and panning across it.** Turns
unwrapped lines on or off for now, without changing the setting. No key by default.

**Flow: Pans unwrapped lines right by the width of the display** and **Flow: Pans unwrapped lines
left by the width of the display.** Move every line across together without moving the caret, and
say which column is now at the left. On the Monarch, these are the zoom keys while lines are
unwrapped; see [Layered keys](#layered-keys).

### Tables

These act on the table your cursor is in. See [Tables in a flow](#tables-in-a-flow) for details.

**Table: Toggle table columns on or off.** Lays the table out in columns on the display, or
stops.

**Table: Next columns** and **Table: Previous columns.** Move across a table too wide to show at
once, without moving the cursor.

**Table: Show/Hide the current column.** Hides the column your cursor is in, or shows it again.

**Table: Changes how the column you are in is trimmed when it does not fit.** Cycles that column
between wrapped, cut keeping the start, and cut keeping the end.

**Table: Open table layout designer for the current table.** Opens the dialog where each column
can be named, sized, trimmed, and hidden.

**Table: Undo custom table layout.** Restores the table's original layout, without changing
what was saved for it.

**Table: Save table layout.** Saves this arrangement for this table, so it is laid out the same
way the next time you are in it.

**Table: Delete saved table layout.** Deletes the saved layout for this table.

**Table: Manage saved table layouts.** Lists every saved layout, to rename, delete, point at the
table you are in, or change how strictly its address matches.

**Table: Toggle showing the table's rows on one line.** See
[A table's rows on one line](#a-tables-rows-on-one-line).

**Table: Toggles whether the headers of the table at the cursor are spoken.** See
[Not speaking a table's headers](#not-speaking-a-tables-headers).

**Table: Saves whether the headers of the table at the cursor are spoken.** See
[Not speaking a table's headers](#not-speaking-a-tables-headers).

### Drawings and charts

These need a display that can raise pins one at a time, and they are the only commands that come
with keys already assigned. The keys are on the Monarch's keyboard and come with the add-on's
Monarch driver; you can reassign them like any other command. Everything here is also announced
in speech, so you know when something changed.

See [Drawings and charts](#drawings-and-charts) for what each command does.

Only the commands that put a drawing up have keys of their own, so the Monarch's keyboard is
free when no drawing is showing:

- **Graphics: Draw the picture here**: Space with dots 1, 4, and 7.
- **Graphics: Chart the selected cells**: Space with dots 5 and 7.
- **Graphics: Show or hide a drawing on the display**: Space with dots 7 and 8.

Commands used while a drawing is up are in the Monarch's graphics, chart, and picture layers,
which turn on by themselves with the drawing; see [Layered keys](#layered-keys). With the layer
on:

- **Graphics: Magnify the drawing**: the zoom in key, or Space with dot 8.
- **Graphics: Shrink the drawing**: the zoom out key, or Space with dot 7.
- **Graphics: Move the drawing view up, down, left and right**: the left d-pad, or Space with
  dots 1, 4, 3, or 6, each with dot 7.
- **Graphics: Move the drawing view up a whole panel** and **down a whole panel**: the left and
  right panning keys, for reading a tall drawing such as [the layout of a whole
  page](#the-layout-of-a-web-page) a panel at a time.
- **Graphics: Show or hide the braille line beside the drawing**: Space with dots 2 and 7.
- **Graphics: Zoom a chart to one pin per point**: o, on a chart.
- **Graphics: Show the next set of lines on a chart**: v, on a chart.
- **Graphics: Show the previous set of lines on a chart**: v with dot 7, on a chart.
- **Graphics: Next point on a chart**: Space with dot 4, on a chart.
- **Graphics: Previous point on a chart**: Space with dot 1, on a chart.
- **Graphics: First point on a chart**: Space with dots 1, 2, and 3, on a chart.
- **Graphics: Last point on a chart**: Space with dots 4, 5, and 6, on a chart.
- **Graphics: Unmark the point on a chart**: u, on a chart.
- **Graphics: Move the level line to the next line of a chart**: l, on a chart.
- **Graphics: Draw the picture as outlines**: o, on a picture.
- **Graphics: Draw the picture as single lines**: l, on a picture.
- **Graphics: Draw the picture by brightness**: b, on a picture.
- **Graphics: Draw the picture by brightness, reversed**: r, on a picture.
- **Graphics: Draw only the colour last touched on a picture, or all colours again**: c, on a
  picture.
- **Graphics: Change how a picture is drawn**: Space with dots 1, 4, and 8, on a picture. Cycles
  through the four styles.

These have no key:

- **Graphics: Reports the drawing on the display**: tells you what is showing, how far it is
  magnified, and where you are in it, without changing anything.
- **Graphics: Draw the picture on the clipboard**: see [Drawing a picture from the
  clipboard](#drawing-a-picture-from-the-clipboard). Assign it a key in NVDA's Input gestures
  dialog.
- **Graphics: Show the glyph catalogue**: draws every role and state shape with the braille it
  replaces beside it, for learning the shapes. See "Draw roles and states as shapes instead of
  words" in [Dividing a single display into segments](#dividing-a-single-display-into-segments).

### Overview

None of these has a key; assign them in NVDA's Input gestures dialog. See [The layout of a web
page](#the-layout-of-a-web-page).

- **Overview: Draw the layout of the part of the page on screen, or of the window**: the main
  areas of the web page on screen, drawn as labelled boxes in their places; outside a web page,
  the areas of the application window.
- **Overview: Draw the layout of the whole page**: the same for the whole page, top to bottom.
- **Overview: Show the layout of the page, or of the window, as text**: the same areas as lines of
  text in a window.
- **Overview: Show what is inside the area last pressed in a page's layout**: dot 8 on the Monarch
  while a layout is drawn.
- **Overview: Go back out to the area around, in a page's layout**: dot 7 on the Monarch while a
  layout is drawn.

### Layered keys

Experimental. A layer gives a display's keys, or the keyboard's, different commands while it is
on. For example, with a drawing up, the Monarch's left d-pad can move the drawing while the
right d-pad stays the arrow keys. The keyboard and each display have their own layers, and
turning one on doesn't affect the others. A key the layer doesn't use does what it always does,
so you can still type and read inside a layer.

- **Layered keys: Turns the layer on or off for the device it is pressed on**: Space with dots 1,
  2, 3, and 7 on the Monarch; NVDA+Control+Shift+L on the keyboard. With a drawing up, it turns on
  the chart, picture, or graphics layer, whichever fits the drawing; otherwise, the default layer.
  The default layer is one-shot: it turns off after the next key.
- **Layered keys: Chooses which layer is on for the device it is pressed on**: no key by default.
- **Layered keys: Reports which layers are on**: no key by default.
- **Layered keys: Turns every layer off**: no key by default.
- **Layered keys: Opens the layered keys dialog**: no key by default.
- **Layered keys: Turns the layer on or off for the first, second or third display**: no key by
  default. For turning on a display's layer from the keyboard.

Space with z, or Escape, turns a layer off.

The Monarch and the keyboard come with these layers:

- **Monarch, default layer.** Press the layer key, then the left d-pad: up reads the current
  line, down starts Say All, left reports the focus, right reports the window title.
- **Monarch, graphics layer.** Turns on by itself when a drawing goes up, and off when it comes
  down. The left d-pad moves the drawing, the panning keys move it up and down a whole panel, and
  the zoom keys magnify and shrink it. On a page's layout, dot 8 goes into the area last pressed
  and dot 7 back out. Space with dot
  7 and Space with dot 8 also shrink and magnify, and Space with dots 2 and 7 shows or hides the
  braille line. The right d-pad stays the arrow keys. If you turn the layer off with the layer
  key, it stays off until the drawing is taken down and put up again.
- **Monarch, chart layer.** Turns on instead of the graphics layer when the drawing is a chart,
  and includes all the graphics layer keys. Adds o to zoom to one pin per point, and v and v with
  dot 7 for the next and previous set of lines. Other letters still type.
- **Monarch, picture layer.** The same, for a picture from the screen. Adds o for outlines, l for
  single lines, b for brightness, r for brightness reversed, Space with dots 1, 4, and 8 to
  cycle through them, and c to draw only the colour last touched.
- **Monarch, table layer.** With the caret in a table on a web page, or in a table laid out in
  columns, press the layer key to turn it on. The left d-pad moves by table cell, and the zoom
  keys go to the next and previous page of columns. It stays on until you turn it off.
- **Monarch, unwrapped lines layer.** Turns on by itself while lines are shown unwrapped, and off
  when they wrap again. The zoom keys pan across the lines; every other key works as usual. If you
  turn it off with the layer key, it stays off until lines wrap again.
- **Monarch, pinned document layer.** With a pinned document on the Monarch, such as the Outlook
  reading pane, press the layer key to turn it on. Browse mode's letters move that document: h
  heading, k link, t table, l list, i list item, g graphic, f form field, d landmark and q block
  quote, and with dot 7 the previous one. s chooses the next pinned document on the Monarch. It
  stays on until you turn it off, and the d-pads, panning and routing keys work as usual. See
  [Moving through a pinned document](#moving-through-a-pinned-document).
- **Keyboard, default layer.** Press the layer key, then numpad 5 reads the current line.
- **Keyboard, graphics layer.** The numpad arrows move the Monarch's drawing, numpad plus and
  minus magnify and shrink it, and numpad 5 reads the current line. Turn it on with the layer key.
  It doesn't turn on by itself, so the numpad stays the review cursor unless you change that in
  Properties.
- **Keyboard, Simulated display layer.** The keys of the first simulated display, for trying the
  add-on without a braille display. Up and down arrow pan back and forward. Left and right arrow
  are the Monarch's zoom keys: they turn a table's pages, magnify a drawing, or pan unwrapped
  lines, as the zoom keys do in the layer that is on. g draws the navigator object as a picture,
  Shift+g takes the drawing off, and c copies what the displays show. Turn it on with the layer
  key; it stays on until you turn it off, and while it is on the arrow keys don't move the caret.
  A simulated display also comes with the Monarch's layers.

Other displays start with an empty default layer.

Once you save a device's layers in the dialog, your saved layers replace the ones it came with,
as a whole. A later version of the add-on that improves the built-in layers won't change what you
changed. The exception is keys the add-on moved: when the graphics keys were moved out of the
global commands on September 15, 2026, layers saved before then were given the chart and picture
layers and the graphics layer's new key combinations, once, unless you already had your own
layer for that kind of drawing or had used that key for something else. Layers saved before
unwrapped lines existed are given the unwrapped lines layer the same way, and keyboard layers
saved before the Simulated display layer existed are given that layer and its keys. If you
remove one of
these and save, it stays removed. Use "Reset to factory defaults" in the dialog to restore
everything the add-on includes, which also removes your own changes for that device.

#### The layered keys dialog

Open it from NVDA menu, Preferences, BrlMultiline layered keys; from the Layered keys button in
the BrlMultiline settings panel; or with its command. It works like NVDA's Input Gestures
dialog: a filter, a tree of categories and commands with the keys under each, and Add, Change,
and Remove buttons. Above the tree, choose the device and the layer to edit. Changes are saved in
the configuration profile in use when you press OK.

A profile changes only the keys you change in it, as it does any other NVDA setting. With an
application's profile in force, a key is looked for first in that profile's layer, then in the
normal configuration's layer of the same name, and then left to NVDA. So a key you add in the
normal configuration later works in every profile that hasn't changed that key, and the dialog,
opened in a profile, says so above the tree. A key you remove in a profile goes to NVDA there,
and Does nothing in this layer still blocks it. Layers saved in a profile by an earlier version
were a whole copy of every layer; they are now read as only the keys and layers they add or
change, and everything else comes from the normal configuration.

- **Add** waits for a key on the device being edited. A key on a different display is refused
  with a message, and Escape on the keyboard stops waiting.
- If a key already does something else in the layer, you are asked before it is moved.
- The key that turns layers on and off, and a layer's exit keys, can't be assigned to a command.
- When you assign a keyboard key to a BrlMultiline command or a braille command, you are asked
  which display it acts on, so a numpad key can move the Monarch's drawing.
- **Does nothing in this layer**, under BrlMultiline, blocks a key while the layer is on.
- **New layer**, **Rename**, **Delete layer**, and **Properties** manage the layers. Properties
  sets what the layer is for, whether it turns on by itself when that thing appears (drawings
  only), whether it stays on or is one-shot, its exit keys, and which layer it gets keys from.
  Keys that come from another layer are listed under their commands as "from Graphics layer";
  Remove on one of them makes it do nothing in this layer, without removing it from the other.
- **Only show commands with keys in this layer** turns the tree into a list of what the layer
  does.
- **Clear this layer** removes its keys. **Reset to factory defaults** restores the layers the
  device came with.
- Commands are gathered from where you were when you opened the dialog, the same way Input
  Gestures does it, so open it from a web page to assign browse mode commands. A key for a
  command that isn't available from there is listed under "Unavailable from here," so you can
  still remove it.

### Terminals

These work in Windows Terminal, the Windows console and PuTTY, and nowhere else.

**Terminal: Open the terminal's text in browse mode, where it does not move as output arrives.**
NVDA+Alt+B. Opens a copy of everything the terminal holds, as it was when you pressed the key, in
a browse mode window. Output that arrives afterwards does not move it, so you can read, search
with NVDA's find, and read it as a flow at your own pace. Press Control+End to go to the latest
output, and Escape to close it. In Windows Terminal and newer consoles the copy includes the
scrollback; in PuTTY and older consoles only what is on the screen can be read, and the window's
title says "Terminal screen".

The add-on notes where each command's output starts when you press Enter, so the next commands
can take you there. They move the review cursor, say the line, and put it at the top of the
flow, as a heading does in a document. Commands run before NVDA was watching, such as in a
terminal that was already open, are found by their PowerShell, cmd or bash prompt. An Enter
anywhere else that prints something, such as answering a question, still counts as the latest
output.

Other prompts, such as zsh, fish or Python's `>>>`, are learned once you have run two commands at
them: from then on they count as commands, including the ones you ran before, and the history
above is searched for them too. A prompt is learned for the terminal you ran the commands in, and
lasts until NVDA restarts.

In a chat program such as Claude Code, which shows your message again above its input box, each
message you send is a turn. Turns count as commands: previous and next command move between your
messages, and in the copy each one is a heading.

**Terminal: Moves the review cursor to where the latest output starts.** NVDA+Alt+O. Pressed
twice, goes to the line you pressed Enter on. If the output has not arrived yet it says "Still
waiting for output"; if the command printed nothing, "No output"; and if the place cannot be
found, such as after a menu was redrawn or the output scrolled out of the terminal, "Output not
found", and the review cursor stays where it is.

**Terminal: Moves the review cursor to the previous command's line / next command's line.**
NVDA+Alt+Page Up and NVDA+Alt+Page Down, from wherever the review cursor is.

**Terminal: From a command's line, moves the review cursor to where its output starts.**
NVDA+Alt+Shift+O, on a command's line, such as after moving there with Page Up.

In the copy NVDA+Alt+B opens, each command's line is a heading, so H and Shift+H move between
commands. A command whose Enter NVDA watched is a level 2 heading; one found only by its prompt,
such as in a terminal that was already open, is level 3. So 2 and Shift+2 move between only the
commands NVDA watched.

**Terminal: Open the latest output alone in browse mode.** NVDA+Alt+Shift+B. Opens just the
latest output, under a heading with the line you pressed Enter on, without the prompt after it or
a program's input box and status line. It says the same as NVDA+Alt+O where there is nothing to
open.

### Diagnostics

**Debug: Reports what the flow on the display has cost, and copies the detail.** Says how long the
slowest part of reading took, and how often the flow ran out of time and showed less than the
display could hold, and writes the details to the log. If a page feels slow, or you notice the
marker meaning "there is more not yet read," press this and send the log with your report.

**Debug: Copies what a flowed reading of this object would show to the clipboard.** Reads the
navigator object as a flow and copies the result to the clipboard, without moving anything or
changing the display. Useful for reporting how the flow presented something.

**Debug: Copies what the focus's application would arrange the display as to the clipboard.**
Asks the focus's application how it would arrange the display here, and copies the answer: which
rows are free, what it was offered, and where each part of its layout would go, or why the
layout was refused. It changes nothing on the display, and it works even where applications are
not allowed to arrange the display, so an add-on author can check a layout first.

## Notes and limitations

The number of segments is limited to 8, the default row count of a Monarch.

Cursor routing keys work per segment: pressing a routing key over a segment routes within that
segment's own content.

Only the segment that follows the focus shows a cursor, because NVDA tracks a single cursor
position.

A single-row display can't be made to act like a multi-row one. Telling NVDA that a Focus 80 has
two rows of 40 makes NVDA write only the first row and leave the rest blank, because it shapes
its output to the hardware's physical row count. Splitting a single row into side-by-side
segments, as this add-on does, is a different arrangement that does work.

## For add-on developers: making your application's content flow

The flow already knows how to read web pages, documents, editors, lists, menus, and tree views.
Some applications present content in a way it can't figure out on its own. A chat history is the
common case: the messages look like a list to a person, but the accessibility tree doesn't
connect them the way a list is connected.

An NVDA app module can tell BrlMultiline how to read such content by setting a few attributes on
an overlay class. There is nothing to import and nothing to register. BrlMultiline looks for these
names on the objects it reads; nothing in NVDA reads them. So your app module works exactly the
same whether BrlMultiline is installed, disabled, or an older version that doesn't know about
them.

### The attributes

On the class for each item (for example, one message):

1. `brlMultilineFlowRun = True`. Declares that this object is one item in a run that can be read
   as a flow. This is the only required attribute.
2. `brlMultilineFlowNext(self)`. Optional. Returns the next item in the run, or `None` at the end.
3. `brlMultilineFlowPrevious(self)`. Optional. Returns the previous item, or `None` at the start.
4. `brlMultilineFlowAdmits(self, other)`. Optional and rarely needed. Returns whether `other`
   belongs to the same run. By default, any object that also has `brlMultilineFlowRun` belongs.
   Only supply this if two different runs can sit next to each other.

If you don't supply `brlMultilineFlowNext` and `brlMultilineFlowPrevious`, BrlMultiline assumes
the items are siblings and steps with `next` and `previous`. If a step lands on something outside
the run, or your method raises an exception, the run simply ends there. You may get a shorter run
than expected, but never the wrong content.

On the class for the container that holds the run (for example, the message list), which is
needed for pinning:

1. `brlMultilineFlowRunContainer = True`. Declares that the run is somewhere inside this object.
   When a user pins the container, BrlMultiline reads the run instead of just the container.
2. `brlMultilineFlowRunStart(self)`. Returns the item to start reading at, or `None`. Recommended.
   Without it, BrlMultiline searches inside the container, within a limit, and starts at the first
   item it finds. That is right for a list, but for a chat you probably want the newest message.

When the user is already on an item in the run, reading starts there, no matter what
`brlMultilineFlowRunStart` returns. The container's answer is only used when nothing else says
where to start, such as when the user pins the list from somewhere else.

### Example: Microsoft Teams

The [Microsoft Teams add-on](https://github.com/travisroth/ms-teams) is a working example. In
Teams' chat history, each message has the role GROUPING and sits in its own wrapper element, next
to a timestamp and an unnamed element. No two messages are siblings, so stepping with `next`
doesn't reach the next message, and NVDA's `simpleNext` leaves the history entirely and lands on
the compose box. Only the app module knows how to get from one message to the next.

Here is a simplified version of what it adds. The helper functions `_isMessageObject`,
`_isMessageListObject`, and `_findMessageWithin` identify messages and the message list by their
DOM ids, and look a few levels down inside a wrapper for the message it holds. See
`addon/appModules/ms-teams.py` in that repository for the full code.

```python
import appModuleHandler
import controlTypes
from NVDAObjects import NVDAObject

# Keep each step cheap: these run while the user is panning.
_SIBLING_LIMIT = 12
_DESCENT_DEPTH = 3


class TeamsMessage(NVDAObject):
	"""One message in the chat history."""

	role = controlTypes.Role.LISTITEM

	# Declare that messages form a run BrlMultiline can flow across.
	brlMultilineFlowRun = True

	def _flowStep(self, forward: bool):
		# Messages are not siblings: climb to this message's wrapper, move to the
		# next or previous wrapper, and look inside it for a message. Skip wrappers
		# that hold no message, up to a limit.
		wrapper = self.parent
		for _ in range(_SIBLING_LIMIT):
			if wrapper is None:
				return None
			wrapper = wrapper.next if forward else wrapper.previous
			message = _findMessageWithin(wrapper, _DESCENT_DEPTH)
			if message is not None and message != self:
				return message
		return None

	def brlMultilineFlowNext(self):
		return self._flowStep(forward=True)

	def brlMultilineFlowPrevious(self):
		return self._flowStep(forward=False)


class TeamsMessageList(NVDAObject):
	"""The container holding the whole chat history."""

	# Declare that a run is inside, so the list can be pinned.
	brlMultilineFlowRunContainer = True

	def brlMultilineFlowRunStart(self):
		# Start at the newest message: walk back from the last wrapper.
		wrapper = self.lastChild
		for _ in range(_SIBLING_LIMIT):
			if wrapper is None:
				return None
			message = _findMessageWithin(wrapper, _DESCENT_DEPTH)
			if message is not None:
				return message
			wrapper = wrapper.previous
		return None


class AppModule(appModuleHandler.AppModule):
	def chooseNVDAObjectOverlayClasses(self, obj, clsList):
		if _isMessageObject(obj):
			clsList.insert(0, TeamsMessage)
		elif _isMessageListObject(obj):
			clsList.insert(0, TeamsMessageList)
```

The real add-on also wraps each property access in `try` and `except`, since a COM call into
Teams can fail at any time, and logs the failure instead of letting it escape.

### Tips

- Derive your overlay classes from `NVDAObject`, or from another NVDA class. NVDA only turns
  `_get_` methods into properties on classes built on its own base, and an overlay class with no
  NVDA base is silently ignored.
- Keep each step fast and bounded. `brlMultilineFlowNext` and `brlMultilineFlowPrevious` are
  called while the user pans, so they should never scan the whole document. Set a limit on how
  many siblings and how many levels deep you search, as the Teams example does.
- Never move the focus, change the selection, or otherwise change the application's state in
  these methods. BrlMultiline calls them just to read.
- Give items a sensible role and name. The flow shows each item the way NVDA would show it in
  braille, so an item with the right role and a good name reads well. In Teams, changing messages
  from GROUPING to LISTITEM also removed the role text NVDA put in front of every message.
- Content that is still being added to, such as a chat, is handled for you. When the user is at
  the end of a pinned run, BrlMultiline asks for the next item again as time passes, so new
  messages appear without any event from your code.
- To see what BrlMultiline makes of your objects, move the navigator object to one and use
  "Debug: Copies what a flowed reading of this object would show to the clipboard."

### Arranging the display around the focus

The reader has to allow this, with "Let applications arrange this display" in the BrlMultiline
settings. Use the debug command "Copies what the focus's application would arrange the display
as" to see what your app module offers, whether or not it is allowed. The design is in
`docs/design/app-layouts-plan.md`.

An app module may offer a layout for where the focus is, so that related things are read
together: a chat's messages above its compose box, or a message list beside its reading pane. As
with the flow attributes, there is nothing to import. Give the app module a method named
`brlMultilineLayout`. An overlay class may have it instead, for one kind of object in any
application; the focus is asked before its app module.

```python
def brlMultilineLayout(self, focus, area):
	if not _inChat(focus):
		return None
	return {
		"name": "chat",
		"segments": [
			{"show": self._findMessageList},
			{"size": 1, "show": "focus"},
		],
	}
```

1. `focus` is the object with the focus. Return `None` where you have no layout.
2. `area` has `rows` and `columns`: the free run of the display the focus is in, holding no
   pinned object. With more than one row, segments run top to bottom and sizes are rows. With one row, as on a Focus
   80, segments run left to right and sizes are cells. Several displays driven as one are one
   tall display here, and `columns` is the narrowest of them. When the layout is spread across
   displays, `area.displays` also gives the `(rows, columns)` of the focus display and then of the
   display your other segments go on; otherwise it is empty. The focus segment takes the whole
   of its display, and the others share theirs, so a layout that needs to know what each part
   gets can read it there.
3. `name` identifies the layout. The same name and segment sizes for the next focus keep the
   layout where it is, with the functions of the new answer.
4. Each segment has `show`, which is `"focus"` for the segment that follows the focus, an object
   to show, or a function taking no arguments that returns the object to show, asked again each
   time the segment is refreshed. Use a function for something that is replaced, such as a
   reading pane whose document changes with each message.
5. `size` is optional on one segment, which takes what the others leave. Without one, the sizes
   must add up to the area. Exactly one segment must show the focus.
6. `"flow": True` on the focus segment reads the focus as the reader's flow does, where the
   reader has the flow on and the segment has at least two rows: a message list then shows the
   messages around the focus rather than one row of it. Otherwise the flow waits while your
   layout is up, keeping the reader's place, and the focus segment shows the focus as itself,
   which is right for a compose box. Only the focus segment may ask for it.
7. `"caretApart": True` on a focus segment that asks for the flow says another of your segments
   shows the caret's line. While the flow follows the caret, it then ends on the line above, as
   the screen does above an input line, rather than showing that line twice.
8. `"needsRows": True` on the focus segment says it is no use on one row. Spread across displays
   with the focus on a one-row display, it then takes the tallest other display and your other
   segments take the focus display. Without it, the focus segment stays on the one row, which is
   right for a message list that shows the selected message there.

How it behaves once it is up:

1. BrlMultiline asks on every focus change in your application. The same layout is kept at once.
   A different layout, or `None`, waits until the focus has stayed put for a quarter of a second,
   so passing through containers on the way somewhere does not rebuild the display.
2. Leaving the application takes the layout down at once, without asking.
3. A function given as `show` is asked again on every focus change and about once a second. A
   different object replaces what is shown and starts at its top. The same object, by `==`,
   keeps the reader's place. `None` blanks the segment. A function that raises three times in a
   row takes the layout down.
   If your application reuses one element for different content, so that `==` cannot tell them
   apart, set `brlMultilineShowKey` on the object you return to anything naming what it shows
   now, such as the selected message. A different key is a different object and starts at its
   top. The same key still has to be the same object by `==`.
4. A segment showing an object reads like a pinned one: as a flow where it has room, following a
   growing run such as a chat, and panned with the per segment commands. A routing key there goes
   to what it is on, as a click would, and so moves the focus. The reader cannot pin anything into
   your segments.
5. Your segments are read again about every 0.4 seconds, including while the reader types in
   your application. The reader's own pins in other windows wait while they type, and yours do
   not.

#### Saying that something changed

To have a change shown at once rather than on the next 0.4 second tick, call
`brlMultilineContentChanged` on BrlMultiline's global plugin when you know something arrived,
such as from the event your application sends for a new message. As with the rest, you find it
by name, so you import nothing:

```python
import globalPluginHandler


def _tellBrlMultiline(appModule):
	for plugin in globalPluginHandler.runningPlugins:
		changed = getattr(plugin, "brlMultilineContentChanged", None)
		if changed is not None:
			changed(appModule)
```

Pass your app module. It is cheap to call often: calls close together are answered once, about
50 milliseconds after the first, and a call while your layout is not up does nothing. Your
segments' functions are asked again too, so this also brings a replaced reading pane on at once.

You do not need to know where one display ends and the next begins. When several displays are
driven as one, the focus stays on the display the reader put it on, whatever order the displays
are stacked in:

1. If that display has several rows, such as a Monarch, your whole layout goes on it, and you
   are told only its rows. The other displays keep the reader's own arrangement.
2. If it has one row, such as a Focus 80, or the reader has turned on "Spread app layouts
   across combined displays", the focus segment takes that whole display, whatever size you
   gave it. Your other segments go on the tallest of the other displays, in your order, and the
   one without a size takes what is left there. If that display is a single row, your other
   segments share its cells evenly. You are told the rows of the two together.

So write your layout for the `area` you are given, and handle both shapes: one row, where sizes
are cells across, and several rows. If your layout only makes sense with several rows, return
`None` when `area.rows` is 1. A layout that cannot be used, or a method that raises, costs the
reader nothing: they keep their own arrangement, and the debug command says why.

BrlMultiline also has a `register` function for code that wants to supply a complete adapter for
controls it doesn't own. That requires importing from this add-on, which creates a load-order
dependency, so the attributes above are the recommended approach for app modules.

## Building from source

This add-on uses the NVDA add-on template, which is a `uv` project.

```bash
python -m uv sync
```

Then build, lint, and test with:

```bash
python -m uv run scons
```

```bash
python -m uv run ruff check .
```

```bash
python -m uv run python -m unittest discover -s tests
```

### Checking against a real NVDA

The unit tests run against stubs, which is fast and needs no NVDA, but can't notice when NVDA's
own API changes underneath the add-on. `tests/nvdareal.py` covers that: it starts a real NVDA
from a source checkout, imports the add-on into it the way NVDA does at runtime, and checks that
what the add-on calls is still there and still behaves as expected. It is safe to run while NVDA
is running, touches no configuration or hardware, and needs NVDA's own Python interpreter rather
than this project's:

```bash
C:/code/nvda/.venv/Scripts/python.exe tests/nvdareal.py
```

Set `BRLMULTILINE_NVDA` if the NVDA source is somewhere other than `C:\code\nvda`. Add
`--displays` to see what braille hardware NVDA can find, or `--log` to read the end of the log
NVDA writes when run from source. Read the file's docstring before relying on its results; it
explains what it does and does not prove.

Design documentation, including notes on the parts of NVDA this add-on depends on, is in
`docs/design/`.

## Development & Acknowledgments

This project was independently designed, architected, and maintained by Travis Roth, with AI assistants (such as Claude and ChatGPT) utilized for code drafting, refactoring, and documentation support.

## Copyright

Copyright (c) 2026, Travis Roth.

## License

GNU General Public License version 2.
