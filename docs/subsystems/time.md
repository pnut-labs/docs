# Time

Time, in the system program, keeps the clock and the time zone
([RFC 0028](https://github.com/pnut-labs/design/blob/master/rfcs/0028-time.md)),
and, beside it, the apps' alarms (below).

- **Sources**, best first: the modem's network time when registered, NTP
  when Wi-Fi or mobile data is up, the GNSS receiver's time with a fix;
  the owner's own time only when there is none. Each source reports on a
  topic (`network_time`, `gnss_time`), stamped with when it was taken; a
  held reading needs *another* source to agree.
- **Who may set it:** the system UI, and a command typed in the developer's
  shell ([`clock`](../getting-started/shell.md#clock)). Both set the owner's
  own time, so the next reading of a source takes its place.
- **The zone**: an IANA name in a setting, one of the tz database's
  `zone.tab` (about 420) or UTC, each with its current POSIX rule (summer
  time included), in a table kept in the source (`src/lib/tz_zones.c`,
  written by `tools/gen-zones`: run it again to update the rules); by
  default it follows the network's offset. Local time is converted by
  libpnut (`pnut/tz.h`), not by NuttX's localtime.
- The last good time, and where it came from, is kept in Time's state
  file (`/var/lib/time` on the T-Deck Max, `CONFIG_PNUT_TIME_STATE`), so
  that after a power loss the clock starts near it. Across a reset the
  chip's RTC keeps the time.
- A step of the clock or a change of the zone is told to the alarms
  first, then announced on the `time` topic.

Interface: [Time](../interfaces/time.md). Code: `src/system/wallclock.c`,
`ntp.c`, `src/lib/tz.c`.

!!! warning "Trap: the clock gains in light sleep"
    The RC slow clock that times light sleep runs fast: uncorrected, the
    clock gained 107 ppm of the time slept (about 9 s for a day asleep),
    measured with sleeps of at most 2 s. Single sleeps of about 24 s had
    gained about 0.85 %, a separate measurement; why they differ is not
    known. The board's description gives the sleep clock's rate
    (`sleep_clock`, in ppb); Power hands it to the kernel
    (`BOARDIOC_SLEEP_RATE`), which takes it off each sleep.

## Alarms for the apps

Time keeps the apps' alarms: Clock's alarms and timers, Calendar's
reminders and Reminders' due alerts. They were built before their RFC,
from the apps' notes. Interface: [Alarms](../interfaces/alarms.md),
`pnut.Alarms`, served on `alarms` by the module `alarms` of the system
program. Code:
[`src/system/alarms.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/system/alarms.c)
(the service),
[`alarms_store.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/system/alarms_store.c)
(the rules and the file),
[`alarms_post.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/system/alarms_post.c)
(their notifications, the module `alarms-post`).

| Method | Does |
|---|---|
| Set | an alarm, or a replacement for the app's one of the same id; replacing one that rings or is snoozed ends that (`STOPPED`) |
| Cancel | one of the app's alarms, or all of them (id 0) |
| List | the app's alarms by id, 12 a page; for the system UI and the shell naming no app, every app's, by app and id |
| Stop | ends a ring or a snooze; id 0 every one of the app's, or with no app every app's |
| Snooze | a ring or a snooze, for its own minutes or 1 to 60 given |

An app reaches its own alarms only. The system UI and a command typed in
the developer's shell reach any app's; only they may Snooze. A task that
is no program is told *Denied*; one Service states cannot tell now,
*Unavailable*.

### An alarm

| Field | Is |
|---|---|
| `id` | the app's own; not 0 |
| `label` | up to 64 bytes: shown as it goes off, a notification's title |
| `kind` | `RING` (rings full screen, and vibrates) or `NOTIFY` (a notification) |
| `on` | whether it goes off at all |
| `at` | an instant, seconds since 1970 UTC, up to 2099-12-31 23:59:59; 0 for a wall time |
| `countdown` | `at` counts down from when it was set: a **timer** |
| `minute` | the wall time, minutes since midnight, in the phone's zone |
| `days` | the weekdays it repeats on, bit 0 Monday to bit 6 Sunday; 0 for once |
| `date` | once on a day, `yyyymmdd`; 0 for the next day the wall time comes |
| `snooze` | minutes, 1 to 60; 0 for none. Three snoozes at most |
| `channel` | a notify alarm's notification channel |

The fields from `next` on are Time's, left out of Set: when it goes off
next, when it last went off and for which time, whether it rings,
snoozed until when and how often, and whether it was **missed** as it
last went off (which List shows, and Set clears).

A wall time follows a change of the zone. Each app keeps **32** alarms
at most, every app **96** together (`CONFIG_PNUT_TIME_ALARMS_MAX`, 32 to
1024, about 260 bytes each); past them Set is refused (`FULL`). A time
more than 15 minutes ago is refused (`PAST`); an instant past 2099, or a
wall time with both a date and days, `INVALID`.

### Going off

- **One timer** for the nearest alarm. It wakes the device **2 minutes
  early**, then is armed again to the second; 12 hours is its longest
  wait. It is armed again at every step of the clock and change of the
  zone, and after every Set, Cancel, Stop and Snooze.
- **Up to 15 minutes late** an alarm still goes off: after a restart, a
  step of the clock, or a Set a little late. **Older, it is missed**:
  `MISSED`, "Missed alarm".
- **A ring alarm** rings until Stop or Snooze, and plays Haptics' alarm
  effect while any alarm rings (a device with no motor is logged once).
  Nobody answers for **10 minutes**: it snoozes, if it has a snooze left;
  else it ends `MISSED`. A ring read back after the phone was off, whose
  10 minutes ended more than 15 minutes ago, ends missed at once.
- **A snooze** ends with the alarm ringing again (`DUE`), or missed if
  that is more than 15 minutes late.
- **A repeating alarm** moves to its next time as it goes off. One that
  does not repeat, once done, is turned off and kept if it is a ring
  alarm at a wall time, for the app to set again; one at an instant (a
  timer among them) and a notify alarm are removed.
- **A notify alarm** neither rings nor snoozes: each time it goes off, it
  is a notification (below).

### Timers and a clock that steps

A **timer** is a ring alarm with `at` and `countdown`: Clock hands a
started timer to Time, so that it rings with Clock closed. When the clock
steps, a timer's time moves with it, so the time left stays the same; so
do a snooze's end and when an alarm went off. A wall time follows the
clock and the zone instead.

Times read back from the file after a restart do not move with a step of
the clock, until the alarm is set, snoozed or goes off again in this
run.

!!! info "Why times read back do not move with the clock"
    After a power loss the clock starts behind, and its first step is the
    time the phone was off. A timer read back would move with it, and ring
    as late as the phone was off.

**A clock that was ahead and is put back:** an alarm that went off more
than 15 minutes early by the corrected clock comes again, at most 15
minutes late, while its time is still ahead or only just past; otherwise
it is dropped, without a ring or a missed report. An alarm stopped at
07:00 by a clock 20 minutes fast rings again at 07:00 corrected time.

!!! info "Why 2 minutes early"
    The sleep clock drifts (see the trap above). The timer wakes the
    device early, and Time arms it again, to the second, by the clock as
    corrected then.

### The file

`CONFIG_PNUT_TIME_ALARMS`: `/var/lib/alarms` on the T-Deck Max,
`/tmp/alarms` by default (empty keeps them until a restart only). Every
app's alarms in one file: a header (`palm`, version 1, the count), then
each alarm as a length-delimited `pnut.Alarm`, so that fields added later
read back. It is written on a worker after each change, beside the old
one and renamed over it; read at start, its `.new` if a crash left only
that. A write that fails is logged, and made again with the next change;
as the program stops the file is written on the loop.

### The `alarm` topic

The ringing screen's: each `DUE`, `SNOOZED`, `STOPPED` or `MISSED`, with
the app, the id, the kind, the label, when it was due, a snooze's end
and `seq`, from 1 when Time starts. A new reader gets the last event,
however old; the topic keeps 4 for a reader, so one that sees a gap in
`seq` asks List what rings, is snoozed or was missed. The system UI's
ringing screen (`src/ui/ring.c`) reads it and calls Stop and Snooze.

Ids and apps are logged at info; a label, the owner's text, only at
debug.

## Alarms' notifications

A notify alarm is gone from List once it went off, and the topic may
miss events, so no reader of the topic could post its notification:
Time's program does, through the module `alarms-post`, told of each
event as it happens, before the topic. It posts for the alarm's app (see
[Notifications](notifications.md)).

**A ring alarm** of a wall time (Clock's; a timer's are its app's own):

| Event | Posted |
|---|---|
| Snoozed | "Snoozed until 07:25", titled with its label (or "Alarm"), on the app's `snoozed` channel, ongoing, quietly, with a Stop button (action `stop`); group `snoozed-<id>` |
| Missed | "Missed alarm", its own time (the one it went off for, not when it last rang after a snooze) and label, on `missed`; group `missed-<id>` |
| Rings again, stopped, removed, replaced | the snoozed one taken back |

Opened, either starts the app with the action `open`.

**A notify alarm** (Calendar's reminders, Reminders' due alerts), as it
goes off: on its own channel, titled with its label or, without one, the
time it was due ("07:25"), no text, no button, not ongoing, group
`alarm-<id>`, so that a repeating one's replaces its last. Opened, it
starts the app with the action `alarm`. Missed (more than 15 minutes
late), it is posted the same, quietly, carrying when it was due, by
which Notifications places it. Snoozed and stopped post nothing.

!!! warning "Trap: reminders that went off silently"
    The first poster returned at once for every alarm but a ring one:
    Calendar's reminders and Reminders' due alerts went off with nothing
    posted, though `alarms.proto` said Time's program posts them. A notify
    alarm's post is tested now (`test_post_notify_*`).

Each action carries the alarm's id, 4 bytes, least significant first.
The words are the app's, from its catalogue.

- **The queue:** posts and take-backs wait for Notifications, 40 at most,
  sent one at a time, each kept until answered. A notify alarm's waits
  only while fewer than 32 do (8 places kept for ring alarms) and fewer
  than 16 of its app's; else it goes, the newest. A ring alarm's takes
  any place; the queue full, the oldest notify alarm's goes, or with none
  the oldest, never the one sent. How many went is logged once
  Notifications is reached, never which.
- **Not taken now** (the caller not known yet, Notifications not ready or
  full, no answer): sent again after 2 s, five times at most.
- **Not found** (the app has no manifest, or the channel is not in it):
  a post is logged with the app's id, the status and the code, never the
  label; a take-back of nothing is not logged.
- **Refused for good** (the owner's *Don't allow*, or invalid): logged
  with the status and the code, and dropped.

!!! warning "Trap: a flood of reminders pushed Clock out"
    Notify alarms share the queue with Clock's, and many come due at once:
    Reminders' with no time at 09:00, or every overdue one after a
    restart, told before Notifications is reached. With 12 places the
    oldest went: other apps' reminders, and Clock's "Missed alarm" and
    take-backs. Hence 40 places, 8 kept for ring alarms, and 16 for each
    app.

## The shell

`alarm` lists, sets, removes, stops and snoozes any app's alarms, and
`alarm test` tries a ring or a notification: see
[The shell](../getting-started/shell.md#alarm).

## Testing

- `tests/unit/test_alarms_store.c`: the rules alone: next times, arming,
  steps of the clock (far ones too), late and missed, unanswered rings,
  the limits, the file, the 2099 bound, a clock put back
  (`test_alarms_put_back`, `test_alarms_set_ahead`,
  `test_alarms_back_later`).
- `tests/unit/test_alarms.c`: the module on a test clock: who may, a ring
  with a fake Haptics, the file across a restart, the poster told of
  each event.
- `tests/unit/test_alarms_post.c`: the notifications, with a fake
  Notifications and with the real one (`test_post_real`,
  `test_post_notify_real`, `test_post_notify_missed_real`); the queue's
  rules (`test_post_queue*`).

The apps and labels in the tests are made up.
