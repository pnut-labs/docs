# Headline, chart and tag

Three blocks of the system UI, for any app's screen
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)):

| Block | Is | Goes on |
|---|---|---|
| [Headline](#the-headline) | the one thing a screen is about: a large icon, a large value, a bold line and up to three lines of text | the top of a [Detail](templates.md#detail) |
| [Chart](#the-chart) | values over time, as a line, bars or both; the owner moves through it without the app | a Detail, under the headline and above the items |
| [Tag](#the-headers-tag) | a few words, a time, or both | the header's right, on any [template](templates.md) |

![A forecast's screen: a headline of 4 degrees with a cloud, three items under it, and "as of 13:40" in the header](app-headline.png){ .screen width="240" }
![A battery's screen: a headline of 72 %, and a chart of its last 24 hours](app-chart-battery.png){ .screen width="240" }

The app sends values and times. The system UI draws them, with the
owner's decimal sign and clock; a chart may be in
[another place's clock](#another-places-clock). The blocks came with
**catalogue level 6**:
an app checks the level before it sends one
([Below level 6](#below-level-6)). They need no new line in the manifest:
a headline and a chart are part of the Detail.

| Part | Code |
|---|---|
| The messages, with every field and limit | [`UiHeadline`](../interfaces/ui.md#uiheadline), [`UiChart`](../interfaces/ui.md#uichart), [`UiTag`](../interfaces/ui.md#uitag) |
| The Detail that holds them | [`src/ui/tpl_detail.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/tpl_detail.c) |
| The chart, drawn | [`src/ui/chart.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/chart.c) |
| The headline and the header, drawn | [`src/ui/blocks.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/blocks.c) |
| An app that uses all three | [Weather](../apps/weather.md): [`weatherapp_now.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weatherapp_now.c) |

## When to use them

- **A headline,** when the owner opened the screen for one value: the
  weather now, the song playing, the battery. When it changes while the
  owner looks at it, an Update replaces it in place
  ([Changing the headline](#changing-the-headline)).
- **A chart,** for up to 48 values a fixed time apart: a forecast's
  hours, the battery's history, the data used each day. Its axis is
  always time, it has one line at most, and a Detail has one chart.
- **A tag,** for what is true of the whole screen: how old the data is,
  or where it comes from.

## A whole example

A battery app's screen, the second picture above. The app keeps `level`
from [Welcome](apps.md#welcome) (`d->level = w->level`):

```c
#define BATTERY_SCREEN  1
#define BATTERY_USES    1         /* An item's id */
#define BATTERY_CHART   2         /* The chart's, no item's */

struct battery_s
{
  struct pnut_ui_client_s ui;
  uint32_t level;                 /* The catalogue level, from Welcome */
  int32_t percent[48];            /* Every half hour, the newest last */
  int64_t newest;                 /* The newest one's time, UTC seconds */
  int least;                      /* Of those in percent */
  int most;
  int screen;                     /* What used it, in percent */
  int network;
  pnut_ui_show_request_t show;    /* 4 KB: with the state, on the heap */
};

static void battery_item(FAR pnut_ui_detail_t *detail, uint32_t id,
                         FAR const char *label, FAR const char *value)
{
  FAR pnut_ui_item_t *item = &detail->items[detail->items_count++];

  item->id = id;
  strlcpy(item->label, label, sizeof(item->label));
  item->which_value = PNUT_UI_ITEM_TEXT_TAG;
  strlcpy(item->value.text, value, sizeof(item->value.text));
  strlcpy(item->icon, id != 0 ? "chevron-right" : "", sizeof(item->icon));
}

static void battery_build(FAR struct battery_s *d)
{
  FAR pnut_ui_show_request_t *in = &d->show;
  FAR pnut_ui_detail_t *detail = &in->content.detail;
  FAR pnut_ui_headline_t *h = &detail->headline;
  FAR pnut_ui_chart_t *c = &detail->chart;
  char text[65];

  memset(in, 0, sizeof(*in));
  in->screen = BATTERY_SCREEN;
  strlcpy(in->title, _("Battery"), sizeof(in->title));
  in->which_content = PNUT_UI_SHOW_REQUEST_DETAIL_TAG;

  if (d->level >= 6)
    {
      detail->has_headline = true;
      h->which_value = PNUT_UI_HEADLINE_NUMBER_TAG;
      h->value.number.value = d->percent[47];
      strlcpy(h->value.number.unit, " %", sizeof(h->value.number.unit));
      strlcpy(h->bold, _("About 1 day left"), sizeof(h->bold));
      h->lines_count = 2;
      strlcpy(h->lines[0], _("Full at 08:00 this morning"),
              sizeof(h->lines[0]));
      snprintf(h->lines[1], sizeof(h->lines[1]),
               _("Screen %d %%, network %d %%"), d->screen, d->network);

      detail->has_chart = true;
      c->id = BATTERY_CHART;
      c->start = d->newest - 47 * 1800;
      c->step = 1800;
      c->label_every = 8;         /* A time under every eighth point */
      c->has_line = true;
      c->line.values_count = 48;
      memcpy(c->line.values, d->percent, sizeof(d->percent));
      strlcpy(c->line.unit, " %", sizeof(c->line.unit));
    }
  else                            /* An older system UI: the same as text */
    {
      snprintf(text, sizeof(text), _("%d %%, about 1 day left"),
               (int)d->percent[47]);
      battery_item(detail, 0, _("Now"), text);
      snprintf(text, sizeof(text), _("From %d %% to %d %%"), d->least,
               d->most);
      battery_item(detail, 0, _("Last 24 hours"), text);
    }

  battery_item(detail, BATTERY_USES, _("Uses most"), "Example Maps");
  battery_item(detail, 0, _("Charged"), _("214 times"));
}
```

`pnut_ui_show()` then sends it, as any screen
([Your first app](../apps/tutorial/screen.md#the-list)).

!!! warning "Trap: a % in a text to translate"
    A text in `_()` is read as a printf format when a language pack is
    checked ([The check of a pack](languages.md#the-check-of-a-pack)). A
    bare `%` in it, as in "41 %, network", makes no valid format, and its
    translation is refused. Write `%%`, and pass the text through
    `snprintf()`, as above. The `unit` is not in `_()`, so it stays `" %"`.

**A number** is a whole number and its `decimals`, up to 4: −45 with 1
decimal is drawn "−4.5", or "−4,5" in Polish. Its unit comes right after
it, as you give it, so the space is yours too: `" %"`, `" mm"`, but a
degree sign alone. The system UI converts no unit: Welcome says which
ones the owner reads, and `pnut_unit_convert()` gives the number in one
([Numbers in your own text](apps.md#numbers-in-your-own-text)).

## The headline

Its large value is one of four:

| `value` | Is | Drawn as |
|---|---|---|
| `text` | your words | as given |
| `number` | a number and its unit | "4.5 mm" |
| `at` | a time, UTC seconds | "13:40" today, "22 Sep" on another day of this year, else the year alone |
| `duration` | seconds | "3:42", "1:02:05" |

- **A time ages by itself:** "13:40" becomes "22 Sep" once that day has
  passed, with no Show. A duration stands still: it is not a running
  clock.
- **A short value is drawn larger.** The system UI takes the largest of
  four fonts that draws all of it and has room. The largest has digits
  and a few signs (`+ , - . : ° −`), no letters and no percent sign: "4°"
  is drawn larger than "4°C" or "72 %".
- **Each text is one line,** cut with an ellipsis. Put what matters first.
- **Without an icon,** or with a name the system UI does not know
  ([Icons](theme.md#icons)), the texts start at the left.
- It takes no focus and sends nothing.
- **Refused** (*Invalid*, `MALFORMED`): a number of more than 4 decimals,
  a time before 1970 or after the year 9999.

### Changing the headline

An Update replaces all of it, so send every part again: one you leave out is
empty from then on. A music player's next song:

```c
  memset(up, 0, sizeof(*up));
  up->screen = PLAYER_SCREEN;
  up->which_change = PNUT_UI_UPDATE_REQUEST_HEADLINE_TAG;
  player_headline(d, &up->change.headline);
```

- **All else stays:** the focus, how far the screen is scrolled, a menu or
  a sheet open over it, the chart's window. The items do not move: a
  headline is as high with one line as with three.
- **Only what changed is drawn.** The same headline again draws nothing, so
  an app may send it whenever its data comes.
- **Refused** (*Invalid*, `MALFORMED`) on a Detail shown without a headline,
  and on any other template. Give it one with a new Show.

!!! tip "A Show or an Update?"
    Use an Update when the screen is the same and its headline is not (new
    weather, the next song). A new Show puts the focus and the chart's
    window where it says, closes a menu and scrolls to the focus.
    [Weather](../apps/weather.md#a-new-forecast-changes-the-screen-in-place)
    finds out by itself which of the two a change needs.

## The chart

A forecast's 48 hours, 24 at a time, and what D shows next:

![Hours 1 to 24: the temperature as a line, the rain as bars, three notes under them](app-chart.png){ .screen width="240" }
![Hours 25 to 48, with one note](app-chart-next.png){ .screen width="240" }

```c
static void weather_note(FAR pnut_ui_chart_t *c, uint32_t window,
                         FAR const char *label, FAR const char *value)
{
  FAR pnut_ui_chart_notes_t *g = &c->notes[window - 1];
  FAR pnut_ui_note_t *note = &g->notes[g->notes_count++];

  g->window = window;
  strlcpy(note->label, label, sizeof(note->label));
  strlcpy(note->value, value, sizeof(note->value));
  c->notes_count = 2;
}

static void weather_chart(FAR struct weather_s *d, FAR pnut_ui_chart_t *c)
{
  c->id = WEATHER_CHART;
  c->start = d->first;
  c->step = 3600;
  c->window = 24;                 /* 48 hours, a day at a time */
  c->shown = d->window;           /* Where the owner left it */
  c->label_every = 3;
  strlcpy(c->source, "Example data", sizeof(c->source));

  c->has_line = true;             /* The temperature, in whole degrees */
  c->line.values_count = 48;
  memcpy(c->line.values, d->degrees, sizeof(d->degrees));
  strlcpy(c->line.unit, "\xc2\xb0", sizeof(c->line.unit));

  c->has_bars = true;             /* The rain: with 1 decimal, 10 is 1.0 */
  c->bars.values_count = 48;
  c->bars.decimals = 1;
  memcpy(c->bars.values, d->rain, sizeof(d->rain));
  strlcpy(c->bars.unit, " mm", sizeof(c->bars.unit));

  weather_note(c, 1, _("Rain"), d->rain_today);
  weather_note(c, 1, _("Wind"), d->wind_today);
  weather_note(c, 1, _("Sun"), d->sun_today);
  weather_note(c, 2, _("Rain"), d->rain_tomorrow);
}
```

It fills the chart of a Show, with `has_chart` set, or of an Update
([below](#changing-it)), cleared first. `d->first` is the first hour's
time in UTC seconds, `d->rain` is in tenths of a millimetre, and the
notes are texts the app has made.

**You give** the points, how many show at once (a **window**), and up to
three notes for each of two windows. **The system UI adds** the days above,
the scales at the left, the times under the axis, a dotted line where a
day starts and a dot at now. Where a time at every `label_every` points has
no room, every second one is written, or every third, and so on. The scales
are the same in every window, so two windows compare.

### Its keys

The chart takes the focus as an item does, and is the first to have it
unless the Show's `focus` names an item.

- **A and D** move it by a window, and so does a tap on the left or right
  half of the drawing; a tap on its notes only focuses it. A key held is
  one move. The header says which window shows, "1/2".
- **Each move is drawn at once,** then told: **Value changed**, the
  chart's id as `row`, the window as `number`, from 1. The app need not
  answer.
- **Enter** is the screen's primary action, as on any item: **Row
  opened**, with the chart's id.

!!! info "Why the window moves without the app"
    The new window is drawn in the redraw of the owner's key. One that
    waited for the app could come too late for it, and cost a second
    redraw.

!!! warning "Trap: a new Show forgets the window"
    A new Show starts at the window it names in `shown`, or at the first.
    An app shows its screen again on **Shown**, so the owner would come
    back from Home to the first window. Keep the one they chose:

    ```c
      case PNUT_UI_INPUT_ACTION_VALUE_CHANGED:
        if (in->row == WEATHER_CHART)
          {
            d->window = in->value.number;
          }

        break;
    ```

    With new data in fewer windows, bring it down too: a `shown` past the
    last window is refused.

### Changing it

An Update replaces the whole chart, its notes too, and keeps the focus:

```c
  memset(up, 0, sizeof(*up));
  up->screen = WEATHER_SCREEN;
  up->which_change = PNUT_UI_UPDATE_REQUEST_CHART_TAG;
  weather_chart(d, &up->change.chart);
```

Once the owner has moved the window, an Update leaves them there, whatever
`shown` says, or at the last window if there are fewer now. Only a new Show
moves them. When an Update is drawn is in
[Drawing on e-paper](apps.md#drawing-on-e-paper).

### Another place's clock

A chart's times are in the owner's clock. For another place, give that
place's:

![A forecast 3 h 45 min ahead of the phone: its times from 17:45, the line at its own midnight, "Times at Sample Ridge" at the top right](app-chart-place.png){ .screen width="240" }

```c
  if (pnut_tz_find(d->zone) != NULL)        /* pnut/tz.h */
    {
      c->which_clock = PNUT_UI_CHART_ZONE_TAG;
      strlcpy(c->clock.zone, d->zone, sizeof(c->clock.zone));
    }
  else
    {
      c->which_clock = PNUT_UI_CHART_UTC_OFFSET_TAG;
      c->clock.utc_offset = d->offset;      /* Seconds east of UTC */
    }

  strlcpy(c->source, _("Times at Sample Ridge"), sizeof(c->source));
```

- **All it writes is in that clock:** the times, the days above, the line
  where a day starts, the days of a chart with
  [a point a day](#a-point-a-day). `start` stays UTC: do not shift it.
- **The dot does not move.** Now is the same instant everywhere.
- **Say whose clock it is.** The system UI does not write it, and the
  header beside it shows the owner's. `source` is a good place, or a note:
  Weather uses the first note of each window, as its `source` is the credit.
- **Your notes** are your text: write their times in the same clock, with
  `pnut_tz_local()`.
- **Only the chart:** a time in the headline or in the tag stays in the
  owner's clock.

!!! tip "The zone's name first, the offset second"
    By its zone, a chart follows that place's summer time, also when it
    starts or ends among the points. An offset is the same for all of them,
    so it is wrong after such a change. The phone knows the current names of
    the zones (`Asia/Kathmandu`), not older ones (`Asia/Katmandu`), and
    refuses a chart in one it does not know: ask `pnut_tz_find()` first, as
    above.

### A point a day

With a `step` of 86400, or a multiple of it, a point is a **day of the
calendar**, not a moment. The first is the day `start` falls in, in the
chart's clock, and the dot is at the day it is there now. Days are named by
their dates.

Count in days of 86400 s, forward from the first midnight or back from
today's: each day is named once, also when summer time starts or ends
between them. For this, a `start` at 23:00 or later belongs to the next
day.

### Refused

A Show or an Update is answered *Invalid* (`MALFORMED`), and the screen
stays as it was, when:

- the chart's id is 0, or an item's;
- it has no point at all, or a `step` of 0;
- `window` is over 48;
- `shown` is past the last window;
- the window of a group of notes is 0, past the last, or another
  group's;
- a value is past ±999,999,999, or has more than 4 decimals;
- a time is before 1970 or after the year 9999, also that of a place left
  empty in the last window;
- `zone` is a name the phone does not know, or empty;
- `utc_offset` is below −43200 (UTC−12), above 50400 (UTC+14), or not a
  multiple of 900 (a quarter of an hour), as when it is given in minutes.

`pnut_ui_show()` itself returns `-EINVAL` for more than 48 points.

!!! info "Why one chart, and 48 points"
    A message is at most 4 KB. The Show of a Detail with twelve items, a
    headline and a chart, each at its limits, takes about 3.9 KB of it.

## The header's tag

The forecast's, "as of 13:40" in the first picture:

```c
static void weather_tag(FAR struct weather_s *d, FAR pnut_ui_tag_t *tag)
{
  strlcpy(tag->text, _("as of"), sizeof(tag->text));
  tag->has_at = true;
  tag->at = d->fetched;
}
```

In a Show:

```c
  in->has_tag = true;
  weather_tag(d, &in->tag);
```

In an Update, cleared and with its `screen` set as for
[the chart](#changing-it). It redraws the header alone:

```c
  up->which_change = PNUT_UI_UPDATE_REQUEST_TAG_TAG;
  weather_tag(d, &up->change.tag);
```

- **The words come first,** then the time: "as of 13:40". The system UI
  writes the time, and dates it once its day has passed: "22 Sep 13:40",
  in another year "22 Sep 2025".
- **It shares its place** with the page's number, a chart's window or a
  Month's year: "as of 13:40 · 1/2".
- **Keep the words short:** 16 bytes at most. The title is cut to make
  room, but keeps 48 px (its views' ▾ included). Past that the tag's
  words are cut, never the time or the page.
- **Each Show gives it again:** a Show without a tag has none. An Update
  with an empty one takes it off.
- **On a sheet** it is refused (`MALFORMED`); the screen beneath keeps
  its own. A Date or a Time picker hides it while it is open. A time
  before 1970 or after the year 9999 is refused too.
- **A Readout** has a `tag` of its own, from before this one. It is drawn
  while the header's is empty.

## Below level 6

An older system UI does not know the blocks:

| Sent to it | What happens |
|---|---|
| a headline, a chart or a tag in a Show | it is skipped and the rest drawn, with no error |
| a Show whose `focus` is the chart's id | *Invalid* (`MALFORMED`) |
| an Update of a headline, a chart or a tag | *Invalid* (`MALFORMED`) |

So a Detail would lose what it is about, and the app would not be told.
Read `level` in Welcome, and below 6 send the same content as text in the
Detail's items. [The example](#a-whole-example) puts the headline's value
and bold line in one item, and what the chart shows in another. The tag
goes the same way, its time written by the app.

## What a chart cannot say yet

**A value missing between two others.** Each value stands for the next
point; none can be marked as missing. Do not send 0 or the last value in
its place: it is drawn as if it were measured. A line or bars may end
early, and the rest is left empty. So end before the gap, or start the
chart after it, and say so in a note.

## Testing it

- **The picture:** a screens test sends the Show to the real system UI
  and saves what it draws ([Testing](../testing/index.md#the-screens-tests-helpers)).
  Check the answer first (`g_app.status`): refused, a chart leaves the
  screen before it, and the picture is of that one.
- **The clock:** the tests' now is 22 September 2026, 12:07 UTC, 14:07 on
  the tests' phone. A chart with no point there has no dot. To see a time
  dated, add a day to `g_now` and call `publish_time()`.
- **A headline's Update:** give the same content once with a Show and once
  with an Update: the frames are the same, pixel for pixel.
- **Another place's clock:** the tests' phone is at UTC+2. Pick a zone
  where it is another day, and look at the first time and the days.
- **The window:** `key('d', false)`, then `app_inputs()` finds the
  Value changed.
- **The older system UI:** in the logic test, let the fake's Welcome give
  a `level` of 5 ([The tests](../apps/tutorial/tests.md)), and check that
  the Show has neither block (`has_headline`, `has_chart`).
- [`fake_charts.h`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/fake_charts.h)
  fills a made-up forecast's chart and a battery's.

The system's own tests are `test_ui_chart` and `test_ui_tag`; their
pictures are `app-headline*.png`, `app-chart*.png` and `app-tag-*.png`.
`test_ui_langs` draws them in Polish and in French. `uidemo` has no shape for
them: open Weather. Its own tests, `test_weather_app` and `test_ui_weather`,
check the blocks in each of its states, and the same content as text on a
system UI below level 6.
