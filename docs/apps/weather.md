# Weather

Weather, `org.pnut.weather`, shows the forecast for where the phone is and
for up to five saved places: now, the next 24 hours, ten days. The last
forecast stays with no connection, and says how old it is. The data comes
from Open-Meteo.com, which every screen that shows it names.

It is the app to read for one that fetches data: it uses the
[fetch helper](../architecture/fetch.md),
[the owner's permissions](permissions.md),
[Location](../subsystems/location.md), and the
[headline, the chart and the tag](../system-ui/headline-chart.md).

![Now: 4 degrees under a cloud, "Rain from 16:00", then Tonight, Tomorrow and Next days; "as of 14:05" in the header](weather-now.png){ .screen width="240" }
![Next 24 hours: the temperature as a line, the rain as bars, and notes on rain, wind and sun](weather-hours.png){ .screen width="240" }
![A forecast of the day before: "Old forecast · offline" under the headline, "as of 17 Dec 14:05" in the header](weather-now-old.png){ .screen width="240" }

| Part | Code |
|---|---|
| The app: connections, events, what it asks for and when | [`weatherapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weatherapp.c) |
| Its screens | [`weatherapp_now.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weatherapp_now.c) (Now, Next 24 hours), [`weatherapp_show.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weatherapp_show.c) (the others) |
| A forecast's record, and what makes one whole | [`weather.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather.h), `weather.c` |
| A fetch: asked, checked, kept | [`weather_fetch.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_fetch.c) |
| The service's table, and Open-Meteo behind it | [`weather_source.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_source.h), [`weather_openmeteo.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_openmeteo.c) |
| Its files; the places and settings | [`weather_store.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_store.c), `weather_prefs.c` |
| What a forecast says, as facts; the same in words and units | [`weather_rules.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_rules.c), [`weather_words.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_words.c) |
| The program, its manifest | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/manifest.toml) |

