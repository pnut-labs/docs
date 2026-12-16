# Clock

Clock, `org.pnut.clock`, is a program of its own, `pnut_clockapp`, which
the system UI starts when the owner opens its tile in Menu › Tools
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
Its alarms and running timers are **Time's**: Time keeps them in the
system program, wakes for them and rings them with Clock closed. Clock
lists, sets and removes its own (see
[Time's alarms for the apps](../subsystems/time.md#alarms-for-the-apps),
the interface [Alarms](../interfaces/alarms.md), and
[RFC 0028](https://github.com/pnut-labs/design/blob/master/rfcs/0028-time.md)).

| Part | Code |
|---|---|
| The app: its views, Time's alarms read, its place | [`src/apps/clock/clockapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/clock/clockapp.c) |
| Alarms: the list, an alarm's Form, its sheets | [`clock_alarms.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/clock/clock_alarms.c) |
| Timers | [`clock_timer.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/clock/clock_timer.c) |
| The stopwatch | [`clock_watch.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/clock/clock_watch.c) |
| Times of day, weekdays, an alarm's row | `clock_words.c` |
| The program, its manifest | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/clock/manifest.toml) |
| An alarm ringing, over every screen | [`src/ui/ring.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/ring.c), `full.c` |
| Its notifications, posted by Time's program | [`src/system/alarms_post.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/system/alarms_post.c) |

Three views, **Alarms**, **Timer** and **Stopwatch**, are the header's
view menu (the title marked ▾; a tap on it, or Options › View). The app
opens on Alarms, or on the view it was left in.

## Alarms

A List of Clock's alarms, by their time, **Add an alarm** last. Each row:
the time, then its repeat and label (or what it is doing: ringing,
snoozed until when), and On or Off. Time's alarms are read whole whenever
they may have changed: the app shown, an alarm's event on the alarm
topic, a change of the zone.

| Key | Does |
|---|---|
| E, Enter, the middle softkey (Open), a tap | open the alarm's Form; on Add an alarm, ask its time first |
| O, or Options › Turn on/off | flip it |
| X, or Options › Delete alarm | asks "Delete the … alarm?", naming it by its time, repeat and label |
| Back | leaves the app |

**Add an alarm** asks the time on the Time sheet (07:00 to start; the
letter keys type it), then opens the Form. Up to **24** alarms; past them
the row says "24 alarms at most".

**An alarm's Form**: Time, Repeat, Sound, Snooze, Label.

- **Repeat**: a Form of seven switches, one a weekday, from the first day
  of the owner's week (Sunday for a region whose week starts so, by
  Welcome's region; Welcome gives no region yet, so Monday for now); its row says "Every day", the days (a run of three
  or more joined by a dash), or "Once" with none on. On the Alarms list a
  once-alarm says "Today only" or "Tomorrow only" when it next goes off
  then.
- **Sound**: Vibration only ("Sounds come later").
- **Snooze**: Off ("Rings for 10 min at most"), 5, 10 or 15 minutes, each
  up to 3 times. A new alarm has 10.
- **Save** is first in Options (V), Delete alarm (X) after it; Back with
  changes asks "Discard your changes?" first. Saving sets the alarm in
  Time whole, and on.

A save Time does not take says "Couldn't save the alarm": "The phone
keeps no more alarms." when Time is full, else "Time didn't answer.", with
Try again. Alarms that cannot be read say "Couldn't read alarms", "Trying
again in a moment.", and are read again shortly.

!!! info "Why Save is in Options"
    A Form's middle softkey acts on the row focused, so Save cannot be
    there; it comes first in Options, and Back with changes asks first:
    the apps' one save rule, as in Calendar, Reminders and Clock's
    timers.

## Timer

Up to **8** saved timers, each its minutes (1 to 1440) and a label
(without one, its length names it). The list: the timers that run, are
paused or ring first, the soonest first, then the others as they were
saved; **New timer** last.

- **New timer** asks its minutes on the Number sheet (5 to start; letter
  keys type them), and starts it at once.
- A timer's row acts on its own: **Enter** or the middle softkey starts,
  pauses, resumes or stops it; **E** or a tap opens its Form (Minutes,
  Label; Save (V) and Delete timer (X) in Options; Back with changes
  asks).
- The middle softkey has one label for all rows, so it says what each
  does when all are alike (Start, Pause, Resume, Stop), else Go/Stop;
  each row's detail says its state.
- A running timer's row says when it ends and about how many minutes are
  left, updated as its minutes go down, and every 10 s in its last
  minute, while the view is on top.
- Options: Cancel timer (C, back to its minutes, while any runs, is
  paused or rings); Delete timer (X), asking "Delete the "…" timer?" first.

A timer started is handed to Time as an alarm counting down (ids from
101, its label the timer's), so it rings with Clock closed. Paused, Time
holds nothing: the app keeps the seconds left. Time is the truth of a
timer that runs: one gone from Time rang and was stopped, or missed.

## Stopwatch

A List: the total first, then each lap, the newest first, up to **20**
laps, unnamed. While it runs the total shows minutes, its row updated
once a minute while the view is on top; Lap and Stop show the exact time,
to 0.1 s.

| Key | Does |
|---|---|
| The middle softkey | Start, Lap (while it runs), or Resume |
| P, or Options › Stop | stop it (while it runs) |
| R, or Options › Reset | reset it (once stopped) |

It is kept in its file, written at Start, Lap, Stop and Reset, so it runs
on when Clock is left and after a restart: what ran before, and when this
run started, in wall-clock time. A step of the clock while it runs moves
its total with it.

## When it rings

An alarm going off is the system UI's own full screen, over Home, an app
or the SIM PIN (`ring.c`): its label in capitals, the time it went off,
the date. Time vibrates while it rings (no sound until Audio), and ends a
ring nobody answers after 10 minutes: snoozed if it may be, else missed.

- **An alarm**: any key or tap snoozes it while a snooze is left; Enter
  or the middle softkey **held a second** stops it.
- **A timer** ("Timer · …"): its left softkey, **+1 min**, has Time ring
  it again in a minute (three times at most); any other key or tap stops
  it.

A call's screen goes over it
([Calls on screen](../system-ui/calls.md#over-every-screen)): an alarm
that goes off during a call waits beneath the call's screen, and shows
once it goes. A call that rings here answers the alarm shown as any key
would: an alarm snoozed while a snooze is left, a timer stopped.

The screen takes no key until the glass has shown it for half a second,
nor a key pressed before it came, nor does the screen beneath once it
goes.

## Its notifications

Time's program posts them for Clock, on the app's channels (see
[Alarms' notifications](../subsystems/time.md#alarms-notifications)):

| Channel | Level at first | Posted |
|---|---|---|
| Snoozed alarms (`snoozed`) | Quiet | "Snoozed until …", ongoing, quietly; its **Stop** button has the app stop the snooze |
| Missed alarms (`missed`) | Normal | "Missed alarm", with the time it went off for, and its label |

Opened, either shows the alarm on Alarms. Stop from the notification keeps
an alarm being changed open, as Back would ask first; the snooze is
stopped all the same.

## Where its data lives

| Where | What |
|---|---|
| Time | the alarms (ids 1 to 24) and the running or ringing timers (from 101): 32 of an app's at most |
| `/var/lib/apps/org.pnut.clock/data/timers` | the saved timers, and a paused one's seconds left |
| `/var/lib/apps/org.pnut.clock/data/stopwatch` | the stopwatch, written beside the old file and renamed over it |
| The resume token | the view, and the alarm focused |

A label, the owner's text, is never logged above debug.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_clockapp.c` | the app against a fake system UI and Time's real alarms, on the test's own clock: alarms set, changed, flipped, deleted; timers; the stopwatch; notifications opened |
| `tests/unit/test_ui_clock.c` | the screens, drawn: `tests/screens/clock-*.png` |
| `tests/unit/test_ui_ring.c` | the ringing screen over Home, an app or the SIM PIN; snooze, held stop, a timer's +1 min (`tests/screens/ring*.png`) |
| `tests/unit/test_alarms_post.c` | Time's poster: "Snoozed until", "Missed alarm", taken back; the queue |
