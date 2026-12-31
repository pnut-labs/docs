# Service states

Service states, in the system program, knows which programs run, which
task is which program, and whether each is ready
([RFC 0006](https://github.com/pnut-labs/design/blob/master/rfcs/0006-manager.md)).
It keeps one watch on NxInit's control socket and answers from it, so
that no other program speaks NxInit's protocol.

Interface: [Services](../interfaces/services.md). Code:
[`src/system/states.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/system/states.c),
the programs' table in `programs.c`; the update's confirm in
`firmware.c`.

## The methods

- **List**, **Get**: the services, 8 a page in the order of their names,
  or one, with its state (`STOPPED`, `STARTING`, `READY`, `STOPPING`,
  `RESTARTING`) and task.
- **Who**: a service asks it who a caller is, from the caller's pid
  (`SO_PEERCRED`): the program's name, or that it was typed in a
  developer's shell (`console`, `adbd`). A task the watch has not shown
  yet, such as a program just started, is asked of NxInit directly, 1 s
  at most; after a failed ask, NxInit is not asked again for 1 s. The
  request may name a permission, and the answer then says whether the
  program has it (`permitted`), by [the table](#the-programs-table). A
  shell's command has every one.
- **Start**, **Stop**: a start or stop passed to NxInit; only the system
  UI and the system program may call them. Start is done when NxInit has
  started the task, not when it is ready; Stop when NxInit has signalled
  it. The system UI starts and stops the apps through them
  (`src/ui/host.c`; see [App hosting](../system-ui/apps.md)).
- A program is ready once every module of its loop is; NxInit is told.
- After an update, the system program confirms the new firmware once
  every program has stayed ready for 10 s
  ([RFC 0013](https://github.com/pnut-labs/design/blob/master/rfcs/0013-firmware-updates.md)).

## The `services` topic

Each change of a service's state, with its task and `seq`, which counts
the messages from 1 when the system program starts. A reader who sees a
gap, or a smaller `seq`, has missed changes and lists the services
again. The system UI follows it to see an app's task start and end.

**A start that Who found** is published too. Who's lookup changes the
table at once: a stopped or restarting service becomes `STARTING` with
the task found; one already up takes the new task, its state kept. Get,
List and Who answer from the table. The topic, though, keeps NxInit's
order:

- The lookup publishes nothing itself. The start is held for NxInit's
  own line about that service, and published then, even when that line
  says the same. A start, a crash and a new start are told in that
  order, never the new start first.
- A line about the same service with another task, or none, read on a
  whole watch while a start is held, is older than the start: it is
  published as it is, once, and the table stays on the start found.
- When the watch is lost, a start held from before is published just
  before the first line of the fresh list that differs from it. A start
  Who finds after the loss is held for NxInit's own line, and dropped if
  that line differs.
- A whole list that does not name a service ends what was held for it:
  the service is published stopped. The table never stays on a task
  NxInit has since reported gone.
- A line the same as the last thing the topic carried for that service
  is not published again.

A program's new task found by Who also starts the 10 s wait for the
firmware's confirm again, though the table keeps it `READY`: the line
saying the old task crashed may still be unread.

!!! info "Why a start Who found is published"
    Before, a start that Who found ahead of NxInit's line was never
    published: the line found the table already up to date. The system UI
    follows the topic to see an app's task start and end, so an app that
    died before it opened was counted as a crash only at the Open's 10 s
    deadline. Now it is counted at once.

## The programs' table

`etc/pnut/programs` (`CONFIG_PNUT_PROGRAMS_PATH`) says which services
each program runs (see [Programs and modules](../architecture/programs.md)),
and which permissions it has:

```text
ui            ui input +radio.lora
```

A word with `+` before it is a **permission**
([RFC 0009](https://github.com/pnut-labs/design/blob/master/rfcs/0009-packages.md)).
A service is one program's; a permission may be many programs'. Those asked
for today:

| Permission | Lets a program | Asked by |
|---|---|---|
| `radio.lora` | open the LoRa radio, once the owner chose the program | [Radio](radio.md#who-gets-the-radio) |
| `contacts.read`, `contacts.calls`, `contacts.write` | read who the contacts are; read the call history; change either | [Contacts](contacts.md#who-may) |
| `messages.read` | read every conversation | [Messages](messages.md#who-may-do-what) |
| `messages.send.<transport>` | send over that transport | Messages |
| `messages.carry.<transport>` | be that transport | Messages |
| `mesh.nodes` | see the LoRa nodes heard | [the mesh layer](mesh.md#who-may) |
| `mesh.manage` | see and change the owner's node and channels, advertise, make an identity | the mesh layer |
| `mesh.provider` | speak a mesh on the air for the layer | [the mesh layer](mesh-provider.md) |
| `motion.shake` | have the owner's shake counted for a new key | [Motion](motion.md#a-shake-for-a-new-key) |

The two of Messages with `<transport>` are families: one permission for each
transport, whose name ends it. In the interface, such a permission ends in
`.*` (`messages.send.*`).

Service states reads the table at start, into the system's heap: **4096
bytes, 48 programs and 128 services** at most, the permissions counted
among the services, the names 63 characters, a permission's 79. Each built-in
app is a program of its own. Each module of a program that gives its modules log levels of
their own is one of its services: its level is a setting it owns (Time's
`alarms-post`, the data program's `calls-feed` and `phone-notify`).

**Room for who asks.** A part of a program that asks Who holds a connection to
Service states for as long as it runs. There are 12
(`CONFIG_PNUT_STATES_CONNS`), of about 12 KB each; one more is closed as it
comes, and that part can tell none of its callers. NxInit's services have room
for 32 (`CONFIG_PNUT_STATES_SERVICES`). Whoever adds a part that asks, or a
program, raises the count when the check below says so.

!!! warning "Trap: a table past its limits"
    The table held 1024 bytes and 16 programs. The apps, a program each,
    took it past both, and Service states loaded no table at all: every
    program a stranger to Settings, every service's settings refused ("not
    the caller's") and left at their defaults. Found on the device. The
    limits were raised, and `tests/tools/test_programs_table.py` now
    checks the table against the source: each such module among its
    program's services, each of NxInit's services a program of the table,
    each permission one that a method in `proto/` asks for, or one of a
    family it asks for (so a misspelt one fails), and room for them all, for
    NxInit's services and for the connections of those that ask Who among it.

## Testing

`tests/unit/test_states.c` runs Service states against a fake NxInit, on
the computer and in NuttX's simulator. Each case of a start found by Who
(`test_states_who_*`) is checked against the exact order of the messages
on the topic. It also loads a table that fills the text but its end,
and one a byte too long.

!!! warning "Trap: the simulator's topic keeps the last test's message"
    NuttX's topic gives a new reader its latest message, and in the
    simulator that is the previous test's. The fixture ignores what comes
    before its own Service states has published, or is numbered past it.
