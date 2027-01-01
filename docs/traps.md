# Device and tooling traps

Things that bit us, gathered in one place; each subsystem's page has its
own. The hardware itself — its parts, pins and their quirks — is
described on the board's page in the NuttX fork:
[lilygo-tdeck-max](https://github.com/pnut-labs/nuttx/tree/master/Documentation/platforms/xtensa/esp32s3/boards/lilygo-tdeck-max).

## USB and the serial port

!!! warning "Never open the port while the chip sleeps"
    On battery the ESP32-S3 light-sleeps, and its USB goes with it.
    Opening the serial port then once made the computer give up on the
    device until it was unplugged. Tests that run on battery wait a fixed
    time before talking to the device again.

!!! warning "The port stays while the device is gone"
    The computer does not drop `/dev/ttyACM0` when the chip disconnects its
    USB: a script cannot wait for the port to vanish. Wait fixed times.

!!! warning "A new name after re-enumeration"
    After the USB link comes back, the port may be `/dev/ttyACM1`.

## Power

!!! warning "Never cut USB power from the console"
    Setting the charger's EN_HIZ (USB power cut, to measure the battery)
    takes the console with it. If the line restoring it is never written,
    the device stays on battery with its USB dead until a key or a reset.
    Start a separate restore on the device first, and check the script
    before running it.

## The modem

!!! warning "Never send `AT+ICF`"
    The modem reports `2,2`, which matches the chip's 8N1. `AT+ICF=3,0`
    cut the link until the modem was powered off and on.

!!! warning "Band and mode experiments"
    `AT+CNMP` and `AT+CNBP` can leave the modem searching for a network it
    never finds, drawing ~80 mA and not answering. Telephony's setup
    restores them at its start, but don't experiment with them on a phone
    in use.

## Memory

!!! info "Two heaps"
    The kernel's heap, **Kmem** in `free`, is in the ESP32-S3's internal
    RAM; the programs' heap, **Umem**, is the 8 MB PSRAM. Kmem runs out
    first: note `free` before and after a test. See
    [Memory](architecture/memory.md).

!!! warning "A static is internal RAM, all the time"
    In the flat build every program's statics sit in the internal RAM
    whether it runs or not: put a program's state on its heap. See
    [Memory](architecture/memory.md#writing-code-that-keeps-it).

!!! warning "A stack too small resets silently"
    A task's stack overflow can show as a reset loop with nothing printed:
    USB enumerates, writes time out, no prompt. A board init thread's stack
    of 2 KB did this once. On the Xtensa's windowed ABI, 2048 bytes are too
    few for a thread that logs through the system log.

!!! info "The PSRAM is tested at one start in five"
    MCUboot has NuttX test the PSRAM at one start in five, not at every
    start ([Start-up](subsystems/startup.md#the-psram-test)). On the other
    starts a faulty PSRAM shows only as programs that crash. MCUboot's
    console line at a start says whether that start tested.

## Debugging with JTAG

!!! warning "Never leave hardware breakpoints armed"
    Killing gdb and OpenOCD can leave IBREAKENABLE and DBREAKC set. Without
    a debugger the next thread to hit one traps forever, `Ready` in `ps`
    and never running. End every session with `delete`,
    `monitor reg ibreakenable 0`, `monitor reg dbreakc0 0`,
    `monitor reg dbreakc1 0`, `monitor resume`, `detach` — or reset the
    board.

## The radios

!!! info "2.4 GHz only"
    The ESP32-S3's Wi-Fi is 2.4 GHz only: a phone's hotspot must offer it
    (on an iPhone, *Maximize Compatibility*).

## Languages

!!! warning "A catalogue mapped by a program that exits"
    NuttX's gettext freed a catalogue's mapping when the program that made
    it exited; the fork's reads it into the heap. See
    [Languages](system-ui/languages.md#traps).

!!! warning "English searched the flash at every string"
    With `LANG` unset, NuttX's gettext looked for a catalogue at every
    `_()`; the fork's does not. See
    [Languages](system-ui/languages.md#traps).

!!! warning "A pack is printf formats"
    A wrong pack could crash a program at every start, so each program
    checks it first. See
    [Languages](system-ui/languages.md#the-check-of-a-pack).

!!! warning "A letter the fonts lack is left out"
    A letter outside the fonts is dropped without a sign. See
    [Languages](system-ui/languages.md#marking-strings).

## Programs and calls

!!! warning "`svc start` while it still stops"
    `svc stop` answers `ok` as the program is asked to stop, not when it has
    ended. A `svc start` that comes before that finds it running, does nothing,
    and answers `ok` too: the program then stays stopped. In the simulator a
    program ends so fast that this shows only now and then, with both commands
    on one line or in a script. On a phone the telephony program switches the
    modem off first, which takes seconds. Wait until `svc state` says `stopped`.

!!! warning "A call without an answer keeps its place"
    A call that timed out counts among those under way until its late answer
    comes or the connection ends, and past 8 of them a connection takes no
    more. See [IPC](architecture/ipc.md#calls-in-flight).

!!! warning "A topic's last word is there after its program"
    A program that crashed leaves what it said last, and a new reader takes it
    for the present. See [Topics](architecture/topics-settings.md#topics).

## The simulator

!!! warning "No program's files in the computer's folder"
    `/data` is the folder the simulator was started in. There a file whose
    path is longer than 7 characters cannot be renamed
    (`mv: rename failed: 2`), and each file that a program writes is renamed
    into its place. So a program's folder stays in `/tmp`, the simulator's
    memory. To keep the files, stop the programs and copy `/tmp` out, and back
    after the next start, as `restart()` in
    [`tools/sim-mesh-test.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/sim-mesh-test.py)
    does.

!!! warning "A letter twice in a line you typed"
    On a busy computer the simulator's console now and then shows a letter of
    a typed line twice (`messages shoow`). The command runs as it was typed,
    and its answer is whole. A script should compare the answers, not the
    echo.

!!! info "Its random numbers"
    NuttX's software generator gives the same numbers at each start. Two
    simulators would make the same keys, and be one node on a mesh. So
    `etc/init.d/pnut.rc` seeds it from the computer's `/dev/urandom`, on `sim`
    alone. A key made there is a test's all the same.

## Sensors

!!! warning "`SNIOC_SET_INTERVAL` takes the time itself"
    Not a pointer to it, as its header says. See
    [Motion](subsystems/motion.md#traps).

## Unit tests

!!! warning "A test's flags go in TEST_CFLAGS"
    Flags in a test target's `CFLAGS` would reach the objects every other
    test links. See
    [Testing](testing/index.md#how-the-unit-tests-are-built).

!!! warning "The objects don't depend on the Makefile"
    After an edit of the flags in `tests/unit/Makefile`, remove
    `build/unit`. See
    [Testing](testing/index.md#how-the-unit-tests-are-built).

!!! warning "`test_uc8253` runs only with the nuttx submodule"
    CI's unit job leaves it out: run it locally after a change of the
    e-paper driver or its submodule. See [Testing](testing/index.md#ci).

## Audio

!!! warning "Each buffer handed to the I2S glitches"
    On the ESP32-S3's I2S driver each buffer handed over is heard as a
    small glitch. In buffers of 21 ms every sound was distorted. Audio
    hands over 170 ms at a time, under 6 buffers a second, and a sound
    then waits up to 0.7 s behind them (see
    [Audio](subsystems/audio.md#the-output)).

!!! warning "A failing I2S looks like played buffers"
    When the kernel's internal heap is short, the I2S driver cannot
    allocate the buffer its DMA needs and hands each buffer straight back,
    emptied as a played one is, saying nothing else. A high-priority thread
    that queues them again without a wait starves every thread below it.
    Audio times each 16 buffers and stops when they come back in less than
    half the time they play.

!!! warning "Buffers kept past a stop"
    When a stop's buffers do not all come back, the driver may still use
    them: they can be neither queued again nor freed. Audio then marks its
    output broken until the media program starts again.

## Files on flash

!!! warning "NuttX's rename removes the old file first"
    On NuttX, `rename()` onto an existing file removes that file before
    it renames the new one. A rename that fails then leaves the new file,
    synced, as the only copy. The apps' journal
    (`src/apps/common/journal.c`) puts such a file in place before it
    writes anything else, and Notes' store does the same with its `.save`
    file. Files refuses a rename onto a name already taken, and a change
    of a name's letters' case alone, which FAT finds to be the same file.
    A store that writes `<name>.new` and renames it looks for
    `<name>.new` when `<name>` is not found, as the
    [Radio app's](apps/radio.md#favourites) files and libpnut's
    [sealed key files](architecture/crypto.md#keys-in-a-sealed-file) do. See
    [Calendar](apps/calendar.md), [Notes](apps/notes.md) and
    [Files](apps/files.md).

## Cryptography

!!! warning "libsodium's random bytes belong to one program"
    libsodium keeps `/dev/urandom` open in a static, which all programs
    share, while the open file is one program's own. Take random bytes with
    `pnut_random()`. See
    [Cryptography](architecture/crypto.md#the-calls).

!!! warning "Espressif's Wi-Fi code reads NuttX's Mbed TLS options"
    The Wi-Fi has an Mbed TLS of its own, under other names, configured by
    macros named as nuttx-apps' `CONFIG_MBEDTLS_*`. It sets most of them
    itself, but not all: with nuttx-apps' defaults, `CONFIG_CRYPTO_MBEDTLS=y`
    turns on DTLS and others in the Wi-Fi's code. The T-Deck Max's
    `fragment.config` turns those off: look at its list again when you add
    an `MBEDTLS` option.

## Network code

!!! warning "Closing a socket wakes no one"
    On NuttX, closing a socket that another thread is waiting on does not
    wake that thread: files are counted, and stay open while a call uses
    them. To cancel a blocking wait, poll an eventfd together with the
    socket and write the eventfd, as libpnut's HTTP client does
    ([HTTP client](subsystems/network.md#timeouts-and-cancel)).

!!! warning "A name's lookup cannot be cancelled"
    `getaddrinfo()` blocks until NuttX's DNS client gives up after its own
    retries; nothing interrupts it. Never wait on an event loop for a
    thread that may be in one: Audio never waits for a stream's threads,
    and frees them once they end.

!!! warning "Wi-Fi's receive thread below the programs"
    At priority 100, Wi-Fi's network device handed what it received to the
    network stack behind busy programs, and an internet radio's stream
    starved and failed. The T-Deck Max's `fragment.config` sets the NuttX
    fork's `CONFIG_ESPRESSIF_WIFI_NETDEV_PRIORITY` to 120.
