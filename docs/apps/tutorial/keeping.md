# Part 3: the counts kept, Reset, its place

Tally keeps its counts in a file, asks before a Reset, gets its place
back, and leaves. Part of [Your first app](index.md).

## Keeping the counts

The counts live in `/var/lib/apps/org.example.tally/data/counts`: a
version byte, then each count as 4 bytes, little-endian, 17 bytes in
all. The app makes the folders itself. `tally_save()` writes the file
beside the old one and renames it over:

```c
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
```

and `tally_load()` reads the new file when the old one is missing:

```c
  got = tally_read(d->path, buf, sizeof(buf));
  if (got == -ENOENT)
    {
      /* NuttX removes the old file before it renames the new one over
       * it: a restart between the two leaves only the new
       */

      snprintf(temp, sizeof(temp), "%s.new", d->path);
      got = tally_read(temp, buf, sizeof(buf));
    }
```

A file of another size or another version is read as all 0 (and logged):
the version byte lets a later Tally change the format and still read the
old one.

!!! warning "Trap: NuttX's rename removes the old file first"
    On NuttX, `rename()` onto a file that exists removes that file, then
    renames. A restart between the two leaves only `counts.new`. See
    [Files on flash](../../traps.md#files-on-flash).

**When to write.** Not on every key:

```c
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
```

A change starts a timer of 2 s; the changes made meanwhile join it, and
the timer writes them all at once. `tally_write()` cancels a timer due
and writes only when something changed; a write that fails leaves the
counts marked changed, so the next chance writes them. The app also
writes at once when it leaves, and in its module's `stop`, however the
loop ends.

!!! warning "Trap: a flash write on every key"
    A flash write holds the whole phone while it lasts. Twofold first
    wrote its game after every move, and quick moves waited on the
    writes ([Twofold](../twofold.md#where-its-data-lives)). Five quick Enters
    on Tally are one write. The cost: a restart of the phone within those
    2 s loses those counts.

## Reset, asked first

Options › Reset shows a **Confirm**, always a sheet, over the list. A
sheet has an id of its own, never the screen's beneath:

```c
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
```

The owner's answer closes the sheet by itself and comes with the
sheet's id: **Confirmed** or **Cancelled**. The app sends nothing to take
it off:

```c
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
```

While the sheet is up, `tally_input()` drops the list's Row opened and
Option chosen (`d->asking`).

!!! warning "Trap: an input that crosses a sheet"
    The system UI sends nothing about the screen while a sheet is open,
    but what the owner did just before the sheet came reaches the app
    after it. An Enter pressed as the Confirm came would add one under
    the sheet, unseen, and Cancel would leave it there. The sheet's
    answer decides.
    See [Writing an app](../index.md#the-session).

## Its place

When the system UI stops an app that is behind (to make room for
another), it keeps the app's **resume token**, up to 512 bytes, and gives
it back in Welcome the next time the app starts
([Resume tokens](../../system-ui/apps.md#resume-tokens)). Tally's token is
one byte, the counter focused, given whenever it changes:

```c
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
```

- A List does not tell the app when its focus moves. Tally's place is the
  counter it last added to or asked to reset, the last one it heard of.
- The token is kept in memory by the system UI: a restart of the phone
  forgets it. It is forgotten too when the app leaves of itself (Back)
  or crashes. What must survive those goes in the app's file.
- A warm app brought back is sent **Shown**, not Welcome: it shows its
  screen as it is. Welcome `RESUMED` comes only to an app started again.

## Leaving

Back on the list, the app's only screen, is the app's to answer: it
**Leaves** ([Templates](../../system-ui/templates.md#what-every-screen-has)).
So does **Stop**, which the system UI sends to an app it needs gone; the
app has 3 s.

```c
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
```

Leave's answer stops the loop (`tally_left()`), and `main()` returns.

---

Previous: [Part 2: opening, the list, Enter](screen.md) · Next: [Part 4:
into the system, its strings](system.md)
