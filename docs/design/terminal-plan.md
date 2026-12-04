# Terminals

Plan for reading a terminal by its structure: a copy of the buffer to read as a document that
does not move, going straight to where the latest command's output starts, and moving from
command to command. Windows Terminal is the main case, since SSH, WSL, PowerShell and programs
such as Claude Code all run in it; the classic console and PuTTY get what their text allows.

Read [review-flow-plan.md](review-flow-plan.md) first, for how the flow follows the review
cursor and holds the reader's place against output, and
[app-layouts-plan.md](app-layouts-plan.md) for laying out a display for one kind of object.

Status: phase 0, the probe, run in Windows Terminal's diffing mode; "What phase 0 found" has the
results and what is still to test. Phase 1, the frozen copy, built on NVDA+Alt+B and confirmed in
Windows Terminal: it opens as quickly as NVDA's other browse mode messages. Phase 2, marks and
going to them, built and confirmed in Windows Terminal with the Monarch, then revised for a
review; "How phase 2 is built" says where it settled what the decisions left open, what the
hardware runs found, and what the review changed, and the revision is not yet tried on hardware.
Phase 3, headings in the copy and the latest output alone, built and not yet tried on hardware;
"How phase 3 is built" has the details. Phase 4, learning the reader's prompt, built and confirmed
with Python's prompt, then revised for a review; "How phase 4 is built". Phase 5, the layout, built
and not yet tried on hardware; "How phase 5 is built". "Review of the first draft" says what the
review of the plan changed.

## The problem

NVDA speaks new output as it arrives, but the reader who wants to read it again, with the review
cursor in speech or on the display, has to find where it starts. After `git log` that is
somewhere above, past an unknown number of lines; in Claude Code it is above a response that may
run to several screens, below an input box that is redrawn all the time. Review by line from the
prompt finds it eventually. Nothing finds it directly.

The flow and the review hold keep the reader's place once they have found it
(review-flow-plan.md, phase 4); they do not help them find it. Finding the place and keeping it
are different needs, and this plan is the first.

A jump to the wrong output is worse than saying the start could not be found, so every command
here either lands on a boundary it can stand behind or says it has none.

## What the terminals give us

### The objects NVDA makes

1. **Windows Terminal, NVDA's default ("diffing").** `_DiffBasedWinTerminalUIA`, an
   `EnhancedTermTypedCharSupport`, which is a `Terminal`. Its text is the whole scrollback, read
   through UIA without bounds. On every text change NVDA's monitor thread reads all of it
   (`LiveText._getText`, `POSITION_ALL`), compares it with the last copy and queues the new lines
   to `_reportNewLines`. It does that only while "Report dynamic content changes" is on, and it
   drops a change of a single character, taking it for typing. Its `event_UIA_notification`
   discards Terminal's notifications, to avoid speaking output twice.
2. **Windows Terminal with "Speak new text in Windows Terminal via" set to notifications.**
   `_NotificationsBasedWinTerminalUIA`, which is plain UIA with the terminal role and none of
   `Terminal`, `LiveText` or the diffing. NVDA speaks each notification's lines in
   `event_UIA_notification` and calls `handleUpdate`.
3. **The console in its own window (conhost), by UIA.** `WinConsoleUIA`, a `Terminal`. The newer
   API levels read the scrollback too; the older ones are bounded to the screen.
4. **The console by the legacy window path.** `WinConsole`, a `Terminal`, screen only.
5. **PuTTY.** NVDA's `putty` app module gives the window `KeyboardHandlerBasedTypedCharSupport`,
   a `Terminal`, over `DisplayModelLiveText`: the screen as drawn, through the display model,
   with an editable text info. There is no scrollback to read; what has scrolled off is gone.
   The same holds for KiTTY and others NVDA treats as PuTTY. SSH from Windows Terminal is the
   better route for anything long, and the add-on says so rather than working around it.

`reviewHold.isTerminal` accepts all of these: the `Terminal` behaviour, or the terminal role for
the second (since d5a9f3b).

In the classes built on `EnhancedTermTypedCharSupport` (items 1, 3 and 5), Enter and numpad
Enter are bound to `script_flush_queuedChars`, which clears NVDA's typed character state and
sends the key on. So an Enter there is a gesture with a script, not a key with none.

### Windows Terminal's marks, and where they go

Windows Terminal has shell integration (stable since 1.21). A shell set up for it sends the
FinalTerm sequences, OSC 133 A to D, around its prompt, the command line and the output; and the
per-profile setting `autoMarkPrompts` marks the line the reader pressed Enter on, with no shell
set up at all. From Terminal's source (`src/buffer/out/Marks.hpp`, `TextAttribute.hpp`):

1. A mark is `ScrollbarData` on a row of the text buffer: a category (prompt, error, warning,
   success) and an exit code.
2. Shell integration also tags each cell's `TextAttribute` with a `MarkKind`: prompt, command or
   output. `TextBuffer::GetMarkExtents` turns those into extents: where a prompt starts, where
   its command starts and ends, where the output ends.
3. What uses them: the marks drawn on the scrollbar, the `scrollToMark` action,
   `selectCommand` and `selectOutput`, which select a command or its output, and the Quick Fix
   menu.

None of it reaches UIA. `UiaTextRangeBase::GetAttributeValue` answers only colours, font name,
font weight, italic, strikethrough, underline and read-only; there is no attribute or annotation
for a mark, no paragraph unit, and the automation peer raises nothing about marks. Terminal's
accessibility plan (doc/terminal-a11y-2023.md, "Movement by prompt") proposes treating the
space between two prompts as a UIA paragraph, tracked under issue 11000, and it is not built.
So the feature is complete for a sighted user and was never carried to screen readers. Open
question 1 is about raising it; this plan does not wait for it.

### Windows Terminal's notifications

`TermControlAutomationPeer::NotifyNewOutput` raises `RaiseNotificationEvent(ActionCompleted,
All, text, "TerminalTextOutput")` with each piece of output as the program wrote it, sanitised.
It takes the echo of the reader's own keys off the front, and raises nothing for output that is
only whitespace. It carries no marks. Terminal raises notifications with other activity ids too
(search results, Quick Fix, previews), and NVDA's notification mode speaks them all alike; only
`TerminalTextOutput` is output. In the diffing mode the notifications still arrive and NVDA
discards them, so an overlay can hear them there without changing what NVDA speaks.

### Terminal Access for NVDA

The add-on at github.com/PratikP1/Terminal-Access-for-NVDA finds structure by matching lines
against fixed patterns: prompts (`PS C:\...>`, `user@host:path$`, `$ `, `> `), errors, stack
traces, progress bars, headings, and a separate set for AI tools whose markers ("Claude:") do not
match what Claude Code prints. Its ideas worth having here are its buffer window, the scrollback
opened in a browse mode window that cannot move while it is read, and moving between commands.
The rest (a modal command layer, profiles for thirty terminals, typing echo, tones, bookmarks,
AI explanations, tables found by spacing) is left alone.

## Decisions

1. **One overlay class for every terminal, from the global plugin.** `chooseNVDAObjectOverlayClasses`
   puts `TerminalReading` first in the class list of any object `reviewHold.isTerminal` would
   accept, judged from the class list (a class that is a `Terminal`, or whose `role` is the
   terminal role), since the object is not built yet. NVDA asks the global plugins after the app
   modules, so PuTTY's classes are already there. Not an app module: Windows Terminal, conhost
   and PuTTY are different processes, NVDA builds Windows Terminal's support from UIA rather than
   from an app module, and one class covers them all. Its scripts are bound only in terminals,
   so its keys cannot clash anywhere else.
