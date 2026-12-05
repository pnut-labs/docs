# Reminders

Reminders, `org.pnut.reminders`, is a program of its own, `pnut_remapp`,
which the system UI starts when the owner opens its tile in Menu, its
shortcut on Home, or one of its due reminders' notifications
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
The reminders and lists are the app's own files; the nearest due ones are
handed to Time's alarms, which post them as they go off.

| Part | Code |
|---|---|
| The app: the lists, the views, Done, Due now, its place | [`src/apps/reminders/remapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/remapp.c) |
| The forms: a reminder, quick add, a list's name | [`remedit.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/remedit.c) |
| Quick add's reader | [`remparse.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/remparse.c) |
| The reminders on flash | [`remstore.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/remstore.c) |
| The lists' file | [`remlists.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/remlists.c) |
| Due alerts: the alarms wanted, and Time kept in step | [`remalert.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/remalert.c), [`remsync.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/remsync.c) |
| Dates, repeats, priorities in words | `remwords.c` |
| The journal and dates it shares with Calendar | [`src/apps/common/journal.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/journal.c), `dates.c` |
| The program, its manifest | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/reminders/manifest.toml) |

It uses the system UI, Time's alarms (interface
[Alarms](../interfaces/alarms.md),
[Time's alarms for the apps](../subsystems/time.md#alarms-for-the-apps))
and Time's topic for the phone's zone. Dates are the phone's, in its
zone, on a 24-hour clock.

## The lists

The first screen: **Today** (how many are due today or overdue, and how
many of them are overdue), **Scheduled** (how many are due after today,
and the next date), then **Inbox** and the owner's lists, each with how
many it holds not done and how many are overdue.

| Key | Does |
|---|---|
| E, Enter, the middle softkey (Open), a tap | open the row |
| N, or Options › New reminder | quick add, into the list focused (Inbox otherwise) |
| L, or Options › New list | a list's name, then the list |
| R, or Options › Rename list | its name |
| X, or Options › Delete list | asks "Delete … and its … reminders?", then deletes the list with them |
| Back | leaves the app |

Inbox is always first, never renamed nor removed ("Inbox stays"). Its
name is stored empty and shown in the owner's language. Up to **16**
lists, Inbox among them ("Lists are full"), each name up to 32 bytes, no
two alike ("Name taken"); a list's id is never given again.

## Today, Scheduled, a list, Done

| View | Shows |
|---|---|
| Today | due today, and overdue |
| Scheduled | due after today |
| A list | its reminders not done |
| Done | the done ones, newest first |

Today, Scheduled and Done are the header's view menu (the title marked
▾); a list is opened from the lists.

Each row is a **box** with the reminder's title, when it is due and its
list ("Overdue · …"), and "!!" for high priority. Ticked, a row stays
where it is, "Done just now", until the owner leaves the view. Today and
a list end with a **Done today · N** row, which opens Done.

| Key | Does |
|---|---|
| Enter, the middle softkey (Done), a tap on the box | tick the box, in place; again, untick it |
| E, a tap on the row | open the reminder's form |
| N, or Options › New reminder | quick add |
| X, or Options › Delete reminder | asks first, then deletes it |

With nothing to show: "Nothing due today", "Nothing scheduled", or "No
reminders in …", and New on the middle softkey.

**Done**: Enter, or the middle softkey (**Undo**), undoes the focused
one. X, or Options › Delete all done, asks first, then deletes them in
one write (a list's Done deletes that list's alone). With none: "Nothing
done yet".

A **repeating** reminder ticked is not done: it moves to its next due
date, the first its rule gives after both its due date and today, so one
done late does not come back overdue. A snooze ends either way.

## A reminder's form

A **Form**: Title, Due, Repeat, Priority, List.

- **Due** opens the Date sheet, then a Choice of no time ("It alerts at
  09:00") or a time, then the Time sheet.
- **Repeat**: Never, every day, every week on its day, every month on its
  day, every year on its date. A reminder's own "every n" (RRULE's
  INTERVAL), when it has one, is offered too.
- **Priority**: High (shows "!!"), Normal, Low (sorts lower), stored as
  iCalendar's 1, 5 and 9.
- **List**: a Choice of up to 12 lists, the reminder's always among them.

**Save** is first in Options; then No due date (for one that has one),
and Delete reminder (X) for one kept. Back with changes asks "Discard your changes?" first. A
title is needed ("A reminder needs a title"); a repeat needs a due date.
Past **400** reminders, adding says "Reminders are full".

## Quick add

One line, typed at the top, read in **English** as it is committed; what
was understood is shown under it before anything is added. **Add** is
first in Options; Change list (L) and More details (M), the whole form,
follow. Whole words only, any case (`remparse.h`):

| Read | As |
|---|---|
| `today`, `tomorrow`, `next week` (its Monday) | a date |
| a weekday, full or short (`mon`, `tue`, `tues`, `wed`, `thu`, `thur`, `thurs`, `fri`), maybe after `next` | the next one after today |
| `23.9`, `23.9.`, `23.09.2027`, `23/9`, `2027-09-23`, `23 Sep`, `23rd September`, `Sep 23`, `Sep 23, 2027` | a date; without a year, the next to come, today included; `9/23` where the region writes the month first (Welcome's region `US`; Welcome gives no region yet, so day first for now) |
| `18:00`, `6:30`, `6pm`, `6 pm`, `6:30pm`, `6.30pm`, `12am`, `12pm` | a time; with no date, today's, or tomorrow's once past |
| `at`, `on`, `by` before a date or time | go with it |
| `!`, alone (one or more) | high priority |

The rest is the title. The first date and the first time are read;
another stays in the title, as does a date or time that is none (`31.2`,
`25:00`). A number followed by a unit (`2.5 kg`) is no date.

!!! info "Why sat and sun are not days"
    They are words too. Saturday and Sunday are read only by their full
    names.

## Due alerts

The app hands Time an alarm for each of its **nearest 32** due
reminders, at every change and every start (`remalert.h`):

- a notify alarm, its id the reminder's (an id never comes again), its
  label the title, on the channel **Due reminders** (`due`, Normal at
  first);
- at a wall time on the due date in the phone's zone, so that it follows
  a change of the zone; **09:00** for one with no time; at an instant
  once snoozed;
- only those still to come: Time refuses one more than 15 minutes past,
  and one that went off is gone from it.

Time's program posts the notification as the alarm goes off, titled with
the label. Opened, it starts the app with the action `alarm` and the
reminder's id (4 bytes, least significant first): **Due now**, "Due now ·
…", the title and its list.

| Key | Does |
|---|---|
| The middle softkey (Done) | marks it done |
| Options › Snooze 10 minutes, Snooze 1 hour, Snooze until tomorrow 09:00 | snoozes it: Reminders keeps the snooze, and hands Time a one-off alarm for it |
| O, or Options › Open reminder | its form |
| Back | closes it |

The app also takes a `done` action, for a Done button on the
notification; Time's poster posts no button yet.

!!! info "Why the app stays a moment after it is told to stop"
    A due alert not handed to Time is missing until the app is opened
    again. Asked to stop, the app waits for the sync under way, for the
    loop's finish time at most (2 s).

## Where its data lives

| File | What |
|---|---|
| `/var/lib/apps/org.pnut.reminders/data/reminders` | the reminders, done ones included until deleted: `pnut.Reminder` items in the apps' journal ([Reminders](../interfaces/reminders.md), [Journal](../interfaces/journal.md)) |
| `/var/lib/apps/org.pnut.reminders/data/lists` | the lists: `pnut.RemindersLists`, one small file written whole and renamed |

Every reminder is in memory, **400** at most. Each field keeps
iCalendar's meaning (RFC 5545's VTODO), so that sync can come later; a
due date is floating, on the phone's clock wherever it is. A tick appends
one record and syncs it, on the app's own thread: 0.07 to 0.24 s on
littlefs, as measured. Once half the file is stale it is written anew
after the change.

A list removed takes its reminders with it: they go first, then the
list, then the lists' file is saved, so that a reset between leaves an
empty list, not reminders in none.

When the reminders or the lists cannot be read, the app says "Couldn't
read reminders", and neither writes nor changes Time's alarms, lest what
it could not read be lost. A reminder's title and a list's name are never
logged.

!!! warning "Trap: NuttX's rename"
    The journal is Calendar's too, and so is its trap: see
    [Calendar](calendar.md#where-its-data-lives).

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_remapp.c` | the app against a fake system UI and fake alarms: what it shows, keeps and hands to Time |
| `tests/unit/test_remstore.c` | the reminders on flash: saved, after a restart, the checks, the cap of 400, done and undone, a repeating one moving on, Delete all done in one write, a list's reminders deleted; the lists' file |
| `tests/unit/test_remparse.c` | quick add's reading |
| `tests/unit/test_remalert.c` | when each alert goes off, the alarm handed to Time, the nearest 32 |
| `tests/unit/test_ui_reminders.c` | the screens, drawn: `tests/screens/reminders-*.png` |
| `tests/unit/test_ui_rowact.c`, `test_ui_views.c` | a List's rows of their own action and boxes; the header's view menu |
| `tests/unit/test_journal.c` | the journal, shared with Calendar |
| `tests/unit/test_alarms_post.c` | Time's poster: a notify alarm's notification as it goes off |
