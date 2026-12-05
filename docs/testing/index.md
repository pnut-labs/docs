# Testing

| Command | Runs |
|---|---|
| `make test` | the unit tests on the computer (cmocka); the system UI's screens compared with the images kept; the tools' tests (`tests/tools`); and the check of every catalogue of every language |
| `make screens` | the screens' tests alone, then keeps what they drew as the images in `tests/screens` |
| `make sim test` | libpnut's tests, and the system program's (Board, Power, Settings and its cache, Service states, Time's clock), inside NuttX's simulator; the list is in `configs/sim/target.mk` |
| `make style` | NuttX's `nxstyle` on the C code |
| `make tdeck-max ram-check` | no object of pnut-os's keeps more than 1024 bytes of statics in the device's internal RAM ([Memory](../architecture/memory.md)) |

`make test` first makes what the tests need: the interfaces' code, LVGL,
the system UI's fonts and icons, minimp3 and the language packs
(`make packs`). After that, `make -C tests/unit run` runs the unit tests
alone, and each test is a program of its own,
`build/unit/test_<name>`, which can be run by itself.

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

The shared fakes in `tests/unit`:

| File | Stands for |
|---|---|
| `fake_app.h` | an app of the system UI's tests: the test's own task, with its manifest, drawing into a frame in memory |
| `fake_gettext.c` | NuttX's gettext, reading the packs as it does (below) |
| `fake_server.c` | an HTTP server on 127.0.0.1, for the HTTP client's and the Radio directory's tests |
| `fake_nuttx/` | the kernel's parts the e-paper driver needs, for `test_uc8253` |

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
- A test with flags of its own (`TEST_CFLAGS`) compiles every source
  itself, with them: the gettext tests (`test_ui_langs`, `test_language`,
  `test_daynames`) and `test_http` (which wraps `connect()` and
  `getaddrinfo()`). A test's own extra files go in `TEST_SRCS`.
- The tests run one at a time, which is now most of the unit job's time.

!!! warning "Trap: a test's flags in its target's CFLAGS"
    A test's flags go in `TEST_CFLAGS`, never in a `CFLAGS` of its
    target: the objects it links would be made with them, and every
    other test would link those.

!!! warning "Trap: the objects don't depend on the Makefile"
    After an edit of the flags in `tests/unit/Makefile`, the objects
    already built stay as they were: `rm -rf build/unit`. CI always
    builds from clean.

## Screens

A UI test saves what it draws (`save("name")`) as a 1-bit picture in
`build/unit/screens`, made afresh at each run; `make test` compares every
one with `tests/screens/<name>.png`, pixel for pixel
(`tools/screens.py check`). `make screens` writes the images again after
a change meant to show, and removes those no test draws any more: the
pull request shows the change as images.

- `tests/screens/pl-*.png` and `fr-*.png` are the system UI in Polish
  and French, drawn by `test_ui_langs` from the packs `make packs` builds
  ([Languages](../system-ui/languages.md)).
- `tests/screens/boot.png`, drawn by `test_ui_boot`, is also the boot
  screen's picture: the build turns it into the device's
  `/etc/pnut/boot.pbm`. A font change fails the screens check until it is
  kept again.

## Language checks

- `make test` runs `tools/i18n.py check` on every catalogue,
  `po/<domain>/<code>.po`: a string marked in the code and not translated,
  a translation of a string no longer marked, or a translation taking
  other printf arguments than its English fails it.
- `test_language`, `test_ui_lang`, `test_ui_langs` and `test_daynames`
  test the language a program picks, Settings › Language, the screens in
  each language and the days' and months' names.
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
| `test_i18n.py` | `tools/i18n.py`: the marks found, a catalogue checked, the `.mo` written |
| `test_programs_table.py` | `etc/pnut/programs` against the source: each module with a log level of its own is one of its program's services, each NxInit service is a program of the table, and Service states has room for them all |
| `test_ram_statics.py` | `tools/ram_statics.py`, on maps written by the test |
| `test_screens.py` | `tools/screens.py pbm`: a kept image made a PBM, as the boot screen's |

## Proving a test can fail

A test that has never failed proves nothing. Write it first and see it
fail; when it is written after the code, break the code on purpose — the
rule the test is for — and see that test fail, then put it back.

!!! warning "Trap: a test failing for the wrong reason"
    After a failure the loop may be left half torn down: the next tests
    fail at their setup (`0xfffffffffffffff0 != 0`). Read the first
    failure, not the count.

## On the phone

Test images and the phone's shell: [Flashing](../getting-started/flashing.md),
[The shell over serial](../getting-started/shell.md). A test on the phone
never uses its owner's real data: made-up apps, made-up messages, no
sends, no deletes. Calls are tested only against a fake modem
(`tests/unit/test_call.c`, `test_telephony.c`): a test never dials or
answers on the phone, and never an emergency number.
