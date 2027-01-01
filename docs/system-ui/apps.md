# App hosting

An app is a program of its own. The system UI starts it, names it, gives
it the screen in its [templates](templates.md), tells it what the owner
does, and stops it
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
Apps draw nothing themselves. This page is the hosting: who an app is, the
interface, its life cycle and what happens when it fails. How to write
one is in [Writing an app](../apps/index.md).

| Part | Code |
|---|---|
| The apps' service, `pnut.Ui` on `ui`: naming, the life cycle, events, failures | [`src/ui/host.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/host.c) |
| Manifests read | [`src/ui/manifest.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/manifest.c) |
| The open app's screen | [`src/ui/app.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/app.c), the templates `tpl_*.c` |
| The UI's own screens over an app: Opening, Waiting, not responding, stopped working, Couldn't open | [`src/ui/scr_opening.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/scr_opening.c) |
| Menu's and Home's tiles, each app's id | [`src/ui/apps.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/apps.c) |
| The apps as NxInit's services | [`etc/init.d/pnut.rc`](https://github.com/pnut-labs/pnut-os/blob/master/etc/init.d/pnut.rc), [`etc/pnut/programs`](https://github.com/pnut-labs/pnut-os/blob/master/etc/pnut/programs) |
| A manifest from TOML | [`tools/app-manifest`](https://github.com/pnut-labs/pnut-os/blob/master/tools/app-manifest) |

Interfaces: [UI](../interfaces/ui.md), [Manifest](../interfaces/manifest.md).

## Who an app is

A built-in app is an NxInit service named by the app's **id**, a
reverse-DNS name (`org.pnut.notes`), whose program is the app's own
(`pnut_notesapp`). It is declared `norestart` and never started at boot:
the system UI starts it through [Service states](../subsystems/service-states.md)
when the owner opens its tile, or one of its notifications.

Its **manifest** is `/etc/apps/<id>.manifest`: an encoded
`pnut.AppManifest` with its icon, its name, the templates it may show, its
notification channels, the permissions it asks for and its sets of
pictures. The build makes it from the app's
`manifest.toml` (`tools/app-manifest`, staged by `tools/stage-etc.sh`).
A manifest is at most about **3 KB** (`PNUT_APP_MANIFEST_SIZE`, which the
build works out from its fields); an id is lower-case letters, digits,
hyphens and underscores in at least two labels parted by dots, up to **63
bytes**.

When a program calls **Open**, the system UI asks Service states' **Who**
about the connection's task:

| The task is | Then |
|---|---|
| a service's, with a manifest that reads | that app: its id is the service's name; it may show the templates its manifest lists |
| a service's, with no manifest, a damaged one or one too long | *Denied* (`NOT_AN_APP`): a system service is not an app |
| typed in a developer's shell (`console`, `adbd`) | opened under the id it gives in Open, with every template; *Invalid* (`BAD_ID`) for an id that is not one, *Denied* (`BAD_ID`) for an app's id (one with a manifest), *Busy* (`ANOTHER_APP`) for an id already running |
| anything else | *Denied* (`NOT_AN_APP`) |

*Unavailable* when Service states cannot tell or the manifest cannot be
read now, and *Busy* (`ANOTHER_APP`) for an Open that comes while another
is being named, or with no room left (below, [Limits](#timings-and-limits)).

A program from the shell never touches an app's place: no resume token
is kept for it, no crash is counted, and the system UI never asks
Service states to stop it.
`uidemo` is one ([Templates](templates.md#trying-them-uidemo)).

!!! info "Why apps are `norestart`"
    NxInit restarts a service that exits. An app's life is the system
    UI's: an app that leaves is done, and one that crashes is counted, so
    NxInit must not start it again on its own.

## The interface

The app holds one connection to `ui` for its life. It sends requests; the
system UI sends **events** down Open's stream, as the app's credit allows.

| Call | Who may send it | Does |
|---|---|---|
| **Open** | any program | the session: the stream of events, Welcome first |
| **Show** | the open app | a whole screen, or a sheet over it ([Templates](templates.md)) |
| **Update** | the open app | a change to the screen on top |
| **Rows** | the open app | a page of a List's rows, as asked |
| **Bubbles** | the open app | a page of a Conversation's older bubbles, as asked |
| **Text** | the open app | a chunk of an Editor's text, after its Show |
| **ReadText** | any app connected | a chunk of the text an Editor sent up |
| **Resume** | any app connected | the app's resume token |
| **Ask** | any app connected; a sheet comes for the open one alone | a permission its manifest names: the owner's answer, or a sheet to come ([Permissions](../apps/permissions.md)) |
| **Shake** | the open app, after a person's own press in it | the system's screen that has the owner shake the phone before a key is made ([A shake for a new key](../apps/shake.md)) |
| **Leave** | any app connected | the app is done: its screen and sheet go |

| Event | When |
|---|---|
| **Welcome** | first, and again before Shown when a tile names a view |
| **Input** | the owner did something on a screen or a sheet: a row opened, an option chosen, the primary action, Back, a sheet's answer, a value set, a view chosen, a move, a square chosen |
| **Page needed** | a List wants rows, or a Conversation older bubbles or its newest back |
| **Text** | a field's text: submitted, echoed live, or a Form's row left; a Board's typed move |
| **Edited** | an Editor's text sent up |
| **Hidden**, **Shown** | the app went behind, and came back on top |
| **Notified** | the owner opened one of its notifications while it runs ([Notifications](../subsystems/notifications.md#in-the-system-ui)) |
| **Permission** | the owner's answer to Ask, or a change of it in Settings |
| **Shaken** | how the shake that was coming ended |
| **Stop** | save and exit |

Every event about a screen names it, so that an app can drop one about a
screen it has left.

**Credit:** up to **16** events wait for an app's credit. One more, or
none read for **3 s** while one waits, and the app is **taken off**: its
stream ended, its task stopped by Service states.

## Welcome

| Field | Says |
|---|---|
| `level` | the system UI's catalogue level: 7 |
| `display` | `EPAPER` |
| `rows_per_page`, `rows_kept` | 20, 200 |
| `languages`, `region`, `clock24` | for now always `en`, no region, a 24-hour clock |
| `decimal_sign`, `units` | how the owner reads numbers: "." or ",", by the language in use; °C, m/s, metric lengths and hPa, always for now ([below](#numbers-in-your-own-text)) |
| `reason` | `OPENED`; `RESUMED`, with `token`, its last resume token; `NOTIFIED`, with the notification's `action`, its `action_data` and `notification` |
| `view` | the view the tile pressed names, in the app's own words (Phone's `dial` and `contacts`); empty for none and for `NOTIFIED` |

A warm app brought back by a tile that names a view is sent Welcome again
just before Shown, with that view, and with no token and no notification.

!!! warning "Trap: Welcome's languages"
    Welcome does not carry the owner's language yet. An app translates its
    own strings with gettext in its own domain.

The system UI does not act on Open's `level` yet.

### Numbers in your own text

The system UI writes a typed number itself, a
[headline](headline-chart.md)'s or a chart's. A number inside an app's own
words ("Wind 12.4 m/s") is the app's to write, and Welcome says how. For
measures, libpnut has
[`pnut/units.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/units.h):
the units to show them in, the sums, and the text. Keep the owner's units and
decimal sign as Welcome comes:

```c
  pnut_units_metric(&d->units);   /* What the phone's units are, for now */
  if (w->decimal_sign[0] != '\0')
    {
      d->units.decimal = w->decimal_sign[0];
    }
```

then write with them, here a speed kept in tenths of m/s:

```c
/* "Wind 12.4 m/s", from tenths of m/s */

static void app_wind(FAR const struct app_s *d, int32_t tenths,
                     FAR char *line, size_t size)
{
  int unit = pnut_units_for(&d->units, PNUT_UNIT_MPS);
  char wind[PNUT_UNIT_TEXT_MAX];

  pnut_unit_format(wind, sizeof(wind),
                   pnut_unit_convert(tenths, 1, PNUT_UNIT_MPS, 1, unit),
                   1, unit, d->units.decimal);
  snprintf(line, size, _("Wind %s"), wind);
}
```

With km/h and a comma chosen, the same 124 is "Wind 44,6 km/h".

- **Keep and send metric units,** as whole numbers with their decimals: 124
  with 1 decimal is 12.4. `pnut_units_for()` gives the unit to show one in,
  `pnut_unit_convert()` the number in it, rounded, without floating point.
- **Measures it knows:** temperatures, speeds, lengths (rain, snow, heights)
  and pressures. The units' names are in the library's own catalogue, in the
  owner's language, whatever the app's domain is.
- **A temperature** is written with its degree sign alone, "4°".
- **The sign is a comma** in Polish and French. An older system UI gives
  none: write ".".
- **Welcome's units** have one value each today, all metric, which is why
  `pnut_units_metric()` is right for all of them. Others will come with the
  regions that use them: write metric for one you do not know, or one not
  given.
- **The sign and the units change only with a restart** of the device, as
  the language and the region do. The next Welcome has the new ones: do not
  save them.
- **Units of the app's own** are a setting of the app's:
  [Weather](../apps/weather.md#measures-in-the-owners-units) has them.
- **A minus** is − (U+2212) in the numbers the system UI writes, and in
  `pnut_unit_format()`'s. Use it in your own too, so that all look the same.

## The life cycle

| State (`host.c`) | What it means |
|---|---|
| Opening | started through Service states; its Open not taken yet |
| Open | its screen is on top, or under a screen of the system UI's own |
| Warm | running, behind: Home, or another app opened over it |
| Stopping | told to stop, or done with, its task still exiting |

Up to **four** apps at once: the open one, one kept warm, one being
opened, one stopping.

### Opening

- A tile asks Service states to **Start** the app. If nothing is drawn
  after **0.7 s**, the UI's own Busy says "Opening *app*…" with the app's
  icon and name; Back or Cancel stop the app. Its first Show takes the
  Busy's place.
- The app must **Open** within **10 s** (Start's answer is waited for as
  long). Otherwise it is stopped, and a Start never answered says
  "Couldn't open *app*" in the Busy's place, with Close; any key or tap
  takes it off. A Start refused says the same.
- **The newer tap wins:** an app still opening, nothing drawn yet, is
  cancelled by another app's tile, or by Home.
- **A task still exiting:** while the app's last task has not exited, or
  with no room for another app, the Busy shows at once, and the app
  starts as soon as Service states' `services` topic says the old task is
  stopped or restarting, or, where the topic may have missed it, Service
  states' Get says stopped, restarting or unknown.
- A task that opens after a newer start of the same app is told to stop;
  its exit is no crash.
- A tile whose app has no manifest shows "Not available yet"; one whose
  app is disabled, "*app* stopped working" (below, [Failures](#failures)).
- A **warm** app's tile brings it back: it is sent **Shown**.

!!! info "Why an app waits for its old task"
    NxInit's Start of a task still running starts nothing: the Open would
    never come. So the system UI keeps an app's place until its task is
    seen gone, and starts it again only then.

### Behind: Hidden and Shown

- **Home** (Alt and Backspace held, outside a text field) keeps the open
  app warm and sends it **Hidden**. Over the SIM PIN or a ringing alarm,
  Home does nothing, nor over a call under way
  ([Calls on screen](calls.md)).
- **Another app opened** keeps the open one warm, Hidden too. **One app is
  kept warm:** when another goes warm, the one open longest ago is told
  to stop.
- **A screen of the system UI's own** over the app's (the notification
  centre, the SIM PIN, any other) sends Hidden; on top again, the app is
  sent **Shown**. Its own sheets, Options, the views' menu, the UI's
  Busy over it and a banner send neither. Hidden is told once: Home while
  covered sends no second one.
- **Shown** is answered with a Show of the app's current screen.
- Before Hidden or Stop, an Editor's text typed since it was last sent up
  is sent up (Edited).

### Stopping

- **Stop:** the app saves, may give its resume token, and leaves or exits
  within **3 s**. Past that, Service states stops its task (logged "did
  not stop"). Stop is sent to the warm app that makes room, to an app
  cancelled or closed by the owner after it opened, and to an app the
  system UI did not start (after the system UI's own restart).
- **Leave** of itself (Back on its first screen): the app is done. Its
  resume token is forgotten and its crash count cleared. Its task has
  **3 s** to exit, then is stopped (logged "still running").
- An app's place is kept until its task has exited, as the services topic
  tells, or the 3 s pass; the same app starts again only once that task
  is gone.

### Resume tokens

An app gives **Resume**, an opaque token of up to **512 bytes**, whenever
its place changes: which screen, which item, a draft's id. The system UI
keeps it in memory and gives it back in Welcome (`RESUMED`) when the app
is started again.

| The token is | When |
|---|---|
| kept | until the app gives another; through a Leave that answers Stop (it saved its place as it stopped); when the app is taken off for not keeping up, which is no crash |
| forgotten | when the app gives an empty one, leaves of itself, crashes, or the owner closes it while waiting for it or when it isn't responding |

Four apps' tokens are kept; a fifth app's replaces the one given longest
ago. They are in memory only: a restart of the ui program forgets them.
An app does not write flash each time it is left; anything larger it saves
itself.

## Answers owed

Some events must be answered:

- the **first screen** after Welcome, **Shown**, **Page needed** and
  **Back**. Each is answered by a Show that is drawn (a screen, or a sheet
  such as a Confirm), by Rows taken for the page asked, by Bubbles, by a
  [Shake](../apps/shake.md) whose screen comes, or by Leave;
- **a move on a [Grid](templates.md#grid)**, by an Update of the grid, or a
  Show;
- **a square chosen, a move or a Text of a [Board](templates.md#board)'s**, by
  an Update of the board, or a Show of it, that names its serial. A Board may
  answer Back with an Update too, one that names none.

A Show refused, Rows dropped and any other Update answer nothing.

| An answer late by | The system UI |
|---|---|
| the key's window | draws what it has |
| **3 s** | shows "Waiting for *app*…", a full screen of its own; Cancel closes the app |
| **10 s** | shows "*app* isn't responding": **Wait** (or Enter) gives it 10 s more, **Close** (or Back) closes it |

The answer, when it comes, takes these off. Closing an app this way
forgets its resume token.

!!! info "Why full screens, not sheets"
    The app's screen may not exist yet, and a hung app's screen is not the
    owner's to act on.

The apps' contract is to answer within **200 ms** (RFC 0037), so that the
answer joins the redraw of the owner's key.

## Failures

| Failure | What happens |
|---|---|
| The connection closes, the app not told to stop | a **crash**: logged with the app's id, its token forgotten, counted; the app's screen goes, the one beneath shows |
| The task exits before it opens | a crash; the Busy goes at once |
| **3 crashes in a row** | the app is disabled: its tile shows "*app* stopped working", **Try again** (or Enter) turns it on and opens it, Cancel leaves it off |
| 16 events waiting, none read for 3 s, an event that cannot be sent | taken off: stream ended, task stopped; no crash, token kept |
| No Open within 10 s | stopped; "Couldn't open *app*" when Start was never answered |
| A Start refused | "Couldn't open *app*" |
| The system UI restarts | Home; an app that opens again is told to stop |

Crashes are counted for four apps at once, in memory: a restart of the ui
program clears them. A program from the shell is never counted. An app
that leaves, or exits after Stop, starts its count again.

## Drawing on e-paper

An app's changes follow [the redraw rules](epaper.md), with these:

- A Show or Update that answers something owed (a key, Shown, a first
  screen), or comes while the UI's Busy is up, is drawn at once.
- One nobody's key caused is **gathered** for **1 s**, and the app's screen
  drawn at most every **2 s**; `now` draws it at once (a timer reaching
  zero, a game's move), `quiet` waits for the next redraw anything causes
  (a counter). In a key's window it joins that redraw.
- **Switching to an app** (its first screen, or a warm app's Show
  answering Shown) takes a **full refresh**, even when that screen opens
  in a text field. So does every way back to Home or Menu from an app:
  the Home key, the app leaving, crashing or being closed.
- An Editor's Show is drawn once all of its text came.

## Catalogue levels

The templates and their blocks are numbered together as one **catalogue
level**; the system UI serves level **7** and says so in Welcome. Level 1
is List, Detail, Confirm, Empty and Busy, with the life cycle's Shown,
Hidden and Resume; level 2 the Conversation; level 3 Form, Choice, Date,
Time and Number; level 4 the Editor, Readout and Month; level 5 the Grid;
level 6 a Detail's headline and chart, and the header's tag; level 7 the
Board, and a Confirm's answers. The
[catalogue](templates.md#the-catalogue) has them all, and
[Below level 6](headline-chart.md#below-level-6) says what an app sends to
an older system UI, and [Answers of its own](templates.md#answers-of-its-own)
shows the same for a Confirm before level 7.

## Timings and limits

| What | Value |
|---|---|
| Apps connected at once | 4 |
| Apps kept warm | 1 |
| Nothing drawn, then "Opening" | 0.7 s |
| Open after a Start | 10 s |
| Who names a caller | 1 s |
| An answer owed: "Waiting"; "isn't responding"; Wait | 3 s; 10 s; 10 s more |
| Events waiting for credit; none read | 16; 3 s |
| Stop's deadline; a task's exit after Leave | 3 s; 3 s |
| An app's changes gathered; its screen drawn at most every | 1 s; 2 s |
| An Editor's text sent up after a pause; at most every | 2 s; 10 s |
| A press of the owner's that may bring a [shake](../apps/shake.md) | 10 s |
| A resume token; apps whose token is kept | 512 bytes; 4 |
| Crashes in a row that disable an app; apps counted | 3; 4 |
| A manifest; an app's id | about 3 KB; 63 bytes |
| Rows a page asks; rows kept per screen | 20; 200 |

The times are `UI_TIME_*` in `src/ui/ui.h`, the counts `HOST_*` in
`src/ui/host.h`; the tests shorten the times.

## Testing

`tests/unit/fake_app.h` runs a fake app and a fake Service states on one
loop with the ui module, which draws into a frame in memory: a test
writes a manifest, sets who the app is, and runs steps at times
([Testing](../testing/index.md)). `test_ui_life` covers the life cycle,
`test_ui_host` the connection (Open and its refusals, Show denied,
credit, Leave), `test_ui_app` each template's screens and events,
`test_ui_manifest` reading manifests and ids. The UI's own screens are
`app-opening`, `app-waiting`, `app-hung`, `app-hung-long`,
`app-stopped` and `app-open-failed` in `tests/screens`.
