# Permissions

An app that uses the internet or the owner's rough location, or that
notifies, has to be allowed first. The question is the system UI's, on a
sheet of its own: the app says why in its manifest, asks, and works without
when the answer is no.

![The sheet: PERMISSION, "Notes wants to use the internet for:", a bullet "syncing your notes", "Only sync.example.com, files.example.org.", "Not encrypted: your network can see it.", Allow Y, Don't allow N](perm-internet.png){ .screen width="240" }
![The sheet for notifications, with three reasons and three answers: Allow Y, Allow quietly U, Don't allow N](perm-messages.png){ .screen width="240" }

| Permission | In the manifest | Asked by |
|---|---|---|
| the internet | `[internet]`, with its hosts | the app, with [Ask](#asking) |
| rough location: to a few km, no height, only while the app is on screen | `[location]`, `approximate` (a `precise` list alone is never asked about) | the app, with Ask |
| notifications | `[notifications]` | the system, at the app's [first post](../subsystems/notifications.md#asked-first) |

| Part | Code |
|---|---|
| Asking, and the answer kept while the app runs | [`src/apps/common/appperm.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/appperm.h) |
| The calls under it: Ask, and the event Permission | [`pnut.Ui`](../interfaces/ui.md) |
| The sheets, and the answers kept | [`src/ui/perm.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/perm.c), [`src/ui/question.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/question.c) |
| The manifest's checks | [`tools/app-manifest`](https://github.com/pnut-labs/pnut-os/blob/master/tools/app-manifest) |
| Apps that ask and follow the answer | [Weather](weather.md#from-opening-to-a-forecast), for both: `app_permitted()` in [`weatherapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weatherapp.c). [Radio](radio.md#allowed-first), for the internet: the same in [`netradio_app.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_app.c) |

The design is
[RFC 0019](https://github.com/pnut-labs/design/blob/master/rfcs/0019-system-ui.md)
(Permission sheets),
[RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)
(Permissions) and
[RFC 0015](https://github.com/pnut-labs/design/blob/master/rfcs/0015-network.md)
(the hosts). The permissions of a **program**, such as `radio.lora`, are
something else: a line in a file of the system's, which the owner is not
asked about
([The programs' table](../subsystems/service-states.md#the-programs-table)).

## What the owner sees

- **The sentence,** the line about the hosts and "Not encrypted" are the
  system's. Only the bullets are the app's.
- **Nothing is highlighted** when the sheet opens: Enter does nothing until
  the owner moves to an answer with W or S. Y, N and a tap answer at once.
- **New, it takes no key and no tap** until the glass has shown it and half a
  second more. A key held down never answers it.
- **Allow and Don't allow are kept,** through restarts too, and not asked
  about again (but for [an update's new host](#updates)).
- **Back answers nothing:** the app does without, and the question can come
  again once the owner has opened the app anew.
- **In Settings › Notifications,** an app's page has a row for each permission
  its manifest names. It opens the same sheet, so an answer can be changed
  at any time.

## The manifest

```toml
[internet]
reasons = ["fetching the forecast", "finding a place by name"]
hosts = ["api.example.com", "tiles.example.org"]

[location]
approximate = ["the forecast where you are"]

[notifications]
reasons = ["warning you of a storm"]
```

- **Reasons:** one to three for each permission. Each ends the system's
  sentence ("Forecast wants to use the internet for:"), so it starts with a
  small letter and has no full stop and no line break. At most 40
  characters and 64 bytes: about 37 fit on a line, and a longer one wraps. A
  translation may be longer.
- **An app with notification channels gives its reasons** under
  `[notifications]`.
- **Hosts:** one to eight domains in lower case, or `["any"]` alone. A domain
  has two labels at least and 63 bytes at most, and is no address. It covers
  the names under it: `example.com` also covers `api.example.com`.
- **The order counts.** The sheet names the hosts it has room for, in the
  manifest's order, and counts the others: "and 3 more", with an H beside it,
  the key that lists them all (long ones in pages: "W / S · 2/3"). Name the
  one or two that matter first.
- **When there is no room,** the app's reasons give way before a host does: a
  long one is cut to a line, then the last ones are left out. The first
  always stays. A host is never shortened.

`tools/app-manifest` refuses anything else, and the build stops there. The
system UI checks the hosts again: an app whose manifest has any other host in
it is refused the internet, with no sheet.

![Eight hosts: five named on the sheet, "and 3 more" with an H at its end](perm-hosts.png){ .screen width="240" }
![After H: "Only these sites:", all eight, one a line](perm-hosts-list.png){ .screen width="240" }

### Translations

`make po` puts the manifest's reasons, and the app's name, into the app's own
catalogue, `po/<app id>/<language>.po`, beside its other strings; nothing marks
them
([Languages](../system-ui/languages.md#adding-a-string)). The system UI reads
them from there. A translation ends the system's sentence in its language
too:

| Language | The sentence ends | So a reason is |
|---|---|---|
| English | "for:" | "syncing your notes" |
| Polish | "aby:" | an infinitive: "synchronizować notatki" |
| French | "pour :" | an infinitive: "synchroniser vos notes" |

The sentence begins with the app's name, translated in the same catalogue
([The name in other languages](index.md#the-name-in-other-languages)). In Polish
it begins with "Aplikacja", then the name: "Aplikacja Pogoda chce korzystać z
internetu, aby:".

## Asking

Ask just before the first request, never as the app opens. The helper asks,
keeps the answer while the app runs, and follows it when the owner changes
it:

```c
struct forecast_s
{
  struct pnut_module_s module;    /* First: its handlers cast it back */
  struct pnut_ui_client_s ui;
  struct appperm_s perm;
  FAR struct pnut_fetch_s *fetch; /* Under way, or NULL */
  bool needed;                    /* The forecast waits for the answer */
};

/* The owner's answer: to an ask, or given in Settings, the same one again
 * too
 */

static void app_permitted(int kind, pnut_ui_answer_t answer, FAR void *arg)
{
  FAR struct forecast_s *d = arg;

  if (kind != APPPERM_INTERNET)
    {
      return;
    }

  if (appperm_allowed(&d->perm, kind))
    {
      if (d->needed)
        {
          d->needed = false;
          forecast_fetch(d);      /* What waited for it, once */
        }
    }
  else
    {
      if (d->fetch != NULL && !d->perm.failed)
        {
          pnut_fetch_cancel(d->fetch);
          d->fetch = NULL;
        }

      forecast_without(d);        /* Say so, and where to allow it */
    }
}

/* The app needs the forecast: its screen is up */

static void forecast_need(FAR struct forecast_s *d)
{
  if (appperm_allowed(&d->perm, APPPERM_INTERNET))
    {
      forecast_fetch(d);
      return;
    }

  d->needed = true;
  if (appperm_ask(&d->perm, APPPERM_INTERNET) < 0)
    {
      forecast_without(d);        /* Else app_permitted() follows */
    }
}
```

and, in the app's own handlers:

```c
  appperm_init(&d->perm, &d->ui, app_permitted, d);   /* At its start */
  appperm_event(&d->perm, ev);           /* Each event of Open's stream,
                                          * but not its end, a NULL */
  appperm_lost(&d->perm);                /* The connection to ui gone:
                                          * nothing is allowed any more, and
                                          * app_permitted() is not called */
```

The request itself takes the answer from the helper too
([Fetching over HTTP](../architecture/fetch.md#the-owners-yes)):

```c
  req.allowed = appperm_allowed(&d->perm, APPPERM_INTERNET);
```

The app's `Makefile` takes `appperm.c` from `src/apps/common`: the lines
under "The apps' common files" in
[Radio's](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/Makefile).

- **Ask at every need.** Keep nothing about when you asked. The system UI
  answers at once when the owner has answered before.
- **After Back** the app is told `ASK`. It works without the permission and
  says so on its screen. Asking again in the same visit brings no sheet: the
  answer is `ASK` at once. The sheet can come again once the owner has opened
  the app anew, from Home, Menu or a notification, even if it was only kept
  in memory.
- **`ASK` at once, and no sheet,** also comes for a permission the manifest
  does not name, for a program typed in the developer's shell (it has no
  manifest), and while the app is behind another or in a scheduled run. The
  helper logs nothing then: look at the manifest first.
- **Do not ask from the callback:** it would be answered at once, again and
  again. Ask where the permission is needed, and when the app is on top again
  (*Shown*).
- **The sheet comes over the app's own screen,** so show that screen first: a
  [Busy](../system-ui/templates.md#busy) will do. It waits while the app's
  own question, a menu or typing is open. A Busy does not hold it back.
- **Tell the owner where to allow it:** Settings, Notifications, the app. Not
  on a sheet right after they said no: the screen alone says it then, and a
  sheet is for the next time they ask for what needs it (Weather's Update).
- **No answer from the system UI** (it did not reply in 3 s) is told as `ASK`
  too, with `failed` set in `struct appperm_s`: do without, but take nothing
  back that the owner had allowed, such as a stream that plays.
- **The owner may answer in Settings while the app runs,** behind another
  app too: the callback is called, also for the same answer given again. So
  start only what waited. On anything but allowed, stop what uses the
  permission.

![Radio without the internet: "Radio can't use the internet", "Allow it in Settings: Notifications, then Radio."](radio-no-internet.png){ .screen width="240" }

!!! info "What the check is for"
    Nothing holds a native app to the owner's answer but the app itself and
    the fetch helper, which refuses a request without it; an app that uses
    `pnut/http.h` itself, as Radio does, has only itself. That guards against
    a mistake, not against intent
    ([RFC 0002](https://github.com/pnut-labs/design/blob/master/rfcs/0002-build-mode.md)).
    Location checks no app yet.

## Updates

An Allow of the internet is for the hosts the manifest named then. An update
of the app that names a new host is asked about again at the app's next Ask,
with the new hosts first, on the sheet and in H's list. A host under a domain
already allowed is not new, and dropping hosts asks nothing. After Don't
allow nothing is asked.

## Testing

- **The developer's shell cannot allow anything:** `keys y` on a sheet does
  nothing, and the log says `a key from the shell allows nothing`. W, S and
  Enter do nothing either. `keys n` and Back work. `notify answer` takes
  `deny` and `ask` only. So a script on a phone needs a person to press Y
  first, or the answer kept already.
- **In a unit test** the fake keyboard's keys (`key()` in
  [`fake_app.h`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/fake_app.h))
  are a person's; `key_injected()` is the shell's.
- **In the test of an app's logic,** the fake system UI has to answer Ask, or
  the app never fetches anything. Radio's and Weather's do:
  [`test_netradio_app.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_netradio_app.c),
  [`test_weather_app.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_weather_app.c).
- **The answers** are in `/var/lib/ui/permissions`, a line for each app, such
  as `org.example.notes y- sync.example.com,files.example.org`: its id, a
  letter each for the internet and location (`y`, `n`, `-` for not asked),
  and, with the internet allowed, the hosts it was allowed for. If those are
  not all domains, or `any` alone, the owner is asked again. The answer on
  notifications is kept in Notifications' settings.
- The system's own tests are `test_ui_perm` and `test_appperm`; the sheets in
  Polish and French are `test_ui_langs`'s. The pictures are `perm-*.png`,
  `pl-perm-*.png` and `fr-perm-*.png` in `tests/screens/`.
