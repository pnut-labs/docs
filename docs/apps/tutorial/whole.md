# The files, whole

Tally's new files, as they were tested on pnut-os at
[`eab20c2fc6`](https://github.com/pnut-labs/pnut-os/commit/eab20c2fc63ee4fbaf266356aac1dbeb54b55319).
With the changes Part 4 makes to the system's own files
([Into the system](system.md#into-the-system),
[Its strings](system.md#its-strings)) and Part 5's
([The screens test](tests.md#the-screens-test)), `make screens` drew
the pictures these pages show, and `make test` passed. `make tdeck-max`
built them into the phone's image on
[`4d77ac35ce`](https://github.com/pnut-labs/pnut-os/commit/4d77ac35ce756725b2476473b87f34f6b4d78a1c),
the master they were written on. They have not been run on a phone.
The page shows the `Kconfig`'s tabs as spaces: Kconfig takes either,
and NuttX's own files indent with tabs. Put your own name in each file's
copyright line, `Your Name` here; the SPDX line stays.

<!-- whole files: written by tools/tutorial_files.py from the files that passed -->

??? example "`src/apps/tally/Kconfig`"

    ```kconfig
    #
    # For a description of the syntax of this configuration file,
    # see the file kconfig-language.txt in the NuttX tools repository.
    #
    # SPDX-License-Identifier: Apache-2.0
    #

    config PNUT_APP_TALLY
    	bool "Tally"
    	default n
    	depends on PNUT_LIB && NETUTILS_NANOPB && PNUT_UI
    	---help---
    		The Tally app, org.example.tally: a few counters on a List,
    		Enter adding one, Options' Reset putting one back to 0.  A
    		program of its own, pnut_tally, which the system UI starts when
    		the owner opens it from Menu's Tools.

    if PNUT_APP_TALLY

    config PNUT_APP_TALLY_STACKSIZE
    	int "The program's stack, in bytes"
    	default 6144

    endif
    ```

??? example "`src/apps/tally/Makefile`"

    ```makefile
    ############################################################################
    # pnut-os/src/apps/tally/Makefile
    #
    # SPDX-License-Identifier: Apache-2.0
    # Copyright 2026 Your Name
    #
    ############################################################################

    include $(APPDIR)/Make.defs

    # The Tally app: pnut_tally, the service org.example.tally

    PROGNAME  = pnut_tally
    PRIORITY  = SCHED_PRIORITY_DEFAULT
    STACKSIZE = $(CONFIG_PNUT_APP_TALLY_STACKSIZE)
    MODULE    = $(CONFIG_PNUT_APP_TALLY)

    MAINSRC   = main.c
    CSRCS     = tallyapp.c

    GENDIR    = $(realpath $(APPDIR)/external)/../build/gen
    CFLAGS   += ${INCDIR_PREFIX}$(GENDIR)
    CFLAGS   += ${INCDIR_PREFIX}$(APPDIR)/netutils/nanopb/nanopb

    include $(APPDIR)/Application.mk
    ```

??? example "`src/apps/tally/Make.defs`"

    ```makefile
    ############################################################################
    # pnut-os/src/apps/tally/Make.defs
    #
    # SPDX-License-Identifier: Apache-2.0
    # Copyright 2026 Your Name
    #
    ############################################################################

    ifneq ($(CONFIG_PNUT_APP_TALLY),)
    CONFIGURED_APPS += $(APPDIR)/external/apps/tally
    endif
    ```

??? example "`src/apps/tally/manifest.toml`"

    ```toml
    # The Tally app's manifest, encoded by tools/app-manifest into
    # /etc/apps/org.example.tally.manifest

    id = "org.example.tally"
    icon = "tick"
    name = "Tally"
    templates = [
      "ui_template_list",
      "ui_template_confirm",
    ]
    ```

??? example "`src/apps/tally/main.c`"

    ```c
    /****************************************************************************
     * pnut-os/src/apps/tally/main.c
     *
     * SPDX-License-Identifier: Apache-2.0
     * Copyright 2026 Your Name
     *
     ****************************************************************************/

    /* pnut_tally: the Tally app, the service org.example.tally, which the
     * system UI starts when the owner opens its tile.  Its state holds a
     * Show's request, so it comes from the heap, in external memory.
     */

    /****************************************************************************
     * Included Files
     ****************************************************************************/

    #include <nuttx/config.h>

    #include <stdio.h>
    #include <stdlib.h>

    #include <pnut/loop.h>
    #include <pnut/module.h>

    #include "tallyapp.h"

    /****************************************************************************
     * Public Functions
     ****************************************************************************/

    int main(int argc, FAR char *argv[])
    {
      struct pnut_loop_config_s config;
      FAR struct pnut_loop_s *loop;
      FAR struct tally_s *d;
      int ret;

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

      ret = pnut_loop_create(&config, &loop);
      if (ret < 0)
        {
          fprintf(stderr, "pnut_tally: no loop: %d\n", ret);
          free(d);
          return EXIT_FAILURE;
        }

      ret = pnut_module_add(loop, &d->module);
      if (ret >= 0)
        {
          ret = pnut_loop_run(loop);
        }

      pnut_loop_destroy(loop);
      free(d);
      return ret < 0 ? EXIT_FAILURE : EXIT_SUCCESS;
    }
    ```

??? example "`src/apps/tally/tallyapp.h`"

    ```c
    /****************************************************************************
     * pnut-os/src/apps/tally/tallyapp.h
     *
     * SPDX-License-Identifier: Apache-2.0
     * Copyright 2026 Your Name
     *
     ****************************************************************************/

    #ifndef __PNUT_OS_APPS_TALLY_TALLYAPP_H
    #define __PNUT_OS_APPS_TALLY_TALLYAPP_H

    /****************************************************************************
     * Included Files
     ****************************************************************************/

    #include <stdbool.h>
    #include <stdint.h>

    #include <pnut/module.h>
    #include <pnut/timer.h>

    #include "pnut/ui.pnut.h"

    #ifdef CONFIG_LIBC_LOCALE_GETTEXT   /* The configuration: pnut/module.h's */
    #  include <libintl.h>
    #endif

    /****************************************************************************
     * Pre-processor Definitions
     ****************************************************************************/

    /* The app's id: its service's name, its gettext domain, its folder */

    #define TALLY_ID          "org.example.tally"
    #define TALLY_UI          "ui"
    #define TALLY_PATH        "/var/lib/apps/org.example.tally/data/counts"

    /* A change is written this long after it (ms), with those made meanwhile:
     * a flash write holds the whole phone while it lasts
     */

    #define TALLY_KEEP_DELAY  2000

    /* The counters, and their file: a version byte, then each count as 4
     * bytes, little-endian
     */

    #define TALLY_COUNTERS    4
    #define TALLY_VERSION     1
    #define TALLY_SAVED       (1 + 4 * TALLY_COUNTERS)

    /* Its strings, translated in its own domain; without gettext (the
     * tests), the English.  N_() marks one kept in a table.
     */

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

    /* Its screen, the sheet over it, its option */

    #define TALLY_LIST        1
    #define TALLY_SHEET       2
    #define TALLY_OPT_RESET   1

    /****************************************************************************
     * Public Types
     ****************************************************************************/

    /* The app: its connection to the system UI, the counts and where they are
     * kept, the write due, its place (the counter last used), the counter the
     * Confirm asks about; the requests it sends, large, so in this state,
     * which main() takes from the heap
     */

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

    /****************************************************************************
     * Public Function Prototypes
     ****************************************************************************/

    /* The app's module, to add to a loop */

    void tally_init(FAR struct tally_s *d);

    /* The counts from their file (0, or a negated errno: all 0 in their
     * place), and into it (0, or a negated errno)
     */

    int tally_load(FAR struct tally_s *d);
    int tally_save(FAR struct tally_s *d);

    /* The screens, built into d->show, so that the screens' test draws them
     * as the app sends them: the list, focused on d->place; the Confirm
     * before a counter is reset
     */

    void tally_build_list(FAR struct tally_s *d);
    void tally_build_reset(FAR struct tally_s *d, uint8_t counter);

    #endif /* __PNUT_OS_APPS_TALLY_TALLYAPP_H */
    ```

??? example "`src/apps/tally/tallyapp.c`"

    ```c
    /****************************************************************************
     * pnut-os/src/apps/tally/tallyapp.c
     *
     * SPDX-License-Identifier: Apache-2.0
     * Copyright 2026 Your Name
     *
     ****************************************************************************/

    /* Tally, org.example.tally: a few counters on a List, each row a counter
     * and its count.  Enter adds one; Options › Reset puts the focused one
     * back to 0, asked first.  The counts are written to the app's data two
     * seconds after a change, and at once when the app goes; the counter last
     * used is its place, given to the system UI as its resume token.
     */

    /****************************************************************************
     * Included Files
     ****************************************************************************/

    #include <errno.h>
    #include <fcntl.h>
    #include <stdio.h>
    #include <string.h>
    #include <unistd.h>
    #include <sys/stat.h>

    #include <pnut/log.h>
    #include <pnut/loop.h>

    #include "tallyapp.h"

    /****************************************************************************
     * Pre-processor Definitions
     ****************************************************************************/

    #define TALLY_CREDIT      8       /* Events the system UI may send ahead */
    #define TALLY_TIMEOUT     5000    /* A request's answer, ms */
    #define TALLY_LEVEL       1       /* List and Confirm: catalogue level 1 */
    #define TALLY_PATH_MAX    96

    /****************************************************************************
     * Private Data
     ****************************************************************************/

    /* The counters' names, translated where they are shown */

    static FAR const char *const g_names[TALLY_COUNTERS] =
    {
      N_("Cups of tea"),
      N_("Glasses of water"),
      N_("Flights of stairs"),
      N_("Birds seen"),
    };

    /****************************************************************************
     * Private Functions
     ****************************************************************************/

    /* The system UI answered a request: a refusal is logged */

    static void tally_done(FAR struct pnut_ui_client_s *client, int status,
                           FAR const pnut_ui_reply_t *out,
                           FAR const pnut_error_t *err, FAR void *arg)
    {
      FAR struct tally_s *d = arg;

      if (status != PNUT_STATUS_OK)
        {
          pnut_log(&d->module, PNUT_LOG_WARNING, "ui refused: %d, %u", status,
                   err != NULL ? (unsigned)err->code : 0);
        }
    }

    /* The folders of a file's path made, those there kept */

    static int tally_mkdirs(FAR const char *path)
    {
      char dir[TALLY_PATH_MAX];
      FAR char *p;

      if (strlcpy(dir, path, sizeof(dir)) >= sizeof(dir))
        {
          return -ENAMETOOLONG;
        }

      for (p = dir + 1; *p != '\0'; p++)
        {
          if (*p == '/')
            {
              *p = '\0';
              if (mkdir(dir, 0700) < 0 && errno != EEXIST)
                {
                  return -errno;
                }

              *p = '/';
            }
        }

      return 0;
    }

    /* A file read into buf: its length, or a negated errno */

    static ssize_t tally_read(FAR const char *path, FAR uint8_t *buf,
                              size_t size)
    {
      ssize_t got;
      int fd;

      fd = open(path, O_RDONLY);
      if (fd < 0)
        {
          return -errno;
        }

      got = read(fd, buf, size);
      if (got < 0)
        {
          got = -errno;
        }

      close(fd);
      return got;
    }

    /* The counts written now if they changed, the write due cancelled; a
     * failure logged, the counts still to write
     */

    static void tally_write(FAR struct tally_s *d)
    {
      int ret;

      if (d->keep != NULL)
        {
          pnut_timer_cancel(d->module.loop, d->keep);
          d->keep = NULL;
        }

      if (!d->changed)
        {
          return;
        }

      ret = tally_save(d);
      if (ret < 0)
        {
          pnut_log(&d->module, PNUT_LOG_WARNING, "counts not saved: %d", ret);
          return;
        }

      d->changed = false;
    }

    static void tally_keep_due(FAR struct pnut_loop_s *loop,
                               FAR struct pnut_timer_s *timer, FAR void *arg)
    {
      FAR struct tally_s *d = arg;

      d->keep = NULL;                 /* It ran once: its handle is gone */
      tally_write(d);
    }

    /* The counts changed: written keep_delay after, with the changes made
     * meanwhile; at once without a timer
     */

    static void tally_keep(FAR struct tally_s *d)
    {
      d->changed = true;
      if (d->keep != NULL)
        {
          return;                     /* Due already */
        }

      if (pnut_timer_start(d->module.loop, d->keep_delay, 0, tally_keep_due,
                           d, &d->keep) < 0)
        {
          d->keep = NULL;
          tally_write(d);
        }
    }

    /* The app's place, the counter focused: given to the system UI as its
     * resume token whenever it changes
     */

    static void tally_place(FAR struct tally_s *d, uint8_t counter)
    {
      FAR pnut_ui_resume_request_t *in = &d->resume;

      if (counter == d->place)
        {
          return;
        }

      d->place = counter;
      memset(in, 0, sizeof(*in));
      in->token.bytes[0] = counter;
      in->token.size = 1;
      if (pnut_ui_resume(&d->ui, in, TALLY_TIMEOUT, tally_done, d) < 0)
        {
          pnut_log(&d->module, PNUT_LOG_WARNING, "place not kept");
        }
    }

    /* Leave: the app is done; its loop stops once the system UI answers */

    static void tally_left(FAR struct pnut_ui_client_s *client, int status,
                           FAR const pnut_ui_reply_t *out,
                           FAR const pnut_error_t *err, FAR void *arg)
    {
      FAR struct tally_s *d = arg;

      pnut_loop_stop(d->module.loop, d->ret);
    }

    static void tally_leave(FAR struct tally_s *d)
    {
      pnut_ui_leave_request_t in;

      if (d->leaving)
        {
          return;
        }

      tally_write(d);                 /* Kept before it goes */
      d->leaving = true;
      memset(&in, 0, sizeof(in));
      if (pnut_ui_leave(&d->ui, &in, TALLY_TIMEOUT, tally_left, d) < 0)
        {
          pnut_loop_stop(d->module.loop, d->ret);
        }
    }

    /* A counter's row: its name, its count at the right */

    static void tally_row(FAR struct tally_s *d, FAR pnut_ui_row_t *row,
                          uint8_t counter)
    {
      memset(row, 0, sizeof(*row));
      row->id = counter + 1;          /* A row's id is never 0 */
      strlcpy(row->title, _(g_names[counter]), sizeof(row->title));
      row->which_value = PNUT_UI_ROW_TEXT_TAG;
      snprintf(row->value.text, sizeof(row->value.text), "%lu",
               (unsigned long)d->counts[counter]);
    }

    static void tally_show_list(FAR struct tally_s *d)
    {
      tally_build_list(d);
      d->asking = false;
      if (pnut_ui_show(&d->ui, &d->show, TALLY_TIMEOUT, tally_done, d) < 0)
        {
          pnut_log(&d->module, PNUT_LOG_WARNING, "list not shown");
        }
    }

    /* A counter's row replaced, as its count is now */

    static void tally_refresh(FAR struct tally_s *d, uint8_t counter)
    {
      FAR pnut_ui_update_request_t *in = &d->update;

      memset(in, 0, sizeof(*in));
      in->screen = TALLY_LIST;
      in->which_change = PNUT_UI_UPDATE_REQUEST_ROW_TAG;
      tally_row(d, &in->change.row, counter);
      if (pnut_ui_update(&d->ui, in, TALLY_TIMEOUT, tally_done, d) < 0)
        {
          pnut_log(&d->module, PNUT_LOG_WARNING, "row not sent");
        }
    }

    /* One added to a counter */

    static void tally_add(FAR struct tally_s *d, uint8_t counter)
    {
      if (d->counts[counter] < UINT32_MAX)
        {
          d->counts[counter]++;
        }

      tally_place(d, counter);
      tally_refresh(d, counter);
      tally_keep(d);
    }

    /* Reset asked first, over the list */

    static void tally_ask_reset(FAR struct tally_s *d, uint8_t counter)
    {
      tally_place(d, counter);
      tally_build_reset(d, counter);
      d->asking = true;
      d->reset  = counter;
      if (pnut_ui_show(&d->ui, &d->show, TALLY_TIMEOUT, tally_done, d) < 0)
        {
          d->asking = false;
          pnut_log(&d->module, PNUT_LOG_WARNING, "sheet not shown");
        }
    }

    /* The Confirm answered: it closed by itself */

    static void tally_answer(FAR struct tally_s *d,
                             FAR const pnut_ui_input_t *in)
    {
      if (!d->asking)
        {
          return;
        }

      d->asking = false;
      if (in->action == PNUT_UI_INPUT_ACTION_CONFIRMED)
        {
          d->counts[d->reset] = 0;
          tally_refresh(d, d->reset);
          tally_keep(d);
        }
    }

    static void tally_input(FAR struct tally_s *d,
                            FAR const pnut_ui_input_t *in)
    {
      if (in->screen == TALLY_SHEET)
        {
          tally_answer(d, in);
          return;
        }

      /* An input about another screen, or a counter that is not one, is
       * dropped; so is one the owner gave just before the Confirm came, as
       * its answer decides
       */

      if (in->screen != TALLY_LIST ||
          (in->action != PNUT_UI_INPUT_ACTION_BACK &&
           (in->row < 1 || in->row > TALLY_COUNTERS || d->asking)))
        {
          return;
        }

      switch (in->action)
        {
          case PNUT_UI_INPUT_ACTION_ROW_OPENED:
            tally_add(d, in->row - 1);
            break;

          case PNUT_UI_INPUT_ACTION_OPTION_CHOSEN:
            if (in->option == TALLY_OPT_RESET)
              {
                tally_ask_reset(d, in->row - 1);
              }

            break;

          case PNUT_UI_INPUT_ACTION_BACK:
            tally_leave(d);           /* Back on its only screen */
            break;

          default:
            break;
        }
    }

    /* Welcome: the counts read, the list shown at the place the system UI
     * gives back, if it gives one
     */

    static void tally_welcome(FAR struct tally_s *d,
                              FAR const pnut_ui_welcome_t *w)
    {
      int ret;

      if (d->welcomed)
        {
          return;                     /* A second one names a view: none */
        }

      d->welcomed = true;
      ret = tally_load(d);
      if (ret < 0 && ret != -ENOENT)
        {
          pnut_log(&d->module, PNUT_LOG_WARNING, "counts not read: %d", ret);
        }

      if (w->reason == PNUT_UI_WELCOME_REASON_RESUMED &&
          w->token.size == 1 && w->token.bytes[0] < TALLY_COUNTERS)
        {
          d->place = w->token.bytes[0];
        }

      tally_show_list(d);
    }

    static void tally_event(FAR struct pnut_ui_client_s *client, int status,
                            FAR const pnut_ui_event_t *ev, FAR void *arg)
    {
      FAR struct tally_s *d = arg;

      if (ev == NULL)
        {
          d->ui_open = false;         /* The system UI ended the stream */
          pnut_loop_stop(d->module.loop, d->ret);
          return;
        }

      pnut_ui_open_credit(client, d->stream, 1);
      switch (ev->which_kind)
        {
          case PNUT_UI_EVENT_WELCOME_TAG:
            tally_welcome(d, &ev->kind.welcome);
            break;

          case PNUT_UI_EVENT_INPUT_TAG:
            tally_input(d, &ev->kind.input);
            break;

          case PNUT_UI_EVENT_SHOWN_TAG:
            if (d->welcomed)
              {
                tally_show_list(d);   /* On top again: the list, as it is */
              }

            break;

          case PNUT_UI_EVENT_STOP_TAG:
            tally_leave(d);           /* The counts written first */
            break;

          default:
            break;                    /* Hidden: nothing to do behind */
        }
    }

    static void tally_opened(FAR struct pnut_ui_client_s *client, int status,
                             FAR const pnut_error_t *err, FAR void *arg)
    {
      FAR struct tally_s *d = arg;

      if (status != PNUT_STATUS_OK)
        {
          pnut_log(&d->module, PNUT_LOG_ERROR, "open: %d", status);
          d->ret = -EIO;
          pnut_loop_stop(d->module.loop, d->ret);
        }
    }

    /* Connected to the system UI: Open; gone: the app ends */

    static void tally_ui_state(FAR struct pnut_ui_client_s *client,
                               bool connected, FAR void *arg)
    {
      FAR struct tally_s *d = arg;
      pnut_ui_open_request_t in;

      if (!connected)
        {
          if (d->ui_open)
            {
              pnut_loop_stop(d->module.loop, 0);
            }

          return;
        }

      d->ui_open = true;
      memset(&in, 0, sizeof(in));
      in.level = TALLY_LEVEL;
      if (pnut_ui_open(client, &in, TALLY_CREDIT, TALLY_TIMEOUT, tally_opened,
                       tally_event, d, &d->stream) < 0)
        {
          d->ret = -EIO;
          pnut_loop_stop(d->module.loop, d->ret);
        }
    }

    static int tally_start(FAR struct pnut_module_s *module,
                           FAR struct pnut_loop_s *loop)
    {
      FAR struct tally_s *d = (FAR struct tally_s *)module;
      int ret;

      ret = pnut_ui_connect(loop, TALLY_UI, tally_ui_state, d, &d->ui);
      if (ret < 0)
        {
          return ret;
        }

      pnut_module_ready(module);
      return 0;
    }

    static void tally_stop(FAR struct pnut_module_s *module,
                           FAR struct pnut_loop_s *loop)
    {
      FAR struct tally_s *d = (FAR struct tally_s *)module;

      tally_write(d);                 /* However it ends: the counts kept */
      pnut_ui_disconnect(&d->ui);
    }

    /****************************************************************************
     * Public Functions
     ****************************************************************************/

    int tally_load(FAR struct tally_s *d)
    {
      char temp[TALLY_PATH_MAX];
      uint8_t buf[TALLY_SAVED];
      ssize_t got;
      int i;
      int k;

      memset(d->counts, 0, sizeof(d->counts));
      got = tally_read(d->path, buf, sizeof(buf));
      if (got == -ENOENT)
        {
          /* NuttX removes the old file before it renames the new one over
           * it: a restart between the two leaves only the new
           */

          snprintf(temp, sizeof(temp), "%s.new", d->path);
          got = tally_read(temp, buf, sizeof(buf));
        }

      if (got < 0)
        {
          return got;
        }

      if (got != TALLY_SAVED || buf[0] != TALLY_VERSION)
        {
          return -EINVAL;
        }

      for (i = 0; i < TALLY_COUNTERS; i++)
        {
          for (k = 0; k < 4; k++)
            {
              d->counts[i] |= (uint32_t)buf[1 + 4 * i + k] << (8 * k);
            }
        }

      return 0;
    }

    int tally_save(FAR struct tally_s *d)
    {
      char temp[TALLY_PATH_MAX];
      uint8_t buf[TALLY_SAVED];
      ssize_t put;
      int ret;
      int fd;
      int i;
      int k;

      if (snprintf(temp, sizeof(temp), "%s.new", d->path) >= (int)sizeof(temp))
        {
          return -ENAMETOOLONG;
        }

      ret = tally_mkdirs(d->path);
      if (ret < 0)
        {
          return ret;
        }

      buf[0] = TALLY_VERSION;
      for (i = 0; i < TALLY_COUNTERS; i++)
        {
          for (k = 0; k < 4; k++)
            {
              buf[1 + 4 * i + k] = (uint8_t)(d->counts[i] >> (8 * k));
            }
        }

      /* Written beside, then renamed over the old: a file is never half
       * written
       */

      fd = open(temp, O_WRONLY | O_CREAT | O_TRUNC, 0600);
      if (fd < 0)
        {
          return -errno;
        }

      put = write(fd, buf, sizeof(buf));
      ret = put == (ssize_t)sizeof(buf) ? 0 : put < 0 ? -errno : -EIO;
      if (close(fd) < 0 && ret == 0)
        {
          ret = -errno;
        }

      if (ret == 0 && rename(temp, d->path) < 0)
        {
          ret = -errno;
        }

      if (ret < 0)
        {
          unlink(temp);
        }

      return ret;
    }

    void tally_build_list(FAR struct tally_s *d)
    {
      FAR pnut_ui_show_request_t *in = &d->show;
      FAR pnut_ui_list_t *list = &in->content.list;
      uint8_t i;

      memset(in, 0, sizeof(*in));
      in->screen = TALLY_LIST;
      strlcpy(in->title, _("Tally"), sizeof(in->title));
      strlcpy(in->middle, _("Add"), sizeof(in->middle));
      in->focus = d->place + 1;

      in->options_count = 1;
      in->options[0].id = TALLY_OPT_RESET;
      strlcpy(in->options[0].label, _("Reset"), sizeof(in->options[0].label));
      strlcpy(in->options[0].letter, "r", sizeof(in->options[0].letter));

      in->which_content = PNUT_UI_SHOW_REQUEST_LIST_TAG;
      list->count = TALLY_COUNTERS;
      list->rows_count = TALLY_COUNTERS;
      for (i = 0; i < TALLY_COUNTERS; i++)
        {
          tally_row(d, &list->rows[i], i);
        }
    }

    void tally_build_reset(FAR struct tally_s *d, uint8_t counter)
    {
      FAR pnut_ui_show_request_t *in = &d->show;
      FAR pnut_ui_confirm_t *c = &in->content.confirm;

      memset(in, 0, sizeof(*in));
      in->screen = TALLY_SHEET;
      in->sheet  = true;
      in->which_content = PNUT_UI_SHOW_REQUEST_CONFIRM_TAG;
      snprintf(c->question, sizeof(c->question), _("Reset %s?"),
               _(g_names[counter]));
      snprintf(c->detail, sizeof(c->detail),
               _("Its count, %lu, goes back to 0."),
               (unsigned long)d->counts[counter]);
      strlcpy(c->confirm, _("Reset"), sizeof(c->confirm));
    }

    void tally_init(FAR struct tally_s *d)
    {
      memset(d, 0, sizeof(*d));
      d->module.name  = "tally";
      d->module.start = tally_start;
      d->module.stop  = tally_stop;
      d->path         = TALLY_PATH;
      d->keep_delay   = TALLY_KEEP_DELAY;
    }
    ```

??? example "`tests/unit/test_tallyapp.c`"

    ```c
    /****************************************************************************
     * pnut-os/tests/unit/test_tallyapp.c
     *
     * SPDX-License-Identifier: Apache-2.0
     * Copyright 2026 Your Name
     *
     ****************************************************************************/

    /* The Tally app (tallyapp.c) against a fake system UI: the list it shows,
     * Enter adding one, the counts written a moment after the changes and
     * read back, Reset asked first, its place given and taken back.
     */

    /****************************************************************************
     * Included Files
     ****************************************************************************/

    #include <errno.h>
    #include <setjmp.h>
    #include <stdarg.h>
    #include <stddef.h>
    #include <stdio.h>
    #include <stdlib.h>
    #include <string.h>
    #include <sys/stat.h>

    #include <cmocka.h>

    #include <pnut/loop.h>
    #include <pnut/timer.h>

    #include "tallyapp.h"

    /****************************************************************************
     * Pre-processor Definitions
     ****************************************************************************/

    #define FAKE_SHOWS    8
    #define FAKE_UPDATES  16

    /****************************************************************************
     * Private Types
     ****************************************************************************/

    struct step_s
    {
      uint32_t at;                    /* ms after the loop starts */
      CODE void (*run)(void);         /* NULL: the loop stops */
    };

    /****************************************************************************
     * Private Data
     ****************************************************************************/

    static char g_dir[] = "/tmp/pnut-tally-XXXXXX";
    static char g_path[64];
    static FAR struct pnut_loop_s *g_loop;
    static FAR struct tally_s *g_app;

    /* The fake system UI: the token its Welcome gives back, what the app
     * sent
     */

    static struct pnut_ui_server_s g_ui;
    static struct pnut_stream_s g_stream;
    static int g_token;               /* -1: opened, not resumed */
    static uint32_t g_level;
    static pnut_ui_show_request_t g_shows[FAKE_SHOWS];
    static int g_nshows;
    static pnut_ui_update_request_t g_updates[FAKE_UPDATES];
    static int g_nupdates;
    static pnut_ui_resume_request_t g_resumed;
    static int g_resumes;
    static int g_leaves;

    /****************************************************************************
     * Private Functions
     ****************************************************************************/

    static void ui_ready(FAR struct pnut_stream_s *stream, FAR void *arg)
    {
    }

    static void ui_closed(FAR struct pnut_stream_s *stream, int status,
                          FAR void *arg)
    {
    }

    static void push(FAR const pnut_ui_event_t *ev)
    {
      assert_int_equal(pnut_ui_open_push(&g_ui, &g_stream, ev), 0);
    }

    /* Open: accepted, and Welcome at once, opened or resumed */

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

    static void ui_ok(FAR const struct pnut_request_s *req,
                      CODE int (*reply)(FAR struct pnut_ui_server_s *,
                                        FAR const struct pnut_request_s *, int,
                                        FAR const pnut_ui_reply_t *))
    {
      pnut_ui_reply_t out;

      memset(&out, 0, sizeof(out));
      reply(&g_ui, req, PNUT_STATUS_OK, &out);
    }

    static void ui_show(FAR struct pnut_ui_server_s *server,
                        FAR const struct pnut_request_s *req,
                        FAR const pnut_ui_show_request_t *in, FAR void *arg)
    {
      assert_true(g_nshows < FAKE_SHOWS);
      g_shows[g_nshows++] = *in;
      ui_ok(req, pnut_ui_show_reply);
    }

    static void ui_update(FAR struct pnut_ui_server_s *server,
                          FAR const struct pnut_request_s *req,
                          FAR const pnut_ui_update_request_t *in,
                          FAR void *arg)
    {
      assert_true(g_nupdates < FAKE_UPDATES);
      g_updates[g_nupdates++] = *in;
      ui_ok(req, pnut_ui_update_reply);
    }

    static void ui_resume(FAR struct pnut_ui_server_s *server,
                          FAR const struct pnut_request_s *req,
                          FAR const pnut_ui_resume_request_t *in,
                          FAR void *arg)
    {
      g_resumed = *in;
      g_resumes++;
      ui_ok(req, pnut_ui_resume_reply);
    }

    static void ui_leave(FAR struct pnut_ui_server_s *server,
                         FAR const struct pnut_request_s *req,
                         FAR const pnut_ui_leave_request_t *in, FAR void *arg)
    {
      g_leaves++;
      ui_ok(req, pnut_ui_leave_reply);
    }

    static const struct pnut_ui_handlers_s g_ui_handlers =
    {
      .open    = ui_open,
      .show    = ui_show,
      .update  = ui_update,
      .resume  = ui_resume,
      .leave   = ui_leave,
    };

    /* What the owner does, as the fake system UI tells it */

    static void input(uint32_t screen, int action, uint32_t row,
                      uint32_t option)
    {
      pnut_ui_event_t ev;

      memset(&ev, 0, sizeof(ev));
      ev.which_kind = PNUT_UI_EVENT_INPUT_TAG;
      ev.kind.input.screen = screen;
      ev.kind.input.action = action;
      ev.kind.input.row    = row;
      ev.kind.input.option = option;
      push(&ev);
    }

    static void event(pb_size_t kind)
    {
      pnut_ui_event_t ev;

      memset(&ev, 0, sizeof(ev));
      ev.which_kind = kind;
      push(&ev);
    }

    static void add_tea(void)
    {
      input(TALLY_LIST, PNUT_UI_INPUT_ACTION_ROW_OPENED, 1, 0);
    }

    static void add_birds(void)
    {
      input(TALLY_LIST, PNUT_UI_INPUT_ACTION_ROW_OPENED, 4, 0);
    }

    static void press_back(void)
    {
      input(TALLY_LIST, PNUT_UI_INPUT_ACTION_BACK, 0, 0);
    }

    static void stop(void)
    {
      event(PNUT_UI_EVENT_STOP_TAG);
    }

    /* The steps, each at its time on the loop; the app as main() makes it,
     * but for its file and its delay
     */

    static void step_timer(FAR struct pnut_loop_s *loop,
                           FAR struct pnut_timer_s *timer, FAR void *arg)
    {
      FAR const struct step_s *s = arg;

      if (s->run != NULL)
        {
          s->run();
        }
      else
        {
          pnut_loop_stop(loop, 0);
        }
    }

    static void run(FAR const struct step_s *steps, int nsteps)
    {
      struct pnut_loop_config_s config;
      int i;

      pnut_loop_defaults(&config);
      config.rundir = g_dir;
      config.timers = 32;
      assert_int_equal(pnut_loop_create(&config, &g_loop), 0);
      assert_int_equal(pnut_ui_serve(g_loop, TALLY_UI, 0, &g_ui_handlers,
                                     NULL, &g_ui), 0);
      tally_init(g_app);
      g_app->path       = g_path;
      g_app->keep_delay = 200;
      assert_int_equal(pnut_module_add(g_loop, &g_app->module), 0);
      for (i = 0; i < nsteps; i++)
        {
          assert_int_equal(pnut_timer_start(g_loop, steps[i].at, 0,
                                            step_timer, (FAR void *)&steps[i],
                                            NULL), 0);
        }

      pnut_loop_run(g_loop);
      pnut_ui_close(&g_ui);
      pnut_loop_destroy(g_loop);
    }

    /* The counts in the file, as a fresh app reads them: 0, or an error */

    static int kept(FAR uint32_t *counts)
    {
      FAR struct tally_s *d = calloc(1, sizeof(*d));
      int ret;

      assert_non_null(d);
      tally_init(d);
      d->path = g_path;
      ret = tally_load(d);
      memcpy(counts, d->counts, sizeof(d->counts));
      free(d);
      return ret;
    }

    /* Counts written to the file before the app starts */

    static void keep(uint32_t tea, uint32_t water, uint32_t stairs,
                     uint32_t birds)
    {
      FAR struct tally_s *d = calloc(1, sizeof(*d));

      assert_non_null(d);
      tally_init(d);
      d->path = g_path;
      d->counts[0] = tea;
      d->counts[1] = water;
      d->counts[2] = stairs;
      d->counts[3] = birds;
      assert_int_equal(tally_save(d), 0);
      free(d);
    }

    static FAR const pnut_ui_row_t *last_row(void)
    {
      FAR const pnut_ui_update_request_t *u = &g_updates[g_nupdates - 1];

      assert_true(g_nupdates > 0);
      assert_int_equal(u->screen, TALLY_LIST);
      assert_int_equal(u->which_change, PNUT_UI_UPDATE_REQUEST_ROW_TAG);
      return &u->change.row;
    }

    static int setup(void **state)
    {
      strcpy(g_dir, "/tmp/pnut-tally-XXXXXX");
      assert_non_null(mkdtemp(g_dir));
      snprintf(g_path, sizeof(g_path), "%s/data/counts", g_dir);
      g_app = calloc(1, sizeof(*g_app));
      assert_non_null(g_app);
      g_token = -1;
      g_level = 0;
      g_nshows = g_nupdates = g_resumes = g_leaves = 0;
      return 0;
    }

    static int teardown(void **state)
    {
      char cmd[64];

      free(g_app);
      snprintf(cmd, sizeof(cmd), "rm -rf %s", g_dir);
      assert_int_equal(system(cmd), 0);
      return 0;
    }

    /****************************************************************************
     * Name: test_tally_first
     *
     * Description:
     *   First opened, nothing kept: a List at catalogue level 1, its four
     *   counters at 0, the first focused; Add the primary action; Options ›
     *   Reset (R).  Back leaves, with nothing to write.
     ****************************************************************************/

    static void test_tally_first(void **state)
    {
      static const struct step_s steps[] =
      {
        { 100, press_back },
        { 200, NULL },
      };

      FAR const pnut_ui_show_request_t *in = &g_shows[0];
      FAR const pnut_ui_list_t *list = &in->content.list;
      uint32_t counts[TALLY_COUNTERS];

      run(steps, 2);
      assert_int_equal(g_level, 1);
      assert_int_equal(g_nshows, 1);
      assert_int_equal(in->screen, TALLY_LIST);
      assert_string_equal(in->title, "Tally");
      assert_string_equal(in->middle, "Add");
      assert_int_equal(in->focus, 1);
      assert_int_equal(in->options_count, 1);
      assert_string_equal(in->options[0].label, "Reset");
      assert_string_equal(in->options[0].letter, "r");
      assert_int_equal(in->which_content, PNUT_UI_SHOW_REQUEST_LIST_TAG);
      assert_int_equal(list->count, 4);
      assert_int_equal(list->rows_count, 4);
      assert_int_equal(list->rows[0].id, 1);
      assert_string_equal(list->rows[0].title, "Cups of tea");
      assert_string_equal(list->rows[0].value.text, "0");
      assert_string_equal(list->rows[3].title, "Birds seen");
      assert_int_equal(g_leaves, 1);
      assert_int_equal(kept(counts), -ENOENT);
    }

    /****************************************************************************
     * Name: test_tally_add
     *
     * Description:
     *   Enter on a row adds one, answered with that row; three quick ones are
     *   one write, 200 ms (the test's delay) after the first, not three.  The
     *   place is given when it changes, once: Birds seen, the fourth.
     ****************************************************************************/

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

    /****************************************************************************
     * Name: test_tally_restored
     *
     * Description:
     *   Counts kept, and a place given back (Welcome RESUMED, the third
     *   counter): the list shows them, focused on it.
     ****************************************************************************/

    static void test_tally_restored(void **state)
    {
      static const struct step_s steps[] =
      {
        { 100, NULL },
      };

      FAR const pnut_ui_list_t *list = &g_shows[0].content.list;

      keep(3, 0, 12, 1);
      g_token = 2;
      run(steps, 1);
      assert_int_equal(g_nshows, 1);
      assert_int_equal(g_shows[0].focus, 3);
      assert_string_equal(list->rows[0].value.text, "3");
      assert_string_equal(list->rows[2].value.text, "12");
      assert_string_equal(list->rows[3].value.text, "1");
    }

    /****************************************************************************
     * Name: test_tally_reset
     *
     * Description:
     *   Options › Reset on a row asks first, a Confirm over the list naming
     *   the counter.  An Enter that comes while it is up is dropped; Cancel
     *   changes nothing.  Asked again and confirmed: 0, that row sent, kept.
     ****************************************************************************/

    static void reset_ask(void)
    {
      input(TALLY_LIST, PNUT_UI_INPUT_ACTION_OPTION_CHOSEN, 3,
            TALLY_OPT_RESET);
    }

    static void reset_asked(void)
    {
      FAR const pnut_ui_show_request_t *in = &g_shows[g_nshows - 1];

      assert_int_equal(g_nshows, 2);
      assert_int_equal(in->screen, TALLY_SHEET);
      assert_true(in->sheet);
      assert_int_equal(in->which_content, PNUT_UI_SHOW_REQUEST_CONFIRM_TAG);
      assert_string_equal(in->content.confirm.question,
                          "Reset Flights of stairs?");
      assert_string_equal(in->content.confirm.detail,
                          "Its count, 12, goes back to 0.");
      assert_string_equal(in->content.confirm.confirm, "Reset");
      input(TALLY_LIST, PNUT_UI_INPUT_ACTION_ROW_OPENED, 3, 0);
    }

    static void reset_cancel(void)
    {
      assert_int_equal(g_nupdates, 0);              /* The Enter dropped */
      input(TALLY_SHEET, PNUT_UI_INPUT_ACTION_CANCELLED, 0, 0);
    }

    static void reset_confirm(void)
    {
      assert_int_equal(g_nupdates, 0);
      reset_ask();
      input(TALLY_SHEET, PNUT_UI_INPUT_ACTION_CONFIRMED, 0, 0);
    }

    static void reset_check(void)
    {
      uint32_t counts[TALLY_COUNTERS];

      assert_int_equal(g_nupdates, 1);
      assert_int_equal(last_row()->id, 3);
      assert_string_equal(last_row()->value.text, "0");
      assert_int_equal(kept(counts), 0);
      assert_int_equal(counts[0], 3);
      assert_int_equal(counts[2], 0);
    }

    static void test_tally_reset(void **state)
    {
      static const struct step_s steps[] =
      {
        { 100, reset_ask },
        { 150, reset_asked },
        { 200, reset_cancel },
        { 250, reset_confirm },
        { 600, reset_check },
        { 650, NULL },
      };

      keep(3, 0, 12, 1);
      run(steps, 6);
    }

    /****************************************************************************
     * Name: test_tally_stop
     *
     * Description:
     *   Stop: the counts written at once, before the delay, and the app
     *   leaves.  Shown before it: the list shown again, as it is.
     ****************************************************************************/

    static void stop_shown(void)
    {
      event(PNUT_UI_EVENT_SHOWN_TAG);
    }

    static void test_tally_stop(void **state)
    {
      static const struct step_s steps[] =
      {
        { 100, add_tea },
        { 120, stop_shown },
        { 140, stop },
        { 1000, NULL },               /* Not reached: Leave ends the loop */
      };

      uint32_t counts[TALLY_COUNTERS];

      run(steps, 4);
      assert_int_equal(g_nshows, 2);
      assert_string_equal(g_shows[1].content.list.rows[0].value.text, "1");
      assert_int_equal(g_leaves, 1);
      assert_int_equal(kept(counts), 0);
      assert_int_equal(counts[0], 1);
    }

    /****************************************************************************
     * Name: test_tally_damaged
     *
     * Description:
     *   A file that does not hold together (another size, another version)
     *   is read as all 0, and the list shows.
     ****************************************************************************/

    static void test_tally_damaged(void **state)
    {
      static const struct step_s steps[] =
      {
        { 100, NULL },
      };

      uint32_t counts[TALLY_COUNTERS];
      FILE *f;

      keep(3, 0, 12, 1);
      f = fopen(g_path, "r+b");
      assert_non_null(f);
      fputc(TALLY_VERSION + 1, f);
      fclose(f);
      assert_int_equal(kept(counts), -EINVAL);
      run(steps, 1);
      assert_int_equal(g_nshows, 1);
      assert_string_equal(g_shows[0].content.list.rows[2].value.text, "0");
    }

    /****************************************************************************
     * Public Functions
     ****************************************************************************/

    int main(void)
    {
      const struct CMUnitTest tests[] =
      {
        cmocka_unit_test_setup_teardown(test_tally_first, setup, teardown),
        cmocka_unit_test_setup_teardown(test_tally_add, setup, teardown),
        cmocka_unit_test_setup_teardown(test_tally_restored, setup, teardown),
        cmocka_unit_test_setup_teardown(test_tally_reset, setup, teardown),
        cmocka_unit_test_setup_teardown(test_tally_stop, setup, teardown),
        cmocka_unit_test_setup_teardown(test_tally_damaged, setup, teardown),
      };

      return cmocka_run_group_tests_name("tallyapp", tests, NULL, NULL);
    }
    ```

??? example "`tests/unit/test_ui_tally.c`"

    ```c
    /****************************************************************************
     * pnut-os/tests/unit/test_ui_tally.c
     *
     * SPDX-License-Identifier: Apache-2.0
     * Copyright 2026 Your Name
     *
     ****************************************************************************/

    /* The Tally app's screens as the system UI draws them: built by the app's
     * own code (tally_build_list, tally_build_reset) from made-up counts,
     * sent by a fake app, drawn, and kept as tests/screens/tally*.  And the
     * app itself on the test's loop, started as Menu starts it, a counter
     * added with Enter.
     */

    /****************************************************************************
     * Included Files
     ****************************************************************************/

    #include <setjmp.h>
    #include <stdarg.h>
    #include <stddef.h>

    #include <cmocka.h>

    #include "fake_app.h"

    #include "apptpl.h"
    #include "keymap.h"

    #include "tallyapp.h"

    /****************************************************************************
     * Private Data
     ****************************************************************************/

    static const int g_templates[] =
    {
      PNUT_UI_TEMPLATE_UI_TEMPLATE_LIST,
      PNUT_UI_TEMPLATE_UI_TEMPLATE_CONFIRM
    };

    /* The app's state, its screens built from made-up counts; or the app
     * itself, its file in the test's folder
     */

    static FAR struct tally_s *g_d;
    static char g_path[96];
    static bool g_seen[2];

    /****************************************************************************
     * Private Functions
     ****************************************************************************/

    static void connect_app(void)
    {
      app_connect(&g_app);
    }

    static void open_app(void)
    {
      app_open(&g_app, NULL, 32);
    }

    /* Made-up counts, the third counter focused */

    static void counts(void)
    {
      g_d->counts[0] = 3;
      g_d->counts[1] = 0;
      g_d->counts[2] = 12;
      g_d->counts[3] = 1;
      g_d->place = 2;
    }

    static void send_list(void)
    {
      counts();
      tally_build_list(g_d);
      app_send_show(&g_app, &g_d->show);
    }

    static void send_reset(void)
    {
      tally_build_reset(g_d, 2);
      app_send_show(&g_app, &g_d->show);
    }

    static void options(void)
    {
      key(KEYMAP_F1, true);
    }

    static void img_list(void)
    {
      save("tally");
    }

    static void img_options(void)
    {
      save("tally-options");
    }

    static void img_reset(void)
    {
      save("tally-reset");
    }

    static void img_added(void)
    {
      save("tally-added");
    }

    /* The app's module on the loop, started a little later, as Menu starts
     * its task once Service states is asked
     */

    static CODE int (*g_start)(FAR struct pnut_module_s *module,
                               FAR struct pnut_loop_s *loop);

    static void app_started(FAR struct pnut_loop_s *loop,
                            FAR struct pnut_timer_s *timer, FAR void *arg)
    {
      assert_int_equal(g_start(&g_d->module, loop), 0);
    }

    static int app_later(FAR struct pnut_module_s *module,
                         FAR struct pnut_loop_s *loop)
    {
      return pnut_timer_start(loop, 100, 0, app_started, NULL, NULL);
    }

    static void app_module(FAR struct pnut_loop_s *loop)
    {
      g_d->path = g_path;
      g_start = g_d->module.start;
      g_d->module.start = app_later;
      assert_int_equal(pnut_module_add(loop, &g_d->module), 0);
    }

    /* The rows the List keeps, as the app sent them */

    static FAR const pnut_ui_row_t *row(int i)
    {
      return &((FAR struct app_scr_s *)ui_top(&g_ui)->state)->
              t.list.list.rows[i];
    }

    static void played_start(void)
    {
      assert_int_equal(host_start(&g_ui.host, TALLY_ID), 0);
    }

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

    static int teardown(void **state)
    {
      free(g_d);
      return fake_teardown(state);
    }

    /****************************************************************************
     * Name: test_tally_list
     *
     * Description:
     *   The counters on a List, each its count at the right, the third
     *   focused; Options, Add, Back.  Its Options: Reset, lettered R.
     ****************************************************************************/

    static void test_tally_list(void **state)
    {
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

      run(steps, 7);
      assert_int_equal(g_app.status, PNUT_STATUS_OK);
    }

    /****************************************************************************
     * Name: test_tally_reset
     *
     * Description:
     *   Reset asked over the list: the counter's name, its count, Reset and
     *   Cancel.
     ****************************************************************************/

    static void test_tally_reset(void **state)
    {
      static const struct step_s steps[] =
      {
        { 20, connect_app },
        { 60, open_app },
        { 200, send_list },
        { 300, send_reset },
        { 900, img_reset },
        { 950, NULL },
      };

      run(steps, 6);
      assert_int_equal(g_app.status, PNUT_STATUS_OK);
    }

    /****************************************************************************
     * Name: test_tally_played
     *
     * Description:
     *   The app started from Menu shows its counters at 0; Enter on the first
     *   adds one, and the row says 1.
     ****************************************************************************/

    static void test_tally_played(void **state)
    {
      static const struct step_s steps[] =
      {
        { 20, played_start },
        { 1500, played_first },
        { 2300, played_added },
        { 2350, img_added },
        { 2400, NULL },
      };

      snprintf(g_path, sizeof(g_path), "%s/counts", g_dir);
      g_before = app_module;
      run(steps, 5);
      assert_true(g_seen[0]);
      assert_true(g_seen[1]);
    }

    /****************************************************************************
     * Public Functions
     ****************************************************************************/

    int main(void)
    {
      const struct CMUnitTest tests[] =
      {
        cmocka_unit_test_setup_teardown(test_tally_list, setup, teardown),
        cmocka_unit_test_setup_teardown(test_tally_reset, setup, teardown),
        cmocka_unit_test_setup_teardown(test_tally_played, setup, teardown),
      };

      return cmocka_run_group_tests_name("ui_tally", tests, NULL, NULL);
    }
    ```

??? example "`po/org.example.tally/pl.po`"

    ```po
    msgid ""
    msgstr ""
    "Content-Type: text/plain; charset=UTF-8\n"
    "Language: pl\n"
    "Plural-Forms: nplurals=3; plural=(n==1 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2);\n"

    #: src/apps/tally/tallyapp.c
    msgid "Cups of tea"
    msgstr "Filiżanki herbaty"

    #: src/apps/tally/tallyapp.c
    msgid "Glasses of water"
    msgstr "Szklanki wody"

    #: src/apps/tally/tallyapp.c
    msgid "Flights of stairs"
    msgstr "Piętra po schodach"

    #: src/apps/tally/tallyapp.c
    msgid "Birds seen"
    msgstr "Widziane ptaki"

    #: src/apps/tally/tallyapp.c
    msgid "Tally"
    msgstr "Licznik"

    #: src/apps/tally/tallyapp.c
    msgid "Add"
    msgstr "Dodaj"

    #: src/apps/tally/tallyapp.c
    msgid "Reset"
    msgstr "Wyzeruj"

    #: src/apps/tally/tallyapp.c
    msgid "Reset %s?"
    msgstr "Wyzerować: %s?"

    #: src/apps/tally/tallyapp.c
    msgid "Its count, %lu, goes back to 0."
    msgstr "Stan licznika, %lu, wróci do 0."
    ```

??? example "`po/org.example.tally/fr.po`"

    ```po
    msgid ""
    msgstr ""
    "Content-Type: text/plain; charset=UTF-8\n"
    "Language: fr\n"
    "Plural-Forms: nplurals=2; plural=(n > 1);\n"

    #: src/apps/tally/tallyapp.c
    msgid "Cups of tea"
    msgstr "Tasses de thé"

    #: src/apps/tally/tallyapp.c
    msgid "Glasses of water"
    msgstr "Verres d’eau"

    #: src/apps/tally/tallyapp.c
    msgid "Flights of stairs"
    msgstr "Étages à pied"

    #: src/apps/tally/tallyapp.c
    msgid "Birds seen"
    msgstr "Oiseaux vus"

    #: src/apps/tally/tallyapp.c
    msgid "Tally"
    msgstr "Compteur"

    #: src/apps/tally/tallyapp.c
    msgid "Add"
    msgstr "Ajouter"

    #: src/apps/tally/tallyapp.c
    msgid "Reset"
    msgstr "Réinitialiser"

    #: src/apps/tally/tallyapp.c
    msgid "Reset %s?"
    msgstr "Réinitialiser « %s » ?"

    #: src/apps/tally/tallyapp.c
    msgid "Its count, %lu, goes back to 0."
    msgstr "Son compte, %lu, revient à 0."
    ```
