# Part 2: opening, the list, Enter

Tally connects to the system UI, shows its counters on a List, and adds
one on Enter. Part of [Your first app](index.md).

## Connecting and opening

The module's `start` connects a `pnut.Ui` client to the system UI's
service, `ui`, and says the module is ready:

```c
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
```

Once connected, it calls **Open** with the catalogue level it was built
for and some credit. List and Confirm are level 1
([Catalogue levels](../../system-ui/apps.md#catalogue-levels)):

```c
  d->ui_open = true;
  memset(&in, 0, sizeof(in));
  in.level = TALLY_LEVEL;
  if (pnut_ui_open(client, &in, TALLY_CREDIT, TALLY_TIMEOUT, tally_opened,
                   tally_event, d, &d->stream) < 0)
```

The events come to `tally_event()`. Each one read gives one credit back:
with 16 events waiting for credit, or none read for 3 s, the system UI
takes the app off ([App hosting](../../system-ui/apps.md#the-interface)).

```c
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
```

An event of `NULL` is the stream's end: the system UI ended it, and the
app stops its loop. A connection that goes (the system UI restarted)
stops it too.

**Welcome** comes first. Tally reads its counts and shows the list:

```c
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
```

The first screen after Welcome is an answer the system UI waits for:
after 3 s it says "Waiting for Tally…", after 10 s that Tally isn't
responding ([Answers owed](../../system-ui/apps.md#answers-owed)). Reading a
17-byte file is quick; an app whose first screen needs slow work shows a
[Busy](../../system-ui/templates.md#busy) first and does the work on a
worker ([The event loop](../../architecture/loop.md#the-budget)).

## The list

A Show is a whole screen: its id, a title, the primary action's label,
the options, and the content. Tally's list:

```c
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
```

- **The primary action** is the middle softkey: its label, *Add*, says
  what Enter does.
- **Options** each have an id (never 0), a label and a command letter.
  The system UI opens the menu, and sends **Option chosen** with the row
  focused. A letter that steers (W, A, S, D, Q, E) is drawn without it;
  R is free ([Options](../../system-ui/templates.md#options)).
- **All the rows are in the Show:** with `count` equal to the rows given,
  the system UI never asks for more. A longer list gives its first 20 and
  answers **Page needed** with Rows ([List](../../system-ui/templates.md#list)).
- **The focus** names a row by its id.

Each row is a counter: an id, never 0, so the counter's index plus one; a
title; and the count as text at the right:

```c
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
```

The names are a `const` table marked with `N_()`, and translated with
`_()` where they are drawn:

```c
static FAR const char *const g_names[TALLY_COUNTERS] =
{
  N_("Cups of tea"),
  N_("Glasses of water"),
  N_("Flights of stairs"),
  N_("Birds seen"),
};
```

Every text has its field's size in bytes (a title 48, a row's value 16):
`strlcpy()` and `snprintf()` cut what does not fit, translations too.

## Enter adds one

On a List of plain rows, E, Enter, the primary action and a tap all open
the row: **Row opened**, with its id. Tally adds one:

```c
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
```

The answer is an **Update** of that row alone, replaced by its id; the
focus stays where it is:

```c
  memset(in, 0, sizeof(*in));
  in->screen = TALLY_LIST;
  in->which_change = PNUT_UI_UPDATE_REQUEST_ROW_TAG;
  tally_row(d, &in->change.row, counter);
  if (pnut_ui_update(&d->ui, in, TALLY_TIMEOUT, tally_done, d) < 0)
```

It comes within the key's redraw, so it is drawn with the key: keys
within 500 ms are drawn once, at the end
([E-paper redraw rules](../../system-ui/epaper.md)). An app sets `now` only
for a change no key caused that must show at once (a timer reaching
zero). The apps' contract is to answer within **200 ms**
([Writing an app](../index.md#the-session)): Tally changes a number in
memory and sends one row.

`tally_input()` takes the events of the list and of the sheet:

```c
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
```

Every event about a screen names it: the app drops one about a screen it
is not showing, and checks every id it is given before it uses it as an
index.

---

Previous: [Part 1: the folder, the manifest, the program](program.md) ·
Next: [Part 3: the counts kept, Reset, its place](keeping.md)
