# A shake for a new key

Some keys have to last: who the owner is on a mesh, a key that seals their
files, a password. Before your app makes one, it can have the owner shake the
phone. The movement goes into the system's random numbers, which the key is made
of. Your app never sees the movement, only how the shake ended.

![The screen: the title New key, a phone shaken, "Shake the phone", "Your new key is made now, and shaking makes it harder to guess.", an empty bar, "A few seconds are enough.", Cancel](shake-key.png){ .screen width="240" }
![A new identity's screen at half: five of the bar's ten steps filled, "Half done. Keep shaking.", Cancel](shake-half.png){ .screen width="240" }
![After 10 s without movement: "No movement felt now. Can't shake it? Skip: the phone can do it alone.", Skip, Cancel](shake-still.png){ .screen width="240" }

| Part | Code |
|---|---|
| The call **Shake**, the event **Shaken** | [`pnut.Ui`](../interfaces/ui.md) |
| Who may ask, and when | [`src/ui/host.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/host.c) |
| The screen and its words | [`src/ui/scr_shake.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/scr_shake.c), `UI_T_SHAKE_*` in [`src/ui/text.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/text.h) |
| How much the phone moved | [Motion](../subsystems/motion.md#a-shake-for-a-new-key) |

The design is
[RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)
(A shake for a key) and
[RFC 0039](https://github.com/pnut-labs/design/blob/master/rfcs/0039-mesh.md)
(What the owner sees).

!!! warning "The movement does not reach the random numbers yet"
    The screen counts the movement, but the sensor's driver does not mix it in
    with the NuttX that pnut-os builds with today
    ([Motion](../subsystems/motion.md#a-shake-for-a-new-key)). So the screen is
    left out of the build (`PNUT_UI_SHAKE`), and `Shake` answers `NOT_SHOWN` at
    once. Your app's part is the same either way.

## What your app does

1. **The owner presses something** in your app that makes a key: a row, a
   softkey, the answer of a Confirm.
2. **Ask at once,** in the handler of that Input: call `Shake`, and say what the
   key is for. No permission is needed.
3. **The answer comes before the shake,** within half a second. Only where
   Motion cannot be reached does it take 2 s.
    - `coming` is true: the screen comes, and `Shaken` will say how it ended.
    - `coming` is false: there is no screen, and `end` says so now.
4. **Act on the end.** It comes once, in the answer or as `Shaken`:

| `end` | Means | Your app |
|---|---|---|
| `DONE` | the owner shook the phone for long enough | makes the key now |
| `SKIPPED` | they chose Skip | makes the key now |
| `NOT_SHOWN` | no motion sensor that works, it failed on the way, or the system was built without the screen | makes the key now |
| `CANCELLED` | Back, Home, your app went behind, or a call kept the screen from being seen | **makes nothing** |

The key itself is made as ever, with
[`pnut_random()`](../architecture/crypto.md#the-calls). A shake is a help and no
condition, so the first three ends are the same to you.

```c
#include <string.h>

#include <pnut/module.h>
#include <pnut/msg.h>

#include "pnut/ui.pnut.h"

struct vault_s
{
  struct pnut_module_s module;    /* First: its handlers cast it back */
  struct pnut_ui_client_s ui;
  bool shaking;                   /* Asked: how it ended is still to come */
};

/* How it ended, from the answer or from Shaken */

static void vault_ended(FAR struct vault_s *d, int end)
{
  d->shaking = false;
  if (end != PNUT_UI_SHAKE_END_UI_SHAKE_CANCELLED)
    {
      vault_make_key(d);          /* Of pnut_random() */
    }
}

static void on_shake(FAR struct pnut_ui_client_s *client, int status,
                     FAR const pnut_ui_shake_reply_t *out,
                     FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct vault_s *d = arg;

  if (status != PNUT_STATUS_OK)
    {
      d->shaking = false;         /* Refused: no key.  They press again */
    }
  else if (!out->coming)
    {
      vault_ended(d, out->end);
    }
}

/* The owner pressed "New key" */

static void vault_new_key(FAR struct vault_s *d)
{
  pnut_ui_shake_request_t in;

  if (d->shaking)
    {
      return;
    }

  memset(&in, 0, sizeof(in));
  in.key     = PNUT_UI_SHAKE_FOR_UI_SHAKE_KEY;
  d->shaking = pnut_ui_shake(&d->ui, &in, 0, on_shake, d) >= 0;
}
```

And among the events of Open's stream:

```c
      case PNUT_UI_EVENT_SHAKEN_TAG:
        vault_ended(d, ev->kind.shaken.end);
        break;
```

**Your app under the screen.** It is covered as by any screen of the system's:
it is told `Hidden` as the screen comes, then `Shaken`, then `Shown`. Answer
`Shown` with your screen as it is by then. If making the key takes longer, show
a [Busy](../system-ui/templates.md#busy). When the owner goes Home, or opens
another app, the end is `CANCELLED`, and no `Shown` follows until your app is
back.

## What the key is for

Your app picks it from the system's list (`UiShakeFor`), and the words are the
system's, in the phone's language. No app writes on a screen of the system's.

| `key` | The header | The sentence |
|---|---|---|
| `UI_SHAKE_MESH_IDENTITY` | New identity | Other phones know you by your identity. It is made now, and shaking makes it harder to guess. |
| `UI_SHAKE_KEY` | New key | Your new key is made now, and shaking makes it harder to guess. |
| `UI_SHAKE_PASSWORD` | New password | Your new password is made now, and shaking makes it harder to guess. |

A purpose that is not there is a change to the system UI: a value in
[`ui.proto`](https://github.com/pnut-labs/pnut-os/blob/master/proto/pnut/ui.proto),
its two texts in `text.h`, translated, and a row in `g_shake_for` in
`scr_shake.c`.

## When it is refused

| Status, code | When | Do |
|---|---|---|
| *Denied*, `NOT_BY_HAND` | no press of a person's own stands for it, or one of more than 10 s ago (below) | have the owner press again; never ask again by yourself |
| *Denied*, `NOT_OPEN` | your app is not the open one | ask once the owner has opened it, and pressed |
| *Invalid*, `MALFORMED` | no `key`, or one that is not in the list | name one that is |
| *Busy*, none | a shake is asked for or on the screen | wait for its end |
| *Internal*, none | the system UI could not begin it | have the owner press again |

**Which press stands for it.** The last Input your app was told, or the last
Text that was submitted, with
[`by_hand`](../system-ui/input.md#typed-text-and-apps) set. It counts

- for **10 s** from when your app was told of it: so ask first, and do slow work
  after;
- for **one shake**: whatever was pressed until that one ended is used up with
  it;
- while your app stays **the open one**: what was pressed before the owner went
  Home, or to another app, does not count.

A key typed in the developer's shell is nobody's own, and an echo of what is
typed is no press. Nor is a Back that cancelled the shake and is held on: your
app is told nothing of it until the key is let go and pressed again. If the
owner answers a question of yours first ("Replace your key?"), it is that answer
that counts.

!!! info "Why only after a press"
    The screen comes over whatever the owner does, and looks like the system's
    own wish. An app that could bring it by itself, or again and again, would
    be a nuisance, and would teach people to shake for anything.

## What the owner does

- **About 5 s of movement** is enough, with pauses or without (a guess, not
  tried on a phone yet). The bar is drawn again once, at half ("Half done. Keep
  shaking."), since nobody reads while shaking. A short buzz says that it is
  done.
- **Skip** comes after **10 s in a row without movement**, with Enter: "No
  movement felt now. Can't shake it? Skip: the phone can do it alone." The
  first movement after that takes it away again, and it comes back only after
  another 10 s without any. Past half, Skip comes too, and the line stays "Half
  done. Keep shaking."
- **Cancel** is Back, at any time.
- **While the phone moves** only Back and Home are taken: no touch, no Enter, no
  function key, no Alt + N. A thumb on the glass would choose something.
- **Skip takes a key or a tap** only once the glass has shown it, and half a
  second more. So does your app's screen after a shake that ended by itself:
  the hand may still be moving.
- **Something over it,** a call, the SIM PIN or the notification centre: once
  the owner has seen the shake's screen it waits, however long that takes, and
  keeps what it has. One that came under a call and was not seen within the
  press's 10 s goes away, `CANCELLED`.
- **A notification permission's question** waits until the shake is over.

## From a page of the system UI's own

Such a page calls `scr_shake()`
([`ui.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/ui.h)) with
its serial, and is told the same: that the screen comes, then how it ended. No
press is checked there: the page asks as the owner presses. It may say until
when a screen that came under a call waits to be seen (`until`; 0: as long as
it takes). The page may be gone by the time it is told, so it finds itself with
`ui_find()`.

No page and no built-in app asks for a shake yet. The developer's shell shows no
such screen: `mesh identity new` makes the identity at once.

## Testing

- **Your app's logic,** against a fake system UI of the test's own: it has to
  answer `Shake`, and to send `Shaken`. Try each of the four ends, a refusal,
  and a `coming` of false.
- **With the real system UI,** in a screens test: `key()` of `fake_app.h` is a
  person's press, `key_injected()` the shell's, which brings no shake
  ([The screens tests' helpers](../testing/index.md#the-screens-tests-helpers)).
  [`tests/unit/test_ui_shake.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_ui_shake.c)
  has a fake Motion to start from, and is the test of all this.
- **On a phone,** a script cannot bring the screen: a person has to press, and
  to shake.
