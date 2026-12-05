# Calendar

Calendar, `org.pnut.calendar`, is a program of its own, `pnut_calapp`,
which the system UI starts when the owner opens its tile in Menu, its
shortcut or the left softkey on Home, or one of its reminders'
notifications
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
One calendar, "On this phone": the events are the app's own file, and its
reminders are handed to Time's alarms, which post each one as it goes
off.

| Part | Code |
|---|---|
| The app: the Day, an event, a reminder, the sheets, Time's alarms kept in step | [`src/apps/calendar/calapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calendar/calapp.c) |
| New and Edit event | [`caledit.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calendar/caledit.c) |
| The Month view | [`calmonth.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calendar/calmonth.c) |
| The events on flash | [`calstore.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calendar/calstore.c) |
| Occurrences of a repeating event | [`calrepeat.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calendar/calrepeat.c) |
| The reminders planned for Time | [`calalert.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calendar/calalert.c) |
| Dates and times as the screens write them | `calwords.c` |
| The journal and the dates it shares with Reminders | [`src/apps/common/journal.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/journal.c), `dates.c` |
| The program, its manifest | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calendar/manifest.toml) |

It uses the system UI, Time's alarms (interface
[Alarms](../interfaces/alarms.md)) and Time's topic for the phone's zone
([Time](../subsystems/time.md)). Times are shown in the phone's zone, on a
24-hour clock. At start it waits up to 1 s for the zone before its first
screen.

## The Day and the Month

Two views, **Day** and **Month**, in the header's view menu (the title
marked ▾; a tap on it, or Options › View).

**The Day**, titled with its date: a List of the day's events, all-day
ones first, up to 100. Each row: the title ("(No title)" without one);
the time, or "All day" (a day of several: "All day · day 2/3"), and the
place. Today, the next event to start is bold. With none: "Nothing on
…", "New adds an event.", and New on the middle softkey.

| Key | Does |
|---|---|
| E, Enter, a tap | open the event |
| Options › Next day, Previous day | another day |
| T, or Options › Today | today |
| G, or Options › Go to date | a Date sheet |
| N, or Options › New event | New event on the day shown |
| Back | leaves the app |

**The Month**, on the [Month](../system-ui/templates.md#month) template: a
month's grid from Monday, today's number underlined, the day focused
inverted, the year at the header's right. Under a day, a dot for each timed event of that day alone, and a
bar for an all-day event or one of several days, one bar across the days
it covers. Under the grid, the day focused and its events, as many as fit,
the others counted.

| Key | Does |
|---|---|
| A, D, W, S, Space, Shift + Space, a tap | move the focus; the app answers each move with that day's marks and events |
| Enter, the middle softkey (Day), a tap on the day focused | that day in the Day view |
| T, G, N | Today, Go to date, New event, as on the Day |
| Back | leaves the app |

The occurrences are worked out for the month shown, never stored.

## An event

A **Detail**, titled with the event's title: When, Where (when it has
one), Calendar ("On this phone"), Repeat, Reminder. The middle softkey is
**Edit**, from any item; Options: Edit, Delete (X).

Delete asks first: "Delete this event?". A repeating event asks which
ones, "Delete a repeating event": **Only this one** (that date is
skipped), **This and following**, or **All of them**.

## New and Edit

A **Form**: Title, All day (a switch), Starts, Ends, Repeat, Reminder,
Where. Starts and Ends open the Date sheet, then, for a timed event, the
Time sheet; Repeat and Reminder a Choice sheet.

| Row | Choices |
|---|---|
| Repeat | Never, every day, every weekday, every week on its day, every month on its day, every year on its date |
| Reminder, timed | None, at start, 5, 10, 15 or 30 minutes before, an hour before, a day before |
| Reminder, all day | None, on the day at 09:00, the day before at 18:00 |

A new event is an hour long, with a reminder 10 minutes before; today it
starts at the next whole hour (23:00 at the latest), on another day at
09:00. A new timed event keeps the phone's zone.

**Save** is the first of Options; Delete (X) is there for an event
already saved. Back with changes asks "Discard your changes?" first. An
occurrence of a repeating event is edited as that occurrence; saved, it
asks "Change a repeating event": **This and following**, or **All of
them**.

A save or a delete that cannot be done says why on a sheet:

| Says | When |
|---|---|
| The calendar is full | a new event past 300 |
| Not saved: "It would end before it starts, or have no day left." | the event does not hold together (`calstore_check()`) |
| Not saved: "This phone's storage could not be written." | the flash failed |
| Not deleted: "A repeating event skips 8 dates at most." | a ninth skipped date; This and following is the way |

What the choices do (`calrepeat.h`):

- **This and following** ends the series the day before that occurrence,
  and the rest becomes a new event, as the Form left it; deleted, the
  series just ends there. On the series' first occurrence it is all of
  them.
