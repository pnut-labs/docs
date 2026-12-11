# Part 5: the tests

Tally's logic test, its screens test and pictures, the whole of `make
test`, and the phone. Part of [Your first app](index.md).

## The logic test

`tests/unit/test_tallyapp.c` runs the app's module on a real loop
against a **fake system UI**: a `pnut.Ui` server written in the test, on
the same kind of socket as on the device. The test keeps what the app
sent, sends it events, and checks what came back
([Testing](../../testing/index.md#unit-tests-and-fakes)). It is modelled on
Twofold's, `test_foldapp.c`.

The fake answers Open with Welcome, opened or resumed:

```c
static void ui_open(FAR struct pnut_ui_server_s *server,
                    FAR const struct pnut_request_s *req,
                    FAR const pnut_ui_open_request_t *in, FAR void *arg)
{
  pnut_ui_event_t ev;

  g_level = in->level;
  assert_int_equal(pnut_ui_open_accept(server, req, &g_stream, ui_ready,
                                       ui_closed, NULL), 0);
  memset(&ev, 0, sizeof(ev));
  ev.which_kind = PNUT_UI_EVENT_WELCOME_TAG;
  ev.kind.welcome.level = 5;
  ev.kind.welcome.reason = PNUT_UI_WELCOME_REASON_OPENED;
  if (g_token >= 0)
    {
      ev.kind.welcome.reason = PNUT_UI_WELCOME_REASON_RESUMED;
      ev.kind.welcome.token.bytes[0] = g_token;
      ev.kind.welcome.token.size = 1;
    }

  push(&ev);
}
```

and keeps each Show, Update and Resume. `run()` makes the loop, serves
the fake under the name `ui`, adds the app with a folder of the test's
own and a delay of 200 ms, and runs **steps at times**, each a timer on
the loop:

```c
  tally_init(g_app);
  g_app->path       = g_path;
  g_app->keep_delay = 200;
  assert_int_equal(pnut_module_add(g_loop, &g_app->module), 0);
```

The test of the delayed write: three Enters in 40 ms, then the file
looked at before and after the delay:

```c
static void add_check(void)
{
  uint32_t counts[TALLY_COUNTERS];

  assert_int_equal(g_nupdates, 3);
  assert_int_equal(last_row()->id, 4);
  assert_string_equal(last_row()->value.text, "2");
  assert_int_equal(kept(counts), -ENOENT);      /* Not yet */
  assert_int_equal(g_resumes, 1);
  assert_int_equal(g_resumed.token.size, 1);
  assert_int_equal(g_resumed.token.bytes[0], 3);
}

static void add_kept(void)
{
  uint32_t counts[TALLY_COUNTERS];

  assert_int_equal(kept(counts), 0);
  assert_int_equal(counts[0], 1);
  assert_int_equal(counts[3], 2);
}

