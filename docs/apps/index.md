# Writing an app

An app is a native program of its own that talks to the system UI over
`pnut.Ui`
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
It describes its screens in the system UI's [templates](../system-ui/templates.md)
and is told what the owner does; the system UI starts it, keeps it warm
behind, and stops it ([App hosting](../system-ui/apps.md)). The built-in
apps are in [`src/apps/`](https://github.com/pnut-labs/pnut-os/tree/master/src/apps):
[Messages](messages.md), [Phone](phone.md) (with [Contacts](contacts.md)),
[Calendar](calendar.md), [Reminders](reminders.md), [Notes](notes.md),
[Clock](clock.md), [Files](files.md), [Calculator](calculator.md),
[Radio](radio.md), [Weather](weather.md), [Twofold](twofold.md) and
[Chess](chess.md), each with a page here. Weather is the one to read for an
app that fetches data, Chess for a board game. Twofold
([`src/apps/twofold/`](https://github.com/pnut-labs/pnut-os/tree/master/src/apps/twofold))
is the smallest; `uidemo`
([`src/commands/uidemo.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/uidemo.c))
shows the protocol alone, from the shell. [Your first app](tutorial/index.md)
builds a small one, Tally, step by step, with its tests.

!!! info "Why templates, not pixels"
    The e-paper's redraw rules, the key map, the fonts and the owner's
    design are the system UI's. An app that sends content gets all of
    them, and works on the next device unchanged.

## What an app is made of

| Part | Where | Twofold's |
|---|---|---|
| The program: a loop and the app's module | `src/apps/<name>/main.c` and the app's code | `pnut_twofold`: `main.c`, `foldapp.c`, the game in `fold.c` |
| Its build option | `Kconfig` (`CONFIG_PNUT_APP_<NAME>`, depending on `PNUT_UI`), `Makefile`, `Make.defs`; turned on in the target's `configs/<target>/fragment.config` | `CONFIG_PNUT_APP_TWOFOLD` |
| Its manifest | `src/apps/<name>/manifest.toml`, made into `/etc/apps/<id>.manifest` at build | Grid, Confirm, Choice |
| Its service | a `service <id> <program>` block in `etc/init.d/pnut.rc`, `norestart`, never started at boot | `service org.pnut.twofold pnut_twofold` |
| Its program's line | `etc/pnut/programs`: the app's id as both program and service; it owns no settings of the system's | `org.pnut.twofold org.pnut.twofold` |
| Its tile | Menu's or Home's, in `src/ui/apps.c`: a name, an icon, the id, and a view if the tile opens one | Menu › Games |
| Its strings | its own gettext domain, named by its id: `po/<id>/`, listed in the Makefile's `I18N_DOMAINS`; `textdomain(<id>)` at its start. Its manifest's are among them: its name, its reasons, its notification channels | `org.pnut.twofold` |
| Its files | `/var/lib/apps/<id>/data/`, folders made by the app | `.../data/game` |

The **id** is a reverse-DNS name: lower-case letters, digits, hyphens and
underscores, at least two labels, up to 63 bytes. It names the service,
the manifest, the gettext domain and the app's folder.

Nothing lists the app's folder. `src/apps/Make.defs` includes every
`src/apps/*/Make.defs`; as NuttX is configured, nuttx-apps'
`tools/mkkconfig.sh` writes `src/apps/Kconfig` with every
`src/apps/*/Kconfig` in it, under the Apps menu. At each build of a
target, `tools/stage-etc.sh` encodes every `src/apps/*/manifest.toml`
into `/etc/apps/`, whether the app's option is on or not.

### The manifest

```toml
id = "org.pnut.example"
icon = "notes"                 # a name from src/ui/theme/icons
name = "Example"
templates = [
  "ui_template_list",
  "ui_template_confirm",
]

[[channels]]                   # notification channels, 8 at most
id = "done"
name = "Finished"
description = "When a job is done"
level = "notification_level_normal"

[notifications]                # why, for the sheet that asks the owner
reasons = ["telling you when a job is done"]
```

`tools/app-manifest` encodes it as a `pnut.AppManifest`
([Manifest](../interfaces/manifest.md)), each field checked against the
message's sizes: up to 32 templates, a name of up to 32 bytes, an icon
name of up to 16. A Show of a template the manifest does not list is refused
(`NOT_LISTED`).

**What the owner reads is English here,** and translated in the app's own
catalogue: the name, the reasons, the channels' names and descriptions. Nothing
marks them, `make po` finds them, and the system shows them in the phone's
language ([below](#the-name-in-other-languages)).

Channels are for posting notifications
([Notifications](../subsystems/notifications.md#who-may-post)), and an app
with channels gives its reasons. An app that downloads names its hosts, and
why, in an `[internet]` table; what the owner is asked, and when, is in
[Permissions](permissions.md). One that shows a Board names its sets of
pictures in `[[pictures]]`
([Its pictures](../system-ui/templates.md#its-pictures)); Chess's is an
example.

The **icon** is the name of a file in
[`src/ui/theme/icons`](https://github.com/pnut-labs/pnut-os/tree/master/src/ui/theme/icons),
without `.svg` (`notes`, `tick`, `twofold`): an app picks one of them.
Nothing checks the name; one not in the set draws no icon. A new icon is
a change to the system UI, not to the app: icons are numbered in the
order of their files, so a new one moves the code points of those after
it ([Theme](../system-ui/theme.md#icons)).

To check a manifest by hand, after `make gen`, into a folder that
exists:

```sh
mkdir -p build/check
PYTHONPATH=build/gen/py tools/app-manifest build/gen/descriptors.pb \
  src/apps/<name>/manifest.toml build/check
```

It writes `build/check/<id>.manifest`, or names the field that is wrong.
`make test` encodes every app's manifest in `src/apps` too, and stops at a wrong
one.

### Its tile

A tile is a row of a table in `src/ui/apps.c`, in the order shown:
`g_menu` (Menu), `g_shortcuts` (Home), or a folder's, `g_tools` (Tools)
or `g_games` (Games). Its icon is `UI_ICON_<NAME>`, from the same set as
the manifest's.

`test_menu_order` in `tests/unit/test_ui_screens.c` pins each table, and
the screens' tests keep pictures of each:

| Table | `test_menu_order` checks | A new tile there changes | Its pictures |
|---|---|---|---|
| `g_menu` | the count (20), each page's names in order (`page1`, `page2`), Tools and Games by their places (18, 19) | the count; its page's list, its size and its loop; the folders' places if it goes before them | `menu-1.png`, `menu-2.png`, `pl-menu-1.png`, `fr-menu-1.png` |
| `g_tools` | the count (4) and every name in order (`tools`) | its name in `tools` at its place; 4 made 5 in the list's size, the count and the loop | `folder-tools.png`, `pl-folder-tools.png`, `fr-folder-tools.png` |
| `g_games` | the first two names, by index; no count | after Twofold, nothing fails: add a check of its name, by its index; before, the names after it move | `folder-games.png` |
| `g_shortcuts` | the count (6) and every name in order (`shortcuts`) | its name in `shortcuts`; 6 made 7 in the list's size, the count and the loop | `home.png`, `pl-home.png`, `fr-home.png` |

A new tile changes the pictures that show its table. `make screens`
writes them again; look at them, and commit them with the change: the
pull request shows them.

The tile's name, `N_("…")` in `src/ui/apps.c`, is a string of the system UI's
domain, `pnut-ui`, not the app's: `make po` adds it to `po/pnut-ui/pl.po` and
`fr.po`, and it is translated there too, **in the same words** as the
manifest's name in the app's own catalogue. Menu and Settings then call the app
the same; `test_ui_names` fails where they differ. Where one app has two tiles
(Phone and Contacts), the second one's name is a string of the app's too.

!!! info "Why Menu does not read the app's catalogue"
    A catalogue is read from flash the first time something in it is asked for.
    Menu would read one for every app on the page as it opens. The system UI's
    own is loaded already.

### Its strings

Every string an app shows is translated in every catalogue, Polish and
French today: `make test` fails on one left out. The app's own are in
its domain ([Adding a domain](../system-ui/languages.md#adding-a-domain));
each new one goes in as [Adding a string](../system-ui/languages.md#adding-a-string)
says. The app defines the marks in its own header, as Twofold's
`foldapp.h` does:

```c
#include <pnut/language.h>
#include <pnut/module.h>

#ifdef CONFIG_LIBC_LOCALE_GETTEXT   /* The configuration: pnut/module.h's */
#  include <libintl.h>
#endif

#ifndef _                         /* The system UI's tests have theirs */
#  ifdef CONFIG_LIBC_LOCALE_GETTEXT
#    define _(s)        gettext(s)
#  else
#    define _(s)        (s)
#  endif
#  define NG_(s, p, n)  pnut_language_ngettext(s, p, n)
#endif
```

`NG_()` is a plural, translated in the program's domain; without gettext
(the unit tests) it gives the English
([Marking strings](../system-ui/languages.md#marking-strings)).

### The name in other languages

The system says an app's name in its own sentences, so the app translates it
once, for all of them:

| Where the system says it | In Polish, for example |
|---|---|
| a [permission's sheet](permissions.md) | "Aplikacja Pogoda chce korzystać z internetu, aby:" |
| Settings › Notifications, the list and the app's own page | "Pogoda" |
| the notification centre, over an app's notifications, and for an app that could not be opened | "WIADOMOŚCI", "Nie udało się otworzyć: Pogoda" |
| an app that opens, is waited for, does not answer, stopped working or cannot be opened | "Otwieranie: Pogoda…", "Aplikacja Pogoda nie odpowiada" |
| the heading of a [Confirm with answers of its own](../system-ui/templates.md#answers-of-its-own) | "KALENDARZ", then the app's own words |

What you do:

1. Write the name in English in `manifest.toml` (`name = "Weather"`).
2. Run `make po`. It puts the name into `po/<app id>/<language>.po` with the
   app's other strings.
3. Translate it there, in each language, as the app calls itself on its own
   screens. The same English text is one entry, so the two cannot differ. A name
   that stays as it is (Twofold, Radio) is written again as its own translation:
   `make test` fails on one left out.
4. If your own words send the owner to the app's page in Settings ("Allow it in
   Settings: Notifications, then Weather."), use the translated name in them: it
   is what Settings shows.

What to know:

- **32 bytes at most, translated too.** A letter outside ASCII takes two or
  more. `make test` fails on a longer one. In a pack from elsewhere it is cut,
  at a whole letter.
- **Write it as a name on its own,** in its basic form. The system puts it into
  its sentences as it is, and never changes its ending
  ([Sentences with an app's name](../system-ui/languages.md#sentences-with-an-apps-name)).
- **It is in the language pack, not in the firmware.** With a new firmware and
  an old pack, a name that is new in the catalogue shows in English
  ([Packs and the slot](../system-ui/languages.md#packs-and-the-slot)).
- **Without a translation** it shows in English. A program from the developer's
  shell, which has no manifest, shows its id.
- **It is shown as a network's name is:** a letter that no font has, or a word
  that could pass for a Latin one, shows as its bytes
  ([Fonts](../system-ui/fonts.md#how-a-name-is-shown)). A translation that
  falls under that rule needs another word; `test_ui_names` finds one of a
  built-in app.
- **The shell and the log** keep the app's id.

### Its notification channels in other languages

The `name` and the `description` of each of the `[[channels]]` are translated in
the same way. Settings › Notifications shows them in the list, on the app's page
and over the channel's own.

- **Each is one line,** cut at its end where it is too long. Beside the level
  some 25 letters have room: keep a translation about that long. Nothing
  refuses a longer one, but for a built-in app `test_ui_names` fails when one
  is cut.
- **In the list** an app's channels stand on one line, one after the other. Put
  the one that matters most first.
- **The `id`** is never shown, and never translated.
- **A text used elsewhere in the app too** is one entry with one translation:
  Messages' "A message could not be kept" is a channel's description and a
  notification's text.

## The session

1. **Connect** a `pnut.Ui` client to `ui` (`pnut_ui_connect()`). Once
   connected, call **Open** with the catalogue level the app was built
   for and some credit (Twofold gives 8); give one credit back for each
   event read (`pnut_ui_open_credit()`). With 16 events waiting for its
   credit, one more takes the app off; so does none read for 3 s.
2. **Welcome** comes first. By its `reason`: `OPENED`, show the first
   screen (its `view`, when a tile names one); `RESUMED`, the place its
   `token` says; `NOTIFIED`, what the notification's `action` and data
   say. Keep its `level` if you send a
   [headline, a chart or a tag](../system-ui/headline-chart.md), a
   [Board](../system-ui/templates.md#board) or a Confirm with
   [answers of its own](../system-ui/templates.md#answers-of-its-own), and its
   [decimal sign](../system-ui/apps.md#numbers-in-your-own-text) if you
   write numbers in your own words. A second Welcome may come later, just
   before Shown: a warm app brought back by a tile that names a view. It
   has the first one's fields again, `reason` `OPENED`, that `view`, and
   no token or notification, so its `view` is how you know it.
3. **Show** a screen: an id the app chooses (never 0), a template, its
   content, the item focused. Keep the app's own stack of screens: the
   system UI holds only the one on top.
4. **Answer the events:**
    - **Input:** a new Show, an Update, a sheet, or Leave;
    - **Back:** the screen before, a Confirm (changes to throw away), or
      **Leave** on the first screen;
    - **Page needed:** Rows from the index asked, or Bubbles; every page
      asked is answered, with none when there is nothing to give;
    - **Shown:** a Show of the current screen;
    - **Permission:** the owner's answer, which the app follows
      ([Permissions](permissions.md#asking));
    - **Text**, **Edited:** what was typed ([Keys and input](../system-ui/input.md#typed-text-and-apps)).
5. **Resume** whenever the app's place changes (which screen, which item,
   a draft's id): up to 512 bytes, kept in memory by the system UI and
   given back in Welcome. Larger state the app saves itself.
6. **Hidden:** the app is behind. It may go on working, but nothing it
   shows is seen: Messages, hidden, shows a message arriving in the open
   thread without marking it read, and marks it on Shown.
7. **Stop:** save, give the token, and Leave, all within 3 s; past that
   the task is stopped. A background job is told to stop first, or the save
   waits behind it
   ([Telling it to stop](../architecture/loop.md#telling-it-to-stop)). An
   app that crashes three times in a row is disabled until the owner tries
   it again.
8. **The connection gone** (the system UI restarted): stop the loop.

The apps' contract is to answer an event that needs a new screen within
**200 ms**, so that the answer is drawn with the owner's key. Slow work
(a file read or written, a folder listed) goes to a job on a worker
thread ([Jobs](../architecture/loop.md#jobs)): Notes and Files run one
worker. Work that computes for long, a game's search for a move, goes to a
[background job](../architecture/loop.md#background-jobs), which keys and the
screen never wait for: [Chess](chess.md#the-phones-move) thinks in one.

**An app that makes a key which has to last,** or a password, has the owner
shake the phone first: [A shake for a new key](shake.md) says what to call,
when it is refused, and what to do then.

**An app that fetches data** shows the last answer at once and says how old
it is, asks for a new one when that is due, and lets no failure take the old
one's place: [Weather's page](weather.md#the-last-answer-and-its-age) says
how, with an example.

**A board game** needs no drawing of its own: the
[Board](../system-ui/templates.md#board) shows the squares, the pieces from
[your pictures](../system-ui/templates.md#its-pictures), the marks and a line
of words, and gives you the squares the owner chooses, one at a time. Answer
each with the board as it stands, naming its serial, within 200 ms; do the
thinking in a background job, and send its move as an Update that names none.
[Chess](chess.md#on-the-board) does all of it.

!!! warning "Trap: a flash write on every move"
    A flash write holds the whole phone while it lasts. Twofold first
    wrote its game after every move, and quick moves waited on the
    writes; it now writes two seconds after a change: see
    [Twofold](twofold.md#where-its-data-lives). Chess writes at each move,
    so that a crash loses at most the one being written, but answers the
    owner first and writes on its worker
    ([Why](chess.md#one-worker-in-order)).

!!! warning "Trap: an input that crosses a sheet"
    The system UI sends nothing about the screen while a sheet is open,
    but what the owner did just before the sheet came reaches the app
    after it. Twofold once undid a move under its "No moves left" sheet,
    and the sheet's New game then threw that game away. It now acts on the
    sheet's answer alone while the sheet is up, and answers a move that
    crossed it with the same board.

## Testing an app

- **Its logic:** `tests/unit/test_<app>app.c` runs the app against a fake
  system UI and fake services, without drawing (`test_foldapp.c`). The
  app's Leave ends the test's loop
  ([Testing](../testing/index.md#unit-tests-and-fakes)).
- **Its screens:** `tests/unit/test_ui_<app>.c` builds them with the
  app's own code and sends them from a fake app (`fake_app.h`,
  [its helpers](../testing/index.md#the-screens-tests-helpers)) to the
  real system UI, drawing into memory, and keeps them as images in
  `tests/screens` ([Testing](../testing/index.md#screens));
  `test_ui_twofold` also runs the app itself, started as Menu starts it.
- **Its screens test's name** goes on the `SCREEN_TESTS` lines of
  `tests/unit/Makefile`. `make test` runs every `test_*.c` and compares
  what it draws, but `make screens` runs only the tests named there:
  without the name, none of the test's images is kept, and `make test`
  fails with `<name>: no image kept`.
- Every app's sources but `main.c` are compiled into every unit test:
  [Testing](../testing/index.md#how-the-unit-tests-are-built).
- **On the phone:** open it from its tile; a program of the developer's
  shell (`uidemo`) can show any template with made-up content
  ([Templates](../system-ui/templates.md#trying-them-uidemo)).
