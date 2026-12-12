# Part 1: the folder, the manifest, the program

Tally's folder and its build, its manifest, its `main()`, and the header
that holds its state. Part of [Your first app](index.md).

## The folder and its build

Make `src/apps/tally/`. Nothing else lists the folder: nuttx-apps builds
pnut-os's `src/` as its `external` folder, `src/apps/Make.defs` includes
every app's `Make.defs`, and the build gathers every folder's `Kconfig`
into the menu of options.

`Kconfig` gives the app its option and its stack:

```kconfig
config PNUT_APP_TALLY
	bool "Tally"
	default n
	depends on PNUT_LIB && NETUTILS_NANOPB && PNUT_UI
	---help---
		...

if PNUT_APP_TALLY

config PNUT_APP_TALLY_STACKSIZE
	int "The program's stack, in bytes"
	default 6144

endif
```

`Makefile` makes it a program of its own, with its own stack and the
interfaces' generated headers:

```makefile
PROGNAME  = pnut_tally
PRIORITY  = SCHED_PRIORITY_DEFAULT
STACKSIZE = $(CONFIG_PNUT_APP_TALLY_STACKSIZE)
MODULE    = $(CONFIG_PNUT_APP_TALLY)

MAINSRC   = main.c
CSRCS     = tallyapp.c

GENDIR    = $(realpath $(APPDIR)/external)/../build/gen
CFLAGS   += ${INCDIR_PREFIX}$(GENDIR)
CFLAGS   += ${INCDIR_PREFIX}$(APPDIR)/netutils/nanopb/nanopb
```

`Make.defs` adds the folder to the build when the option is on:

```makefile
ifneq ($(CONFIG_PNUT_APP_TALLY),)
CONFIGURED_APPS += $(APPDIR)/external/apps/tally
endif
```

Turn the option on for the phone: add `CONFIG_PNUT_APP_TALLY=y` to
`configs/tdeck-max/fragment.config`, beside the other apps. A misspelt
option there stops the build ([Building](../../getting-started/building.md#how-a-build-goes)).

!!! info "Why 6144 bytes"
    The stack comes from the PSRAM, as the other small apps' stacks do
    (Calculator, Twofold): see [Memory](../../architecture/memory.md). Tally
    keeps its large requests in its state, on the heap, not on the stack.

## The manifest

`src/apps/tally/manifest.toml`:

```toml
id = "org.example.tally"
icon = "tick"
name = "Tally"
templates = [
  "ui_template_list",
  "ui_template_confirm",
]
```

The build encodes it as `/etc/apps/org.example.tally.manifest`
(`tools/app-manifest`, staged by `tools/stage-etc.sh` for every
`src/apps/*/manifest.toml`). The system UI reads it when the app calls
Open: the icon goes in the header of every screen, and a Show of a
template not listed is refused (`NOT_LISTED`). The icon is a file name in
[`src/ui/theme/icons`](https://github.com/pnut-labs/pnut-os/tree/master/src/ui/theme/icons);
`tick` is one of the system's. See [The manifest](../index.md#the-manifest).

## The program: `main.c`

`main()` takes the app's state from the heap, picks the app's gettext
domain, makes one loop, adds the app's module to it and runs it:

```c
  d = calloc(1, sizeof(*d));
  if (d == NULL)
    {
      fprintf(stderr, "pnut_tally: no memory\n");
      return EXIT_FAILURE;
    }

  tally_init(d);
#ifdef CONFIG_LIBC_LOCALE_GETTEXT
  textdomain(TALLY_ID);           /* The app's own domain */
#endif

  pnut_loop_defaults(&config);
  config.name    = TALLY_ID;
  config.workers = 0;             /* No slow work: no worker thread */
  config.jobs    = 0;
```

!!! warning "Trap: a static is internal RAM, all the time"
    pnut-os is NuttX's flat build: every program's statics sit in the
    chip's internal RAM, whether the program runs or not. The app's state
    holds a Show request of a few kilobytes, so it is `calloc()`'d, from
    the PSRAM. A table never written (Tally's counters' names) is `const`,
    in flash. See [Memory](../../architecture/memory.md#writing-code-that-keeps-it).

The rest of the app is its **module** (`tallyapp.c`): the loop calls its
`start` once the loop runs and its `stop` when the loop ends, however it
ends ([The event loop](../../architecture/loop.md)). `main.c` is the only
C file of the app's that the computer's tests do not compile.

## The app's state: `tallyapp.h`

The header names the id, the data file and the delay before a write:

```c
#define TALLY_ID          "org.example.tally"
#define TALLY_UI          "ui"
#define TALLY_PATH        "/var/lib/apps/org.example.tally/data/counts"

#define TALLY_KEEP_DELAY  2000
```

It defines the marks for translated strings, as each app does: gettext
in the app's own domain on the device, the English in the tests. The
`#ifndef _` is there because the screens' test includes the system UI's
headers, which have their own `_()`:

```c
#ifndef _                         /* The system UI's tests have theirs */
#  ifdef CONFIG_LIBC_LOCALE_GETTEXT
#    define _(s)        gettext(s)
#  else
#    define _(s)        (s)
#  endif
#endif

#ifndef N_
#  define N_(s)         s
#endif
```

And the state: the module first (the loop is given `&d->module` and the
app casts it back), the connection, the counts, the write due, the place,
and the three requests the app sends, kept here rather than on the stack:

```c
struct tally_s
{
  struct pnut_module_s module;    /* First */
  struct pnut_ui_client_s ui;
  bool ui_open;
  bool welcomed;
  bool leaving;
  bool asking;                    /* The Confirm is up */
  uint16_t stream;
  int ret;                        /* The program's exit */

  uint32_t counts[TALLY_COUNTERS];
  FAR const char *path;           /* TALLY_PATH; the tests' own */
  FAR struct pnut_timer_s *keep;  /* The write due, or NULL */
  uint32_t keep_delay;            /* TALLY_KEEP_DELAY; the tests' own */
  bool changed;                   /* Since the counts were written */
  uint8_t place;                  /* The counter focused, from 0 */
  uint8_t reset;                  /* The counter the Confirm asks about */

  pnut_ui_show_request_t show;
  pnut_ui_update_request_t update;
  pnut_ui_resume_request_t resume;
};
```

`path` and `keep_delay` are fields, not constants, so that the tests can
point the app at a folder of their own and shorten the delay.

The functions the header makes public are those the tests call: the
module's `tally_init()`, the file's `tally_load()` and `tally_save()`,
and the screens' builders, `tally_build_list()` and `tally_build_reset()`.
The screens' test draws what these build, so the pictures are the app's
own screens.

---

Previous: [Your first app](index.md) · Next: [Part 2: opening, the list,
Enter](screen.md)