static void test_tally_add(void **state)
{
  static const struct step_s steps[] =
  {
    { 100, add_tea },
    { 120, add_birds },
    { 140, add_birds },
    { 160, add_check },
    { 400, add_kept },
    { 450, NULL },
  };

  run(steps, 6);
  assert_int_equal(g_resumes, 1);               /* Not again for Birds */
}
```

The six tests:

| Test | Checks |
|---|---|
| `test_tally_first` | nothing kept: a List at level 1, four counters at 0, *Add*, Options › Reset (R); Back leaves |
| `test_tally_add` | Enter answered with its row; three quick ones one write, after the delay; the place given once, when it changes |
| `test_tally_restored` | counts kept and a place given back: shown, focused on it |
| `test_tally_reset` | the Confirm names the counter; an Enter while it is up dropped; Cancel changes nothing; Reset puts 0, sent and kept |
| `test_tally_stop` | Shown answered with the list; Stop writes at once, before the delay, and leaves |
| `test_tally_damaged` | a file of another version read as all 0 |

!!! info "Leave ends the test's loop"
    The app and the fake share the test's loop, and Leave's answer stops
    it. A test that leaves checks after `run()`, not in a step: the
    steps after the Leave never run.

**Building and running one test.** `make test` builds and runs them
all, which can take more than ten minutes. Once it has run (it makes the
generated code, LVGL and the fonts that the tests use), one test builds
alone, named by its absolute path:

```sh
make -C tests/unit "$PWD/build/unit/test_tallyapp"
build/unit/test_tallyapp
```

```text
[==========] tallyapp: Running 6 test(s).
[ RUN      ] test_tally_first
pnut: Ready
[       OK ] test_tally_first
...
[ RUN      ] test_tally_damaged
pnut: Ready
tally: counts not read: -22
[       OK ] test_tally_damaged
[==========] tallyapp: 6 test(s) run.
[  PASSED  ] 6 test(s).
```

`tests/unit/Makefile` finds the test by its name (`test_*.c`), and
compiles every app's sources but `main.c` into every test: two apps
must not define a function of the same name.

**See it fail.** A test that has never failed proves nothing
([Proving a test can fail](../../testing/index.md#proving-a-test-can-fail)).
Break the rule the test is for: make `tally_keep()` write at once, by
adding `tally_write(d);` after `d->changed = true;`. Then (lines left
out):

```text
[ RUN      ] test_tally_add
[  ERROR   ] --- 0 != 0xfffffffffffffffe
[   LINE   ] --- test_tallyapp.c:392: error: Failure!
[  FAILED  ] test_tally_add
[ RUN      ] test_tally_restored
[  ERROR   ] --- 0xfffffffffffffff0 != 0
[   LINE   ] --- test_tallyapp.c:103: error: Failure!
[  FAILED  ] test_tally_restored
```

The first failure is the one: the file was there (`0`) when the test
expected none (`-ENOENT`). The next tests fail as they start because the
failed one left its loop half torn down
([Testing](../../testing/index.md#proving-a-test-can-fail)). Put the line
back.

## The screens test

`tests/unit/test_ui_tally.c` draws Tally's screens with the **real**
system UI, LVGL drawing into a frame in memory, and keeps them as
pictures ([Screens](../../testing/index.md#screens)). `fake_app.h` gives it
the system UI on a loop, a fake app, a fake Service states, keys, and
`save()`. It is modelled on Twofold's, `test_ui_twofold.c`.

The setup writes Tally's manifest where the system UI reads manifests,
and names the fake app's task as Tally:

```c
static int setup(void **state)
{
  fake_setup(state);
  strcpy(g_named, TALLY_ID);
  g_manifest_name = "Tally";
  write_manifest(TALLY_ID, "tick", 2, g_templates);
  g_d = calloc(1, sizeof(*g_d));
  assert_non_null(g_d);
  tally_init(g_d);
  memset(g_seen, 0, sizeof(g_seen));
  return 0;
}
```

The screens are built by the app's own code from made-up counts, sent by
the fake app, and saved:

```c
static void send_list(void)
{
  counts();
  tally_build_list(g_d);
  app_send_show(&g_app, &g_d->show);
}
```

```c
  static const struct step_s steps[] =
  {
    { 20, connect_app },
    { 60, open_app },
    { 200, send_list },
    { 900, img_list },
    { 950, options },
    { 1900, img_options },
    { 1950, NULL },
  };
```

The last test runs the app itself: its module is added to the loop, the
system UI starts it as Menu's tile would (`host_start()`), and a key is
pressed:

```c
static void played_first(void)
{
  g_seen[0] = strcmp(ui_top(&g_ui)->cls->name, "app") == 0 &&
              strcmp(row(0)->title, "Cups of tea") == 0 &&
              strcmp(row(0)->value.text, "0") == 0;
  key(KEYMAP_ENTER, true);
}

