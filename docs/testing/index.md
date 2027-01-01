# Testing

| Command | Runs |
|---|---|
| `make test` | the unit tests on the computer (cmocka); the system UI's screens compared with the images kept; the tools' tests (`tests/tools`); and the check of every catalogue of every language |
| `make screens` | the screens' tests alone, then keeps what they drew as the images in `tests/screens` |
| `make sim test` | libpnut's tests, and the system program's (Board, Power, Settings and its cache, Service states, Time's clock), inside NuttX's simulator; the list is in `configs/sim/target.mk`. Then two copies of the simulator, whose radios programs hear each other over the [simulated LoRa radio](../subsystems/radio.md#the-simulated-radio) (`tools/sim-lora-test.py`), and [two that talk](#two-simulators-that-talk) over MeshCore (`tools/sim-mesh-test.py`) |
| `make style` | NuttX's `nxstyle` on the C code |
| `make tdeck-max ram-check` | no object of pnut-os's keeps more than 1024 bytes of statics in the device's internal RAM ([Memory](../architecture/memory.md)) |

`make test` first makes what the tests need: the interfaces' code, LVGL,
the system UI's fonts and icons, minimp3 and the language packs
(`make packs`). After that, `make -C tests/unit run` runs the unit tests
alone, and each test is a program of its own,
`build/unit/test_<name>`, which can be run by itself.

**One test** is built by its absolute path, then run:

```sh
make -C tests/unit "$PWD/build/unit/test_fold"
build/unit/test_fold
```

It needs what `make test` makes first. `make gen minimp3` is enough for
a test of the programs' code (every test compiles libpnut's MP3
decoder, which reads minimp3); the system UI's tests (`test_ui_*`) need LVGL and
the fonts and icons too, and the tests that translate (`test_ui_langs`,
`test_ui_names`, `test_ui_weather`, `test_ui_notif_set`, `test_ui_shake`,
`test_weather_words`, `test_messages`, `test_daynames`, `test_units`) the packs:
after one `make test`, all of it is there.

The simulator has the system, data and radios programs, the mesh's two and the
shell, but no system UI: `configs/sim/fragment.config` turns on
no `CONFIG_PNUT_UI`, so no screen is drawn and no app runs there. Without
a phone, an app is seen through its tests: its logic against a fake
system UI, and the [pictures](#screens) its screens test keeps.

## What the tests need

- **Time:** the tests run one at a time, most of it waiting on their own
  timers. `make screens` took 22 and 23 minutes when it was timed, twice on
  one computer. `make test`, which has those tests and all the others, takes
  longer; the first build comes on top.
- **Libraries:** cmocka, libsodium and Mbed TLS
  ([Building](../getting-started/building.md#what-you-need)). libpnut's
  [cryptography](../architecture/crypto.md) is linked into every test, so
  without Mbed TLS none compiles: `mbedtls/aes.h: No such file or
  directory`. `MBEDTLS_CFLAGS` and `MBEDTLS_LIBS` name one elsewhere.
- **`/tmp`:** about 100 MB free.
- **The path to the clone:** short, 78 characters at most (below).

!!! warning "Trap: a long path to the clone"
    The tests write paths into buffers of a fixed size, 128 bytes for some.
    From 79 characters in the clone's path, some of the screens' tests cut
    the longest names of the pictures they save (`test_ui_lang` first): the
    tests pass, the screens check fails with `kept, but no test draws it`,
    and `make screens` would remove those pictures. From about 84,
    `test_ui_langs` fails, as it cannot read an app's manifest
    (`0xffffffffffffffdc`, a name too long). From about 90, the tests do not
    compile (`-Werror=format-truncation`, in `test_daynames.c`; pnut-os issue
    [210](https://github.com/pnut-labs/pnut-os/issues/210)).

## CI

`.github/workflows/build.yml` runs on every pull request and every push
to master:

| Job | Does |
|---|---|
| `build` | builds each target, `sim`, `qemu` and `tdeck-max`; for `sim`, then `make sim test` |
| `unit` | `make test -j$(nproc)` |
| `style` | `make style` |
| `builds` | passes when every build and the unit job passed: the one check to require |

The unit job does not check out the submodules, so `test_uc8253`, which
needs the NuttX fork's driver, is left out there; it runs where the
`nuttx` submodule is checked out. CI does not run `ram-check`.

## Unit tests and fakes

`tests/unit/test_*.c` build the program's own sources on the computer with
a real libpnut loop: a test runs **steps at times** on the loop (a timer
each) and checks what happened. A service under test talks to **fakes** —
small servers of the interfaces it calls, written in the test — over the
same sockets as on the device; topics are published by the test. The
system UI's tests run real LVGL on a framebuffer in memory.

!!! info "Why real loops, not mocks"
    The bugs worth catching are in the order of things: an answer after
    its screen went, a call with no room, a topic's last message. A real
    loop with fake services meets them; a mock of the library would not.

!!! warning "Trap: Leave ends an app's logic test"
    An app's logic test (`test_foldapp.c`) runs the app's module and the
    test's fake system UI on one loop. The app's Leave, once the fake
    answers it, stops that loop, as it stops the app's on the device:
    the steps timed after a Leave never run. Check what follows a Leave
    after `run()` returns.

The shared fakes in `tests/unit`:

| File | Stands for |
|---|---|
| `fake_app.h` | an app of the system UI's tests: the test's own task, with its manifest, drawing into a frame in memory |
| `fake_charts.h` | the headlines and charts of made-up apps, a forecast's and a battery's, for the tests that show them |
| `fake_games.h`, `fake_board.h` | two made-up games, draughts and reversi, and a made-up app that plays them on a [Board](../system-ui/templates.md#board), its moves typed too |
| `weather_fixture.c` | a made-up forecast as the weather service would send it, whole or changed in one place, for the tests of [Weather](../apps/weather.md#tests) |
| `fake_gettext.c` | NuttX's gettext, reading the packs as it does (below) |
| `fake_server.c` | an HTTP server on 127.0.0.1, for the tests of the HTTP client, of the fetch helper and of what downloads through them ([an example](../architecture/fetch.md#testing-code-that-uses-it)) |
| `fake_clock.c` | the monotonic clock, without the computer's pauses (below) |
| `fake_nuttx/` | the kernel's parts the e-paper driver needs, for `test_uc8253`; NuttX's configuration, for the shell's commands |
| `mesh_turns.h` | no fake: a loop on a thread of its own that runs only while the test waits for something, so that a test reads from top to bottom (the mesh layer's) |
| `mc_bench.c` | a bench for MeshCore's provider: the layer's side, the real Radio on the [simulated air](../subsystems/radio.md#the-simulated-radio), and a clock that the test moves |

### The tests' clock

A test runs its steps at set times. A busy computer may stop it for a
second; every step that fell due meanwhile would then run at once, ahead
of the answers it waits for. So the tests' monotonic clock is the
computer's, less such pauses: the linker's `--wrap` puts
[`fake_clock.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/fake_clock.c)
in front of the calls that read it or sleep. A test does nothing for it.

- **A pause** is more than 100 ms in which a loop's thread did not read
  the clock, or woke that late from a wait or a sleep.
- **Each is printed**, as time "not counted". On an idle computer that line
  means a handler that worked that long, or a test's setup. The loop's own
  warning about a slow handler does not come then: this line stands for it.
- **Shorter pauses are not taken out.** Leave more than a few tens of
  milliseconds between a step and the deadline it follows. A few tests
  still fail on a very busy computer
  ([issue 255](https://github.com/pnut-labs/pnut-os/issues/255)): run one
  again by itself before believing it.

A timer descriptor (`timerfd`) that a loop's thread sets for one time is taken
for the loop's own; one that repeats is not, as the simulated radio's.

A test that times how long its loop is held needs the computer's clock as
it is: `test_fetch` sets `CLOCK_LIBS` empty for itself in
`tests/unit/Makefile`. The simulator's tests keep NuttX's clock.

### The screens tests' helpers

`fake_app.h` puts the real system UI, a fake Service states and a fake
app on one loop. Its main helpers:

| Helper | Does |
|---|---|
| `fake_setup()`, `fake_teardown()` | cmocka's setup and teardown: a folder under `/tmp` for the run and the apps' manifests, the fakes set back; the folder removed |
| `g_named`, `g_manifest_name`, `write_manifest(id, icon, n, templates)` | which app the test's own task is (what Service states' Who answers), and its manifest, written where the system UI reads it |
| `struct step_s`, `run(steps, n)` | runs the loop with the steps, each `{ ms, function }` a timer from the start, `{ ms, NULL }` the end. A step due waits while an app's connection is coming up or the loop has work ready, so the steps keep their order |
| `g_before` | a function run before the system UI starts, to add the test's own fakes or modules (the app's own, to run it) |
| `app_connect(&g_app)`, `app_open(&g_app, id, credit)` | the fake app started as Menu starts it, connected to `ui`, and its Open |
| `app_send_show()`, `app_send_update()`, `app_send_rows()`, `app_send_bubbles()` | the fake app's Show, Update, Rows and Bubbles |
| `g_app.events`, `app_events_of()`, `app_inputs()`, `app_texts()` | the events the fake app was sent; how many of a kind, of an input's action, of text |
| `key(code, special)`, `tap(x, y)` | a key pressed and let go (`special` for `KEYMAP_*`, such as `KEYMAP_ENTER`), a tap: a person's |
| `key_injected(code, special)` | the same key from the developer's shell, which [allows nothing](../apps/permissions.md#testing) |
| `save(name)` | the frame as it is drawn now, `build/unit/screens/<name>.pbm` |

!!! warning "Trap: a topic keeps the last test's message"
    NuttX's topic gives a new reader its latest message. In the simulator
    that is the previous test's: `test_states` ignores what comes before
    its own Service states has published, or is numbered past it.

## How the unit tests are built

Every source is compiled **once**, into objects, and each test links the
objects it needs
([pull request 198](https://github.com/pnut-labs/pnut-os/pull/198); the
unit job went from about 38 to about 22 minutes):

| Objects | Compiled with | Linked by |
|---|---|---|
| `build/unit/obj/plain/…` | the tests' flags | every test but the system UI's |
| `build/unit/obj/ui/…` | the same, LVGL's and the system UI's | the system UI's tests (`test_ui_*`) |

- An object's path mirrors its source's absolute path, so sources from
  outside the tree (another checkout's generated code or nanopb) work.
- `-MMD -MP` record the headers each object reads: an edit compiles again
  only the objects it touches. The UI's objects are also compiled again
  when LVGL changes.
- Tests link lists of objects, not archives: a test that defines a
  function the sources also define fails to link.
- Every app's sources but its `main.c` (`src/apps/*/*.c`) are among
  them, linked into every test: a function that is not static needs a
  name no other app uses. `main.c` is compiled only by the device's
  build: `tdeck-max` is the one target with the system UI and the apps.
- A test with flags of its own (`TEST_CFLAGS`) compiles every source itself,
  with them: the gettext tests (`test_ui_langs`, `test_language`,
  `test_daynames`, `test_units`, `test_ui_names`, `test_ui_weather`,
  `test_ui_notif_set`, `test_ui_shake`, `test_weather_words`, `test_messages`),
  and `test_http`, `test_fetch`,
  `test_weather_fetch` and `test_weather_app` (which wrap `connect()` and
  `getaddrinfo()`) and `test_keyfile` (which fails the calls that write a file,
  each at the step it asks for) among them. A test's own extra files go in
  `TEST_SRCS`.
- `test_mc_fuzz`, `test_mc_crypt` and `test_mc_channel` are built with GCC's
  checks of memory and of undefined behaviour
  (`-fsanitize=address,undefined`). The first compiles every source so, more
  than a minute; the other two only the few sources that the Makefile names
  for them (`SRCS`): a source that they come to need is added there.
- **A shell's command** is tested by `test_<command>_cmd.c`, which needs no
  line in the Makefile. It includes the command's source, and gives it a
  `printf()` and loop defaults of the test's own: `test_mesh_cmd`,
  `test_clock_cmd`, `test_messages_cmd`, `test_settings_cmd`.
- The tests run one at a time, which is now most of the unit job's time.

!!! warning "Trap: a test's flags in its target's CFLAGS"
    A test's flags go in `TEST_CFLAGS`, never in a `CFLAGS` of its
    target: the objects it links would be made with them, and every
    other test would link those.

!!! warning "Trap: the objects don't depend on the Makefile"
    After an edit of the flags in `tests/unit/Makefile`, the objects
    already built stay as they were: `rm -rf build/unit`. CI always
    builds from clean.

## Test vectors and broken packets

A program that speaks somebody else's protocol is tested against what the
others really send. MeshCore's packets are in
[`tests/unit/vectors/meshcore/`](https://github.com/pnut-labs/pnut-os/tree/master/tests/unit/vectors/meshcore),
as text: adverts, texts, receipts, channels, and wrong or odd ones, each with
its keys and what is to become of it. They are what MeshCore's own code sent
on a made-up radio with a made-up clock. The folder's `README.md` says how they
were made, and what each line means. Every key, name, text and position in them
is made up.

- `mc_vectors.h` reads them for a test.
- **A file ends with `end <how many>`.** The reader refuses one without it, or
  with another number: a file cut short is noticed. Whoever adds a vector
  changes that line; no test has the number.

**Broken packets.** What comes from the air comes from strangers.
`test_mc_fuzz` gives 200,000 packets, random ones and spoiled vectors, to the
readers, each in memory of its own size, so that one byte read too far is seen.
They are the same in every run, and a failure prints the packet.
`test_mc_traffic` gives 40,000 to the whole provider.

## Two simulators that talk

[`tools/sim-mesh-test.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/sim-mesh-test.py)
starts two whole simulators in one folder, types on their consoles, and has
them talk over [MeshCore](../subsystems/meshcore.md): each text goes from
Messages through the mesh layer, MeshCore's program and Radio, and up the
other side. It is the last part of `make sim test`, and runs alone too:

```sh
tools/sim-mesh-test.py nuttx/nuttx
```

It takes about two minutes, most of it the packets' own time on the air, and
prints a line for each of its eleven steps: the identities, the public
channel, a text to somebody who does not know the sender (three tries, then
`no-answer`), texts between contacts, a lost receipt, `#name` channels, LoRa
off, MeshCore's program stopped under a text, adverts, at least 200 broken
packets, and both started again with their files. What each does stands above
it in the script.

It also fails when a program died and was started again, when the log has a
warning or an error that is not expected, and when a line above debug has a
node's id or name, a channel's name or a text. Then it prints both consoles
and the air's file. No secret key is in them.

**Run it** after a change to libpnut, the system program, Radio, Messages,
Contacts or the mesh's two programs.

## Screens

A UI test saves what it draws (`save("name")`) as a 1-bit picture in
`build/unit/screens`, made afresh at each run; `make test` compares every
one with `tests/screens/<name>.png`, pixel for pixel
(`tools/screens.py check`). `make screens` writes the images again after
a change meant to show, and removes those no test draws any more: the
pull request shows the change as images.

- `tests/screens/pl-*.png` and `fr-*.png` are the system UI and Chess in Polish
  and French, drawn by `test_ui_langs`, Weather, by `test_ui_weather`, the
  [shake's screen](../apps/shake.md), by `test_ui_shake`, and what says an
  app's name, by `test_ui_names` (an app that opens, hangs, stopped or cannot
  be opened, the notification centre, Settings › Notifications), from the packs
  `make packs` builds ([Languages](../system-ui/languages.md)).
- `tests/screens/boot.png`, drawn by `test_ui_boot`, is also the boot
  screen's picture: the build turns it into the device's
  `/etc/pnut/boot.pbm`. A font change fails the screens check until it is
  kept again.
- `make screens` runs only the tests named on the `SCREEN_TESTS` lines of
  `tests/unit/Makefile`. A new screens test goes there, or none of its
  images is kept, and `make test` fails with `<name>: no image kept`.

### One test's pictures

A test run by itself adds its pictures to `build/unit/screens`, as
1-bit PBM files (P4, 240 × 320), and leaves those of earlier runs there:
only `make test` and `make screens` empty the folder first. To see one
test's as PNG files:

```sh
rm -rf build/unit/screens
build/unit/test_ui_twofold
python3 tools/screens.py update build/unit/screens build/look
```

`tools/screens.py` has three commands: `check DRAWN KEPT` compares each
`DRAWN/<name>.pbm` with `KEPT/<name>.png`, pixel for pixel, and names
every image kept that nothing drew; `update DRAWN KEPT` writes a PNG for
each PBM and removes every PNG in `KEPT` that none matches; `pbm PNG OUT`
turns a PNG back into a PBM.

!!! warning "Trap: `update` after one test"
    After a test run alone, `screens.py update build/unit/screens
    tests/screens` deletes every kept image that test did not draw. Write
    into a folder of your own, as above, and keep images with
    `make screens`. `check` after one test names every other image as
    `kept, but no test draws it`: read the lines of your own test's.

## Language checks

- `make test` runs `tools/i18n.py check` on every catalogue,
  `po/<domain>/<code>.po`: a string marked in the code and not translated,
  a translation of a string no longer marked, a translation taking
  other printf arguments than its English, or an app's name of more than 32
  bytes fails it.
- `test_language`, `test_ui_lang`, `test_ui_langs` and `test_daynames`
  test the language a program picks, Settings › Language, the screens in
  each language and the days' and months' names.
- `test_ui_weather` measures every text of Weather's screens in each language,
  in pixels: none may be cut by the end of its line or its field.
- The tests with gettext on read the packs through `fake_gettext.c`, a
  gettext of their own that reads catalogues as NuttX's does (the
  originals searched in two halves, a plural's form by the header's
  expression): the computer's gettext translates nothing in the C locale,
  and other locales may be missing.

## The tools' tests

`make test` runs `python3 -m unittest` over `tests/tools/test_*.py`:

| Test | Of |
|---|---|
| `test_app_manifest.py` | `tools/app-manifest`: a built-in app's manifest, TOML to the encoded `pnut.AppManifest` |
| `test_i18n.py` | `tools/i18n.py`: the marks and a manifest's strings found, a catalogue checked, the `.mo` written; and that every app of `src/apps` is in the Makefile's `I18N_DOMAINS` |
| `test_lora_air.py` | `tools/lora-air.py`: the lines it writes, a packet's time on the air, what it prints; and that no device's build can have the simulated radio |
| `test_mkpictures.py` | `tools/mkpictures.py`: a Board's pictures, from a drawing in text to the file, and checked against the manifest |
| `test_priorities.py` | the `Makefile`s and Kconfig: every program at NuttX's default priority, a background job's below it, and the priorities a target's fragment sets for NuttX's threads no lower than the programs' ([Priorities](../architecture/programs.md#priorities)) |
| `test_programs_table.py` | `etc/pnut/programs` against the source: each module with a log level of its own is one of its program's services, each NxInit service is a program of the table, each permission one that a method in `proto/` names, or one of a family it names, and Service states has room for them all, and connections for every part that asks it who calls |
| `test_ram_statics.py` | `tools/ram_statics.py`, on maps written by the test |
| `test_screens.py` | `tools/screens.py pbm`: a kept image made a PBM, as the boot screen's |

## Proving a test can fail

A test that has never failed proves nothing. Write it first and see it
fail; when it is written after the code, break the code on purpose — the
rule the test is for — and see that test fail, then put it back.

!!! warning "Trap: a test failing for the wrong reason"
    After a failure the loop may be left half torn down: the next tests
    fail as they start (`0xfffffffffffffff0 != 0`). Read the first
    failure, not the count.

## On the phone

Test images and the phone's shell: [Flashing](../getting-started/flashing.md),
[The shell over serial](../getting-started/shell.md). A test on the phone
never uses its owner's real data: made-up apps, made-up messages, no
sends, no deletes. Calls are tested only against a fake modem
(`tests/unit/test_call.c`, `test_telephony.c`), and the call screen
against a fake Telephony (`test_ui_callscr.c`): a test never dials or
answers on the phone, and never an emergency number. A test never
sends a PIN not known to be right: three wrong ones block the SIM.
