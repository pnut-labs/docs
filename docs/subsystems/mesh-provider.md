# Writing a mesh provider

A **provider** is a program that speaks one mesh's protocol on the air. It
makes and reads that mesh's packets, does its cryptography, and decides when to
try again. Everything else is [the mesh layer](mesh.md)'s: Messages, the
contacts, the owner's keys on flash, the table of nodes
([RFC 0039](https://github.com/pnut-labs/design/blob/master/rfcs/0039-mesh.md)).

It calls two services and no other: **Radio**
([LoRa](radio.md)), and the layer's **MeshProvider**, on the socket
`mesh-provider`. It reads its own settings. It never calls Messages, Contacts
or Notifications.

Interface: [MeshProvider](../interfaces/mesh_provider.md), with every field
and its limit. The layer's side:
[`src/mesh/mesh_link.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/mesh/mesh_link.h).
The one provider there is, to read beside this page: [MeshCore](meshcore.md),
[`src/meshcore/mc.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/meshcore/mc.c).

!!! info "Why a program of its own"
    A provider reads what strangers send. A bad packet that crashes it takes
    down that one mesh, for 5 s. The owner's keys and messages are elsewhere.

## What it needs

- **Its id**, such as `org.example.mesh`. It is the program's name in the
  programs' table, the mesh's name everywhere, the owner of its settings, and
  its transport in Messages. It never changes: the owner's keys and
  conversations go by it.
- **Its line** in `etc/pnut/programs`:

    ```text
    org.example.mesh    org.example.mesh +radio.lora +mesh.provider
    ```

- **One word more on the layer's line** there, the one that begins with `mesh`:
  add `+messages.carry.org.example.mesh` at its end. By it the layer may carry
  your texts.
- **A service in `etc/init.d/pnut.rc`,** started once `svc.mesh.state` is
  `ready`, as MeshCore's is. It runs whether its mesh is on or not.
- **The program around it:** its folder in `src/` with `main.c`, `Kconfig`,
  `Makefile` and `Make.defs`, and a `.proto` for its settings.
  [`src/meshcore/`](https://github.com/pnut-labs/pnut-os/tree/master/src/meshcore)
  is the one to copy, and [Programs](../architecture/programs.md) says what
  each program has to keep to. Turn it on in the simulator too
  ([Radio](radio.md#for-a-mesh-provider)).
- **A place at the layer.** Its service takes **3 connections**, one from each
  program (`MESH_PROVIDER_CONNS` in
  [`mesh.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/mesh/mesh.h)).
  Two providers fit, and one place is left for a provider that was started
  again before its old connection was seen to close. Whoever adds a third raises
  that number. Above 4, raise `MESH_LINK_SIDES`
  ([`mesh_link.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/mesh/mesh_link.h))
  too: with more connections than sides the layer does not start.
- **How its nodes' ids look,** in libpnut's
  [`pnut/node.h`](contacts.md#a-nodes-id-pnutnodeh). Without an entry there any
  text of up to 64 bytes is an id.

The layer knows 8 meshes at most, and one of them is on at a time.

## Its life

1. **Connect, then Attach,** with what the mesh is: its id, its network's name
   ("MeshCore"), a tag of up to 3 letters, the kinds of text it has, each with
   its limit (1 to 255 bytes) and its receipt, how many channels (32 at most)
   and how many texts it works on at once. The layer gives 8 texts at most,
   whatever you say.
2. **Start** is the answer: the owner's identity, or none; the name the owner
   gave the node, or none; and three times to go on from (below).
3. **With an identity:** `OwnNode`, then `KnownChannels` and `KnownNodes`, page
   by page, until `next` is 0. **Without one:** nothing. Go on to 4, and wait.
4. **`Orders`:** the stream that the layer's orders come on. The first is always
   `run` or `stop`.
5. Then, as they happen: `Heard`, `Received`, `Report`, `Keys`, `Channels`,
   `OwnNode`.

**The program is ready as soon as its loop runs,** whatever is missing. Do not
wait for the layer, for Radio or for an identity before
`pnut_module_ready()`: after an update the new firmware is confirmed only once
every program is ready ([Firmware updates](updates.md)).

**When the connection goes, all of it is over.** Give the radio back, drop every
text, try and receipt, and wipe every key from memory. Then connect, and begin
with Attach. Report nothing of the time before: the layer has told Messages
already.

| Attach is refused | Because | Do |
|---|---|---|
| `NOT_YET` | the layer's files, its keys, or who calls are not known yet; or a key or a list of yours is still on its way to the flash | again after `wait_s` |
| `PERMISSION` | without `mesh.provider` | say it once in the log, ask again seldom: MeshCore's waits 60 s |
| `BAD_ID` | not the caller's own program's name; or a ninth mesh; or one whose files are named as another's | the same |
| `BAD_DESCRIPTION` | no network's name, a tag too long, no kind of text, a limit of 0 or over 255, no text at once, more than 32 channels | the same |

A command typed in the developer's shell is no program, so it cannot attach.

## Its orders

Give credit for a few, and give one back **as soon as an order is taken in**,
not when it is done. A receipt must not wait behind a text on its way.

| Order | Do | Report |
|---|---|---|
| `run` | open the radio, listen and send | none |
| `stop` | close the radio, drop every text, advert and receipt | none |
| `text` | send it | `SENT` once a try of it really went out, then `DELIVERED` or `FAILED`; or `FAILED` alone, when none did |
| `give_up` | no more tries of that text | none |
| `stored` | with `kept`, send the network's receipt for that text now. Without, send none | none |
| `add_channel` | [below](#channels) | `DONE`, with the channel's id, or `FAILED` |
| `remove_channel` | [below](#channels) | `DONE` or `FAILED` |
| `advertise` | tell others of the owner's node | `DONE` once it is on the air, or `FAILED` |
| `make_keys` | [below](#the-owners-identity) | `DONE` or `FAILED` |
| `nodes_changed` | read `KnownNodes` again | none |

- **The order they come in:** what became of texts that came (`stored`) goes
  before all others. The others come as they were made.
- **A number** is never 0, and never given twice while the layer runs.
- **An order you do not know** has no report: pass it over.
- **A text is clean:** valid UTF-8, with no control character but the new line
  ([Clean texts](messages.md#clean-texts)). Messages refuses any other before it
  gets here.
- **`run` with no region or in airplane mode** comes too. Radio refuses what may
  not be sent; you listen meanwhile.
- **Every order that has a report in the table needs one.** Without it the
  order stays under way until your connection ends, and its caller waits
  [until the limit](mesh.md#no-answer-in-time).
- **How many at once:** as many texts as you said in Attach, and six others. So
  after six orders that you never reported, each new one is refused as `BUSY`.

### What became of a text

| `reason` with `FAILED` | Messages has |
|---|---|
| `NO_ANSWER` | `no-answer` |
| `CHANNEL_BUSY` | `radio-busy` |
| `AIR_TIME` | `air-time` |
| `NOT_ALLOWED` | `airplane` or `no-region`, whichever is so now; else `not-sent` |
| any other | `not-sent`; the layer's log has your number for it |

- **`SENT` is the end** of a text whose kind has no receipt. A `FAILED` after it
  changes nothing.
- **`CHANNEL_BUSY` is for a text that did not go out at all.** Radio waits 4 s
  for a free channel, then refuses the packet. Try again by yourself a few times
  before you report it, as MeshCore's does
  ([A busy channel](meshcore.md#a-busy-channel)), and say nothing meanwhile: the
  message shows as being sent.
- **With `DELIVERED` say `how`:** `ACKNOWLEDGED`, the other node said so, or
  `REPEATED`, another node was heard passing it on. If you leave it out, the
  message is delivered, but Messages cannot say how.
- **A receipt that comes late** is worth a `DELIVERED` for **10 minutes** after
  `NO_ANSWER`: the message is then delivered after all
  ([Messages](messages.md#5-take-what-is-to-be-sent)).
- **The same report twice is safe.** One that got no answer: tell it again.

For the other orders the caller hears `CHANNEL_BUSY`, `AIR_TIME` (with
`wait_s`, an hour at most), `BAD_CHANNEL`, `FULL`, `BUILT_IN`, `NO_CLOCK` and
`NO_RANDOM` under the same names. `NOT_ALLOWED` is for an advert alone. Anything
else is `RADIO` for an advert, and `STORE`, "nothing changed", for the rest.

## What came

**A node:** `Heard`, when it told of itself or was heard again. Leave out what
you do not know: it stays as it was. Leave out `hops` and the signal of a node
that another node told of, since they would be that one's.

**A text:** `Received`, with the peer (the node, or the channel), the text and
the **key**. A node that writes counts as heard, with no `Heard` beside it.

1. It is answered at once. OK: the layer has it, and hands it to Messages.
   `FULL`: it has no room. Drop the text, send no receipt, and forget that you
   heard the packet, so that another copy of it is taken.
2. `stored` comes once Messages has it on flash, or could not keep it within
   60 s.
3. **Only then the receipt goes out.** So a text that was acknowledged is never
   lost.

- **The key names the message, not the try.** All of a sender's tries of one
  text have one key, so the text is kept once, and each try gets its receipt.
  Make it of what the packet says: the sender, its time, a hash of the text.
  Messages keeps the keys: their form never changes.
- **Broken characters are yours to put right.** The text has to be valid UTF-8,
  without the characters under U+0020 and U+007F to U+009F. Tab and new line may
  be in a text; a carriage return may not. MeshCore's provider writes one U+FFFD
  for each run of bytes that are none.

## The owner's identity

**A provider makes one only when it is ordered to,** never by itself, however
early it started: the owner may still be shaking the phone.

1. `make_keys` comes. Make the keys of `pnut_random()`, on a worker if that is
   slow.
2. `Keys`, with the order's number, no channel, and the key: 32 to 64 bytes.
   **Give the call 60 s:** before the first key of all, the secret that seals
   them goes to the flash.
3. OK: the new identity is the owner's. **Use it only now.** The texts and
   adverts ordered before this answer were the old identity's. Drop them, and
   send no report of them: the layer has ended them itself.
4. `OwnNode`, with the new node, then `Report` `DONE`. If the layer does not
   take `OwnNode`, report all the same, since the identity is in use, and tell
   it again until it does.

An error means that the old identity stays. **No answer means that nobody
knows** which of the two the layer has: close the connection, and Start says.

`OwnNode` tells the node's id, its name, and the id written short (`node`),
which has to be a piece of the id: it goes onto a topic that every program
reads. With `group_max` it says how much of a channel's text is left for the
owner beside the node's name.

**Three times outlast a restart** in `OwnNode`, and come back in Start: of the
last advert, of the last one across the whole mesh, of the last text. A mesh may
take a time that was used before for a repeat, as MeshCore does. Tell the first
two as an advert went out, the last at most once a minute.

## Channels

The layer keeps the list, and each key. The provider knows what a channel is.

- **To add one:** `add_channel` carries nothing but its number, since a stream
  holds no key. Ask `KnownChannels` with that `order`: it has what the owner
  gave, a name, a key as typed, or a link. Then `Keys` with the channel's id and
  its key (32 bytes at most), then `Channels` with the whole list, then `Report`
  `DONE` with the id.
- **To remove one:** `Channels` with the list without it, then `DONE`. The layer
  drops the key.
- **`Channels` is always the whole list,** in place of the one before. A channel
  left out is gone, and its key with it. The very list that is kept already is
  answered OK, and nothing is written.
- **The mesh's own public channel** needs no `Keys`: tell it with the kind
  `PUBLIC`. Any other is `NAMED` or `PRIVATE`, whatever the owner calls it: it
  is by the kind that a screen tells a private channel called "Public" from it.
- **A name that nobody can read** is refused, and the whole list with it
  (`INVALID`): look at each name with
  [`pnut_name_readable()`](mesh.md#names-that-nobody-can-read) before you take
  the channel, and report `BAD_CHANNEL`. A channel that the layer has under such
  a name already keeps it. One without a name is taken.
- **An id** has 1 to 22 bytes, is not `id`, and must be one no node can have. It
  is kept in the clear: nothing in it may give the key away.
- **A text in a channel that is not in the last answered list is refused**
  (`INVALID`). Tell the channel first.
- **One at a time.** Do the orders that change keys or channels one after
  another, as each tells the whole list. With another list still on its way to
  the flash, `Channels` is `STORE`.
- **`KnownChannels` may give a channel with no name:** the layer's list was
  lost, and its keys were not. Use it, and tell the list.

## What the layer checks

It takes nothing a provider says for true, built in or not:

- **The connection.** Any call but Attach, on a connection that did not attach
  or was replaced, is `NOT_ATTACHED`. A newer Attach of the same id takes the
  older one's place. A program has one connection.
- **`Keys` only under an order.** An identity for `make_keys`, a channel's key
  for `add_channel`; anything else is `INVALID`. So a provider cannot replace
  the owner's identity by itself. The identity that is there already is
  refused too.
- **Strings.** Not valid UTF-8, a control character, an id that is none of that
  mesh's: `INVALID`. The log has the first of them, and how many there were as
  the provider goes.
- **A channel's name,** but for the one that it has already: one that nobody can
  read is `INVALID` too, and is not in the log.
- **Numbers that no radio measures** are taken as not said: more than 255
  hops, a signal outside -200 to 50 dBm, a ratio beyond 100 dB, a time before
  1970 or after the year 9999.
- **`DONE`.** A channel or an identity that is not on flash is told its caller
  as not kept, whatever the report says
  ([Why the layer looks for itself](mesh.md#no-answer-in-time)).

A string longer than its field is refused by the library, as a request that does
not parse, without a code.

## What it must never do

- **Send while stopped,** or send a text that is over.
- **Send a receipt before `stored`.**
- **Send again by itself after `FAILED`,** or after a restart. Sending again is
  the owner's.
- **Make an identity unasked.**
- **Log** a key, a node's id, a node's or a channel's name, or a text, above
  debug; a key at no level.
- **Send what nobody waits for as if somebody did:** adverts sent by itself and
  other nodes' packets passed on go to Radio as
  [`spare`](radio.md#a-packet-that-nobody-waits-for).
- **Use a time twice** in a text, or in an advert.

## A call without an answer

A layer that hangs is not a layer that is gone, and waiting costs more than
time: each call that got no answer keeps its place. A client has 8 calls under
way, a stream that did not open among them, and a service takes 8 of one
connection. Past that every call is refused as busy, without a code.

So where an answer to `Orders`, `Keys` or `Channels` does not come, or a call is
refused as busy without a code, close the connection and begin with Attach on
another one. `NOT_ATTACHED`, and orders that end, mean the same.

The other way round: a provider that hangs with its connection open is not
ended by the layer. Its orders stay under way.

## An example

A made-up mesh, whole but for the radio: it attaches, makes the owner's
identity as ordered, and answers each order. Its nodes' ids are 16 digits made
of the key. What it would send, it reports as sent.

```c
#include <stdio.h>
#include <string.h>

#include <pnut/crypto.h>
#include <pnut/log.h>
#include <pnut/module.h>
#include <pnut/msg.h>
#include <pnut/timer.h>

#include "pnut/mesh_provider.pnut.h"

#define CAIRN_ID      "org.example.mesh"    /* The program's name too */
#define CAIRN_KEY     32          /* An identity, in bytes */
#define CAIRN_FLASH   60000       /* A call answered once it is on flash */

#define CAIRN_DONE    PNUT_MESH_PROVIDER_REPORT_REQUEST_RESULT_DONE
#define CAIRN_SENT    PNUT_MESH_PROVIDER_REPORT_REQUEST_RESULT_SENT
#define CAIRN_FAILED  PNUT_MESH_PROVIDER_REPORT_REQUEST_RESULT_FAILED
#define CAIRN_WHY(n)  PNUT_MESH_PROVIDER_REPORT_REQUEST_REASON_##n

struct cairn_s
{
  struct pnut_module_s module;    /* First: its handlers cast it back */
  struct pnut_mesh_provider_client_s layer;
  bool open;                      /* There is a client of the layer */
  FAR struct pnut_timer_s *later; /* To begin again, or NULL */
  uint16_t orders;                /* Their stream */
  bool runs;                      /* Ordered to: the radio may be open */
  bool own;                       /* The owner has an identity here */
  uint8_t key[CAIRN_KEY];
  uint8_t made[CAIRN_KEY];        /* A new one, until the layer has it */
  uint32_t making;                /* The order for it, or 0 */
};

static void cairn_attach(FAR struct cairn_s *d);
static void cairn_connect(FAR struct cairn_s *d);

static void on_later(FAR struct pnut_loop_s *loop,
                     FAR struct pnut_timer_s *timer, FAR void *arg)
{
  FAR struct cairn_s *d = arg;

  d->later = NULL;
  if (d->open)
    {
      cairn_attach(d);
    }
  else
    {
      cairn_connect(d);
    }
}

static void cairn_later(FAR struct cairn_s *d, uint32_t seconds)
{
  if (d->later == NULL &&
      pnut_timer_start(d->module.loop, seconds * 1000, 0, on_later, d,
                       &d->later) < 0)
    {
      d->later = NULL;
    }
}

/* The layer is gone, or the program ends: nothing of before goes on */

static void cairn_over(FAR struct cairn_s *d)
{
  if (d->later != NULL)
    {
      pnut_timer_cancel(d->module.loop, d->later);
      d->later = NULL;
    }

  d->runs   = false;              /* And the radio closed, texts dropped */
  d->own    = false;
  d->making = 0;
  pnut_wipe(d->key, sizeof(d->key));
  pnut_wipe(d->made, sizeof(d->made));
}

/* Nobody knows what the layer has: all of it anew, on another connection */

static void cairn_anew(FAR struct cairn_s *d)
{
  if (d->open)
    {
      d->open = false;
      pnut_mesh_provider_disconnect(&d->layer);
    }

  cairn_over(d);
  cairn_later(d, 1);
}

static void on_told(FAR struct pnut_mesh_provider_client_s *client,
                    int status, FAR const pnut_mesh_provider_reply_t *out,
                    FAR const pnut_error_t *err, FAR void *arg)
{
  if (status != PNUT_STATUS_OK && pnut_client_connected(client->client))
    {
      cairn_anew(arg);
    }
}

/* What became of an order.  A real one keeps those that wait, and tells one
 * at a time: a client has 8 calls under way at most.
 */

static void cairn_report(FAR struct cairn_s *d, uint32_t order, int result,
                         int reason)
{
  pnut_mesh_provider_report_request_t in;

  memset(&in, 0, sizeof(in));
  in.order  = order;
  in.result = result;
  in.reason = reason;
  if (pnut_mesh_provider_report(&d->layer, &in, 0, on_told, d) < 0)
    {
      cairn_anew(d);
    }
}

/* The owner's node, made of the key.  What others know of it is a hash
 * here; on a real mesh, a public key.
 */

static void cairn_own_node(FAR struct cairn_s *d)
{
  pnut_mesh_provider_own_node_request_t in;
  uint8_t hash[PNUT_SHA256_BYTES];
  int i;

  memset(&in, 0, sizeof(in));
  pnut_sha256(d->key, sizeof(d->key), hash);
  for (i = 0; i < 8; i++)
    {
      snprintf(&in.id[2 * i], 3, "%02x", hash[i]);
    }

  snprintf(in.node, sizeof(in.node), "%.4s", in.id);
  snprintf(in.name, sizeof(in.name), "Cairn %.4s", in.id);
  if (pnut_mesh_provider_own_node(&d->layer, &in, 0, on_told, d) < 0)
    {
      cairn_anew(d);
    }
}

/* The new identity is on flash: only now it is used */

static void on_kept(FAR struct pnut_mesh_provider_client_s *client,
                    int status, FAR const pnut_mesh_provider_reply_t *out,
                    FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct cairn_s *d = arg;
  uint32_t order = d->making;

  if (status == PNUT_STATUS_TIMEOUT)
    {
      cairn_anew(d);              /* The old one, or the new?  Start says */
      return;
    }

  d->making = 0;
  if (status == PNUT_STATUS_OK)
    {
      memcpy(d->key, d->made, sizeof(d->key));
      d->own = true;              /* And every text of the old one dropped */
      cairn_own_node(d);
    }

  pnut_wipe(d->made, sizeof(d->made));
  if (d->open)
    {
      cairn_report(d, order,
                   status == PNUT_STATUS_OK ? CAIRN_DONE : CAIRN_FAILED,
                   status == PNUT_STATUS_OK ? CAIRN_WHY(NONE) :
                                              CAIRN_WHY(KEPT_NOT));
    }
}

static void cairn_make(FAR struct cairn_s *d, uint32_t order)
{
  pnut_mesh_provider_keys_request_t in;
  int ret;

  if (pnut_random(d->made, sizeof(d->made)) < 0)
    {
      cairn_report(d, order, CAIRN_FAILED, CAIRN_WHY(NO_RANDOM));
      return;
    }

  d->making = order;
  memset(&in, 0, sizeof(in));
  in.order    = order;
  in.key.size = sizeof(d->made);
  memcpy(in.key.bytes, d->made, sizeof(d->made));
  ret = pnut_mesh_provider_keys(&d->layer, &in, CAIRN_FLASH, on_kept, d);
  pnut_wipe(&in, sizeof(in));
  if (ret < 0)
    {
      cairn_anew(d);
    }
}

static void on_order(FAR struct pnut_mesh_provider_client_s *client,
                     int status, FAR const pnut_mesh_provider_order_t *item,
                     FAR void *arg)
{
  FAR struct cairn_s *d = arg;

  if (item == NULL)
    {
      if (pnut_client_connected(client->client))
        {
          cairn_anew(d);          /* The layer ended them */
        }

      return;
    }

  /* Taken in: the next may come, before this one is done */

  pnut_mesh_provider_orders_credit(client, d->orders, 1);
  switch (item->which_kind)
    {
      case PNUT_MESH_PROVIDER_ORDER_RUN_TAG:
        d->runs = true;           /* Radio's Open goes here */
        pnut_log(&d->module, PNUT_LOG_INFO, "Runs");
        break;

      case PNUT_MESH_PROVIDER_ORDER_STOP_TAG:
        d->runs = false;          /* The stream that Open gave cancelled */
        pnut_log(&d->module, PNUT_LOG_INFO, "Stopped");
        break;

      case PNUT_MESH_PROVIDER_ORDER_TEXT_TAG:
        /* Radio's Send, and the report as that is answered */

        cairn_report(d, item->kind.text.order,
                     d->runs ? CAIRN_SENT : CAIRN_FAILED,
                     d->runs ? CAIRN_WHY(NONE) : CAIRN_WHY(NOT_ALLOWED));
        break;

      case PNUT_MESH_PROVIDER_ORDER_ADVERTISE_TAG:
        cairn_report(d, item->kind.advertise.order,
                     d->runs ? CAIRN_DONE : CAIRN_FAILED,
                     d->runs ? CAIRN_WHY(NONE) : CAIRN_WHY(NOT_ALLOWED));
        break;

      case PNUT_MESH_PROVIDER_ORDER_MAKE_KEYS_TAG:
        cairn_make(d, item->kind.make_keys.order);
        break;

      case PNUT_MESH_PROVIDER_ORDER_ADD_CHANNEL_TAG:
        /* It has none, as it said, and has to answer all the same */

        cairn_report(d, item->kind.add_channel.order, CAIRN_FAILED,
                     CAIRN_WHY(BAD_CHANNEL));
        break;

      case PNUT_MESH_PROVIDER_ORDER_REMOVE_CHANNEL_TAG:
        cairn_report(d, item->kind.remove_channel.order, CAIRN_FAILED,
                     CAIRN_WHY(BAD_CHANNEL));
        break;

      default:
        break;                    /* give_up, stored, nodes_changed: it sends
                                   * no receipt and no second try, and keeps
                                   * no nodes */
    }
}

static void on_orders(FAR struct pnut_mesh_provider_client_s *client,
                      int status, FAR const pnut_error_t *err, FAR void *arg)
{
  if (status != PNUT_STATUS_OK && pnut_client_connected(client->client))
    {
      cairn_anew(arg);
    }
}

static void on_start(FAR struct pnut_mesh_provider_client_s *client,
                     int status, FAR const pnut_mesh_provider_start_t *out,
                     FAR const pnut_error_t *err, FAR void *arg)
{
  static const pnut_mesh_provider_orders_request_t orders;

  FAR struct cairn_s *d = arg;

  if (status != PNUT_STATUS_OK)
    {
      if (!pnut_client_connected(client->client))
        {
          return;                 /* on_layer() comes, and Attach again */
        }

      if (err != NULL && err->wait_s > 0)
        {
          cairn_later(d, err->wait_s);      /* NOT_YET */
          return;
        }

      pnut_log(&d->module, PNUT_LOG_ERROR, "Refused by the layer: %s",
               err != NULL ? err->text : "no answer");
      cairn_later(d, 60);
      return;
    }

  if (out->identity.size == sizeof(d->key))
    {
      memcpy(d->key, out->identity.bytes, sizeof(d->key));
      d->own = true;
      cairn_own_node(d);          /* KnownChannels and KnownNodes go here */
    }

  if (d->open &&
      pnut_mesh_provider_orders(&d->layer, &orders, 4, 0, on_orders,
                                on_order, d, &d->orders) < 0)
    {
      cairn_anew(d);
    }
}

static void cairn_attach(FAR struct cairn_s *d)
{
  pnut_mesh_provider_attach_request_t in;

  memset(&in, 0, sizeof(in));
  strlcpy(in.id, CAIRN_ID, sizeof(in.id));
  strlcpy(in.network, "Cairn", sizeof(in.network));
  strlcpy(in.tag, "CN", sizeof(in.tag));
  in.has_direct = true;           /* To a node only: it has no channels */
  in.direct.max = 100;
  in.texts      = 1;
  if (pnut_client_connected(d->layer.client) &&
      pnut_mesh_provider_attach(&d->layer, &in, 0, on_start, d) < 0)
    {
      cairn_later(d, 1);
    }
}

static void on_layer(FAR struct pnut_mesh_provider_client_s *client,
                     bool connected, FAR void *arg)
{
  if (connected)
    {
      cairn_attach(arg);
    }
  else
    {
      cairn_over(arg);
    }
}

static void cairn_connect(FAR struct cairn_s *d)
{
  d->open = pnut_mesh_provider_connect(d->module.loop, "mesh-provider",
                                       on_layer, d, &d->layer) >= 0;
  if (!d->open)
    {
      cairn_later(d, 60);
    }
}

static int cairn_start(FAR struct pnut_module_s *module,
                       FAR struct pnut_loop_s *loop)
{
  cairn_connect((FAR struct cairn_s *)module);
  pnut_module_ready(module);      /* At once, whatever is missing */
  return OK;
}

static void cairn_stop(FAR struct pnut_module_s *module,
                       FAR struct pnut_loop_s *loop)
{
  FAR struct cairn_s *d = (FAR struct cairn_s *)module;

  if (d->open)
    {
      d->open = false;
      pnut_mesh_provider_disconnect(&d->layer);
    }

  cairn_over(d);
}
```

What is easy to get wrong:

- **`on_later()` does one of two things:** Attach again on the connection that
  is there, or connect anew. There is one timer for both, and it goes with the
  connection: else a second Attach would end the Orders of the first.
- **A report after `on_kept()` may find no connection:** `OwnNode` in between
  may have ended it. So it looks at `open` first.
- **A lost connection comes twice,** as the end of each call under way and as
  `on_layer()`. The handlers leave it to the second. Only `on_kept()` does not:
  its report fails, so it closes the client and begins anew itself.
- **The client's struct is big,** about 5 KB: it has room for the largest
  request and the largest answer. Keep it on the heap, never on a stack.

## Testing

- **In a unit test:** `tests/unit/test_mesh_link.c` has providers of its own
  over the layer's real socket, with every refusal. `tests/unit/test_mesh.c`
  runs them against the layer whole. A new provider's tests can start from
  `tests/unit/test_meshcore.c`, which plays the layer and Radio.
- **What it hears and sends:** `tests/unit/mc_bench.c` puts MeshCore's
  provider on the real Radio and the
  [simulated air](radio.md#the-simulated-radio), on a clock that the test
  moves.
- **Broken packets:** give it a hundred thousand
  ([Testing](../testing/index.md#test-vectors-and-broken-packets)). It reads
  what strangers send.
- **Two whole simulators:**
  [`tools/sim-mesh-test.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/sim-mesh-test.py)
  is the one to copy.