2. **The frozen copy comes first, and is honest about what it holds.** One command opens the
   text the terminal makes available in `ui.browseableMessage`, as HTML: preformatted, every
   piece of terminal text escaped before it is placed, and NVDA's own sanitiser left on. Its
   title says whether it is the whole scrollback or only the screen, as for PuTTY and the older
   consoles. Browse mode's find, BrlMultiline's flow and quick navigation read it unchanged.
   Headings for commands are added only where a boundary is substantiated (decisions 4 to 8);
   until then the copy has none rather than guessed ones. A second command opens the latest
   command's output alone, once marks exist.
3. **An Enter is a candidate, recognised by the key, not by its script.** A keyboard gesture
   whose key is Enter or numpad Enter without modifiers, in a focused terminal, whose script is
   NVDA's `script_flush_queuedChars` or none, is a submission. A reader who has bound Enter to
   another command there is respected: that gesture is not one. A braille keyboard's Enter is the
   braille gesture and then the keyboard Enter NVDA emulates for it; only the keyboard gesture
   counts, so one submission makes one candidate. `reviewHold.decideExecuteGesture` already sees
   every gesture, and does this too, in one decider.
4. **Nothing is read from the terminal while a key is on its way.** The decider runs inside the
   keyboard hook, before the key is delivered. So it only notes the candidate, with a reference
   to the caret position the overlay last saw, which it keeps from caret events without reading
   any text. What decision 5 compares with is a copy of the lines around the caret, the screen's
   worth, read off the hook once the caret has been still for a moment, not on every keystroke.
   Phase 0 measures what that costs.