The design is
[RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)
(apps),
[RFC 0015](https://github.com/pnut-labs/design/blob/master/rfcs/0015-network.md)
(the internet) and
[RFC 0035](https://github.com/pnut-labs/design/blob/master/rfcs/0035-location.md)
(the position). Interfaces it uses: [UI](../interfaces/ui.md),
[Location](../interfaces/location.md), and the topics `network` and
`time` ([Network](../interfaces/network.md),
[Time](../interfaces/time.md)).

## What the owner sees

**Menu › Weather.** The first time it says "No place yet" and asks nothing of
anyone: **My area** turns *Here* on, *Add a place* finds one by name.

| Screen | Shows |
|---|---|
| **Now** | the temperature, the next change ("Rain from 16:00"), feels-like and wind; Tonight, Tomorrow, Next days. With two places, a menu on the title switches between them |
| **Next 24 hours** | a chart of two days, a day at a time, each with its rain, wind and sun. Tomorrow has the same screen, for its own 24 hours |
| **Next days** | ten days, five a page. `~` marks those from the forecast's sixth on as less sure. A later day opens to its own figures |
| **Places** | Here and up to five saved ones, each with its weather by its last forecast. Nothing is fetched for this list |
| **Add a place** | a name typed, looked up, then the places found, told apart by region and height |
| **Settings** | *Here uses my location*, and three [units](#measures-in-the-owners-units) |
| **About** | the credits: the service, its licence, where its places' names come from |

Options, the same letters on every screen that has them: Next 24 hours (`h`),
Next days (`y`), Places (`p`), Update (`u`), Settings (`g`), About (`i`); in
Places: Add a place (`n`), Move to top (`t`), Remove (`x`, asks first).

On a system UI [below level 6](../system-ui/headline-chart.md#below-level-6)
Now and Next 24 hours say the same as text.

## What leaves the phone

| Asked for | Sent to | Says |
|---|---|---|
| the forecast for Here | `api.open-meteo.com` | the position as Location rounds it, to 0.05 degrees (a few km), and no height |
| the forecast for a saved place | `api.open-meteo.com` | its position to 0.01 degrees (about 1 km), and its height, if the search gave one |
| places by name | `geocoding-api.open-meteo.com` | the words typed, and the phone's language: `pl`, `fr` or `en` |

- **Each request's User-Agent is `pnut-os/0.1`,** and nothing else in it
  tells about the phone or its owner.
- **It goes over plain HTTP:** whoever is on the way can read it, and could
  change the answer. The system's sheet says so before the owner allows it.
- **Nothing is sent before the owner allowed the internet,** and for Here the
  rough location too. The area kept from the last time is the owner's
  position as well: it is not sent once the location is refused.
- **Nothing new is asked for behind another app:** no position, no forecast.
  The connection to Location is closed as the app goes behind, and
  [the receiver goes off](../subsystems/location.md). A forecast already on
  its way is still read and kept.
- **The log** has "forecast asked, place 1", results and error numbers; no
  position, no place's name, no words of a search. `test_weather_app` reads
  the log for them (its case `test_log`).

## From opening to a forecast

Each thing is asked for just before it is needed, and only if it is:

1. **For Here, the rough location's permission,** then a position: one of the
   last 30 minutes, or a new one, waited for 60 s at most. Not once the
   internet was refused, or its sheet closed: no forecast would come of it.
2. **A link,** from the `network` topic. Without one it waits, and goes on by
   itself when one comes.
3. **The internet's permission.**
4. **The forecast,** when the one kept is over an hour old or for another
   area, or the owner chose Update.

One function takes the next step, `app_refresh()`. It is called again as
each answer comes, a permission, a position, a link, the time, and looks at
the state from the start. So an answer that comes late, twice or in another
order needs no code of its own, and a step already done is passed over.

What is missing is said on the screen, over the last forecast if there is
one. Where a permission is missing, the last item of Now says where to allow
it.

!!! info "Why the internet is not asked for first"
    The owner is asked when the answer is needed
    ([Permissions](permissions.md#asking)). The price: on a first run a
    position may be looked for, and the internet refused after it.

## The last answer, and its age

The last good forecast of each place is kept in a file, and in memory while
the app runs. The app opens with it at once. Its age is counted from when it
was fetched, by the phone's clock:

| Age | Shown |
|---|---|
| up to 12 hours | as it is |
| up to 48 hours | "Old forecast", with why if there is a reason: "offline", "no answer" |
| more, or its hours have passed | "3 days old": its days from today on, as text, with no headline and no chart |
| its last day has passed | none: the screen says why there is none, and what to do |

- **Over an hour old, a new one is asked for,** with the last one on the
  screen meanwhile. Under an hour, nothing is.
- **When it was fetched is always there:** in the header ("as of 14:05"),
  which the system UI writes and dates by itself, or beside the credit.
- **It is checked before it replaces anything:** read to its end, each hour
  and each day there, and its *now* within 2 hours of the phone's clock
  (`weather_check()`). A login page, half a reply or an old answer from a
  cache changes neither the file nor the screen.
- **An update that fails changes one line:** "Couldn't update at 14:07". It is
  tried again when a link comes, when the app is shown again, or by Update;
  not by a timer.
- **Written, then shown.** The write is a job of its own on the worker. One
  that fails is logged, and the forecast is good until the app ends.
- **Without the time no age is known.** After a power cut the clock may be
  hours behind until the network sets it, and the `time` topic's `source`
  says so. Until then nothing is shown or fetched: "Waiting for the time".
- **Time passes on the screen too.** A timer at each new hour, and at the
  place's midnight, builds the screen again; it fetches nothing.

### The same in your app

This part of an app keeps tide times. It goes on from the
[fetch helper's example](../architecture/fetch.md#into-a-file-checked-first),
whose piece handler reads the reply, but keeps a record of its own instead
of the reply: `read`, which it fills on the worker, its `fetched` set as the
fetch is started. `tides_show()` builds the screen.

```c
#define TIDES_FRESH  (1 * 3600)   /* No new one is asked for before this */
#define TIDES_OLD    (12 * 3600)  /* It says that it is old after this */

struct tides_record_s
{
  int64_t fetched;                /* By the phone's clock, UTC; 0: none */
  int32_t cm[TIDES_MAX];
  int count;
};

struct tides_s
{
  FAR const char *path;
  FAR struct pnut_fetch_s *fetch; /* Under way, or NULL */
  struct tides_record_s good;     /* The last good one: the screen's */
  struct tides_record_s read;     /* The worker's until the answer */
  int failed;                     /* Why the last fetch gave none, or OK */
};

struct tides_save_s               /* The file's job, on a copy */
{
  FAR const char *path;
  struct tides_record_s record;
};

static void tides_save(FAR void *arg)         /* On the worker */
{
  FAR struct tides_save_s *s = arg;

  pnut_file_replace(s->path, &s->record, sizeof(s->record));
}

static void tides_saved(FAR struct pnut_loop_s *loop, FAR void *arg)
{
  free(arg);
}

/* The fetch's answer.  A failure leaves the last good one as it is. */

static void tides_done(FAR struct pnut_loop_s *loop,
                       FAR const struct pnut_fetch_answer_s *answer,
                       FAR void *arg)
{
  FAR struct tides_s *t = arg;
  FAR struct tides_save_s *s;

  t->fetch  = NULL;
  t->failed = answer->ret;
  if (answer->ret == OK)
    {
      t->good = t->read;          /* Shown, whether it can be kept or not */
      s = malloc(sizeof(*s));
      if (s != NULL)
        {
          s->path   = t->path;
          s->record = t->good;
          if (pnut_job_submit_drop(loop, tides_save, tides_saved, free,
                                   s) < 0)
            {
              free(s);
            }
        }
    }

  tides_show(t);
}

/* Whether to ask for a new one, as the screen is shown.  now is 0 while the
 * phone's clock is not set: no age is known then.
 */

static bool tides_due(FAR const struct tides_s *t, int64_t now)
{
  return now > 0 && (now - t->good.fetched > TIDES_FRESH ||
                     now < t->good.fetched - TIDES_FRESH);
}

/* What the screen says of the forecast's age: its time in the header, and
 * a line when something is wrong
 */

static void tides_say(FAR const struct tides_s *t, int64_t now,
                      FAR pnut_ui_tag_t *tag, FAR char *line, size_t size)
{
  strlcpy(tag->text, _("as of"), sizeof(tag->text));
  tag->has_at = true;             /* The system UI writes the time */
  tag->at     = t->good.fetched;

  strlcpy(line, now - t->good.fetched > TIDES_OLD ? _("Old tide times") :
                t->failed != OK ? _("Not updated") : "", size);
}
```

- **`now` before `fetched`** happens: the clock was wrong when it was fetched,
  and has been put right since. Without the second test in `tides_due()` such
  a forecast would stay new for as long as the clock was ahead.
- **With no record yet** (`fetched` is 0), show an
  [Empty](../system-ui/templates.md#empty) instead of `tides_say()`'s words:
  they would be "Old tide times", with a time of 1970.
- **It shows before it writes.** Weather writes first, so that its answer can
  say whether the file was kept. The screen is the same either way.
- **Read back at the start,** the file is checked as a reply is. If it is
  gone, look beside it
  ([why](../architecture/fetch.md#into-a-file-checked-first)). Weather's
  files also have a version and a checksum ([below](#its-files)).

## A new forecast changes the screen in place

A forecast may come while the owner is halfway down a list, or in a menu. A
new Show would close the menu and move the focus. So `app_sync()` builds the
whole screen from the state, compares it with the one on the glass, and sends
only what differs, each part as an Update: the header's tag, the headline,
the chart, an item, a row.

- **It needs the same items in every state.** Now has its items whether the
  forecast has a value for them or not, "–" for one it has not. When the
  items differ, the whole screen is shown again.
- **One request at a time:** the next difference is looked for once the
  system UI has answered. If it refused one, the next is a whole Show.
- **What the owner changed is taken over first,** the chart's window or a
  switch, or the comparison would set it back.

## The service, behind one table

Everything that is Open-Meteo's is in one file, behind
`struct weather_source_s`. No other file knows an address of its, a key of
its reply, or what its hours mean.

| Member | Is |
|---|---|
| `id` | the source's number, kept in each forecast's file; never used again for another |
| `credit`, `licence`, `places` | the names the screens show, the same in every language |
| `hosts`, `nhosts` | the hosts it reaches |
| `reader_size` | the memory one reading needs; the caller has it |
| `forecast_url()`, `search_url()` | the URL for a place, and for the words of a search |
| `forecast_begin()`, `search_begin()` | a reply is to be read, into a forecast or into a list of places |
| `feed()`, `end()` | its next bytes, and its end; on the worker |

Another service is a table of its own. This is one for a made-up service,
without its search and without `example_event()`, the
[JSON reader's](../architecture/json.md) callback, which writes each value
into its place in `w`:

```c
static FAR const char *const g_example_hosts[] =
{
  "forecast.example.com"
};

static int example_forecast_url(FAR const struct weather_place_s *place,
                                FAR char *url, size_t size)
{
  int n;

  n = snprintf(url, size, "http://forecast.example.com/v1/forecast"
               "?lat=%d&lon=%d", place->lat, place->lon);
  return n < 0 || (size_t)n >= size ? -ENAMETOOLONG : OK;
}

static void example_forecast_begin(FAR void *reader, FAR struct weather_s *w)
{
  FAR struct example_reader_s *r = reader;

  weather_clear(w);               /* Each value: not given */
  r->w = w;
  pnut_json_init(&r->json, example_event, r);
}

static int example_feed(FAR void *reader, FAR const uint8_t *data,
                        size_t len)
{
  FAR struct example_reader_s *r = reader;
  int ret = pnut_json_feed(&r->json, (FAR const char *)data, len);

  return ret < 0 ? ret : OK;
}

static int example_end(FAR void *reader)
{
  FAR struct example_reader_s *r = reader;

  return pnut_json_finish(&r->json);
}

const struct weather_source_s g_weather_example =
{
  .id             = WEATHER_SOURCE_EXAMPLE,
  .credit         = "Example Weather",
  .licence        = "CC BY 4.0",
  .places         = "Example Gazetteer",
  .hosts          = g_example_hosts,
  .nhosts         = 1,
  .reader_size    = sizeof(struct example_reader_s),
  .forecast_url   = example_forecast_url,
  .search_url     = example_search_url,
  .forecast_begin = example_forecast_begin,
  .search_begin   = example_search_begin,
  .feed           = example_feed,
  .end            = example_end
};
```

A place's `lat` and `lon` are in hundredths of a degree. The record
(`weather.h`) has tenths of a degree Celsius, of a millimetre and of m/s,
[WMO codes](../system-ui/theme.md#icons), and times in UTC seconds.

To put it in use:

1. Its file in `src/apps/weather/`, on a `CSRCS` line of the app's
   `Makefile`; its `id` and its `extern` in `weather_source.h`.
2. A row in `g_sources` (`weather_source.c`). The first is the one in use.
   Keep the old one after it: a forecast kept from it is still credited to it.
3. Its hosts in `manifest.toml`, the same as in the table: `test_weather_app`
   compares them (its case `test_manifest`). A new host is
   [asked about again](permissions.md#updates).
4. Its replies in the tests. `test_weather_source` reads a made-up one whole,
   in pieces, and broken in each way that `end()` or `weather_check()` must
   refuse. The app's own tests are served by the source in use, whose reply
   `weather_fixture.c` writes.

- **`weather_check()` is not the source's work.** The fetch calls it after
  `end()`, whichever service it was. It wants now's temperature and code; a
  temperature, the rain and a code for all 48 hours; a high, a low, the rain
  and a code for all 10 days. The rest may be missing, and the screens leave
  it out.
- **Refuse in `feed()` what cannot be yours:** a login page ends at its first
  byte. `pnut_json_feed()` answers 1 once the reply has ended, and a piece
  handler has to answer zero, hence the last line of `example_feed()`.
- **A key for the service** has no place in the table yet. In the URL,
  everyone on the way can read it; as a [header](../architecture/fetch.md#headers)
  it needs a member that `fetch_start()` passes on.

!!! warning "Trap: whose hour the rain is"
    In the record, hour *i* runs from its start to the next one's. Open-Meteo
    gives the temperature at an hour's start, but the rain of the hour
    **before** it. Read as they come, every shower is an hour late. So its
    reader asks for 49 hours, and takes an hour's rain, its chance, its gusts
    and a code of rain or snow from the time after. Look up what each value
    of a new service is of.

## Measures in the owner's units

A forecast is kept in metric units and written in the owner's, so a change
of units needs no fetch. The library does the sums and the names
(`pnut/units.h`,
[Numbers in your own text](../system-ui/apps.md#numbers-in-your-own-text)).

In Settings the owner may choose for Weather alone, or leave *As the phone's*:

| Measure | Units |
|---|---|
| Temperature | °C, °F |
| Wind | m/s, km/h, mph, kn |
| Rain, snow, heights | mm (cm for snow, m for heights), in (ft for heights) |

- **`weather_prefs_units()`** puts the two together: the phone's units, but
  for those set here. Every text is written with the result. The decimal sign
  is always the phone's.
- **The headline and the chart take numbers,** and the system UI converts
  none. They get the value already in the owner's unit, with the unit's name
  (`weather_temp_in()`, `weather_rain_in()`, `weather_rain_unit()`).

!!! warning "Trap: a little rain that rounds to none"
    0.1 mm is 0.004 in, which is written "0.00 in" and has no bar in the
    chart. A value that is not zero and rounds to it is written as the
    smallest one there is, 0.01.

## Another place's time

A place whose clocks differ from the phone's has its hours in its own time,
and the first note under the chart says so:

![The chart of a place 4 h 45 min ahead of the phone: its hours from 18:45, "Rain · Times in UTC+5:45" under it](weather-hours-zone.png){ .screen width="240" }

- **Its zone by name,** if the phone knows it and it gives the same offset as
  the service did, or else the service's offset
  ([Another place's clock](../system-ui/headline-chart.md#another-places-clock)).
- **Each window of the chart is looked at by itself,** hour by hour: two
  places may be apart on one side of a change of the clocks only.
- **When the forecast was fetched** is in the phone's time everywhere.

## Its files

In `/var/lib/apps/org.pnut.weather/data/`:

| File | Is |
|---|---|
| `forecast-0` | the last good forecast for Here, with the area it is for |
| `forecast-1` to `forecast-5` | the saved places', by their ids; about 1 KB each |
| `places` | the saved places in their order, and the settings |

- **Each has** four bytes that say what it is and in which version, its
  values, and a CRC-32 of it all. It is replaced whole (`pnut/file.h`).
- **Damaged, cut short or of another version, it counts as none,** and the
  next one written takes its place. A forecast can be fetched again; the
  saved places have to be added again.
  ([Chess](chess.md#its-games-on-flash) keeps such a file: a game cannot be
  had back.)
- **A saved place's forecast is for its position and height.** One left there
  from a place that had the same id before is not shown.
- **A place removed takes its forecast along,** once `places` is written
  without it.
- **A change the storage does not take** is tried three times, a second
  apart, then undone, and a sheet says so: what the owner sees is what the
  next start will show.

!!! info "Why one function reads and writes"
    A layout is written down once, as a walk over the values
    (`walk_weather()`), which writes them or reads them. Two functions can
    come to differ; one cannot.

## Configuration

| Option | Default | What |
|---|---|---|
| `CONFIG_PNUT_APP_WEATHER` | n | the app, `pnut_weather`; on for the T-Deck Max |
| `CONFIG_PNUT_APP_WEATHER_STACKSIZE` | 6144 | the program's stack, bytes |
| `CONFIG_PNUT_APP_WEATHER_WORKER_STACKSIZE` | 8192 | its worker's stack, bytes: the fetch helper's least |

A fetch has 20 s and 32 KB at most. A forecast's reply is about 4.6 KB by the
code's own note; the one made up for the tests is 3.7 KB.

## Tests

Every place, position and forecast is made up, and nothing leaves the
computer: the test answers for the service's names
(`getaddrinfo()`), and `connect()` goes to a server of its own on
127.0.0.1.

| Test | Covers |
|---|---|
| `test_weather_app` | the app against a fake system UI, a fake Location, the two topics and the server: what is asked of whom and when, each refusal and failure, what changes in place, its log, its manifest |
| `test_weather_fetch` | above all what must never happen: a good forecast replaced by a login page, an empty reply or half of one |
| `test_weather_source` | the requests; replies read in pieces and broken; the search's places |
| `test_weather_store` | the files: every byte changed, every length cut, a write that fails |
| `test_weather_rules`, `test_weather_words` | what a forecast says; its words in English, Polish and French, and that each fits its field |
| `test_ui_weather` | the screens in the three languages (`tests/screens/weather-*.png`, `pl-weather-*`, `fr-weather-*`), no line cut; the app itself beside the real system UI, by keys |
| `test_units` | the library's units |

`test_weather_app` keeps the fake system UI's glass as the app's Shows and
Updates leave it, so a test asks what the owner sees, not which messages
were sent.

## Known gaps

- **A forecast is fetched only while the app is on the screen.** Nothing
  updates one in the background, and one on the screen for hours is not
  fetched again by itself.
- **Here has no height:** a rough position has none, so the request gives
  none.
- **Plain HTTP,** as for every app
  ([Fetching over HTTP](../architecture/fetch.md)).