static void played_added(void)
{
  g_seen[1] = strcmp(row(0)->value.text, "1") == 0 &&
              strcmp(row(1)->value.text, "0") == 0;
}
```

So Tally, the system UI and the List template are tested together: Open,
Welcome, the Show, Enter as Row opened, the Update drawn.

**Keep the pictures.** Add the test to `SCREEN_TESTS` in
`tests/unit/Makefile`, after Twofold's:

```makefile
SCREEN_TESTS += $(BUILD)/test_ui_tally
```

`make screens` runs the screens' tests and writes what they drew into
`tests/screens`. Without that line `make test` still draws Tally's
screens, but `make screens` does not keep them, and `make test`'s check
fails on pictures it has nothing to compare with. Look at every picture
before you commit it:

| Picture | Shows |
|---|---|
| `tally.png` | the list: four counters, the third focused; Options, Add, Back |
| `tally-options.png` | Options over the list: Reset, lettered R |
| `tally-reset.png` | the Confirm: "Reset Flights of stairs?", its count, Reset and Cancel |
| `tally-added.png` | the app started from Menu, after one Enter: Cups of tea at 1 |

![The app started as Menu starts it, after one Enter](tally-added.png){ .screen width="240" }

The tile changes three pictures that were there: Menu › Tools has a
fifth tile, in English and in the packs' languages (in Polish
"Licznik", in French "Compteur"):

![Menu › Tools with Tally's tile](folder-tools.png){ .screen width="240" }

| Picture | Changed by |
|---|---|
| `folder-tools.png` | the tile |
| `pl-folder-tools.png`, `fr-folder-tools.png` | the tile, by its translated name (`test_ui_langs`) |

## The whole of `make test`

```sh
make test -j$(nproc)
```

builds and runs every test, compares every screen with the pictures kept,
runs the tools' tests (the programs' table among them) and checks every
catalogue. `make style` runs NuttX's `nxstyle` on the C files, as CI
does: the indentation, the comment blocks, the file's header and its
path on its second line.

The computer's tests compile `tallyapp.c`, but not `main.c`, the
`Kconfig`, the Makefiles or the `pnut.rc` block: only the device's build
does. `make tdeck-max` builds it (Espressif's toolchain,
[Building](../../getting-started/building.md)); CI's `build` job builds it
for every pull request.

## On the phone

```sh
make tdeck-max flash
```

([Flashing](../../getting-started/flashing.md)), then Menu › Tools › Tally.
On the shell, `logs warning` shows the warnings logged, the app's among
them, and `ls /var/lib/apps/org.example.tally/data` its file
([The shell over serial](../../getting-started/shell.md)). Try a branch as
a test image of its own, and put master back on the phone afterwards
([Test images](../../getting-started/flashing.md#test-images)).

## What next

- **More templates.** A [Detail](../../system-ui/templates.md#detail) for a
  counter, with the app's own stack of screens and Back going to the
  list; a [Form](../../system-ui/templates.md#form) to name a counter; an
  [Empty](../../system-ui/templates.md#empty) when there are none. Add each
  template to the manifest, and raise the level in Open to the highest
  template's. `uidemo` on the phone shows every template with made-up
  content ([Trying them](../../system-ui/templates.md#trying-them-uidemo)).
- **Notifications.** A channel in the manifest, then posting
  ([Notifications](../../subsystems/notifications.md#who-may-post)).
- **Slow work.** A file larger than a few bytes, a folder listed: a job
  on a worker thread, with a Busy meanwhile
  ([The event loop](../../architecture/loop.md#the-budget)); Notes and Files
  do so ([Notes](../notes.md), [Files](../files.md)).
- **Send it.** An app for everyone starts as an issue in pnut-os: say
  what it is for, and wait for an answer before you write much more; the
  answer says whether it needs an RFC first
  ([How to help](../../contributing/index.md)). Then it is a pull request to
  pnut-os, with its page here in a pull request to the docs. It takes an
  id of its own: `org.example.*` is for examples.

---

Previous: [Part 4: into the system, its strings](system.md) · Next: [The
files, whole](whole.md)
