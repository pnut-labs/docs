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
[Twofold](twofold.md) and [Radio](radio.md), each with a page here. Twofold
([`src/apps/twofold/`](https://github.com/pnut-labs/pnut-os/tree/master/src/apps/twofold))
is the smallest; `uidemo`
([`src/commands/uidemo.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/uidemo.c))
shows the protocol alone, from the shell. [Your first app](tutorial.md)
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
| Its strings | its own gettext domain, named by its id: `po/<id>/`, listed in the Makefile's `I18N_DOMAINS`; `textdomain(<id>)` at its start | `org.pnut.twofold` |
| Its files | `/var/lib/apps/<id>/data/`, folders made by the app | `.../data/game` |

The **id** is a reverse-DNS name: lower-case letters, digits, hyphens and
underscores, at least two labels, up to 63 bytes. It names the service,
the manifest, the gettext domain and the app's folder.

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
```

`tools/app-manifest` encodes it as a `pnut.AppManifest`
([Manifest](../interfaces/manifest.md)), each field checked against the
message's sizes: up to 32 templates, a name of up to 32 bytes, an icon
name of up to 16. A Show of a template the manifest does not list is refused
(`NOT_LISTED`). Channels are for posting notifications
([Notifications](../subsystems/notifications.md#who-may-post)).

## The session

1. **Connect** a `pnut.Ui` client to `ui` (`pnut_ui_connect()`). Once
   connected, call **Open** with the catalogue level the app was built
   for and some credit (Twofold gives 8); give one credit back for each
   event read (`pnut_ui_open_credit()`). With 16 events waiting for its
   credit, one more takes the app off; so does none read for 3 s.
2. **Welcome** comes first. By its `reason`: `OPENED`, show the first
   screen (its `view`, when a tile names one); `RESUMED`, the place its
   `token` says; `NOTIFIED`, what the notification's `action` and data
   say. A second Welcome may come later, before Shown, with only a view:
   a warm app brought back by a tile that names one.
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
    - **Text**, **Edited:** what was typed ([Keys and input](../system-ui/input.md#typed-text-and-apps)).
5. **Resume** whenever the app's place changes (which screen, which item,
   a draft's id): up to 512 bytes, kept in memory by the system UI and
   given back in Welcome. Larger state the app saves itself.
6. **Hidden:** the app is behind. It may go on working, but nothing it
   shows is seen: Messages, hidden, shows a message arriving in the open
   thread without marking it read, and marks it on Shown.
7. **Stop:** save, give the token, and Leave, all within 3 s; past that
   the task is stopped. An app that crashes three times in a row is
   disabled until the owner tries it again.
8. **The connection gone** (the system UI restarted): stop the loop.

The apps' contract is to answer an event that needs a new screen within
**200 ms**, so that the answer is drawn with the owner's key. Slow work
(a file read or written, a folder listed) goes to a job on a worker
thread ([The event loop](../architecture/loop.md#the-budget)): Notes and
Files run one worker.

!!! warning "Trap: a flash write on every move"
    A flash write holds the whole phone while it lasts. Twofold first
    wrote its game after every move, and quick moves waited on the
    writes; it now writes two seconds after a change: see
    [Twofold](twofold.md#where-its-data-lives).

!!! warning "Trap: an input that crosses a sheet"
    The system UI sends nothing about the screen while a sheet is open,
    but what the owner did just before the sheet came reaches the app
    after it. Twofold once undid a move under its "No moves left" sheet,
    and the sheet's New game then threw that game away. It now acts on the
    sheet's answer alone while the sheet is up; a Grid's move is still
    answered (with the same board), as the Grid waits for each answer.

## Testing an app

- **Its logic:** `tests/unit/test_<app>app.c` runs the app against a fake
  system UI and fake services, without drawing (`test_foldapp.c`).
- **Its screens:** `tests/unit/test_ui_<app>.c` builds them with the
  app's own code and sends them from a fake app (`fake_app.h`) to the real
  system UI, drawing into memory, and keeps them as images in
  `tests/screens` ([Testing](../testing/index.md#screens));
  `test_ui_twofold` also runs the app itself, started as Menu starts it.
- **On the phone:** open it from its tile; a program of the developer's
  shell (`uidemo`) can show any template with made-up content
  ([Templates](../system-ui/templates.md#trying-them-uidemo)).
