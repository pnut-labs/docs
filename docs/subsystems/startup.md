# Start-up

What the T-Deck Max does from a reset or a power-up to the Home screen:
MCUboot, the PSRAM test it decides on, NuttX, the boot screen and the
system UI's first draw. MCUboot and the firmware slots:
[RFC 0013](https://github.com/pnut-labs/design/blob/master/rfcs/0013-firmware-updates.md);
NxInit starting the programs:
[RFC 0006](https://github.com/pnut-labs/design/blob/master/rfcs/0006-manager.md).

| Part | Code |
|---|---|
| MCUboot's screens, and its decision on the PSRAM test | the NuttX fork's [`bootloader/progress.c`](https://github.com/pnut-labs/nuttx/blob/master/boards/xtensa/esp32s3/lilygo-tdeck-max/bootloader/progress.c); its lines are drawn beforehand by `mktext.py` into `progress_text.h` |
| MCUboot calling the board at its start and at its end | the fork's [`mcuboot-board-hooks.patch`](https://github.com/pnut-labs/nuttx/blob/master/tools/espressif/patches/mcuboot-board-hooks.patch) |
| NuttX following MCUboot's decision | the fork's [`esp32s3_start.c`](https://github.com/pnut-labs/nuttx/blob/master/arch/xtensa/src/esp32s3/esp32s3_start.c) |
| The order of the start | [`etc/init.d/pnut.rc`](https://github.com/pnut-labs/pnut-os/blob/master/etc/init.d/pnut.rc) |
| The boot screen | [`src/boot/`](https://github.com/pnut-labs/pnut-os/tree/master/src/boot): `main.c` (the screen), `boot.c` (reading and drawing the picture) |
| The boot screen's picture | [`tests/unit/test_ui_boot.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_ui_boot.c) draws it, `tests/screens/boot.png` keeps it |
| Home's first draw | [`src/ui/ui.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/ui.c) |

The fork's board page,
[lilygo-tdeck-max](https://github.com/pnut-labs/nuttx/tree/master/Documentation/platforms/xtensa/esp32s3/boards/lilygo-tdeck-max),
has the bootloader's side in more detail.

## What the owner sees

| Start | The screen |
|---|---|
| Four starts in five | The glass keeps what it showed before the reset through MCUboot's check of the firmware, some 3 s, and NuttX's start. Then the boot screen: "pnut" with three dots under it. Then Home. |
| One start in five | At once, MCUboot's screen: "pnut" with "Checking memory…" under it. It stays while NuttX tests the PSRAM, about 2.9 s. Then the boot screen, then Home. |
| A start with an update | MCUboot's "Installing the update" (or "Undoing the update"), a bar of ten blocks and "Don't switch off · about a minute" while it swaps the slots ([Firmware updates](updates.md)). Then as above. |

On a start that both tests the PSRAM and swaps the slots, the screens
come in this order: "Checking memory…", the update's screen, then
"Checking memory…" again.

MCUboot's lines are in English only. MCUboot has no fonts and does not
know the owner's language, so each line is a picture drawn beforehand.
The boot screen has no text for the same reason: it shows before Settings
is read.

## The steps

1. **MCUboot**, at the start of the flash, runs first
   ([Flashing](../getting-started/flashing.md)). Early, before it checks
   the firmware, it decides whether this start tests the PSRAM
   (`esp_board_start()`). On a start that tests, it sends the "Checking
   memory…" screen to the panel and does not wait. The refresh takes about
   a second, and runs while MCUboot checks the firmware, some 3 s.
2. If a firmware waits on trial in the second slot, or the one on trial
   was never confirmed, MCUboot swaps the slots and shows its progress
   ([Firmware updates](updates.md)).
3. Just before it starts the firmware (`esp_board_end()`), MCUboot leaves
   its decision for NuttX in the RTC's memory. On a start that tests, it
   first waits for its refresh to end and powers the panel down, so NuttX
   finds the panel idle.
4. **NuttX** starts. It reads MCUboot's decision, clears it, and tests the
   PSRAM if told to. A fault stops the start: NuttX prints
   `SPIRAM test failed` and panics.
5. **NxInit**, NuttX's first task, reads `/etc/init.d/pnut.rc`. First it
   runs the **boot program**, `pnut_boot`, and waits for it. Then it runs
   the board's own `init.rc` (the console, adbd). Then it starts
   pnut-os's programs: the system program first, the others once it is
   ready ([Programs and modules](../architecture/programs.md)).
6. `pnut_boot` writes the boot picture into the screen's frame, asks for a
   full refresh and exits. The panel refreshes from its driver's thread
   while the start goes on.
7. The **ui program** pushes Home. Its first draw is a full refresh, so no
   ghost of the boot picture stays on the glass.

## MCUboot's screens

MCUboot draws two screens of its own, from the board's
`bootloader/progress.c` (`CONFIG_ESP32S3_MCUBOOT_PROGRESS`), built into
MCUboot and never into NuttX. It has only Espressif's HAL and the chip's
ROM: it drives the panel's lines by hand, with no frame buffer, and makes
each row as it sends it. Its lines of text are bitmaps drawn beforehand
by the fork's `mktext.py` (IBM Plex, with FreeType) into
`progress_text.h`.

**A swap's progress.** A title, "Installing the update" or "Undoing the
update", a bar of ten blocks, and "Don't switch off · about a minute"
under it, from the left margin, as the design draws a task that takes a
while.

- The first call draws the whole screen with a full refresh, and waits
  for it.
- Then the blocks fill one at a time, and only the bar is refreshed,
  partially, in a window of its own. A step of the swap takes some 60 ms,
  a partial refresh most of a second, so MCUboot starts the refresh when
  a block fills and goes on swapping. A block that fills while the panel
  is busy waits for the next step.
- At the end MCUboot waits for the last refresh, and leaves the panel
  powered down, showing a full bar, until the boot screen replaces it.
- A wait for the panel lasts 8 s at most, MCUboot's watchdog fed
  meanwhile.

**The memory check.** "pnut" where the boot screen has it, and "Checking
memory…" centred under it, where the boot screen has its dots. MCUboot
starts its full refresh and goes on (see [The steps](#the-steps)).

!!! info "Why MCUboot powers the LoRa radio"
    The LoRa radio shares the panel's bus, and unpowered it loads that
    bus. Before it draws, MCUboot powers the radio through the I/O
    expander if it is off, as it is after a power-up. Only the radio's
    line changes: the modem's stay as they are.

## The boot screen

`pnut_boot` (`CONFIG_PNUT_BOOT`) runs before the system program, and so
before Board: it takes the screen to be the first framebuffer.

```text
pnut_boot [<picture> [<framebuffer>]]
```

The picture is `/etc/pnut/boot.pbm` and the screen `/dev/fb0` unless
given.

- The screen must be 1 bit a pixel (`FB_FMT_Y1`). Any other screen is
  logged and left alone.
- The picture is a PBM (P4) of exactly the screen's size, 240 × 320 on
  the T-Deck Max. It holds `P4`, its width and its height in decimal, one
  white space character, the rows, and nothing after them. A picture with
  comments is refused. The program reads 32 bytes of header at most, plus
  the frame's size.
- In a PBM a set bit is black; in the panel's frame a set bit is white.
  The program inverts each byte as it copies it.
- It asks for a full refresh (`UC8253_IOC_FULLREFRESH`), then sends the
  frame (`FBIO_UPDATE`).
- Whatever fails (no screen, no picture, a picture of another size), it
  logs a warning and exits with success. A start without a boot screen
  is still a start.
- It is not a service: NxInit never restarts it, and Service states never
  sees it.

The picture: white, "pnut" in big (Pnut Pixel Bold, each pixel doubled,
26 px), centred, its middle 24 px above the screen's; under it three
bullets (U+2022) in the text, Pnut Pixel at 13 px
([Fonts](../system-ui/fonts.md)).

!!! info "Why a boot screen"
    E-paper keeps its picture without power. After a reset the glass went
    on showing whatever it showed before, Home or an app, until the system
    UI drew again, so the phone looked frozen.

!!! info "Why a full refresh, and why it is quicker"
    The glass still shows the picture from before the reset, and a partial
    refresh over it would leave a ghost. The panel's driver begins the
    first refresh after a reset with a clear to white, as nothing is known
    of the glass. A first refresh that is full needs no clear, so it goes
    out alone, about a second sooner.

!!! info "Why the boot program does not wait for the panel"
    NxInit waits for the boot program, and the rest of the start waits
    behind it. The UC8253's driver refreshes from a thread of its own
    (`LCD_UC8253_ASYNC`), so the start goes on during the refresh. The
    T-Deck Max's fragment names that option so that the build stops if it
    is ever turned off, rather than leave NxInit waiting for the panel.

!!! warning "Trap: 2 KB of stack is short"
    The boot program may log, through the system log, and 2048 bytes of
    stack are not enough for that on Xtensa's windowed ABI. The UC8253
    driver's thread found this out. `CONFIG_PNUT_BOOT_STACKSIZE` is 4096,
    taken only while the program runs.

### Changing the picture

`tests/screens/boot.png` is the picture's one source.

- `test_ui_boot` draws it with LVGL in the system UI's fonts and theme.
  `make test` compares the drawing with the kept image, like every other
  screen ([Testing](../testing/index.md)).
- After looking at a new drawing, `make screens` keeps it.
- At every build, `tools/stage-etc.sh` turns the kept image into the
  image's `/etc/pnut/boot.pbm` (`tools/screens.py pbm`).

So a change of a font fails the screens check until the new picture is
looked at and kept.

MCUboot's "pnut" is a separate drawing. It is a bitmap that the fork's
`mktext.py` makes with FreeType, placed where the boot screen has its
word. The screens check does not cover it: a change to the word on the
boot screen needs the same change in the fork, or the word jumps between
the two screens.

## The PSRAM test

NuttX's PSRAM test (`CONFIG_ESP32S3_SPIRAM_MEMTEST`) writes and reads back
a word in every 32 bytes of the 8 MB before NuttX starts: about 2.9 s on
the phone. With `CONFIG_ESP32S3_MCUBOOT_MEMTEST_EVERY` set to N (5 on the
T-Deck Max), MCUboot decides which starts run it: one start in N.

**The count.** MCUboot keeps 16 bytes at the end of the RTC's slow
memory, from `0x50001ff0`. NuttX's memory map leaves them out.

| Word | Holds |
|---|---|
| 1 | a magic number, `MCNT`: a count was written here |
| 2 | the count of starts |
| 3 | the count's complement |
| 4 | the decision for NuttX: `MEM1` (test) or `MEM0` (skip) |

**The decision.** At each start MCUboot reads the block:

- When the magic number and the complement are right, it adds one to the
  count.
- Otherwise it starts a new count at a random number from 0 to N − 1,
  from the chip's random number generator.
- This start tests when the count is a multiple of N.

So while the count is kept, every Nth start tests. When it is lost, one
start in N tests, at random. A reset keeps the count unless the RTC loses
its power. After a power-up the memory holds noise, and the decision is
random.

**The hand-off.** Before it starts NuttX, MCUboot writes its decision to
the block's last word. Early in its start, NuttX reads that word and
clears it, then tests or skips as told. With no word there (from an older
MCUboot), NuttX tests at every start, as it always did.

!!! info "Why one start in five"
    The test took most of the time between MCUboot and NuttX. Skipped at
    every start, a faulty PSRAM would show only as programs that crash.
    At one start in five, a fault still stops a start, and the other
    starts are about 2.9 s quicker.

!!! info "Why MCUboot decides"
    NuttX runs the test in its earliest start-up code, before any driver,
    so it cannot show anything while it tests. MCUboot already drives the
    panel by hand, for a swap's progress, so it decides and says so on the
    screen.

!!! info "Why a magic number and a complement"
    After a power-up the RTC's memory holds noise. The two tell a count
    that MCUboot wrote from noise that happens to look like one.

!!! warning "Trap: an update does not change MCUboot"
    An update goes into the second slot and never writes MCUboot, at the
    start of the flash; `make tdeck-max flash` does. Firmware that expects
    MCUboot to decide, on a phone whose MCUboot is older, gets no word: it
    tests the PSRAM at every start, and no "Checking memory…" screen
    shows.

### Reading the count

MCUboot logs each step on the console, the same USB port as the shell,
before NuttX runs; NuttX's own line follows, printed straight to the
console too. The fork's board page gives them as:

```text
[esp32s3] [INF] PSRAM test: reset reason 3, counted start 10, 1 in 5: test
[esp32s3] [INF] PSRAM test: screen sent in <ms> ms
[esp32s3] [INF] PSRAM test: refresh begun <ms> ms ago, waited <ms> ms
[esp32s3] [INF] PSRAM test: NuttX told to run it
SPIRAM test: run, as MCUboot says
```

- `counted` marks a start that found the count; `random`, one that did
  not. The number after it is the count, and `test` or `no test` the
  decision.
- On a start that skips, MCUboot says `NuttX told to skip it`, and NuttX
  `SPIRAM test: skipped, as MCUboot says`.
- `SPIRAM test: no word from MCUboot` is NuttX finding no decision.

## Options

| Option | Where | T-Deck Max | Does |
|---|---|---|---|
| `CONFIG_PNUT_BOOT` | pnut-os, `src/boot/Kconfig` | on | the boot program; needs `PNUT_LIB` and `VIDEO_FB` |
| `CONFIG_PNUT_BOOT_STACKSIZE` | pnut-os | 4096 (the default) | its stack, in bytes |
| `CONFIG_LCD_UC8253_ASYNC` | the fork | on | the panel's driver refreshes from a thread of its own |
| `CONFIG_ESP32S3_SPIRAM_MEMTEST` | NuttX | on | the PSRAM test |
| `CONFIG_ESP32S3_MCUBOOT_MEMTEST_EVERY` | the fork | 5 | 0 (the default): NuttX tests at every start; N, up to 1000: MCUboot decides, one start in N. Needs `ESP32S3_MCUBOOT_PROGRESS` and `ESP32S3_SPIRAM_MEMTEST` |
| `CONFIG_ESP32S3_MCUBOOT_PROGRESS` | the fork | on | MCUboot draws on the panel: a swap's progress and the memory check (the board's `bootloader/progress.c`) |

All but the stack's size, left at its default, are set in the T-Deck
Max's `configs/tdeck-max/fragment.config`.
The T-Deck Max's build makes MCUboot after the firmware
(`make -C nuttx bootloader`), from the same configuration.

- `ESP32S3_MCUBOOT_PROGRESS` is MCUboot's alone: never built into NuttX.
- `ESP32S3_MCUBOOT_MEMTEST_EVERY` is read on both sides. MCUboot counts
  and decides; the firmware leaves MCUboot's 16 bytes out of its memory
  map, and reads the decision.

## Tests

| Test | Checks |
|---|---|
| `tests/unit/test_boot.c` | reading the PBM, the files it refuses, drawing with the bit order and the stride, the wrong size, loading a file |
| `tests/unit/test_ui_boot.c` | the picture, drawn in the UI's fonts and compared with `tests/screens/boot.png`; the boot program's drawing of its PBM equals LVGL's frame |
| `tests/unit/test_uc8253.c` | the real panel driver around a fake panel: a first full refresh is one refresh, a first partial one still clears, a first refresh that hangs recovers. Built only where the `nuttx` submodule is checked out, so not in GitHub's unit job |
| `tests/unit/test_ui_ui.c` | the system UI's first draw is a full refresh |
