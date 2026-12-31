# Memory

The T-Deck Max's ESP32-S3 has two kinds of RAM: its **internal RAM**, on
the chip, small and shared with the kernel, and an **8 MB PSRAM** beside
it. pnut-os runs as NuttX's flat build: every program shares one address
space, and the internal RAM is the one that runs out first.

## Where things go

| Memory | What it holds |
|---|---|
| Internal RAM | the kernel; every program's statics (`.bss`, `.data`), all the time, whether the program runs or not; the kernel's heap (**Kmem** in `free`), from which the kernel takes what it allocates |
| PSRAM, 8 MB | the user heap (**Umem**): what the programs `malloc()` and `calloc()`, and their stacks; a command's stack while it runs; gettext's catalogues of the language in use; the e-paper's frame buffers |

So every byte a program keeps in a static is a byte less of the kernel's
heap, for as long as the device runs. A program's state belongs on its
heap.

The stacks, from the PSRAM (each program's Kconfig default, in bytes):

| Stack | Bytes |
|---|---|
| `pnut_system`, `pnut_telephony`, `pnut_network`, `pnut_data`, `pnut_mesh`, `pnut_ui`; the Calendar, Reminders and Chess apps; a shell command | 8192 |
| `pnut_media`, `pnut_radios`, `pnut_meshcore`, `pnut_sensors`; the Messages, Phone, Clock, Notes, Files, Calculator, Radio, Weather and Twofold apps | 6144 |
| `pnut_boot`, for the moment it runs | 4096 |
| a worker: libpnut's default, the radios' and the sensors' | 4096 |
| a worker: the network's, the data program's, the mesh layer's, MeshCore's, Notes', Files' | 6144 |
| a worker: the Radio app's, Weather's | 8192 |
| a worker: Chess's, for its search; `chessbench`'s thread, for the same | 16384 |
| mobile data's pppd thread | 6144 |

The system UI's 8192 bytes leave room: it used 4496 at most through Home,
Menu, its folders and a placeholder, measured on the device on
2026-11-15, before the apps.

**The mesh's two programs on the heap,** by the device's compiler, not
measured on the phone: the layer 72 KB, 16 KB for its keys' file, and 70 KB
for each mesh with 350 nodes; MeshCore 30 KB, and 53 KB for its own table of
as many. They keep nothing in a static.

A [job](loop.md#jobs), a background one too, runs on its worker's stack:
a program whose jobs need more than 4096 bytes sets `stacksize` when it
makes its loop.

!!! warning "Trap: 2 KB is not enough to log"
    On the Xtensa's windowed ABI, 2048 bytes are too few for a thread
    that logs through the system log (the e-paper driver's thread found
    it). A stack overflow can show as a reset loop with nothing printed.

## The internal RAM budget

The native apps need internal RAM, and there was little left
([issue 180](https://github.com/pnut-labs/pnut-os/issues/180)).
[Pull request 181](https://github.com/pnut-labs/pnut-os/pull/181) freed
77 KB: the kernel's heap free at boot, measured on the phone, went from
**23,096 to 100,632 bytes**.

| Moved out of internal RAM | Size | How |
|---|---|---|
| the radios program's state (Radio) | 12.1 KB | `calloc()` at start, from the PSRAM |
| the sensors program's state (Location, Motion) | 7.7 KB | the same |
| the media program's state (Haptics) | 5.2 KB | the same |
| the Bluetooth LE controller | 22.5 KB in all, 18 KB of it IRAM | not built (`CONFIG_ESPRESSIF_BLE` off) |
| the e-paper driver's frame and glass | 19.2 KB | in the PSRAM (the NuttX fork, pnut-labs/nuttx#63) |
| `/dev/fb0`'s framebuffer | 9.6 KB | the same |

The device build's use of `dram0_0_seg`, the internal RAM's data
region, went from 225,356 to 177,756 bytes, before the fork's change.

These are measurements at that pull request, not a promise for master:
with the apps' first wave, the Radio app's library and Twofold built, the
kernel's heap had 93,544 bytes free at boot (the test images of
[pull request 192](https://github.com/pnut-labs/pnut-os/pull/192)).
Issue 180 names the next candidates for the PSRAM: sockets and pipes,
the file system's heap, uORB.

!!! info "Why Bluetooth LE is off"
    The board's configuration built the ESP32-S3's controller, but nothing
    started it and no pnut-os code uses it. It stays off until the
    Bluetooth work; Wi-Fi's coexistence with it and `/dev/ble_en` go with
    it. NuttX's own Bluetooth stack stays, idle without a controller. The
    board's description (`board.toml`) keeps its Bluetooth part: it
    describes the hardware.

## Writing code that keeps it

- **A program's state** goes on its heap: `calloc()` at start, `free()`
  at exit; no memory is a start failure, as in every program (see
  [`src/radios/main.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/radios/main.c)).
- **Large requests** (a UI `Show`: a List is up to 3.5 KB) live in that
  state, on the heap, as the apps and `uidemo` keep theirs.
- **A background job allocates nothing:** the heap has one lock, which
  every program shares. The loop allocates before it submits the job
  ([The rules](loop.md#the-rules)). So Chess's engine, about 43 KB and a
  table of 256 KB, is made before the first think, and kept.
- **A table never written** is `const`: it stays in flash.
- `make ram-check` before a pull request that adds a program or a large
  structure.

On the device, `free` shows both heaps: note it at boot, with the app
open, and before and after a test.

## `make ram-check`

```sh
make tdeck-max ram-check   # builds the device, then checks its map
make ram-check             # checks the last device build's map
```

It runs
[`tools/ram_statics.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/ram_statics.py)
on `nuttx/nuttx.map`:

```
ram_statics.py <nuttx.map> <pnut-os's root> [limit, bytes]
```

- For each object compiled from pnut-os's `src/` (nuttx-apps names an
  object after its source and the directory it was compiled in), it adds
  up the sections the map places in `dram0_0_seg`: `.bss`, `.data`,
  `COMMON` and anything else there.
- An object with more than **1024 bytes** fails the check. The failing
  objects are listed with their sections, the biggest first, and the
  advice: *A program's state goes on its heap (calloc() at start, in
  external RAM); a table never written, const (flash).*
- When none is over, it prints how many objects it found, what they hold
  together, and the largest.
- Exit status: 0 when none is over, 1 when some are, 2 when the map
  cannot be read: no map, not an ESP32-S3 build's (no `dram0_0_seg`), or
  no object of this tree in it.
- The objects' names carry the path of the tree they were built in: a
  map built in another checkout has none of this one's, and the check
  stops with status 2 rather than pass anything. Build the device in the
  same tree first.
- Only Python's standard library; its tests are
  `tests/tools/test_ram_statics.py`, which `make test` runs.
- CI builds the device but does not run `ram-check`.

At pull request 181 all 213 objects held 441 bytes together; at
[pull request 191](https://github.com/pnut-labs/pnut-os/pull/191), 278
objects, the largest 446 bytes.

## The QEMU target

The QEMU machine has no PSRAM: about 340 KB of heap in all. Its
configuration keeps each service to three connections
(`CONFIG_PNUT_LIB_CONNS=3`) with the smallest send buffer
(`CONFIG_PNUT_LIB_SENDBUF=4096`): about 40 KB is left, room for the
system program alone.