5. **What an Enter did is read from what changed, not from what is below the caret.** A program
   with a status line or an input box, such as Claude Code, has text below the caret all the
   time, and so does a menu; text below the caret says nothing by itself. So once the output
   settles, the lines around the caret are compared with the copy of decision 4, and the change
   is one of these:
   1. **Written after the line the caret was on**, which is unchanged, and the buffer grew: a
      command at a shell prompt. The output starts on the line after it, since that line was
      the end of what was typed, wrapped or not.
   2. **Inserted above the caret's region**, the region itself redrawn, and the buffer grew: a
      program with an input box, as Claude Code is. Its lines go in above the box, so the output
      starts at the first line inserted, which is where the reader's message is shown again.
   3. **Changed in place**, and the buffer did not grow: a menu or a form redrawn. No mark is
      made.
   4. **Only below the caret**: the lines that were below the caret at the Enter are a footer,
      a status line or the bottom of an input box. A change confined to them is never output,
      and they are left out when the boundary is found, so a status line that counts tokens or
      spins does not look like a menu, and is never where a jump lands.

   The result, or the reason there is none, is one of three states the commands report:
   1. **No output**: nothing was written but a fresh prompt.
   2. **Still waiting**: nothing has changed yet outside the footer.
   3. **Not found**: the change was a redraw (3 above), or the anchor cannot be found again. The
      command says so, and goes nowhere.

   Output events are clues to when the output settles, never the boundary. In the diffing mode,
   the discarded `TerminalTextOutput` notifications and `_reportNewLines` (which "Report dynamic
   content changes" can silence) are both heard; in notification mode, `event_UIA_notification`
   is.
6. **A full screen program makes no marks.** vim, less, htop, fzf and full screen menus switch to
   the terminal's alternate screen, which has no scrollback. In Windows Terminal its text should
   shrink to about a screen's worth while it is there; while it has, an Enter is not a
   candidate. Phase 0 confirms that this can be seen through UIA. A status line in such a program
   therefore never needs decision 5 at all.
7. **A mark is validated when it is used, and one bad mark costs only itself.** A mark is kept
   per terminal pane (the UIA element of the tab or pane, not the window handle, which tabs and
   panes share), with a sequence number, the anchor line's text, the lines either side of it, and
   a range where the terminal's ranges survive (phase 0). Going to it finds the anchor again: by
   its range if that still holds the same text, else by its text and neighbours, searching from
   where the newer mark was found. A mark found more than once, or not at all, is skipped and the
   reader told; the others stay. A progress line overwritten in place, a pager that came and went
   or an identical command run twice therefore spoil only the mark they touch. Marks are held in
   memory, at most a hundred per pane, and never saved.
8. **Marks are of two kinds, and prompts are recognised to tell them apart.** A prompt shape is
   one this session has seen, learned from the caret's line before the first key at a fresh
   prompt with any path in it generalised, or one of a short built-in set: PowerShell's
   `PS <path>> `, cmd's `<drive>:\<path>>`, bash's `<user>@<host>:<path>$ `. Claude Code's
   markers join the set only once phase 0 shows what its lines look like in the buffer.
   1. **A command mark** is made where the line the Enter was pressed on starts with a prompt
      shape. Command marks and turn marks are moved between by previous and next command, and
      become headings in the frozen copy.
   2. **A turn mark** is made where decision 5 finds output inserted above the caret's region and
      that output shows the message the reader sent: what was on the input line when Enter was
      pressed, after the part the emptied input line still shows, ends one of the lines inserted. A
      chat program does this; a menu or a list drawn above the input box does not, and makes an
      input mark. It is placed on the inserted lines' first line with text, the reader's message,
      so the heading and the line moved to say something. It is told by the layout and the
      message, not by any one program's text, so any chat program laid out that way makes them
      (open question 7).
   3. **An input mark** is made for any other Enter that decision 5 finds wrote output, such as
      answering `npm init`'s next question or choosing from a menu that prints its result. It is
      used only by "go to the start of the latest output", so the reader can still find what a
      choice printed, and it never adds an entry to the list of commands: its line, "y" or "2",
      says nothing as a heading.

   Prompt shapes also find the commands run before the add-on listened, as boundaries weaker
   than marks; the frozen copy's headings say which they are.
9. **Going to a mark is a structural jump, said and shown as one.** The command moves the review
   cursor with `api.setReviewPosition`, which by itself neither speaks nor places the line. So it
   also speaks the destination line once, as NVDA's own `review_currentLine` does, and notes a
   structural jump for the band, as `flowQuickNav.note` does for `h`, so `followCursor(ground=True)`
   puts the line at the top of the band even when it was already showing lower down. Ordinary line
   review is unchanged. Under an automatic tether braille tethers to review; under a manual focus
   tether braille stays where it is and only speech moves. The review hold then keeps the place in
   braille, since it holds only a terminal the band is showing; holding speech review against
   output is not part of this plan (open question 5).
10. **Speech and braille alike.** Every command works with speech alone and with no display.
11. **The layout is an app layout, offered by the global plugin for terminals.** The layout host
    asks the focused object's app module for `brlMultilineLayout`, so an overlay class alone
    offers nothing. The host is extended to ask the focus object as well, which `TerminalReading`
    answers. In the layout the band reads the terminal and the bottom row shows the caret's line,
    the input, not the last line of output: they differ while output streams and in a full screen
    program, and the input is what the row is for. While the review hold is on and output has
    arrived below the reader, a cell at the end of that row says so.

## Privacy and responsiveness

Terminal text holds private commands, remote output and credentials, and the reader may not have
chosen to keep any of it.

1. The probe logs event kinds, times, lengths and whether an anchor matched, never the text, by
   default. A switch logs text for a run made with synthetic content only.
2. Marks keep the few lines they need, in memory, bounded, and go with the pane.
3. Nothing reconstructs what was typed from keystrokes. The anchor is read from the terminal's
   own text, which already shows it, and typing that is protected is never read.
4. Terminal text placed in HTML is escaped, and NVDA's sanitiser is not turned off.
5. Nothing heavy happens on an Enter or a keystroke: decision 4. Reading and searching the buffer
   happen when the reader asks for a mark or a copy, where a short pause is acceptable. Phase 0
   measures typing latency during a burst of output as well as the time to read 9,000 lines.

## What is not done

1. Sections inside an output, such as errors, stack traces, or Claude Code's tool calls. Patterns
   for these are guesses until phase 0, and a wrong section is worse than none.
2. Tables found by spacing, as in `docker ps`.
3. Anything for the VS Code terminal, which has its own accessible buffer and command navigation
   through shell integration.

## Commands

Names are provisional; gestures are decided when they are built, with Monarch bindings in the
layered keys.

1. Open the terminal's text in browse mode: NVDA+Alt+B.
2. Open the latest command's output in browse mode: NVDA+Alt+Shift+B.
3. Go to the start of the latest output. Pressed again, that command's prompt line.
4. Previous command, next command: the review cursor to that command's prompt line.
5. Go to the start of this command's output, from a prompt line.

## Where each piece goes

1. `terminalReading.py`, new: the `TerminalReading` overlay class, its scripts, the caret position
   it keeps, and its hooks on `_reportNewLines` and `event_UIA_notification`, each passing on to
   NVDA's own so nothing NVDA speaks changes.
2. `terminalMarks.py`, new, NVDA free and unit tested: a pane's marks of both kinds, the
   comparison and the three states of decision 5, finding an anchor in a buffer's lines,
   learning prompts, and the built-in shapes. Duplicate, missing and rewritten lines, a footer
   that changes, and a menu redrawn in place are its tests.
3. `terminalCopy.py`, new: the frozen copy's HTML, built from lines and marks, NVDA free.
4. `reviewHold.decideExecuteGesture`: telling `terminalMarks` about a submission and about the
   first key at a fresh prompt.
5. `flowQuickNav`, or a sibling, for the structural jump of decision 9.
6. `__init__.py`: `chooseNVDAObjectOverlayClasses`. `appLayoutHost`: asking the focus object for
   a layout, for decision 11.

## Order of work

1. **Phase 0, a probe**, as `spikes/terminalProbe.py`, under the rules of "Privacy and
   responsiveness". It traces:
   1. A physical Enter, a numpad Enter and the Monarch's braille Enter, through the decider to the
      key delivered: one submission, one candidate, one Enter delivered, with a custom binding of
      Enter respected.
   2. What the caret's line holds at an Enter, read afterwards from the kept position.
   3. What reaches `_reportNewLines`, the diffing mode's discarded notifications and the
      notification mode's handler after it, and in what pieces; for Claude Code, how much of it is
      the input box and status line being redrawn.
   4. Whether a UIA range survives the buffer filling up, a resize and a pager.
   5. Reading 9,000 lines, moving a range that far, and typing latency during a burst of output;
      and what the copy of decision 4 costs, read once the caret is still.
   6. Whether the alternate screen of decision 6 shows through UIA, as the text shrinking to a
      screen's worth or otherwise.
   7. Which of decision 5's four changes each case below produces, and where Claude Code's footer
      and input box begin and end.

   The acceptance run is small on purpose: a silent command, one that prints only `7`, two
   identical commands, and one that keeps printing while the reader reviews an earlier one. Both
   Windows Terminal modes, with "Report dynamic content changes" on and off. `git --no-pager log`
   for ordinary scrollback; a paged `git log` and Claude Code separately. Then the menus:
   PowerShell's menu completion, `git add -p`, a Claude Code choice menu, and one full screen
   program, vim, with its status line. A pass is the right destination or an honest "not found",
   with no command mark made for a menu choice, the caret not moved, nothing spoken twice, and
   no Enter swallowed.
2. **Phase 1, the frozen copy**: decision 2 and command 1, without headings.
3. **Phase 2, marks and going to them**: decisions 3 to 9, commands 3 to 5, with prompt shapes
   only as far as telling command marks from input marks. Hardware check:
   the acceptance run of phase 0, in speech and on the Monarch, with the target already showing
   halfway down the band, with no display, and under a manual focus tether.
4. **Phase 3, headings in the copy and the latest output alone**: command 2, and headings from
   marks.
5. **Phase 4, prompts before the add-on listened**: the rest of decision 8, so that history can
   be moved through, with weaker headings in the copy.
6. **Phase 5, the layout**: decision 11.

## What phase 0 found

Four runs of `spikes/terminalProbe.py` in Windows Terminal's diffing mode, with PowerShell 7
(which leaves PSReadLine off when it detects a screen reader), WSL, git and vim, and one of the
Enter keys: the keyboard's, the numpad's, and the braille Enter of the Monarch and of a Focus 40.

1. **Enter.** Each of the four reaches the decider in a terminal as a keyboard Enter or numpad
   Enter with `script_flush_queuedChars` as its script, makes one candidate and is delivered
   once. A braille Enter arrives first as the braille gesture, `script_braille_enter`, and then
   as the keyboard Enter NVDA emulates for it; only the second made a candidate. Decision 3 holds
   as written. Outside a terminal the numpad Enter's script is `script_caret_newLine`, and no
   candidate was made.
   1. An Enter pressed before any copy exists has nothing to compare with. The first copy is
      taken once the caret is still after the terminal gains focus, not at the first key.
   2. An Enter on an empty prompt wrote one line, the fresh prompt, and came out as "written
      after the anchor". Telling that from a command that printed one line is decision 5's "no
      output", which needs the line to be recognised as a prompt (decision 8).
2. **The buffer fills and circles.** At 8,919 lines Windows Terminal drops the oldest line for
   each new one, so a UIA range kept from before an Enter points at different text afterwards.
   Ranges are not kept; decision 7's "range where the terminal's ranges survive" never applies in
   a full buffer, and a mark is found by its text and neighbours alone.
3. **Finding by content is cheap and sure.** Reading all 8,919 lines takes about 10 ms, and
   finding a 61 line copy in them under 1 ms. Where the copy appears more than once, the place
   where more of it follows wins, which tells two runs of an identical command apart. Output
   longer than the buffer has pushed the copy out, and the honest answer is "not found".
4. **Rows are padded.** Each row of the text is padded with spaces to the window's width, except
   the row where the text ends. The caret's line is that row before an Enter and a padded one
   after, so lines are compared without their trailing spaces.
5. **Decision 5's comparison works for the shell.** Every shell command, from a one line echo to
   971 lines, came out as "written after the anchor" with the output on the next line, also when
   the reader typed after the copy was taken. `git log` through its pager stays in the main
   buffer (git's default `LESS=FRX`). `git add -p` prints line by line, so each answer is
   ordinary output, not a menu.
6. **The alternate screen shows.** While vim runs, the terminal's text is the screen alone, 30
   lines instead of 8,919. Inside it Enters came out as unchanged, changed in place or only below
   the caret, never as output; leaving it, the copy is not found. Decision 6 holds, and the
   line count is the signal.
7. **Leaving the alternate screen is costly in NVDA itself.** NVDA's diff reports the whole
   buffer as new text, 7,088 lines and 862,000 characters, and blocks NVDA for about 3.2
   seconds. Entering it, NVDA's selection tracking raises a COMError, heard as error sounds.
   Both are NVDA's, not the add-on's; the overlay could spare the reader the first.

Still to test, with phase 2, which is the first to rely on them: Claude Code (run 3 showed a few
lines above the prompt changing, which fits its input box, unconfirmed), the notification mode,
"Report dynamic content changes" off, a custom binding of Enter, and open questions 2, 3 and 6.

## How phase 2 is built

`terminalMarks.py` holds the comparison, the marks and the prompt shapes, NVDA free;
`terminalReading.py` watches the caret and output and runs the commands;
`reviewHold.decideExecuteGesture` passes a submitting Enter to the main thread.

1. **Keys.** NVDA+Alt+O goes to the start of the latest output, and pressed twice to the line
   Enter was pressed on. NVDA+Alt+Page Up and Page Down go to the previous and next command's
   line. NVDA+Alt+Shift+O goes from a command's line to its output. All are bound only in
   terminals, and none is used by NVDA.
2. **Each pane is timed apart, and each Enter keeps its own copy.** The copy is taken 300 ms after
   the caret last moved, and when the terminal gains focus, so the first Enter has one. The Enter
   is tied to the pane that had focus when the key was pressed, which the decider notes without
   reading any text. Its output is judged 800 ms after the last output or caret move in that
   pane, and finally 15 seconds after the Enter. Until that final judgement, a redraw or a copy
   that cannot be found keeps it waiting, since a slow command may not have printed yet; a change
   only at the caret's line and below waits even then, for output that may come. An Enter
   arriving while another waits judges that one first, on the lines as they are. A copy taken
   before the previous Enter shows that Enter's line, not this one's, so it is not used and this
   Enter is not found, rather than given the other's output. Every command judges a waiting
   Enter first.
3. **Trailing blank lines** are left out of both readings before they are compared, so a command
   that has printed nothing yet is "unchanged", not "written after".
4. **Footers and screens.** Where there was text below the caret's line, a status line or the
   bottom of an input box, a change that leaves the lines above the caret's alone is never
   output, even where the text grows: only output inserted above the caret's region counts. A full
   screen program keeps its size, so an Enter inside it never makes the text grow. Where the
   copy's top has scrolled out of text no longer than 200 lines, it is a screen scrolling, as a
   pager does, not a scrollback dropping its oldest lines for output, and no mark is made. A
   screen only partly filled that grows into its blank rows cannot be told from a fresh terminal,
   and is not handled.
5. **A mark is its context and its first line of output.** It keeps the four lines above the start
   of its output, more where fewer than two of those have text, the first line of the output where
   there is one, and no range (phase 0, item 2). It is found where both match, nearest above the
   newer mark found before it, the newest looked for from the end, so identical commands run one
   after another are each found in their place. Where more places match than there are marks that
   look the same, as where a transcript quotes the lines, those marks are not found rather than
   guessed at, as decision 7 says; a mark whose lines are gone is skipped too, and the others are
   still looked for.
6. **An Enter at an empty prompt** writes only a fresh prompt, makes no mark, and leaves the
   latest output where it was. A command that printed nothing is marked with no output, and the
   latest output command says "No output"; pressed twice it goes to the command.
7. **Prompts are the built-in shapes**, each after any number of the prefixes an
   environment or a remote session adds: conda's or a virtual environment's `(base) `, and
   PowerShell remoting's `[server]: `; phase 4 adds the shapes learned from the reader's prompt. An
   Enter in Claude Code makes a turn mark (phase 3), not a command mark, since its line has no
   prompt shape. In screen reader mode Claude Code shows the reader's messages
   as `you: ` lines and its input as `$ ` followed by a no-break space; neither is a shell prompt.
8. **Commands already in the text are found by their prompt**, brought forward from phase 4: a
   terminal open before the add-on watched it has no marks. A line with a prompt shape and a
   command after it counts where another prompt follows, so the line being typed on does not.
   These are guesses, since a quoted transcript looks the same, so they are offered only above the
   oldest mark found, where the add-on was not yet watching; below it every Enter was watched, and
   a prompt with no mark is quoted text or a command whose output was not found. Previous and next
   command move through these and the marks together; where no Enter has been marked, the latest
   output is the last of them.
9. **Output starts at its first line with text** (open question 6), looked for before the next
   command's line.
10. **The jump** is noted for the band as quick navigation's `terminalMark`, which grounds, then
    `api.setReviewPosition` and the line spoken as `review_currentLine` speaks it. Where NVDA
    refuses the move, the note is dropped, so the next ordinary move is not grounded. The commands
    speak in NVDA's speech on demand mode, as `review_currentLine` does.
11. **Moving to a line counts rows.** Windows Terminal's line unit moves by rows of the window,
    and its text puts no line end between the rows of a line that wraps, so a line's index in the
    text is not its row. Moving by characters is no better, since the text pads each row with
    spaces and the unit counts cells. The width is read from the padding, the commonest line
    width, and lines are split into rows by cells: two for a wide character such as CJK or most
    emoji, none for a combining mark, and a wide character that does not fit starts the next row.
    The move is made from whichever end of the text is nearer, and the row landed on, and the row
    above it, are checked against the text; where they differ, eight rows either side are tried.
    Where the row above never reads as expected, as where a character's width is misjudged, a row
    nearby that says the line is taken once the text before it shows it is that line. The probe's `moves`
    confirmed it in a full buffer of 8,924 lines: 62 lines wrap, the rows worked out (9,031) are
    the line unit's (9,032) less the last, and counting text lines or characters from the start
    misses every line below the first wrap, while counting rows lands on all of them, in 7 to
    20 ms.

Hardware, first run in Windows Terminal: a terminal already open had no marks, and the latest
output command said there were none (item 8); jumps failed or landed on a different prompt that
read the same (item 11). The tests had used made-up lines, as the probe keeps no text; they now
model Windows Terminal's padded and wrapped rows, and `probe.sample` saves a made-up session's
lines to test against.

Second run: jumps landed, but the reader's prompt was conda's `(base) PS C:\...>`, which no shape
matched, so no command was found by its prompt and every mark was an input mark; only the WSL
bash lines counted as commands (item 7). `test_terminalSample.py` holds the last lines of that
session, names replaced, and runs the commands and the moves on them.

Third run, with the prefixes: the latest output, previous and next command and a command's own
output all worked in that already open session, and the flow put the line each landed on at the
top of the band. Still to try: the notification mode, "Report dynamic content changes" off, a
custom binding of Enter, with no display, and under a manual focus tether.

Fourth run, Claude Code signed in, in screen reader mode, by the probe (`run-claude1.txt`, no
text kept):

1. Three of the four messages came out as "inserted above the caret's region", decision 5's case
   for a program with an input box, so they make input marks. The fourth, and the Enter that
   chose a slash command, came out as "changed in place", so they make none and the latest output
   command says "Output not found" until the next message. Whether NVDA+Alt+O lands on the
   message's `you:` line is not yet confirmed.
2. The choice menu asked for a number rather than arrows, which fits screen reader mode, and
   answering made an ordinary input mark.
3. In the slash command menu, arrowing changed what NVDA said by little or nothing. With no Enter
   pressed, Claude Code rewrote 23 to 27 lines at a time, every few seconds, which fits its
   redrawing the menu on each arrow key. Two samples of the menu, before and after two Down
   Arrows (`run-cluadeslash1.txt` and `2`), are identical to the character: fifteen commands
   listed above the `$ /` input line, no marker on any, and the caret on the input line, so NVDA,
   which follows text and the caret, has nothing to follow. Nor is it formatting: the probe's
   `colours` (`run-colours.txt`), read before and after an arrow, gave every row of the menu and
   the 15 above it the same default colours, 0C0C0C behind CCCCCC at weight 400, the whole row and
   its first character alike, and no row mixed. Claude Code's screen reader mode appears to drop
   colour altogether, and shows which item is chosen in no way UIA can see. There is nothing for
   the add-on to follow; it is Claude Code's to fix, and typing more of the command to narrow the
   list is the way around it meanwhile. That the probe reads colours where they exist is not yet
   shown.

### Review of phase 2

A review through b632e68 found that "latest output" could not yet be relied on to name the right
command. It reproduced each of these with stubs; each is now a test, and the items above say what
the code does now.

1. An Enter was tied to whatever had focus when the main thread got to it, and every pane shared
   one set of timers, so an Enter could land in the wrong pane and a second pane's Enter left the
   first waiting with no timer. Item 2.
2. A copy older than the previous Enter was reused, giving a second fast command the first one's
   output; and a slow command whose line was typed after the copy came out as a redraw and was
   given up for good before it printed. Item 2.
3. A status line added below an input box made the text grow and was taken for output. Item 4.
4. A quoted copy of a mark's lines, below the real ones, took the mark; and prompts in quoted text
   counted as commands. Items 5 and 8.
5. Rows were counted by characters, not cells, so a wrapped line of CJK above a destination made
   it unreachable. Item 11.
6. A refused jump left its grounding note for the next move, and the commands were silent in speech
   on demand. Item 10.

For the next Monarch run, in both of Windows Terminal's modes: two fast commands; switching split
panes while a command is still running; and a Claude Code status line redrawn before any reply.
The pass is the right destination or an honest "not found", never another command's output.

## How phase 3 is built

1. **Headings in the copy.** NVDA+Alt+B judges a waiting Enter first, then makes each command's
   line a heading, with the text between them preformatted as before. A command whose Enter the
   add-on watched is a level 2 heading; one found by its prompt alone, a weaker boundary, is level
   3, so browse mode's 2 moves only between watched commands and h between all of them. A chat
   turn is a level 2 heading on the reader's message, and a stop for previous and next command, as
   a command is (decision 8). Input marks make no heading: an answer to a question is reached by
   NVDA+Alt+O, not from the copy.
2. **The latest output alone.** NVDA+Alt+Shift+B opens the latest output in browse mode, titled
   "Latest output", under a level 1 heading holding the line its Enter was pressed on. Where the
   output starts by showing the reader's input again, as in Claude Code, there is no heading, since
   that line is the output's first. It says "Still waiting for output", "Output not found", "No
   commands yet" or "No output" where NVDA+Alt+O would, and opens nothing.
3. **Where output ends.** A command's output ends at the next command or mark. The newest has none
   after it, so a mark keeps how many lines its output had when it was made, and the lines that
   followed, its footer: a shell's fresh prompt, or a program's input box and status line, and
   which of them the caret was on. The output ends where that footer is first seen after those
   lines, its lines down to the caret's as they were and the caret's line with or without typing
   after it; the lines below, such as a status line, may have changed. Looking only after the
   output's own lines keeps a line of output that looks like a prompt; looking from the top takes
   the first boundary, so a later command whose Enter made no mark is not swept in. Where the footer
   is not seen, the program has put something else there, such as a question, and the output runs
   to the end, question and all. Where nothing followed, as for a command still printing when it
   was judged, a prompt line at the end past the output's own lines is left out instead. Only blank
   lines are trimmed besides. A command found by its prompt ends at the prompt after it.
   NVDA+Alt+O and NVDA+Alt+Shift+O use the same span for where output starts.

   The first hardware run kept only how many lines the footer had, and cut that many from the end.
   A Claude Code permission request, asked in place of the input line, lost its last choice and the
   line asking for a number.
4. **A pane is known by its text where its id changes.** Marks are kept by the pane's UIA runtime
   id (decision 7), which Windows Terminal may give anew when it rebuilds the pane's automation
   object. The window handle lasts as long as the window but is shared by its tabs and panes, and
   the process by every window. So where a pane's id is new, a pane known in the same window is
   carried on under the new id only where its old element no longer answers UIA, which says the
   terminal replaced it, and its newest mark is found in this pane's text. Matching text alone is
   not enough: two live panes can show the same lines. That reads the text once, the first time the
   new id is seen. A pane's timers end with it, when it is carried on or dropped from the 20 kept,
   and each timer is forgotten once it has run. Each time a terminal gains focus, NVDA's
   log at debug level says the pane's id, whether it was known, how many marks it has and how many
   are found, and what the latest output command would say, never the text. Each terminal command
   logs the same, after what it did: the line it went to, the lines it opened, or what it said
   instead.

   Reported from hardware: after switching to another window and back, a terminal running Claude
   Code had forgotten its marks. Whether its id had changed, or Claude Code had redrawn its
   conversation so each mark was found twice and so not at all (item 5 of phase 2), is what the
   log line tells.
5. **Not yet:** the copy opening at the latest output. `ui.browseableMessage` opens at the top, and
   the reader moves with browse mode's heading keys.

For the Monarch: NVDA+Alt+B after a few commands, moving by h and 2; NVDA+Alt+Shift+B after
`git --no-pager log -3`, after a silent command, and after a Claude Code reply, where it should
hold the reader's message and the reply and none of the input box.

## How phase 4 is built

Phase 2 already finds the commands run before the add-on watched, by the built-in shapes, as
level 3 headings. Phase 4 adds the rest of decision 8: learning the reader's own prompt, so a
shell the built-in shapes miss, such as zsh, fish, a starship prompt or a REPL, gets the same.

1. **Where a prompt is learned from.** After an Enter whose output was written after its line
   (decision 5's first case) at a line no shape matches, the last line with text, once the output
   has settled, is likely the fresh prompt. Its shape is that line with each path standing for any
   path (one starting with `~`, `/` or a drive, with no spaces), and each part in brackets such as a
   git branch or an environment for any text in the same brackets, ending where the line does or at
   a space. A line with no text of its own outside those, such as a prompt that is only a path, has
   no shape: it would match the first word of almost any line. Where the shape matches the start of
   the line Enter was pressed on, that last line is taken for the fresh prompt and left out of the
   output, before the shape is learned. Only an Enter at a shell is learned from: a chat program's
   output is inserted above its input box, so its input line is never taken for a prompt.
2. **Seen twice.** The shape counts only where it also matches the start of the line Enter was
   pressed on, and is learned once that has held for two Enters in a pane. So a last line of output
   still arriving, a command typed before the output settled, or a question asked once, is not
   learned; a question asked again and again is, and its answers are then commands, as a REPL's
   are.
3. **For the pane.** A learned shape counts in the pane it was learned in, as long as its marks
   are kept, at most 20 of them, the oldest dropped first. A prompt learned in one pane therefore
   never makes headings of another pane's output. It is held in memory only, like the marks.
4. **What it changes, at once and backwards.** Learned shapes count wherever the built-in ones do:
   finding commands in the history above the oldest mark, as level 3 headings; telling an empty
   Enter from a command; and ending an output before the prompt after it. A mark made at the prompt
   before its shape was learned becomes a command, since its context's last line is the line Enter
   was pressed on. Such a mark counted the fresh prompt as output, so whether a command has output
   is judged from its lines now: a silent command says "No output", not a jump to its prompt.
5. **Not done:** a prompt over two lines, as some themes draw, is learned by its second line only,
   which is the one Enter is pressed on; the line above it reads as the last of the output before.

For the Monarch: in a shell whose prompt the built-in shapes miss, such as WSL with zsh or fish,
run two commands, then NVDA+Alt+Page Up through them and through the history above, and
NVDA+Alt+B to see the headings. Tried with Python's `>>>` in PowerShell: the prompt was learned,
and previous and next command moved through it and the PowerShell prompts around it.

### Review of phases 3 and 4

A review through 206d809 found six things, each reproduced with stubs and now a test.

1. A prompt that was only a path learned a shape that matched the first word of almost any line,
   and learned shapes counted in every pane, so another pane's output became commands. Phase 4,
   items 1 and 3.
2. Two live panes in a window showing the same lines took each other's marks. Phase 3, item 4.
3. The latest output alone took in a later command whose Enter made no mark, by finding the last
   prompt rather than the first; and a command that printed a prompt was said to have no output,
   since prompts at the end were trimmed. Phase 3, item 3.
4. A first line of output still being written when its mark was made was not found once it had
   grown. A mark's first output line now matches where the line now starts with it.
5. A menu drawn above an input box became a turn. Decision 8, the turn mark.
6. Timers outlived their panes. Phase 3, item 4.

For the next Monarch run: split panes showing similar output, a Claude Code reply that pauses
mid-line, and a shell with a custom prompt.

## How phase 5 is built

`terminalLayout.py` holds the layout and its input line; `TerminalReading.brlMultilineLayout`
offers it.

1. **Offered by the focus.** The layout host asked only the focus's app module, and Windows
   Terminal, the console and PuTTY have different ones, none of them the add-on's. It now asks
   the focus first, then its app module (`appLayout.layoutProvider`), so the overlay class offers
   the layout in every terminal. The rest of the contract is unchanged: the reader allows app
   layouts per display and per profile, off by default, and leaving the application, or moving
   to a focus in it that offers nothing, such as the tab strip, takes the layout down. The debug
   report says when the focus offered it.
2. **The layout.** The band takes every row but the last, as the focus segment asking for the
   flow, so it reads the terminal as the band does now: it follows the review cursor, and the
   review hold keeps the reader's place in it. The last row is the input line. On a display with
   fewer than three rows there is no layout: the band needs two.
3. **The input line follows the caret.** A pinned object keeps the line it first showed, which
   for a terminal is the wrong line as soon as output arrives. So the segment shows an
   `InputLine`, which is the terminal for everything but its regions, and `ObjectMonitor` takes
   an object's own regions where it has `brlMultilineRegions`, unpinned and never read as a flow.
   Its region reads the caret's line at every refresh of the layout, the pin timer's.
4. **Output below the reader.** While the review hold holds the reader's place, output arriving
   in that pane is noted, and the input line puts dots 3, 6, 7 and 8, the bottom half of a cell,
   in the row's last cell; where the line fills the row, after it and a blank. The note goes
   when the hold ends, and with the add-on.
5. **Typing keeps the hold.** Without the layout, typing ends the review hold, since the reader
   wants to see what they type. With it, what they type is on its own row, and the point of the
   split is to read output while typing, such as a path to type back in. So while the layout is
   up and the focus is the terminal held, typing keeps the hold: a key with no command, NVDA's
   editing keys (`caret_` scripts: Backspace, the arrows, Home and End), the keys a terminal
   sends on at once (Tab, Control+C), and typing on a braille keyboard. Enter ends it, so the new
   command's output is followed; so does any other command, as before, and typing in another
   pane. The first version ended the hold on typing, as everywhere else.
6. **Not done:** a full screen program (open question 4). The layout stays up, and the last row
   shows the caret's line, which in vim is the line being edited, not an input line. Standing
   down needs the alternate screen told apart from a terminal with little in it, which the text's
   length alone does not do.

For the Monarch: allow app layouts on it, then in Windows Terminal type a command and read the
output in the band while the bottom row shows what is typed; review up, let a long command print,
and feel for the mark at the end of the bottom row; and move to the tab strip and back.

## Review of phase 5

A review of 88aa34f found six things. Five are fixed and tested; the sixth was tried and taken
back.

1. **The lock screen.** NVDA's guard takes anything that is not an NVDA object as safe unless
   it has a `rootNVDAObject`, and the input line had none, so it could be read while Windows
   was locked. `InputLine.rootNVDAObject` is the terminal, which the guard checks.
2. **Another pane.** Two panes offer layouts of one name, and the host kept the first's input
   line. The input line is now a callable, and the host takes the callables of a same named
   layout of the same shape from the new answer. Input lines of one pane compare equal, so the
   reader's place is kept while the pane is.
3. **The caret.** The row did not follow typing past its width, and NVDA draws its cursor only
   in the focus segment, the band. The input line's caret cell has dots 7 and 8, so a caret move
   changes the cells and is drawn, and the monitor scrolls an object's own regions to their
   cursor, as NVDA does for the focus.
4. **Read by paragraph.** The input line inherited the reader's reading unit, and a terminal may
   be one paragraph. `InputLineRegion` always reads a line.
5. **The output mark.** A caret move counted as output; now only output does. The note is
   forgotten when the hold ends, not when the row next asks, and the mark and the blanks before
   it do not route: monitor routing asks a region's `routesAt` first.
6. **Combined displays, left as it was.** A Focus 80 holding the focus beside a Monarch puts the
   focus segment on the one row and the input line over the Monarch, so the band has no flow.
   Refusing the layout there was tried, and on the hardware it took away what the layout was
   for: with no layout, typing ends the review hold, so the reader lost their place in the
   output at every key. Placed as before, the review hold still holds the reader's place while
   they type, and the Focus 80 shows the review cursor's line. Which display should hold the
   output and which the input line in that arrangement is still open.

## After the phase 5 review, on the Monarch

1. **An identical run above the newest.** A `git status` whose output and the lines above it
   matched one still in the scrollback from before NVDA watched the pane was not found, since
   more places matched than marks. A mark now keeps `at`, the line its output started on. Lines
   are added below and dropped from the top, so it is never found below that line, which also
   keeps a quoting copy printed later from being taken for it; of the places above, the lowest
   is taken, since an identical run above it is older. Where the scrollback is full and drops a
   line for every line added, a copy printed later can come to lie above `at`; that is left.
2. **The prompt on a narrow display.** On the Monarch's 32 cells PowerShell's prompt took most
   of the input row, and keeping the caret in view scrolled it off, leaving only what was typed.
   Below `terminalLayout.NARROW_COLUMNS` cells the input line has two rows, so the layout needs
   four rows there.
3. **The prompt twice.** Outside a hold the band follows the caret, and put the prompt on its top
   row with the input line showing it again below. The layout's focus segment now says
   `caretApart`, and while the band follows the caret it ends on the row above the caret's, so
   it shows the output above the prompt, bottom to top as the screen does, and the prompt is
   shown once, on the input line. Reading at the review cursor, as in a hold, is unchanged, except
   where the review cursor is on the caret's line, as NVDA leaves it when it follows the caret.
   The band ends above the whole of the caret's line, which Windows Terminal pads to its width
   and so wraps onto several rows of a Monarch. After Enter the band is read again from the
   caret, and reading back is often refused before a band's worth of rows comes; what came is
   shown, and the rest is owed and fetched by the band's later passes, as for the rows above the
   caret while writing. The debt is the caret's: it is dropped once the caret's line is no
   longer shown apart, as when the reader reviews elsewhere, and any debt is dropped when the
   reader pans, before the pan reads anything, since paying it would put the band back at the
   caret and undo the pan. Ending above the caret is an operation of its own, since the band
   asks for it when it attaches a flow, outside any operation, and a source that starts the
   budget there leaves it active: every later operation then found it spent, refused every pan
   at once, and ran out of time on every review move. See `FlowController._endAboveTheCaret`.

4. **Padded lines.** Windows Terminal pads every line to its width, which the reader sets, with
   spaces, and the flow wrapped them onto rows of nothing: on 32 cells a blank line took several
   rows. The renderer drops the rows at the end of a block that stand for nothing but spaces,
   told by the text behind each cell, keeping the first and any row holding the cursor. See
   `flowRender.withoutBlankRowsAtTheEnd`.

## Review of the Monarch fixes

A review of 5161278 and b006d68 found five things, each now fixed and tested.

1. **The hold beside a Monarch.** With the focus on a Focus 80, the layout's focus segment is
   one row with no flow, so a review move did not start the hold, which asked only whether the
   flow band showed the terminal. It now also starts where the terminal's layout is up for the
   terminal with the focus, where the Focus 80 shows NVDA's own review line.
2. **The prompt twice with little output.** Ending the window above the caret's line left the
   rows below that line to draw it, where there was too little above to fill the band, or
   reading back fell short. `FlowWindow.stopAt` now blanks the caret's line and every row after
   it while the band ends above it, in the rows themselves, so routing and the text behind the
   rows agree with what is drawn. Anything else that places the band releases it: a pan, a step,
   following the caret where its line is not apart, entering afresh.
3. **Padding trimmed everywhere.** The trimming ran for every block, and a row whose spaces
   carried selection dots was dropped. It is now asked for by the renderer of a terminal's flow
   (`FlowRenderer.trimsPadding`, from `flowBuild` by `reviewHold.isTerminal`), and a row holding
   part of the selection is kept.
4. **Marks after the scrollback rolls over.** With lines dropped from the top, a later copy can
   lie above `Mark.at`, and the lowest place was taken. A place exactly at `at`, less the lines a
   newer mark shows were dropped, is still taken, even with identical runs above. Otherwise,
   with several places, none is: output not found rather than the wrong output.
5. **Notifications that are not output.** Every UIA notification set the output-below mark. Only
   Windows Terminal's `TerminalTextOutput` notifications now do; the others still let a waiting
   Enter settle, and NVDA's own handling of them is unchanged.

## The layout with the focus on a Focus 80

Found on the Monarch and Focus 80 together, with the focus on the Focus 80. Whatever the reader's
spreading setting, the band took the Focus 80 as one row of NVDA's own review line and the input
line went on the Monarch. Three changes, each tested:

1. **Kept means on the Focus 80 alone.** With spreading off, the layout stays on the focus display
   even when it is one row, and the terminal's layout, which needs rows for a band and an input
   line, is not offered there. The Monarch keeps the reader's own arrangement. See
   app-layouts-plan.md, decision 11.
2. **Spread, the band takes the Monarch.** The band says `"needsRows": True`, so spread with the
   focus on the Focus 80, the band goes on the Monarch and the input line on the Focus 80: the
   arrangement the reader liked with the focus on the Monarch.
3. **The hold in any reviewed terminal.** With the layout kept off the Monarch, neither the flow
   nor the layout shows the terminal, and the hold on the Focus 80 was wanted all the same. A
   review move in a terminal under a review tether now starts it wherever the terminal is shown,
   so a single-line display has it too. NVDA's command to change the tether is how a reader on
   such a display chooses it.
4. **Typing under a review tether set by hand.** Tried on the Focus 80 with the layout kept: the
   hold started, and the first letter typed ended it, since typing kept it only where the
   layout shows the input line apart. With braille tethered to review as the reader's setting,
   not NVDA's automatic tether, typing now keeps it too and Enter ends it. Under the automatic
   tether, typing still gives the display back, as NVDA does.
5. **Turning spreading over with nothing up.** Kept on the Focus 80, the terminal offers no
   layout, and the command only placed a layout already up, so spreading showed nothing until
   the focus moved. `placeAgain` now asks the focus afresh when nothing is up, and a rebuild
   that changes spreading or the focus display does the same.
6. **Messages on the display holding the focus.** Spread with the focus on the Focus 80, the
   band is the focus segment and is on the Monarch, so flash messages following the focus went
   there. The reader put the focus on the Focus 80, so with messages following the focus they
   now go to the reader's focus rectangle wherever a layout has put the focus segment on
   another display (`_messageRect`, by `devices.isOnSameDisplay`).
7. **The flow on the Monarch from the start.** Spread with the focus on the Focus 80, the band on
   the Monarch showed one line until the focus had been on the Monarch once. The flow band is
   claimed on the display holding the focus, and a one row display refuses it, so no flow was
   running when the layout came to host it. `FlowBand.start` now claims the rows of the layout's
   flow segment where the focus display has too few, and the band moves back, and is refused,
   when the layout goes.

## Review of dc77b39

A review of the Focus 80 changes found four things, each now fixed and tested.

1. **The input line sized before the trade.** Told the narrowest columns of the two displays, the
   terminal planned two Monarch rows for its input line, 64 cells, and placement gave it the
   Focus 80's 80, so the output-below mark fell at cell 64. And told nine rows of 32, it refused
   two free Monarch rows, which hold the band beside the Focus 80 holding the input line.
   `DisplayArea.displays` now gives a split layout each display's rows and cells, the terminal
   plans by them (see app-layouts-plan.md, decision 12), and the input line's mark is placed by
   the segment it is drawn in (`InputLineRegion.cells`), which the monitor names before the
   region's first update.
2. **Other comparisons of a closed tab's ids.** `FlowWindow.isVisible` and the line focus mark
   still compared ids directly, and raised on a stale row. They use `isSameBlock`, which now
   never raises, a cancelled call included: it is for drawing and for yes or no questions about
   the window. Reading and moving compare directly, so a cancelled call stops them.
3. **The hold with braille off.** NVDA's `handleReviewMove` returns at once with braille off or
   showing speech, and the tether it leaves still reads as review, so the hold could start and
   keep NVDA's review cursor from following the caret for speech alone. `isBrailleInUse` now
   keeps it from starting and ends it.
4. **A copy rolled exactly onto the mark's line.** An exact place was taken for the mark even with
   no way to know how many lines had been dropped, so a quote that rolled exactly onto `Mark.at`
   was taken. `Mark.top` keeps the terminal's first lines: an exact place decides between several
   only where they are still its first lines, or a newer mark found shows how many were dropped.

## Review of the input line's lag

A review looked for why braille on a terminal's input line falls behind fast typing, so that a
character or two seem missing. Three findings, each now fixed and tested.

1. **The input line waited for the pin timer.** The layout's input line is an own region read
   again only at the 400 ms pin interval, and nothing asked for it sooner when the caret or the
   text changed. A caret move, a text change (Delete moves no caret) and output now each ask
   the layout host to draw it again through `contentChanged`, which waits 50 ms and coalesces
   a burst into one read (`terminalLayout.redrawInputLine`). Only where the terminal's layout is
   up and the terminal is the focus. The pin timer still reads it, as a fallback; it was not
   shortened, since it reads every pin and not only this one. A caret notice also asked UIA for
   the pane's runtime id three times, and now asks once.
2. **A quote taken for a mark that had rolled out.** After lines were dropped from the top and
   nothing measured how many, a sole match was taken as the mark, so where the output itself
   had scrolled out a later quote of it was taken, and "latest output" jumped there. A mark now
   keeps the terminal's last lines and length when made (`Mark.ending`, `Mark.size`). After an
   unmeasured drop a place is the mark's only where those last lines lie as far above their old
   place as it does above `Mark.at`, the prompt line perhaps typed on since, and only where one
   place does; otherwise the mark is not found. A quote that copies the prompt line after the
   output as well still passes, beside the real output two places do and neither is taken.
3. **Excel read a cell's formula for a row it did not show.** With rows on one line, the cell's
   header and formula were read and then thrown away for the row. `CellDetails.appendText` now
   reads them only while NVDA's own update reads it, which a row drawn in its place never does.

## Review of the maintainability work

A review of the work that split the terminal code into modules found four places where the input
line could still lag, or where queued work outlived its pane or the add-on.

1. **Delete could still wait for the pin timer.** In Windows Terminal's notification mode NVDA
   drops the terminal's `textChange` events, so an edit that leaves the caret in place reached no
   handler. `reviewHold.decideExecuteGesture` now also passes a typing or editing key, by
   `reviewHold.isTyping`, to the main thread while the terminal's layout is up, where
   `terminalLayout.redrawInputLine` asks for the line. The hook reads only the plugin's
   attributes, never UIA. Not yet confirmed on hardware in both NVDA terminal modes.
2. **The caret could be drawn one character behind.** The change scheduler reads 50 ms after the
   first event of a burst. Where the terminal moves its caret after that read, with no further
   event, nothing read again until the pin timer. `redrawInputLine` now draws the line once more
   `TRAILING_REDRAW_MS` (200 ms) after the last ask, where the terminal's layout is still up and
   the pane still the focus. The pin interval is unchanged.
3. **An Enter queued before shutdown recreated a pane and its timers.** Work the hook queues
   carries `reviewHold._generation`, which `install` and `remove` advance; `_noteSubmission` and
   `_noteTyping` drop work from an older one (`reviewHold.isCurrent`). `terminalReading.stop`
   also stops the trailing draw (`terminalLayout.stop`).
4. **A waiting command lost its timeout when its pane got a new runtime id.** `adoptPane` stopped
   the old key's timers. Each timer is now kept as a `terminalPanes.PaneTimer` with its deadline,
   and `adoptPane` starts it again under the new key for the time it had left, with the pane's new
   object.

## Open questions

1. **Ask Windows Terminal to expose its marks?** Terminal's own accessibility plan already
   proposes movement by prompt as a UIA paragraph (doc/terminal-a11y-2023.md, issue 11000). The
   concrete case to bring them is this one: a screen reader that can get the latest command's
   output range, or its prompt's, without changing the reader's selection. If Terminal adds it,
   its marks replace the ones made at an Enter there.
2. **Can `selectOutput` be used now?** It selects a command's output, and Terminal does expose its
   selection through UIA. But it has no key by default, it needs shell integration set up, and it
   changes the reader's selection. Probably not, but phase 0 can try it.
3. **Does a pane's UIA element last?** Decision 7 keys marks by it. The probe should confirm it
   stays the same while a tab is open and differs between split panes.
4. **What does the layout's bottom row show in a full screen program?** The caret's line in vim or
   less is not an input line. Probably the layout stands down while the terminal is in its
   alternate screen, if that can be told from UIA. Phase 5 leaves it up; see "How phase 5 is
   built", item 6.
5. **Should the hold work for speech alone?** The hold keeps the review cursor from being dragged
   to the caret only in a terminal the band is showing. A reader with no display reviewing output
   loses their place to "review cursor follows system caret" as before. That is a change to the
   review hold, not to this plan.
6. **Should the start of output skip blank lines?** Most commands print one first. Phase 2 lands
   on the first line that has text; the hardware check says whether that is right.
7. **Should a chat program's turns be headings and commands?** Answered yes. Decision 8 first made
   only command marks headings and stops, written before phase 0 showed what any chat program's
   lines look like, to keep out the Enters that answer a question or choose from a menu, whose
   line says nothing as a heading ("y", "2"). But an Enter whose output starts by showing the
   reader's input again above an input box (decision 5's "inserted above") is a turn in a
   conversation, in any program laid out that way, and its first line is the reader's message. So
   those are now turn marks, level 2 headings and stops for previous and next command, kept apart
   from the answers to questions, which are "written after". Turns from before the add-on watched
   are not found, since a chat program's lines have no prompt shape to find them by.

## Review of the first draft

A review of the first draft against NVDA's and Terminal's source changed six things:

1. An Enter was to be "a key with no command", but NVDA binds Enter to `script_flush_queuedChars`
   in the main target, and a braille Enter arrives as two gestures. Decision 3.
2. The first output reported after an Enter was to be the boundary, but NVDA's diff can be
   silenced or drop a lone character, Terminal drops whitespace and echo, and the next change can
   be a new prompt, a background job or a redraw. Decision 5 reads the boundary from the buffer.
3. A mark not found was to drop every older one. Decision 7 skips only that mark.
4. Moving the review cursor was taken to speak the line and put it at the top of the band. It does
   neither. Decision 9.
5. The layout was to be offered by the overlay, which the layout host does not ask. Decision 11,
   which also says what the bottom row shows.
6. Privacy and responsiveness were not requirements. Their section, and decision 4.

The review also moved the frozen copy ahead of command marks, since it helps with nothing proven
about boundaries. Menus came after: an Enter that chooses from a menu, and programs with a status
line or an input box below the caret, are decisions 5, 6 and 8.

## Sources

1. Terminal Access for NVDA: https://github.com/PratikP1/Terminal-Access-for-NVDA
2. Windows Terminal shell integration:
   https://learn.microsoft.com/en-us/windows/terminal/tutorials/shell-integration
3. Windows Terminal's marks spec, doc/specs/#11000 - Marks/Shell-Integration-Marks.md, and its
   accessibility plan, doc/terminal-a11y-2023.md, in https://github.com/microsoft/terminal
4. Windows Terminal's buffer marks and UIA: src/buffer/out/Marks.hpp,
   src/buffer/out/TextAttribute.hpp, src/types/UiaTextRangeBase.cpp and
   src/cascadia/TerminalControl/TermControlAutomationPeer.cpp in the same repository.
5. NVDA: NVDAObjects/behaviors.py, NVDAObjects/UIA/winConsoleUIA.py, NVDAObjects/UIA/__init__.py,
   appModules/putty.py, braille/input/inputHandler.py, api.py, globalCommands.py, ui.py.
