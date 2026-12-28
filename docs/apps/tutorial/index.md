# Your first app

This tutorial builds a small app from nothing: **Tally**,
`org.example.tally`, a few counters with made-up names. It shows them on
a [List](../../system-ui/templates.md#list), each with its count; Enter adds
one; Options › Reset puts one back to 0 after a
[Confirm](../../system-ui/templates.md#confirm). It keeps the counts in its
data folder and gets its place back from the system UI. At the end it has
a logic test, a screens test and four pictures of its screens.

The reference is [Writing an app](../index.md): what an app is made of and
its session with the system UI. These pages walk through one app, file
by file, and say why each piece is there. Every file is given whole on
the last page ([The files, whole](whole.md)).

![Tally's list: four counters and their counts, the third focused](tally.png){ .screen width="240" }
![Options over the list: Reset, lettered R](tally-options.png){ .screen width="240" }
![The Confirm before a counter is reset](tally-reset.png){ .screen width="240" }

## What you need

- A clone of pnut-os and the tools of [Building](../../getting-started/building.md):
  `make test` must pass before you start.
- The same pnut-os, for the pages to hold to the letter: they were
  tested on master at
  [`eab20c2fc6`](https://github.com/pnut-labs/pnut-os/commit/eab20c2fc63ee4fbaf266356aac1dbeb54b55319).
  A later master may have moved a name they use; [Writing an app](../index.md)
  follows master.
- No phone. The tutorial checks everything on the computer.

!!! info "Why no phone, and no simulator"
    The system UI and the apps are built for the T-Deck Max only. The
    `sim` target is NuttX's simulator with the system, data and radios
    programs and the shell: `configs/sim/fragment.config` turns on no
    `CONFIG_PNUT_UI`, so it has no screen, no system UI, and cannot run an app (an app's
    option depends on `PNUT_UI`). Without a phone, an app is seen through
    its two tests: its logic against a fake system UI, and its screens
    drawn by the real system UI into memory and kept as pictures. With a
    phone, flash it and open the app ([On the phone](tests.md#on-the-phone)).

## The plan

| Part | Tally's | Where |
|---|---|---|
| Its id | `org.example.tally`: the service, the manifest, the gettext domain, the data folder | every part |
| The program | `pnut_tally`: `main.c` and the app's module, `tallyapp.c` | `src/apps/tally/` |
| Its build option | `CONFIG_PNUT_APP_TALLY` | `Kconfig`, `Makefile`, `Make.defs` |
| Its manifest | List and Confirm | `manifest.toml` |
| Its service | `service org.example.tally pnut_tally` | `etc/init.d/pnut.rc` |
| Its program's line | `org.example.tally org.example.tally` | `etc/pnut/programs` |
| Its tile | Menu › Tools › Tally | `src/ui/apps.c` |
| Its strings | the domain `org.example.tally`, in Polish and French | `po/org.example.tally/`, the Makefile's `I18N_DOMAINS` |
| Its file | `/var/lib/apps/org.example.tally/data/counts` | written by the app |
| Its tests | the logic, the screens | `tests/unit/test_tallyapp.c`, `test_ui_tally.c` |

An app's id is a reverse-DNS name. `org.pnut.*` is the system's own; an
example takes `org.example.*`.

One screen and one sheet:

| Id | Is | Shown as |
|---|---|---|
| 1, `TALLY_LIST` | the counters | a List |
| 2, `TALLY_SHEET` | "Reset Flights of stairs?" | a Confirm, over the list |

## The parts

Each part is about one sitting's work, in this order:

1. [The folder, the manifest, the program](program.md): the build, the
   manifest, `main.c` and the app's state.
2. [Opening, the list, Enter](screen.md): the session with the system
   UI, the List, an Enter that adds one.
3. [The counts kept, Reset, its place](keeping.md): the file, the
   Confirm, the resume token, leaving.
4. [Into the system, its strings](system.md): the service, the
   program's line, the tile, the option; Polish and French.
5. [The tests](tests.md): the logic test, the screens test and its
   pictures, `make test`, the phone.

[The files, whole](whole.md) gives every new file as it was tested.

---

Next: [Part 1: the folder, the manifest, the program](program.md)