- **All of them** moves every occurrence as this one was moved: a new
  time, or a move by some days. The end date moves with it, and the
  skipped dates too while the repeat stays; they go when it changes.
- A change that would leave no occurrence is refused ("Not saved").

## Repeats

Simple repeats only (RRULE's FREQ, UNTIL and EXDATE), worked out for the
instants asked, never stored (`calrepeat.h`):

- A timed event repeats at its wall time in **its own zone**: a weekly
  09:00 stays at 09:00 there across summer time. An event with no zone,
  or one the zone table lacks, takes the phone's.
- An **all-day** event has no zone: its days are the phone's, wherever
  the phone is.
- An occurrence on a date the rule makes invalid is none: monthly on the
  31st skips the months without it, yearly on 29 February the years that
  are not leap.
- An occurrence is known by the date it starts on in the event's zone;
  the end date and the skipped dates name such dates.

## Reminders

Time keeps up to 32 alarms an app, and posts a notify alarm's
notification as it goes off. Calendar hands it the **next 32
reminders**, looked for up to 400 days ahead, each time it runs; those
beyond wait for its next run (`calalert.h`). Each alarm's label is the
event's title, on the channel **Reminders** (`reminders`, Normal at
first). A reminder Time finds more than 15 minutes late (after a restart,
or a step of the clock) is posted quietly.

Opened, the notification starts the app with the action `alarm` and the
alarm's id (4 bytes, least significant first): the **Reminder** screen,
how soon it starts ("In 10 minutes", "Started 5 minutes ago") over the
title, then when and where. The middle softkey, Open, shows the event;
Options: Snooze 10 min (Z), Dismiss.

The plan, which occurrence each of the 32 slots holds, is kept beside the
events so that a notification opens its own event: a slot that went off
keeps its reminder for a day when others want it, and is used again
last.

!!! info "Why the app stays a moment after it is told to stop"
    A reminder not handed to Time is missing until the app is opened
    again. Asked to stop, the app finishes the sync under way first, for
    the loop's finish time at most (2 s, under the 3 s the system UI
    gives its task to exit). Cut short, its plan is marked unsynced, and
    every reminder is handed again at the next start.

## Where its data lives

| File | What |
|---|---|
| `/var/lib/apps/org.pnut.calendar/data/events` | the events: `pnut.CalendarEvent` items in the apps' journal ([Calendar](../interfaces/calendar.md), [Journal](../interfaces/journal.md)) |
| `/var/lib/apps/org.pnut.calendar/data/alerts` | the reminders' plan: a head and 32 slots of 32 bytes |

Every event is in memory, **300** at most. Each field keeps iCalendar's
meaning (RFC 5545's VEVENT), so that sync can come later. Each change
appends a record and syncs the file, on the app's own thread: 0.07 to
0.24 s on littlefs, as measured. Once half the file is stale it is
written anew after the change; a compaction that fails leaves the change
standing, and the next change tries again. Events that cannot be read
show "Couldn't read the calendar", and nothing is written. An event's
title and place are never logged.

!!! warning "Trap: NuttX's rename"
    NuttX's `rename()` removes the file it replaces before it renames the
    new one. A rename that fails then leaves the new file, synced, as the
    only copy. The journal puts it in place first: nothing is written
    over it, nor a file made beside it, until it is.

!!! warning "Trap: an event gone after a reschedule"
    An event that no longer repeats could keep an end date and skipped
    dates from when it did, and an ordinary reschedule then made it
    vanish. An event that does not repeat is now saved with neither, and
    its one occurrence stands whatever is left in it.

## Its place

The resume token keeps the day (or the month), the event open there and
the view; a Form or a reminder gives back what it was opened over.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_calapp.c` | the app against a fake system UI and fake alarms: what it shows, saves and deletes, which reminders it hands to Time |
| `tests/unit/test_calstore.c` | the events on flash: saved, changed, deleted, after a restart; the cap of 300; the checks; compaction |
| `tests/unit/test_calrepeat.c` | occurrences: repeats in the event's zone across summer time, weekdays, the 31st and 29 February, end and skipped dates, all-day days, the "which ones" |
| `tests/unit/test_calalert.c` | the next 32 reminders, their slots, a sync, a snooze, a notification's reminder, the plan's file |
| `tests/unit/test_ui_calendar.c`, `test_ui_month.c` | the screens, drawn: `tests/screens/calendar-*.png`; the Month template (`app-month*.png`) |
| `tests/unit/test_journal.c` | the journal: records, restarts, the cap, a cut tail, compaction, a rename cut short; the shared dates |
| `tests/unit/test_alarms_post.c` | Time's poster: a notify alarm's notification as it goes off, quietly once missed |
