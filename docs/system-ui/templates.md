# Templates

An app's screen is one of the system UI's **templates**: the app sends the
content, the system UI draws it as the owner's design has it and owns
every key ([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
This page is the catalogue as it is on master: what each template shows,
what it takes, what it tells the app, and its keys. How an app connects,
starts and stops is in [App hosting](apps.md); the messages are in the
[UI interface](../interfaces/ui.md).

| Part | Code |
|---|---|
| The open app's screen: header, softkeys, Options, the views' menu, sheets | [`src/ui/app.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/app.c) |
| The templates | `src/ui/tpl_*.c` (Date and Time in `tpl_pick.c`), their state in [`apptpl.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/apptpl.h) |
| A List's rows kept and pulled | [`src/ui/applist.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/applist.c) |
| The demo app | [`src/commands/uidemo.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/uidemo.c) |

## The catalogue

Templates are numbered with the **catalogue level** that brought them. The
system UI gives its level in Welcome: **7** on master.

| Template | Level | Shown as | Used by | Try it |
|---|---|---|---|---|
| [List](#list) | 1 | screen | Calendar, Chess, Clock, Files, Messages, Notes, Phone, Radio, Reminders, Weather | `uidemo list` |
| [Detail](#detail) | 1 | screen | Calendar, Files, Phone, Radio, Reminders, Weather | `uidemo detail` |
| [Empty](#empty) | 1 | screen | Calendar, Chess, Clock, Files, Messages, Notes, Phone, Radio, Reminders, Weather | `uidemo empty` |
| [Busy](#busy) | 1 | screen or sheet | Files, Radio, Weather | `uidemo busy` |
| [Confirm](#confirm) | 1; its [answers](#answers-of-its-own) 7 | sheet | every app | `uidemo confirm` |
| [Conversation](#conversation) | 2 | screen | Messages | `uidemo conversation` |
| [Form](#form) | 3 | screen | Calendar, Clock, Files, Phone, Radio, Reminders, Weather | `uidemo form` |
| [Choice](#choice) | 3 | screen or sheet | Calendar, Chess, Clock, Phone, Reminders, Twofold, Weather | `uidemo choice`; as a sheet, `uidemo form` |
| [Date](#date) | 3 | sheet, over the whole screen | Calendar, Reminders | `uidemo form` (the Day row) |
| [Time](#time) | 3 | sheet, over the whole screen | Calendar, Clock, Reminders | `uidemo form` (the Time row) |
| [Number](#number) | 3 | sheet | Clock | `uidemo form` (the power row) |
| [Editor](#editor) | 4 | screen | Files, Messages, Notes, Phone | `uidemo editor`, `uidemo reader` |
| [Readout](#readout) | 4 | screen | Calculator, Phone | none: open Calculator |
| [Month](#month) | 4 | screen | Calendar | `uidemo month` |
| [Grid](#grid) | 5 | screen | Twofold | none: open Twofold |
| [Board](#board) | 7 | screen | Chess | none: open Chess |

"Used by" is what the apps' code shows today; a manifest may list more
(Messages and Phone list Busy).

**Level 6** brought blocks, not templates: a Detail's
[headline](headline-chart.md#the-headline) and its
[chart](headline-chart.md#the-chart), and the
[tag](headline-chart.md#the-headers-tag) in the header of any screen.
[Weather](../apps/weather.md) uses all three, [Chess](../apps/chess.md) the
tag; their page has pictures and a whole example. **Level 7**
brought the Board, a Confirm's [answers](#answers-of-its-own), and a
[Form](#form) of more than 12 rows.

!!! info "Why levels"
    A new template or block raises the level; a new field does not. An app
    built for a newer level than the system UI's sends a template the
    system UI cannot decode: the Show arrives with no content and is
    refused (`UNKNOWN_TEMPLATE`), so the app can fall back to an older
    one. A newer block inside a template it knows is skipped, and the app
    is not told, so an app
    [checks the level first](headline-chart.md#below-level-6). The
    Detail's [level](#a-level) and the item Update came later than the
    Grid and kept level 5.

    A Confirm's answers are new fields, not a new template, but they came
    with level 7 all the same: an older system UI skips them and asks a
    plain Confirm, which loses all the answers but one. So an app reads the
    level before it sends them.

## What every screen has

- **The header:** the app's icon (from its manifest, never chosen per
  screen) and the screen's title, up to 48 bytes, which an Update can
  change. At its right, the app's [tag](headline-chart.md#the-headers-tag)
  if it gives one, then the page: a List's and a read-only Editor's from
  two pages on, a chart's window, a Month's year. The title is cut with
  an ellipsis to the room they leave.
- **The softkeys** (F1, F2, F3, or tapped): **Options** on the left, only
  when the screen has options or views; the **primary action** in the
  middle; **Back** on the right (an Editor being typed shows Cancel). The
  primary action's label is the Show's `middle` (16 bytes), or the
  template's own (below); `middle_off` blanks it and turns it off; an
  icon of the system's set can stand in its place (`middle_icon`, Dial's
  call). An Update can change the label or turn it on and off.
- **Back** is the app's: it is sent as **Back**, and the app answers with a
  Show of the screen before, a Confirm, or Leave on its first screen.
  The system UI never pops an app's screen itself.
- **The focus:** a Show names the row or item focused by its id (0: the
  first). On a List, a Detail, a Form or a Choice, an id not among those
  given is refused.
- **Icons** are named from the system's set: the file names in
  [`src/ui/theme/icons`](https://github.com/pnut-labs/pnut-os/tree/master/src/ui/theme/icons)
  (`phone`, `calendar`, `pin`…). A name not in the set draws nothing:
  Welcome's `icon_set` says which icons the system UI knows
  ([Theme](theme.md#icons)).

!!! info "Why an app's text can show \xNN"
    An app's titles, tags, rows, items, messages, questions, hints and
    headings, and the words of its headlines, charts and Boards, are drawn
    through `describe_text()`: a character outside its list or one a font
    lacks, a control, an invisible or a direction-changing one,
    and the backslash are drawn as their bytes, `\xNN` each
    ([Fonts](fonts.md#how-a-name-is-shown)). So those words cannot carry
    hidden or reordered text. The Readout checks its lines against their
    own fonts, and the Editor cleans its text itself. An option's label
    and the middle softkey's label are not checked yet
    ([#229](https://github.com/pnut-labs/pnut-os/issues/229)). The app's
    own name, from its manifest, follows a name's stricter rule
    (`describe_name()`), as a network's name does: the narrow no-break
    space, „, ‚ and − show as bytes there, and so do the Cyrillic letters
    of a word that also has Latin ones, or whose Cyrillic letters are all
    drawn as Latin ones are ("HOME" written in Cyrillic).

### Options

Up to **8** options a screen, each an id (never 0), a label of up to 32
bytes and a **command letter**. The system UI opens and closes the menu;
the option chosen is sent as **Option chosen** with the row or item
focused (a List's row, a Detail's item, a Form's row, a Conversation's
bubble, a Readout's row; none on the others).

A letter is drawn without its letter, and logged, when it is not a letter
from a to z, when it steers (W, A, S, D, Q, E), or when an option before
it has it already: the option is still reached by moving to it. Upper
case is taken as lower case. A letter works while the menu is open; on a
Grid and on a Board it also works on the board itself, but not on a Board
that takes [typed moves](#moves-typed), whose letters type.

### Views

A screen of any template can carry **views** (`views`, up to **6**: an id,
a label of up to 16 bytes, an icon, an optional count, and the one shown).
The title is then marked ▾. A tap on the title, or **Options › View**
(the system UI's own, after the app's, lettered V unless an app's option
has V) opens their menu under the title: W and S move, Select, Enter and
E choose, Back, Cancel and Options close it. Choosing another view than
the one shown sends **View chosen**; the app answers with that view's
Show. An Update can replace the views.

A screen with views keeps at most **7** options of its own, as View is one
more. Views on a sheet, a view id of 0, two of one id, an empty label, or
a view shown that is not among them are refused. Calendar (Day, Month),
Clock (Alarms, Stopwatch, Timer), Phone (Dial, Recent, Contacts) and
Reminders use them.

### Refused, dropped, answered

| A request… | Is answered |
|---|---|
| from an app that is not the open one (Show, Update, Rows, Bubbles, Text) | *Denied* (`NOT_OPEN`) |
| a Show of a template the manifest does not list, or a Board with a set of pictures it does not list | *Denied* (`NOT_LISTED`) |
| a Show with no template, or one of a newer level | *Invalid* (`UNKNOWN_TEMPLATE`) |
| a Show or Update that does not hold together (below, each template's rules), a screen id of 0, a sheet's id the same as the screen beneath, a sheet with no screen under it, a template shown the way it cannot be (a Date as a screen, a Grid as a sheet) | *Invalid* (`MALFORMED`) |
| a Show the system UI has no memory to draw | *Internal*, and the screen before it stays |
| an Update, Rows, Bubbles or Text for a screen that is not on top | OK, and dropped |

A refused Show answers nothing the app owed (see
[App hosting](apps.md#answers-owed)): the app may send another.

## Sheets

A **sheet** is drawn over the app's screen (`sheet` set): Confirm, Busy,
Choice and Number in a frame above the softkeys, Date and Time over the
whole screen, under the header, which takes their title and their own
icon until they close. The sheet's id is its own, apart from the
screen's.

- **One at a time:** a new sheet replaces the one open; Options and the
  views' menu close under it.
- **A Form's text** being typed is committed before a sheet, or the views'
  menu, covers it.
- **The owner's answer closes it** and is sent with the sheet's id. An app
  takes its own sheet off (a Busy whose work is done) with a Show of the
  screen beneath.
- **Back** (or Cancel) on a sheet cancels it (*Cancelled*), except on a
  Busy the app does not let the owner cancel, and on a Number, whose keys
  type: only its Cancel softkey cancels it.
- While a sheet is open, keys, taps and swipes are the sheet's: the
  screen beneath sends nothing. A field it was typing in (a composer, an
  Editor, a Readout's line, a Board's) loses the keys, and has them again
  as the sheet closes.

## List

Rows of a list, six to a page, the focused row inverted
(Cat-List). For inboxes, contacts, recent calls, notes, files.

- **Content:** `count`, the rows in all, and the first rows (up to **20** in
  a message). The others are **pulled**: when the focus comes within a
  page of the end of the rows loaded, the system UI sends **Page needed**
  from the next index, and the app answers with **Rows** from that index.
  One answer at a time; Rows from another index, or for a screen no
  longer on top, are dropped. Rows that come empty end the list there,
  whatever `count` said. Up to **200** rows are kept for a screen: rows
  past the 200th are never asked for, so a list shows its first 200.
- **A row:** a lead (an icon by name, or up to two initials with
  `initials`), a title and a detail of up to 48 bytes each, a value at the
  right (text of up to 16 bytes, or `at`, a time in UTC seconds the
  system UI formats), `unread` (the title bold), a trailer (a chevron, a
  switch's On or Off, an arrow in or out). The value is drawn small, in
  Pnut Small (10 px); the title in the text (13 px), bold when focused or unread
  ([Fonts](fonts.md)).
- **A row of its own action** (`acts`, Clock's timers; or a **box**,
  Reminders' ticks): Enter and the middle softkey run its action, sent as
  **Middle** with the row; E and a tap open it (**Row opened**). A box
  is ticked or emptied at once by the system UI and sent with its new
  state (`on`); a tap on the box does the same, a tap on the row opens
  it. On a list holding such rows, the middle softkey says the app's
  label on them and *Open* on the others.
- **Keys:** W and S move a row, Space and Shift+Space a page; E, Enter
  (on a plain row), the primary action and a tap open the row. Back is
  the app's.
- **Update:** a row, replaced by its id.
- **Refused:** a row id of 0, more rows than `count`, a focus not among
  the rows given.
- **No rows:** a List of none is shown, but E, Enter and the primary
  action send nothing. For "nothing yet", show an [Empty](#empty), whose
  Enter sends **Middle**. A Show replaces the app's screen whatever its
  template, so one screen id can be an Empty, then a List: Notes' list is
  an Empty with no notes, and a List once there is one.
- **Middle label:** *Open*.
- Tests: `test_ui_app`, `test_ui_applist`, `test_ui_rowact`; screens
  `app-list*.png`.

## Detail

Items of a label in capitals over a value, in a column that scrolls
(Cat-Detail). For a contact, an event, a file's details.

- **Content:** up to **12** items. An item with an id takes the focus and
  is opened by the primary action (**Row opened**, its id), with an icon
  at its right saying what opening does (`icon`: a call, an email). One
  without an id is only shown.
- **A value** is text (up to 64 bytes) or a **level**.
- **Above the items,** a headline, a chart, or both, from catalogue
  level 6: the one thing the screen is about, and values over time
  ([Headline, chart and tag](headline-chart.md)). The chart takes the
  focus, before the items.
- **Keys:** W and S move between the items that take the focus, and
  scroll a row where none is left further; E, Enter, the primary action
  and a tap open the item focused. With no item focused, nothing opens.
- **Update:** an item, or the chart, replaced by its id (not 0), or
  [the headline](headline-chart.md#changing-the-headline), the focus kept.
- **Refused:** two items of one id, a focus not among them and not the
  chart's, an Update of an id the screen does not have, a level out of
  its range, a chart or a headline
  [that does not hold together](headline-chart.md#refused).
- **Middle label:** *Open*.

### A level

A value changed in place, such as a volume (`UiLevel`): under its label, a
bar of `max` steps (1 to **20**), `value` of them filled, and the number at
its right.

- Focused, **A** and **D** step it down and up (Find held too); a key held
  is one step, its repeats none. A tap on the bar's left half steps it
  down, on its right half up, and focuses it; a tap elsewhere on it only
  focuses it.
- Each step is drawn at once, in the key's own redraw, and sent at once:
  **Value changed**, the item's id as `row`, the new value as `number`.
  Nothing happens past 0 or `max`. The app need not answer.
- The primary action on a level is the screen's, as on any item.
- An Update of the item draws it as given: an app that corrects the level
  sends it as it stands after every step it has read, or it undoes the
  steps since. The same level again draws nothing.
- The [Radio app](../apps/radio.md)'s Playing screen has one, its
  Volume. `uidemo detail` has one too, a volume of 6 out of 10, and
  prints each step.

!!! info "Why a held key is one step"
    Held keys repeat 20 times a second: each repeat would be sent faster
    than an app answers.

Tests: `test_ui_level`; screens `app-detail.png`, `app-level*.png`.

## Empty

Nothing yet: an icon, a heading (48 bytes) and a line of what to do (128
bytes), in the middle of the screen (Cat-Empty).

- **Keys:** E, Enter and the primary action send **Middle**; the app's
  options and Back as on any screen.
- **Middle label:** none of its own: the app names it (*New*).

## Busy

Waiting: what for (48 bytes), a line of how it goes (128 bytes), and, when
the app knows how far it is, a bar of ten steps (`progress`, 0 to 100 per
cent) (Cat-Busy). A screen or a sheet.

- **Cancel** (the right softkey) and Back send **Cancelled** when the app
  allows it (`cancel`); otherwise the Busy takes no key. It has no
  primary action.
- **Update:** the whole Busy (`busy`), on its screen or on its sheet: the
  only change a sheet takes.
- **Refused:** a progress over 100.

## Confirm

A question before something that cannot be undone, always a sheet
(Cat-Confirm): CONFIRM, the question (96 bytes), what it means (192
bytes).

- The left softkey is the answer, the app's label (`confirm`, 16 bytes) or
  *OK*; it, E and Enter send **Confirmed**. Cancel and Back send
  **Cancelled**. Either closes the sheet.

### Answers of its own

From level 7 a Confirm can carry up to **3** `answers`: an invitation's
Accept, Decline, Later. Each has an id (never 0), a label (32 bytes) and a
letter. The sheet is then drawn as the system's permission sheets are, a row
for each answer:

![A sheet over a list of games: "Draughts · over LoRa · 2 hops" in capitals, "Ridge hut invites you to a game", then Accept Y, Decline N, Later L](app-answers-three.png){ .screen width="240" }

```c
static void invite_answer(FAR pnut_ui_confirm_t *c, uint32_t id,
                          FAR const char *label, FAR const char *letter)
{
  FAR pnut_ui_option_t *a = &c->answers[c->answers_count++];

  a->id = id;
  strlcpy(a->label, label, sizeof(a->label));
  strlcpy(a->letter, letter, sizeof(a->letter));
}

static void invite_build(FAR struct games_s *d,
                         FAR pnut_ui_show_request_t *in)
{
  FAR pnut_ui_confirm_t *c = &in->content.confirm;

  memset(in, 0, sizeof(*in));
  in->screen = GAMES_INVITE;
  in->sheet = true;
  in->which_content = PNUT_UI_SHOW_REQUEST_CONFIRM_TAG;
  snprintf(c->question, sizeof(c->question),
           _("%s invites you to a game"), d->from);
  strlcpy(c->detail, _("You play black. No time limit."),
          sizeof(c->detail));

  if (d->level >= 7)
    {
      strlcpy(c->heading, _("over LoRa · 2 hops"), sizeof(c->heading));
      invite_answer(c, INVITE_ACCEPT, _("Accept"), "y");
      invite_answer(c, INVITE_DECLINE, _("Decline"), "n");
      invite_answer(c, INVITE_LATER, _("Later"), "l");
    }
  else
    {
      strlcpy(c->confirm, _("Accept"), sizeof(c->confirm));
    }
}
```

- **The heading starts with the app's name,** in capitals and in the phone's
  language. The system UI writes it, and the app cannot leave it out or change
  it. The app's own words follow (`heading`, 32 bytes), in the room the name
  leaves.
- **Keys:** W and S move; Enter, E and Select choose; an answer's letter
  chooses it at once, and so does a tap on its row. The app is told
  **Answer chosen**, with the answer's id as `option`. Back is
  **Cancelled**, as on any sheet.
- **The letters** follow the [options'](#options) rule: one that steers (W,
  A, S, D, Q, E) or that another answer has is drawn without it, and logged.
  So an invitation's are Y, N and L, not A and D.
- **`focus`** is the id of the answer focused at first; 0: the first.
- **New, it takes no key and no tap,** Back neither, until the glass has
  shown it and half a second more, as a permission sheet does. The same sheet
  shown again, nothing of it changed, is left as it is; with anything
  changed, one letter of it, it is new again. A Show of the screen beneath
  closes it, so a sheet shown after that is new too: while it is open,
  change that screen with an Update, which leaves it open.
- **Long texts:** the sheet stays below the header. The question takes up to
  3 lines, more if there is room, and what it means the rest; each is cut
  with an ellipsis. With three answers that is 6 lines in all.
- **Refused:** an answer with an id of 0 or no label, two of one id, a focus
  that names none of them.

**Before level 7** the system UI skips the answers and the heading: it shows
the question, what it means, and `confirm`'s label (or *OK*) beside Cancel.
Below that level, ask what a plain Confirm can, as above, and take
*Cancelled* for "later".

Tests: `test_ui_answers`, and `test_ui_langs` for Polish and French; screens
`app-answers-*.png`.

!!! info "Why the app's name is in the heading"
    The layout is the one the system asks its own questions in: permissions,
    and later installs. An app that could draw the same sheet with a heading
    of its choice could ask in the system's name.

!!! info "Why a new sheet waits"
    An answer is one letter away. A move being typed on a Board, "nf3", would
    otherwise decline an invitation that came up between two keys, and a
    Backspace that mends it would cancel one nobody has seen.

## Conversation

A thread of messages (Cat-Conversation): the bubbles in a column that
scrolls, the newest at the foot, and the composer under them.

- **A bubble:** the owner's on the right, framed solid; others' on the
  left, dotted, the sender's name over it in a group (`from`). Under it
  the network's icon, its time (formatted by the system UI), a few words
  (`meta`, 24 bytes) and, for the owner's, its mark: a clock while
  sending, a tick once delivered, two ticks once read, a circled ! when
  it failed (sent has none). Text up to 320 bytes; `cut` adds an ellipsis
  for a longer message.
- **Content:** up to **6** bubbles a message, oldest first, `more` when
  older ones can be had, and the composer (`field`) when the owner can
  write: its draft, a line under it (`hint`, a counter such as "54/160"),
  what it says when empty, the network it goes by and its icon, `live`,
  and its most bytes (`max`, up to and by default **480**).
- **The composer has the keys first:** letters type; Enter, the middle
  softkey and Find+E submit a draft that is not empty (**Text**, marked
  submitted). Find+W or Find+Q leave it for the newest bubble. A live
  composer echoes its text (**Text**, marked live) at most every 0.5 s,
  the first 0.5 s after the first key.
- **On the bubbles:** W and S move; S past the newest goes back to the
  composer; E and Enter open the bubble focused (**Row opened**, its id:
  Messages shows the whole message); the middle softkey does nothing
  there; Options name the bubble focused.
- **Older bubbles:** W past the oldest sends **Page needed** (`first`: the
  bubbles held, counted from the newest), once, until the app answers
  with **Bubbles** from that place: the page, or none with `more` still
  set (W asks again). Every page asked must be answered.
- **30 bubbles are kept.** An older page drops the newest for room; while
  they are gone, S past the newest held sends **Page needed** with
  `newer`, which the app answers with a Show of the thread, and a new
  bubble is not added. A new bubble drops the oldest.
- **Update:** a bubble, replaced by its id in its place (the focus stays
  on it) or added as the newest; a bubble taken off (`removed`); the
  composer's hint; its draft (cleared once sent). The hint and the draft
  are apart, so that a counter never undoes what the owner types.
- **Refused:** two bubbles of one id, a composer's `max` over 480.
- **Middle label:** *Send*.
- `uidemo conversation`: a made-up thread; what is sent becomes a bubble,
  the hint counts the draft, an older page sits above.
- Tests: `test_ui_conv`; screens `app-conversation*.png`.

## Form

Rows the owner changes, one under the other (Cat-Form). For a new event,
an alarm, a contact.

- **Content:** 1 to **16** rows, each an id (never 0), a kind and a label
  (32 bytes). A system UI below level 7 takes 12, and answers a Show with more
  *Invalid*:

    | Kind | Shows | The owner |
    |---|---|---|
    | Text | its text in a box | types it in place |
    | Choice | the chosen one's name under the label | opens it: the app answers with a [Choice](#choice) sheet |
    | Value | a value at the right ("14 dBm") | opens it: the app answers with a picker ([Number](#number)) |
    | Switch | On or Off | toggles it in place: **Value changed**, the row, `on` |
    | Date | a day, formatted by the system UI | opens it: the app answers with a [Date](#date) sheet |
    | Time | a time of day, as 24-hour HH:MM | opens it: the app answers with a [Time](#time) sheet |

- **Opening** sends **Row opened** with the row's id; the app shows the
  picker, then replaces the row with the value chosen (Update).
- **A text row** takes the keys on Enter, the middle softkey or a tap. It
  holds up to **64** characters as typed, one byte each (the
  keyboard's ASCII). A focused field shows its end, with the cursor.
  Enter, the middle softkey and Find+E commit it as **submitted**; Back,
  W and S (with Find), the Options key, a tap elsewhere, a sheet or the
  views' menu over it commit it **not submitted**: nothing typed is lost,
  and Back leaves the field, never the screen. Each commit is a
  **Text** with the row's id.
- **Keys:** W and S move; E, Enter, the primary action and a tap act on
  the row focused.
- **Update:** a row (`form_row`), replaced by its id; typing in it is
  given up.
- **Refused:** no rows, a row of id 0, two of one id, a value not of its
  kind, a day outside 1900 to 9999 or not a day, a time past 23:59.
- **Middle label:** *Change*.
- `uidemo form`: a row of each kind, each opening its picker, the row
  replaced with the answer.
- Tests: `test_ui_form`; screens `app-form*.png`.

!!! info "Why a row left still sends its text"
    A Form has no Save of the system UI's: the app saves. A text dropped
    because the owner pressed Back instead of Enter would be lost. Since
    both arrive, `submitted` tells an app that acts on Enter alone (a
    search) which one it was.

## Choice

One of several (Cat-Choice): each item with its radio, its title (32
bytes) and what it means (48 bytes), the chosen one marked and focused
first; on a screen, a note at its foot (128 bytes), above which the items
scroll. Up to **12** items.

- **Keys:** W and S move; Select (the middle softkey), Enter, E and a tap
  choose: **Choice made**, the item's id as `row`.
- **On a screen** Back is the app's. **As a sheet** (CHOICE, the Show's
  title, the items in a box that scrolls past four) Cancel and Back send
  **Cancelled**, and choosing closes it.
- **Refused:** no items, an item of id 0, two of one id, a chosen or
  focused id not among them.
- **Middle label:** *Select*.

## Number

A whole number in a range, as a sheet (Cat-Form-Number): NUMBER, the
title, the value in its box with its unit (8 bytes), and the app's hint
(64 bytes) or the range ("Whole number, 1 to 22", with "letter keys type
digits" on a keyboard that prints digits on its letters).

- **Keys:** digits type, and so do the letter keys the keyboard prints
  digits on; a minus starts a negative value where the range has one;
  Backspace deletes. Up to 20 characters. **Set** (the middle softkey,
  Enter, Find+E) shows only while the value is in the range, and sends
  **Value set** with it as `number`. Cancel (the right softkey) sends
  **Cancelled**.
- **Refused:** `min` over `max`, a value outside them.

## Time

A time of day over the whole screen (Cat-Time): the hours and the minutes
in large boxes, the one changed inverted.

- **Keys:** W and S change the part, wrapping; A and D switch parts.
  Digits fill a part: two digits fill it and move from the hours to the
  minutes; a digit no second one can follow (an hour of 3 to 9, minutes
  of 6 to 9) fills it alone. **Set** (the middle softkey, E, Enter) sends
  **Time set** with `minutes` since midnight; Cancel sends **Cancelled**.
- **Refused:** a time past 23:59.

## Date

A day over the whole screen (Cat-Date): the month with today underlined
and the day chosen inverted; its months; twelve years.

- **Keys on the days:** A and D move a day, W and S a week, Space and
  Shift+Space a month. Select (the middle softkey, E, Enter) sends
  **Date chosen** with the `day`. A tap on a day focuses it; tapped
  again, it is chosen. Cancel sends **Cancelled**.
- **Months and years:** W from the first week reaches the month's name,
  where A and D change the month and the primary action (or a tap on the
  name) opens the year's months. There, the year at the top opens twelve
  years, where four digits typed jump to a year. A year chosen opens its
  months, a month its days; Back goes back a level.
- **Days** from 1900 to 9999.
- **Refused:** no day, or one that is not a day in that range.

## Editor

A long text, typed or read (Cat-Editor): up to **32 KB** of UTF-8.

- **The text travels apart.** The Show gives only its `size`; the app then
  writes it with **Text**, in order from offset 0, in chunks of up to
  **3072** bytes (none for an empty one). The Editor shows it once all of
  it came and takes no key meanwhile. A chunk at another offset, or past
  the size, is refused. A NUL, or a byte of no character, is shown as
  "?". `src/apps/common/edtext.c` is the apps' side of it.
- **Typed:** letters type, Enter makes a new line, Backspace deletes,
  Find held with W, A, S and D moves the cursor. **Done** is the middle
  softkey and Find+E (off while the text is empty, if `required`);
  **Cancel** is the right softkey and Find+Q, sent as **Back** with
  `edited` (typed into since its Show). A character past 32 KB is refused
  and the line under the text says it is full.
- **Sent up:** the Editor sends its text as **Edited** (a serial, the size,
  why, whether typed into, where the cursor was) after a pause in typing
  of **2 s**, at most every **10 s**; on Done, always; and, when typed
  into since it last sent, before Back, an option chosen, its screen
  replaced, and the app hidden or stopped. The app reads it with
  **ReadText** by that serial, 3072 bytes at a time; the system UI keeps
  that copy until the next Edited or until the app is done. An older
  serial is not found. Done is answered with a Show.
- **Sent up as it is typed** (`live`): at most every **0.5 s**, the first 0.5 s
  after the first key, and not after a pause alone. For a short text whose
  line, or whose Done, the app changes by what is typed: Phone counts a key's
  digits so ([A LoRa node](../apps/contacts.md#a-lora-node)). Show it with
  `middle_off`, then Update the line and the middle softkey. On Done check the
  text again: the owner may have deleted a character since the last echo. A
  system UI that does not know `live` waits for the pause.
- **Read-only** (`read_only`): no frame, no cursor; whole lines in pages,
  turned by Space and Shift+Space or W and S, the page in the header from
  two on. The primary action is the app's (**Middle**); nothing is sent
  up.
- **Other fields:** a line under the text (64 bytes; empty: the keys'
  hint), a placeholder while empty, where typing starts (`cursor`, a byte
  offset; none: the end).
- **Update:** the line under the text; the middle softkey, its label or
  whether it is off.
- **Refused:** a size over 32 KB.
- **Middle label:** *Done*.
- `uidemo editor` types a made-up note: each text sent up is read back
  and its size printed, never its words; Done shows it read-only, whose
  Edit types again. `uidemo reader` starts read-only.
- Tests: `test_ui_editor`; screens `app-editor*.png`.

!!! info "Why the text travels apart"
    A message stays within 4 KB. With the text in chunks of its own, an
    Editor's Show stays small, and so does every event: Edited carries a
    serial and a size, never the text.

## Readout

Large lines over the app's rows and touch keys: the
calculator's (CA1) and the dialler's (PH1). From the top: the history's
lines, the typed line, a large line with a small one under it, the rows,
the hint, the touch keys four to a row.

- **Two shapes:** with a large line (`result` set, even empty), the typed
  line is small and at the right above it (the calculator). Without, the
  typed line is the large one, at the top, and the rows follow it (the
  dialler).
- **Content:** up to **6** history lines (a sum of up to 96 bytes at the
  left, its result of 32 at the right); the typed line (192 bytes);
  `accept`, the characters it takes (empty: the digits); `max`, its
  characters at most (0, or over 64: **64**); `live`; the result (32
  bytes) and the small line under it (`note`, 64 bytes: why there is no
  result); up to **4** rows (as a List's); a hint (96 bytes); up to **8**
  touch keys; a tag at the header's right (16 bytes), drawn while the
  screen has no [tag](headline-chart.md#the-headers-tag) of its own;
  `group`; `hold`.
- **The typed line is the system UI's.** A letter key types what is
  printed on it (the Q20's symbols: digits, `* / + - ( ) . , #`), taken
  when `accept` has it or a touch key names it as its `printed` symbol
  (that key's label is typed instead: × for `*`). Backspace deletes the last
  character; **Alt and Backspace tapped clear the line** (held, they go
  Home). Any edit takes the small line off.
- **Submitting:** Enter, the middle softkey, Find+E and the touch key
  marked `enter` submit the line with the row focused, as **Text** marked
  submitted, `row` the row's id (0: none). An empty line is submitted
  only with a row. A tap on a row focuses it and submits. What is
  submitted is what the owner saw, never an echo older than the last key.
- **Held:** Enter or F2 held **0.5 s** submits the line marked `held`. A
  row the app lists in `hold` (Dial's row that would call an emergency
  number) is submitted only so; Enter tapped there, a tap on it or on the
  enter key, and Find+E submit nothing. Any edit takes those marks off
  until the app's next Show or Update of the Readout.
- **Other keys:** Find+W and Find+S move the focus among the rows; Find+Q
  is Back. `group` draws a line of digits alone in threes from its start;
  it is echoed and submitted as typed. A live line is echoed at most
  every 0.5 s.
- **Fonts,** as the Calc board draws them: the history in Small; a small
  typed line and the keys in the text's bold; the large line in big, then
  large's bold, then the text's bold when too wide. The dialler's typed
  line is in the Numerals S while they draw all of it and it fits, else
  in big. Each line is checked against its own font, the result against
  big: a character it lacks is drawn as its bytes
  ([Fonts](fonts.md#how-a-name-is-shown)). A line too long shows its end
  after an ellipsis.
- **Update:** the whole Readout but the typed line, the focus kept on the
  row of the same id (`readout`); or the typed line alone (`typed`,
  cleared once submitted, a result carried on).
- **Refused:** a row of id 0, two of one id, a Readout as a sheet.
- **Middle label:** *OK*.
- No uidemo shape: open Calculator, or Phone's Dial. Tests:
  `test_ui_readout`, `test_ui_calc`, `test_ui_phone`; screens
  `app-readout*.png`.

!!! info "Why the system UI keeps the typed line"
    The app sees the line as submitted, with the row it was submitted
    with, never a stale echo: what is called or calculated is what the
    owner saw on the screen.

## Month

A month's grid from Monday, today's number underlined, the day focused
inverted; under each day the app's dots (three at most) and a bar for an
all-day or several-day event; under the grid, the day focused named, its
events, and a count of the others (Cal-Month). The header's title is the
month's name, the year at its right: the Show's title is not drawn; an
Update's title is, until the month changes.

- **Content:** the day focused (`focus`, its month shown); the marks of
  the days that have any (up to 31: a count of dots, a bar alone, first,
  between or last); up to **4** of the day's events (all day, or a start
  and end in minutes; a title and a line of 48 bytes; a few words at the
  right, 16 bytes; an id); `more`, the day's events past these.
- **The grid is the system UI's:** A and D move a day, W and S a week,
  Space and Shift+Space a month; a tap focuses a day; from 1900 to 9999.
  Each move is drawn at once and sent as **Day focused** with the `day`,
  one unanswered at most: the app answers with an Update of the month for
  that day, and a day focused meanwhile is told once it comes. At a move
  the day's events go until the app gives them; another month shows no
  marks until it does.
- **An Update** is taken for what it is about: its marks when its focus is
  in the month shown, its events when its focus is the day focused.
- **Choosing:** Enter, E, the primary action and a tap on the day focused
  send **Date chosen**; a tap on an event sends **Row opened** with its id
  (an event of id 0 opens nothing).
- With no marks and no events it is a date picker over the whole screen.
- **Refused:** no focus, or not a day; a mark on a day the month does not
  have; a time past 23:59.
- **Middle label:** *Select*.
- `uidemo month`: each day the grid moves to is answered with made-up
  marks and events.
- Tests: `test_ui_month`; screens `app-month*.png`.

## Grid

Rows by columns of square cells, **1 to 8** each way, under a status line
(64 bytes), the board as large as the screen allows (cells of 52 px at
most), centred. Generic: a board's game, a table of short values. The
cells are the app's: the system UI moves nothing on its own.

- **A cell:** up to **4** characters, in a style: empty (a thin outline,
  nothing in it), plain (a thin outline, its text), bold (a thick outline,
  its text bold), inverted (black, its text bold in white). Up to 64
  cells, row by row; those not given are empty. A cell's text is in the
  largest font that fits it ([Fonts](fonts.md#shrink-to-fit)).
- **Moves:** W, A, S and D (Find held too) and a swipe across the board
  are each a move, sent as **Move** with its direction. A key held is one
  move, its repeats none. A touch that moves **24 px** or more is a swipe;
  less, a tap.
- **One move unanswered:** the app answers each with an Update of the grid
  (the same grid when nothing moved). A move made meanwhile, the last
  one, is told once the answer comes. An Update redraws only the cells
  whose text or style changed, and the status line if it did: one
  partial refresh a move. A grid of another size is drawn anew.
- **That answer is owed:** after 3 s without it "Waiting for *app*…" shows,
  after 10 s "*app* isn't responding"
  ([Answers owed](apps.md#answers-owed)). A move made while
  the answer is owed is dropped when "Waiting for" shows, when a sheet
  opens, and under a screen of the system UI's own. A sheet also ends the
  answer owed. The answer is drawn at once, `quiet` or not.
- **A tap on a cell** sends **Cell chosen**, its number from 1, row by row,
  as `row`, and needs no answer; a tap in a gap sends nothing.
- **Enter, E and the primary action** are the app's (**Middle**). An
  option's letter typed on the board chooses that option.
- **Refused:** rows or columns outside 1 to 8, more cells than they make,
  a cell of more than 4 characters or of a style it does not know, a
  Grid as a sheet.
- **Middle label:** *Select* (Twofold names it *Undo*).
- No uidemo shape: open Twofold (Menu › Games). Tests: `test_ui_grid`,
  `test_ui_twofold`; screens `app-grid-4.png`, `-5`, `-8`, `-2048`.

!!! warning "Trap: a held key played many moves"
    Held keys repeat after half a second, 20 times a second, and the Grid
    first sent each repeat as a move. Twofold plays a move as it comes, so
    D held for 1.5 s played five, only the last undoable, and the
    e-paper showed only where they ended. Input now marks a held key's
    repeats (`input_repeated()`), and the Grid and a Detail's level and
    chart take a held key as one press, and a Board its Space. Every other
    screen repeats as ever.

## Board

A game of pieces on squares: rows by columns of them, **1 to 8** each way,
as large as the screen allows, over a line of the app's words. For chess,
draughts, reversi, a puzzle. It holds no rules. The app says what each
square shows and is told which squares the owner chooses; what a move is,
and whose turn, it knows itself.

![A game of draughts: a piece picked up on c3, boxes on the squares it can go to, the cursor on one of them](app-board-cursor.png){ .screen width="240" }
![Reversi: the squares a stone can be placed on marked, the last one placed in brackets](app-board-reversi.png){ .screen width="240" }

- **Content:** `rows` and `columns`; `shade` (plain, every other square
  shaded, or the same with the top left one shaded); `pictures`, the name of
  a [set of pictures](#its-pictures); `squares`, a letter for each square,
  row by row from the top left, "." for none; `marks`, a byte for each;
  `row_labels` and `column_labels`, a character each; the
  [line](#the-line-under-it); `right`, the right softkey's label. The
  header's [tag](headline-chart.md#the-headers-tag) can say the move
  ("7 · white").
- **The board is sent whole** in every Show and Update. The system UI
  compares it with the one drawn and draws only the squares, labels and
  words that changed, so a move is one partial refresh. An Update of 8 by 8
  squares is about 250 bytes, the largest Board 471.
- **Seen from the other side,** the app sends it turned, its labels too.
- **The manifest** lists `ui_template_board`, and the sets of pictures.
- **The shade** is the system UI's, dots on e-paper; so are paper and ink,
  the screen's own colours.
- **Marks** are the app's to use as it likes, but for one. Their values add
  up, and each has a part of the square of its own, so a square can carry
  several:

    | Mark | Value | Looks like |
    |---|---|---|
    | `BOX` | 1 | a small square in the middle: where the piece can go |
    | `TRIANGLES` | 2 | two corners filled: what it can take |
    | `BRACKETS` | 4 | the same corners, open: the last move |
    | `PICKED_UP` | 8 | a double frame: the piece being moved, one square at most |
    | `DASHED` | 16 | a dashed frame: a candidate |

    Where a mark crosses a picture's ink, it is drawn in paper.

### Squares chosen

A **square chosen** is a tap on it, or Enter or E with the
[cursor](#the-cursor) on it. A **move** goes from one square to another: a
drag, or a square chosen while the app marks another picked up.

| The owner | The app is told | It answers with |
|---|---|---|
| taps a piece | *Square chosen*, `square` | the board, the piece `PICKED_UP`, its moves marked |
| then taps where it goes | *Piece moved*, `from`, `square` | the board after the move, nothing picked up |
| drags the piece there | *Piece moved* | the same |
| places a stone (reversi) | *Square chosen* | the board after it |
| taps where nothing can be played | *Square chosen* | the same board again |

Squares are numbered from 1, row by row from the top left. Each of these
events has a `serial`, and the board that answers it names it in `answers`.
A game of draughts:

```c
static void draughts_board(FAR const struct draughts_s *d,
                           FAR pnut_ui_board_t *b)
{
  int i;

  b->rows    = 8;
  b->columns = 8;
  b->shade   = PNUT_UI_BOARD_SHADE_SHADED;
  strlcpy(b->pictures, "men", sizeof(b->pictures));
  memcpy(b->squares, d->at, 64);  /* "w", "b", or "." for none */
  strlcpy(b->row_labels, "87654321", sizeof(b->row_labels));
  strlcpy(b->column_labels, "abcdefgh", sizeof(b->column_labels));

  b->marks.size = 64;
  for (i = 0; i < 64; i++)
    {
      b->marks.bytes[i] = i + 1 == d->picked ?
                          PNUT_UI_BOARD_MARK_PICKED_UP :
                          draughts_goes(d, i + 1) ?
                          PNUT_UI_BOARD_MARK_BOX : 0;
    }

  b->has_line = true;
  strlcpy(b->line.right, d->ours ? _("your move") : _("their move"),
          sizeof(b->line.right));
}

/* serial 0: a board nobody's square asked for, such as the other side's
 * move
 */

static void draughts_send(FAR struct draughts_s *d, uint32_t serial)
{
  FAR pnut_ui_update_request_t *up = &d->update;

  memset(up, 0, sizeof(*up));
  up->screen = DRAUGHTS_SCREEN;
  up->which_change = PNUT_UI_UPDATE_REQUEST_BOARD_TAG;
  draughts_board(d, &up->change.board);
  up->change.board.answers = serial;
  pnut_ui_update(&d->ui, up, 0, draughts_sent, d);
}

static void draughts_input(FAR struct draughts_s *d,
                           FAR const pnut_ui_input_t *in)
{
  switch (in->action)
    {
      case PNUT_UI_INPUT_ACTION_SQUARE_CHOSEN:
        draughts_pick(d, in->square);         /* Or put down, or nothing */
        draughts_send(d, in->serial);
        break;

      case PNUT_UI_INPUT_ACTION_PIECE_MOVED:
        draughts_move(d, in->from, in->square);
        draughts_send(d, in->serial);
        break;

      default:
        break;
    }
}
```

**One at a time.** The next square chosen waits for that answer and is then
read against the board as it stands, so two quick taps always arrive as a
piece picked up and its move, however slow the app. Up to **8** wait beside
the one sent; past them a tap does nothing. A board that names no serial (a
reply of the other side's, the answer to Back) is drawn, and the squares
that wait keep waiting.

**The answer is owed,** as Back's is: after 3 s "Waiting for *app*…" shows,
after 10 s "*app* isn't responding"
([Answers owed](apps.md#answers-owed)). A game that thinks for long answers
the owner's move at once and sends its own later, naming no serial.

**Those waiting are dropped** when the board they were chosen for is no
longer in view: at a sheet, at another screen of the app's, at "Waiting
for", and under a screen of the system UI's own. So they are when the app
answers with a board of other rows or columns: a square told is always one
of the board the app sent last. A sheet or another Show also ends the answer
owed.

!!! info "Why a serial"
    The app may send a board at any time: the other side's move, words for
    the line. Without a serial such a board could pass for the answer to a
    square still on its way, and the next one would be read against a board
    the app had not made for it.

### The cursor

The cursor is the system UI's own: W, A, S and D move it a square, a held
key on and on, never past the edge, and it is drawn in the key's redraw. The
app is told where it is (*Cursor moved*, `square`, 0 when hidden) and may
answer with an Update, for words in the line; it need not. Only the newest
place is told. A Show's `focus` is the square it starts on.

**Space hides the cursor and shows it again,** once however long it is held.
A tap hides it too, and then Space or the next steering key shows it on the
square tapped.

The middle softkey is the app's action, sent as **Middle** with the cursor's
`square`. Without a label it reads *Select* and chooses that square; the
label goes while the cursor is hidden, as there is nothing to choose then.
With the cursor hidden, Enter is the app's action as well, `square` 0. The
right softkey sends **Back** whatever `right` says ("Cancel"), and a Board
may answer Back with an Update that names no serial: the piece put down. A
square still unanswered then stays owed its own answer.

!!! info "Why Space"
    Every screen works with keys alone. Enter chooses the cursor's square, so
    on a phone with two function keys and no touch nothing would be left for
    the app's own action. Space, then Enter, is its way.

### Moves typed

A game with a notation (chess's "Nf3", reversi's "f5") names the characters
its line takes in `accept`, up to 64 of them, and at most how many it holds
in `max` (0, or over 16: **16**). Then:

![Draughts, "d4" typed: the two pieces that can go there in dashed frames, d4 marked, and "c3 or e3? Type c or e" in the line](app-board-typed.png){ .screen width="240" }

- **The board opens with the cursor hidden, and the keys type.** W, A, S, D,
  Q and E type too. A letter key types its Latin letter, never the digit
  printed on it; digits and "-" need Alt on the Q20 keyboard. "n" and "N"
  are two characters: name both if both should be taken. A character not
  named does nothing.
- **Shown** (Space), the cursor has the keys; hidden again (Space, or a tap),
  it gives them back to the line. Find held with W, A, S or D shows and moves
  it.
- **Letters choose no option** on such a board: open Options with its
  softkey, or with Alt and Enter, and use them there.
- **What is typed** is drawn at the left of the line, inverted, and told at
  each key: **Text**, `live`, all of the text, with a `serial` that the
  board's `answers` names. One is unanswered at a time, in turn with the
  squares chosen; keys typed meanwhile are drawn at once and told together
  when the answer comes.
- **Enter and the middle softkey submit it:** Text, `submitted`. Once, until
  it is answered. With nothing typed they are the app's action.
- **Backspace** deletes, Alt and Backspace delete all of it, and so does the
  right softkey, which reads *Clear* while anything is typed.
- **The app takes the text off** with `clear`, once it has played it: the
  text whose serial the board names in `answers`. If the
  app asks a question first (a sheet: what to promote to), the board it
  sends afterwards still names that serial. Characters typed after that text
  stay. If the owner deleted part of it meanwhile, the whole line is
  cleared. A move it cannot play stays, with words that say why,
  for the owner to mend.

A key's answer and an Update of the middle softkey's label come in one
redraw:

| Typed | The app answers with |
|---|---|
| `d` | the board as it is; the middle softkey "Move" |
| `d4`, which two pieces can play | both `DASHED`, d4 a `BOX`, "c3 or e3? Type c or e" |
| `d4c`, Enter | the board after the move, `clear`; the softkey "Moves" |
| `b5`, Enter, where nothing can go | the same board, "No such move" |

A Show of the same screen keeps what is typed. A board whose `accept` is
empty takes no typed moves: sent in the middle of a game (it is over), the
line goes, with what was typed.

!!! warning "Trap: the line is empty after Home"
    A Board shown anew, after another screen of the app's or after Home, has
    an empty line, and no event says so. Forget what was typed when you show
    another screen, and as you answer *Shown*. After the notification centre
    the text is still there; the next key, or Enter, tells you all of it.

!!! warning "Trap: the line has the keys all game long"
    A text field that has the keys holds back banners, vibrations and the
    e-paper's full refresh, so that nothing disturbs the owner typing. A
    Board's line has them for as long as the game lasts. So for those it
    counts as typing only while there is text in it.

!!! warning "Trap: Alt + N is a comma"
    The keyboard's driver applies its Alt layer, so the notification
    centre's chord arrives as Alt and ",", not as Alt and "n". The key map
    asks what the keyboard has printed on N. A Board's line never takes that
    character, named in `accept` or not.

### The line under it

Small letters: what is typed, then `left` (48 bytes), an icon of the
system's set, `after` (32 bytes), and `right` (32 bytes) at the right.
`inverted` draws it white on black, for the other side's turn. Too long, the
words at the right stay whole, up to about half the line, and those at the
left are cut.

### Its pictures

The pieces are the app's own files, not the system's. The manifest names up
to **4** sets:

```toml
[[pictures]]
name = "men"        # What a Board's `pictures` names
file = "men.pic"    # In the app's folder
size = 8            # A picture's side, 2 to 64 pixels
letters = "bw"      # A letter for each, in the file's order
keep_colours = true # Black stays black in a dark theme; false if left out
```

A set is drawn in text, `men.txt` beside `manifest.toml`, and
[`tools/mkpictures.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/mkpictures.py)
makes the file from it:

```text
; A line from a semicolon on is a comment.
edge

b black man
..##..
.####.
######
######
.####.
..##..

w white man
..##..
.#oo#.
#oooo#
#oooo#
.#oo#.
..##..
```

`#` is ink, `o` paper, `.` clear. **Paper** is what lets a light piece stand
on a shaded square: draw it inside the outline. A line `edge` before the
first picture adds a pixel of paper round every shape, which keeps a dark
piece off the shade too; the pictures are then two pixels wider and higher
than drawn, here 8 for 6.

**Colours.** Paper and ink are the screen's own, so in a dark theme a light
piece is drawn dark. Where the colours have a meaning, as White's pieces and
Black's, mark the set `keep_colours`: a Board that draws from it stays ink on
paper, its squares and marks too, while the rest of the screen follows the
theme. Leave it out where they have none, as in a puzzle. On e-paper, which
has one theme, it changes nothing.

`tools/mkpictures.py men.txt men.pic` writes one file and prints the
manifest's entry, but for its `name` and `keep_colours`. For a built-in app the build does it:
`tools/stage-usr.sh` checks each manifest's sets against their drawings and
puts the files in `/usr/lib/apps/<id>`.

A picture is drawn in the middle of its square, 1, 2 or 3 times as big, the
largest that fits, in whole pixels. On the T-Deck Max the squares of an 8 by
8 board are **28 px**: a picture of up to **22 px** leaves room for the
cursor.

- **A set the manifest does not list** is refused (*Denied*, `NOT_LISTED`).
- **A file missing or damaged** is logged once, and the board drawn without
  pictures. A letter the set does not have draws nothing.
- The system UI keeps the last **4** sets in memory, as many as a manifest
  names, so an app's Boards read each file once. It reads the manifest's
  entries once too, while the app runs: a file or an entry changed on a phone
  is seen once the app has stopped.
- **Short of memory,** a set is asked for again with the next board. A Show
  there is no memory for is refused (`INTERNAL`), and the screen before it
  stays.

### Refused, and tested

- **Refused** (`MALFORMED`): rows or columns outside 1 to 8; more squares,
  marks or labels than there are; in `squares`, anything but a letter and
  "."; a mark or a shade it does not know; two squares picked up; a focus
  past the last square; in `accept`, anything but visible ASCII characters;
  a Board as a sheet.
- **Middle label:** *Select* while the cursor shows; *OK* while anything is
  typed; else none.
- No uidemo shape: open Chess (Menu › Games). Tests: `test_ui_board`
  (draughts, reversi and a puzzle, each with pictures of its own),
  `test_ui_board_line` (their moves typed), `test_ui_squares`,
  `test_ui_pictures`; screens `app-board*.png`.
  [`fake_games.h`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/fake_games.h)
  has the two games, as small as they can be, and
  [`fake_board.h`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/fake_board.h)
  the app that plays them: an example to read. [Chess](../apps/chess.md) is
  a whole one.

## Trying them: uidemo

`uidemo` is an app typed in the developer's shell: it opens as
`org.pnut.demo`, shows one template with made-up content, prints every
event (never typed words, only their size), and leaves on Back or Stop.

```sh
uidemo list|detail|empty|confirm|busy|conversation|form|choice|editor|reader|month
```

| Shape | Shows |
|---|---|
| `list` | a List of 40 rows, pulled a page at a time, with two options |
| `detail` | a Detail with a level, each step printed |
| `empty` | an Empty with its primary action |
| `confirm` | a List, then a Confirm sheet over it |
| `busy` | a Busy screen whose bar fills a tenth each second, then the List; Cancel goes to the List at once |
| `conversation` | a thread: what is sent becomes a bubble, the hint counts the draft, older bubbles a page above |
| `form` | a Form with a row of each kind, each opening its picker (Choice, Number, Date, Time sheets) and replaced with the answer; a text row's commit printed as submitted or left |
| `choice` | a Choice on its screen |
| `editor`, `reader` | a made-up note typed, or read first |
| `month` | a Month answered with made-up marks and events |

There is no shape for the Readout or the Grid: Calculator, Dial and
Twofold show them. Nor is there one for a headline, a chart or the
header's tag, which Weather shows ([their page](headline-chart.md)), for a
[Board](#board), which Chess shows, or for a Confirm's answers.
