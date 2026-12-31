# Programs and modules

pnut-os is a few **programs**, each a NuttX task started by NxInit, each
running several **services** as **modules** of one event loop
([RFC 0007](https://github.com/pnut-labs/design/blob/master/rfcs/0007-services.md)).
`etc/pnut/programs` says which:

| Program | Services |
|---|---|
| `pnut_system` | Service states, Settings, Power, Time and the apps' alarms (with their poster, `alarms-post`), Notifications, Board, the log |
| `pnut_telephony` | Telephony (the modem, SMS, mobile data) |
| `pnut_network` | Wi-Fi, Network |
| `pnut_radios` | Radio (LoRa) |
| `pnut_mesh` | [the mesh layer](../subsystems/mesh.md) |
| `pnut_meshcore` | `org.pnut.mesh.mc`: [MeshCore](../subsystems/meshcore.md), a provider of the mesh layer |
| `pnut_sensors` | Location (GNSS), Motion |
| `pnut_data` | Messages, Contacts (with the call history's feed, `calls-feed`, and the missed-call notice, `phone-notify`), Storage |
| `pnut_media` | Haptics, Audio |
| `pnut_ui` | the system UI, Input |

Each built-in app is a program of its own, named by its id
(`org.pnut.messages`, `org.pnut.phone`, …), whose one service is the app;
it owns no settings of the system's ([App hosting](../system-ui/apps.md)).

The file also names services not built yet (Bluetooth, the camera, a second
mesh's provider, …): a program that does not run yet is harmless there.

!!! info "Why few programs, many modules"
    In NuttX's flat build every program shares one address space and the
    internal RAM is small (see [Memory](memory.md)).
    A program costs a task, its stack and its loop's buffers; a module
    costs a struct. Services that belong together share a program, and a
    crash takes down only that program.

## Starting and readiness

NxInit (NuttX's first task) reads `etc/init.d/pnut.rc` and starts the
programs. A program creates its loop, adds its modules, and runs the loop;
each module says when it can serve (`pnut_module_ready()`), and the program is
ready once all are — NxInit is told, and Service states knows (RFC 0006). The
mesh layer starts once the system program is ready, and MeshCore once the mesh
layer is. Both are ready as soon as their loop runs, whatever else is missing,
since an update is confirmed only once every program is
([Firmware updates](../subsystems/updates.md)). Stopping (`SIGTERM`) lets each
module finish in order, within `CONFIG_PNUT_LIB_FINISH` (2 s). A program that
runs a background job has to tell it to stop
([Telling it to stop](loop.md#telling-it-to-stop)).

## Priorities

Every program runs at NuttX's default priority, 100, and so do its workers.
Of the threads that have work, the one with the highest priority runs;
those of one priority take turns. The main ones on the T-Deck Max:

| Priority | What runs there |
|---|---|
| 246 | Audio's output, which feeds the speaker |
| 224 | NuttX's high-priority work queue |
| 120 | Wi-Fi's network device (`CONFIG_ESPRESSIF_WIFI_NETDEV_PRIORITY`) |
| 110 | the decoder of a stream Audio plays (`CONFIG_PNUT_AUDIO_STREAM_PRIORITY`); the GNSS receiver's driver thread |
| **100** | every program and its workers; NuttX's low-priority work queue; the e-paper driver's thread |
| 50 | a [background job](loop.md#background-jobs), while a worker runs it (`CONFIG_PNUT_LIB_BACKGROUND_PRIORITY`) |
| 0 | the idle task |

A new program keeps the default (`PRIORITY = SCHED_PRIORITY_DEFAULT` in its
`Makefile`): a background job stays out of the way of every program only
while all of them are above it. `tests/tools/test_priorities.py` checks
that, and that no target's fragment sets a priority under 100 for one of
NuttX's own threads.

## Who a caller is

A service knows its caller's task from `SO_PEERCRED`; Service states' `Who`
turns the task into its program's name, and says whether it was typed in a
developer's shell (`console` or `adbd`, RFC 0012), and whether the program has
a permission. Settings, Time, the log, Telephony, Wi-Fi and the system UI
decide what a caller may do from its name. Contacts and the mesh layer's calls
go by [permissions](ipc.md#permissions) alone; Radio, Messages, and the mesh
layer's side of its providers by both.

## The settings' owners

Each service owns the settings named after it (RFC 0025): `etc/pnut/programs`
tells Settings which program runs which services, so a program reaches its
own services' settings only. Every module whose loop has levels also owns
its log level, `log.level` ([Logging](logging.md)).
