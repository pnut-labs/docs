# Messages

Messages, in the data program, is the device's one store of text messages:
SMS, a mesh's, and those of any other network
([RFC 0029](https://github.com/pnut-labs/design/blob/master/rfcs/0029-messages.md)).
A **transport** carries them: a program that hands Messages what it received,
and takes what is to be sent. Telephony has `sms`; [the mesh layer](mesh.md)
has one for each LoRa mesh, such as MeshCore's `org.pnut.mesh.mc`.

This page is for whoever writes a transport, or a program that reads or
sends messages. The app the owner sees is [Messages](../apps/messages.md).

Interface: [Messages](../interfaces/messages.md), with every field and its
limit.

| Part | Code |
|---|---|
| The service, module `messages` | [`src/data/messages.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/data/messages.c) |
| The files and their index | [`src/data/store.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/data/store.c) |
| The transport `sms` | [`src/telephony/transport.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/telephony/transport.c) ([Telephony](telephony.md)) |
| The meshes' transports | [`src/mesh/mesh_carry.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/mesh/mesh_carry.c) ([The mesh layer](mesh.md#what-messages-is-told)) |
| An SMS's length, for any program | [`pnut/sms.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/sms.h) |
| The shell | `messages` ([`src/commands/messages.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/messages.c)) |

## What it keeps

**A conversation** is one transport and one peer: a phone number, a node's
id, a channel's id, up to 64 bytes. Its transport says what it is: with a
peer, or a **group** (a channel); its title, if it has one; whether it is
public.

**A message** is text of up to **1530 bytes** of UTF-8, with its times, its
sender in a group, and, for one that came over a mesh, its hops and its
signal. It has a [status](../interfaces/messages.md#messagesmessage-status).
One that goes out is `QUEUED` until its transport takes it, and `SENDING`
while its transport has it; then its transport says what became of it. Two are
easy to misread:

- **`DELIVERED`** says no more than its receipt. `REPEATED` means that another
  node passed the message on, which does not prove that anyone read it. Only
  `ACKNOWLEDGED` is the other side's own.
- **`UNCONFIRMED`:** its transport had it, and went before saying what became
  of it. The message may have gone out.

**Messages never sends by itself.** A message that failed stays failed. No
message goes again, or over another transport, unless it is asked for:
`SendAgain`, or a new `Send`.

!!! info "Why not try again"
    Sending costs the owner something: an SMS money, a mesh its hour's share
    of time on the air. So nothing goes twice, or another way, unless the
    owner asks.

!!! warning "SendAgain is for a person's own key"
    Messages cannot tell whose key it was: the program that asks sees to it.
    An app asks only on an event the system UI marks `by_hand`
    ([Keys from the shell](../system-ui/input.md#keys-from-the-shell)). No
    app asks yet; the shell's `messages again` does.

## Being a transport

### 1. The permission

The program's line in `etc/pnut/programs` names the transport it carries:

```text
org.example.echo    org.example.echo +messages.carry.org.example.echo
```

A transport's name is `sms`, the id of a mesh's provider, or the app's own
id. Only a program with that line can register it: not a mesh's provider,
which gives its messages to the mesh layer, and no command of a developer's
shell.

### 2. Register, at every connection

`RegisterTransport` describes the transport
([MessagesTransport](../interfaces/messages.md#messagestransport)): what it is
called, the kinds of text it has, each with [its limit](#the-limit), and how it
is now (below).

- **Needed:** a name, a label, and at least one kind of text, to a peer or into
  a group. A message of a kind left out is refused.
- **A unit or a receipt** this Messages does not know is refused (`INVALID`):
  it is not taken for bytes, or for none.
- **`clean`** set: your network cannot carry any text as it is, so only
  [clean ones](#clean-texts) are to come. Left out, as by SMS, any text comes.
- **At every connection:** Messages' program may start again, and a
  registration goes with its connection.
- **Again on the same connection,** the transport is described anew: for a
  limit that changed.
- **Several transports** may share a connection. Each request after that
  names its own (`transport`); it may stay empty while there is only one.
- **Eight** are registered at once. A ninth takes the place of one whose
  program is gone, or is answered *Busy*.

### 3. Say how it is

`SetState`, whenever it changes:

| State | A message sent to it | What was queued |
|---|---|---|
| `READY`, with its Take open | goes at once, if there is credit and nothing older waits; else it is queued | goes, the oldest first |
| `WAITING` | is queued | stays, whatever the credit |
| `QUIET`, with a reason | is stored as failed with that reason, and `Send`'s answer says so | fails, all of it, with that reason |

A transport that says `READY` and has no Take open is told to others as
waiting, as when its program is not running. A quiet one stays quiet when
its program goes.

!!! info "Why two ways of not sending"
    Without the network an SMS waits: the network comes back by itself. A
    mesh is quiet because LoRa is off, or another program has the radio, and
    that ends only when the owner changes it. So its message fails now, with
    the reason, and the owner can send it another way.

!!! warning "Trap: quiet for a moment"
    Going quiet fails everything queued, though the transport is ready again
    a moment later. A program that does not know yet whether it may send, as
    at its start, registers as `WAITING`.

### 4. Hand over what comes in

`Deliver` takes the peer, the text, and what is known of it: the sender in a
group, when it was sent (seconds since 1970), hops, signal.

- **It is answered once the message is on flash.** Only then let go of it,
  or send the network's own receipt.
- **The key** names the message on its network, and is needed. A key the
  conversation has already is not stored again: the answer is OK, with
  `again`. So after a timeout, or a restart, deliver the same message with
  the same key.
- **Each delivery says what the conversation is:** `group` and `public` as
  they are now. An empty `title` leaves the one it has, and then `public` can
  be set, not taken back: whoever lost a channel's title may have lost that
  mark too.
- **One at a time.** Eight jobs wait for the store, the system UI's among
  them; one more is *Busy*.
- **Refused `FULL`,** the message is still the transport's: SMS leaves it in
  the modem, and delivers it later.

!!! warning "Trap: a delivery that forgets `group`"
    A conversation is found by its transport and its peer, not by its kind.
    A channel's message delivered without `group` turns the channel into a
    conversation with a peer: it is notified, and its texts are limited, as
    one. For the same reason a channel's peer must be an id no node can
    have.

!!! warning "Trap: a peer is not for secrets"
    The peer is kept as it is, and shown. For a channel, never give the
    channel's key.

### 5. Take what is to be sent

`Take` opens a [stream](../architecture/ipc.md#streams-and-credit). For each
credit given, one message comes, the oldest first; each is on flash as
`SENDING` before it is handed over, so a reset does not hand it over twice.

`Report` then says what became of it: `SENT`; `DELIVERED`, with its receipt;
or `FAILED`, with a reason. The reason is words for the owner, as SMS's are,
or a short code:

| Code | Means |
|---|---|
| `no-answer` | no receipt after its tries |
| `radio-busy` | the channel was busy at each of its tries: nothing went out |
| `air-time` | the hour's time on the air is used up |
| `switched <name>` | the mesh or program of that name has the radio |
| `off` | LoRa is off |
| `airplane`, `no-region` | airplane mode; no region confirmed |
| `no-identity`, `keys-lost`, `keys-newer` | the owner has no identity on that mesh yet; it cannot be read; a newer pnut-os wrote it |
| `not-sent` | it could not go for another cause, which the log says |
| `too-long`, `unsupported`, `bad-text`, `transport removed`, and the words "the message cannot be read" | Messages' own |

The system UI does not word the codes yet: it shows none of them.

**Reports come late, and out of order.** Messages keeps the best it knows:

- A message **delivered** stays delivered. `SENT` or `FAILED` told after that
  is answered OK, and changes nothing.
- **A receipt that comes after the failure** still counts: `DELIVERED`, or
  `SENT`, told of a failed message replaces that. "Couldn't send" is taken back,
  unless another message of the conversation is failed. How late is the
  transport's to say: the mesh layer takes a receipt for 10 minutes.
- `FAILED` for a message that was sent again since, and still waits, is
  answered OK too, and changes nothing.
- A message deleted since is *Not found*: drop it.

**A connection that goes** leaves what was taken `UNCONFIRMED`. A report after
the next registration still says what became of it.

!!! warning "Trap: a message handed over twice"
    A message may come again while the transport still works on it: its
    connection went, and the owner sent it again. Give up the older try, and
    report the new one alone. A report names a message, not a try.

### 6. Describe groups

`Describe` says what a peer is, a group or not, its title and `public`, when no
message says so. **Describe each group at each registration, and as its name
changes.** Nothing else is needed:

- **A peer that nobody wrote to yet** may be described too. Messages remembers
  it, and its conversation is a group, titled and public from its first message
  on, whoever writes that: the owner too, while the transport is quiet or its
  program is not running.
- **What you described wins.** `Send` need not say `group` for such a peer, and
  one that you said is a person stays one.
- **Where nothing changed, nothing is written.** A phone that went back to an
  older firmware for a while may have lost it
  ([Going back](#going-back-to-an-older-firmware)).
- **An empty title** takes the title away here. A peer described as nothing (no
  group, no title, not public) is forgotten.

Peers without a conversation are remembered **in memory alone**, as long as the
transport is registered, also while its program is gone. They go with
`RemoveTransport`, and as Messages' program starts again, after which every
transport registers and describes anyway.

There is room for **128**, all transports' together. Past that, the transport
that has the most loses the one it described longest ago: with two that
describe, each is sure of 64. One that was lost shows its peer in place of a
name, until it is described again.

A conversation that is **deleted** is remembered the same way, where it had a
title or was public: begun again, it has its name.

!!! info "Why not only as a message comes"
    The first text into a channel is often the owner's, and the mesh may be off
    then. Its conversation would have the channel's id for a name, and be a
    person's, not a group's.

### 7. Remove it

`RemoveTransport` is for a transport that is gone for good, its app removed;
not for a program that stops. What is queued fails with `transport removed`.
Its conversations stay, to be read and deleted, until a transport of its name
registers again.

It is answered once all of that is on flash: a write for each conversation
and each queued message. Give the call a minute, not the 5 s a call has by
default. Without an answer it may be done in part: register, and remove it
again.

## An example

A made-up transport, whole. Its network has one user, and gives back each
message a second after it was sent. It shows the five parts of the work:
register, state, take, report, deliver.

One function, `echo_next()`, decides what is next. One call is out at a time;
one that fails is tried again after 2 s.

```c
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#include <pnut/log.h>
#include <pnut/module.h>
#include <pnut/msg.h>
#include <pnut/timer.h>

#include "pnut/messages.pnut.h"

#define ECHO_NAME   "org.example.echo"
#define ECHO_AGAIN  2000          /* ms before a call that failed, again */

/* What is next for the message in out */

enum echo_step_e
{
  ECHO_IDLE = 0,                  /* None: a credit lets the next come */
  ECHO_SENT,                      /* On its way: how it went, to Messages */
  ECHO_HEARD                      /* The network gave it back: delivered */
};

struct echo_s
{
  struct pnut_module_s module;    /* First: its handlers cast it back */
  struct pnut_messages_client_s messages;
  FAR struct pnut_timer_s *timer; /* Something waits, or NULL */
  FAR struct pnut_timer_s *search;      /* For the network, or NULL */
  bool registered;                /* On this connection */
  bool up;                        /* The network is there */
  bool told;                      /* As Messages knows it */
  bool busy;                      /* A call is out: one at a time */
  uint8_t step;
  uint16_t take;                  /* The stream of what is to be sent */
  pnut_messages_queued_t out;
  pnut_messages_deliver_request_t in;   /* 2 KB: not on the stack */
};

static void echo_next(FAR struct echo_s *d);

static void on_timer(FAR struct pnut_loop_s *loop,
                     FAR struct pnut_timer_s *timer, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  d->timer = NULL;
  echo_next(d);
}

static void echo_later(FAR struct echo_s *d, uint32_t ms)
{
  int ret;

  if (d->timer != NULL)
    {
      return;     /* One waits already: echo_next() sees to both */
    }

  ret = pnut_timer_start(d->module.loop, ms, 0, on_timer, d, &d->timer);
  if (ret < 0)
    {
      pnut_log(&d->module, PNUT_LOG_ERROR, "No timer: %d", ret);
    }
}

/* What Messages takes from us: a message over the made-up network, and the
 * made-up network gives it back, a second later
 */

static void on_taken(FAR struct pnut_messages_client_s *client, int status,
                     FAR const pnut_messages_queued_t *item, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  if (item == NULL)
    {
      return;     /* Over: a newer Take, or the connection went */
    }

  d->out  = *item;
  d->step = ECHO_SENT;
  echo_later(d, 1000);
}

static void on_taking(FAR struct pnut_messages_client_s *client, int status,
                      FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  d->busy       = false;
  d->registered = status == PNUT_STATUS_OK;
  if (!d->registered)
    {
      echo_later(d, ECHO_AGAIN);
      return;
    }

  echo_next(d);
}

/* Registered: its messages taken, one at a time.  None while the one before
 * the connection went is still to be told of.
 */

static void on_registered(FAR struct pnut_messages_client_s *client,
                          int status, FAR const pnut_messages_reply_t *out,
                          FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct echo_s *d = arg;
  pnut_messages_take_request_t req;

  d->busy = false;
  if (status == PNUT_STATUS_DENIED)
    {
      pnut_log(&d->module, PNUT_LOG_ERROR, "No permission to carry %s",
               ECHO_NAME);
      return;
    }

  memset(&req, 0, sizeof(req));
  if (status != PNUT_STATUS_OK ||
      pnut_messages_take(&d->messages, &req, d->step == ECHO_IDLE ? 1 : 0,
                         0, on_taking, on_taken, d, &d->take) < 0)
    {
      echo_later(d, ECHO_AGAIN);  /* Messages is starting, or busy */
      return;
    }

  d->busy = true;
}

static int echo_register(FAR struct echo_s *d)
{
  pnut_messages_register_request_t req;
  FAR pnut_messages_transport_t *t = &req.transport;

  memset(&req, 0, sizeof(req));
  req.has_transport = true;
  strlcpy(t->name, ECHO_NAME, sizeof(t->name));
  strlcpy(t->label, "Echo", sizeof(t->label));
  strlcpy(t->tag, "EC", sizeof(t->tag));
  t->has_direct     = true;       /* To a peer only: it has no groups */
  t->direct.max     = 160;
  t->direct.unit    = PNUT_MESSAGES_TEXTS_UNIT_BYTES;
  t->direct.receipt = PNUT_MESSAGES_MESSAGE_RECEIPT_ACKNOWLEDGED;
  t->state = d->up ? PNUT_MESSAGES_TRANSPORT_STATE_READY :
                     PNUT_MESSAGES_TRANSPORT_STATE_WAITING;
  d->told  = d->up;
  return pnut_messages_register_transport(&d->messages, &req, 0,
                                          on_registered, d);
}

static void on_told(FAR struct pnut_messages_client_s *client, int status,
                    FAR const pnut_messages_reply_t *out,
                    FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  d->busy = false;
  if (status != PNUT_STATUS_OK)
    {
      d->registered = false;      /* Not known what Messages has: anew */
      echo_later(d, ECHO_AGAIN);
      return;
    }

  echo_next(d);
}

static int echo_tell(FAR struct echo_s *d)
{
  pnut_messages_state_request_t req;

  memset(&req, 0, sizeof(req));
  req.state = d->up ? PNUT_MESSAGES_TRANSPORT_STATE_READY :
                      PNUT_MESSAGES_TRANSPORT_STATE_WAITING;
  d->told   = d->up;
  return pnut_messages_set_state(&d->messages, &req, 0, on_told, d);
}

/* How it went: the other side has it */

static void on_reported(FAR struct pnut_messages_client_s *client,
                        int status, FAR const pnut_messages_reply_t *out,
                        FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  d->busy = false;
  if (status != PNUT_STATUS_OK && status != PNUT_STATUS_NOTFOUND)
    {
      echo_later(d, ECHO_AGAIN);  /* The same report again is safe */
      return;
    }

  d->step = ECHO_HEARD;           /* Not found: deleted since */
  echo_next(d);
}

static int echo_report(FAR struct echo_s *d)
{
  pnut_messages_report_request_t req;

  memset(&req, 0, sizeof(req));
  req.conversation = d->out.conversation;
  req.message      = d->out.message;
  req.status       = PNUT_MESSAGES_MESSAGE_STATUS_DELIVERED;
  req.receipt      = PNUT_MESSAGES_MESSAGE_RECEIPT_ACKNOWLEDGED;
  return pnut_messages_report(&d->messages, &req, 0, on_reported, d);
}

/* A message received */

static void on_delivered(FAR struct pnut_messages_client_s *client,
                         int status, FAR const pnut_messages_delivered_t *out,
                         FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  d->busy = false;
  if (status != PNUT_STATUS_OK)
    {
      echo_later(d, ECHO_AGAIN);  /* Kept here: its key makes it safe */
      return;
    }

  /* On flash: now a network's own receipt would go out.  Then the next. */

  d->step = ECHO_IDLE;
  if (pnut_messages_take_credit(client, d->take, 1) < 0)
    {
      d->registered = false;
      echo_later(d, ECHO_AGAIN);
    }
}

static int echo_deliver(FAR struct echo_s *d)
{
  FAR pnut_messages_deliver_request_t *in = &d->in;

  memset(in, 0, sizeof(*in));
  strlcpy(in->peer, d->out.peer, sizeof(in->peer));
  strlcpy(in->text, d->out.text, sizeof(in->text));
  snprintf(in->key, sizeof(in->key), "echo-%" PRIu64, d->out.message);
  return pnut_messages_deliver(&d->messages, in, 0, on_delivered, d);
}

/* What is next, once no call is out and nothing waits */

static void echo_next(FAR struct echo_s *d)
{
  int ret;

  if (d->busy || d->timer != NULL ||
      !pnut_client_connected(d->messages.client))
    {
      return;
    }

  if (!d->registered)
    {
      ret = echo_register(d);
    }
  else if (d->told != d->up)
    {
      ret = echo_tell(d);
    }
  else if (d->step == ECHO_SENT)
    {
      ret = echo_report(d);
    }
  else if (d->step == ECHO_HEARD)
    {
      ret = echo_deliver(d);
    }
  else
    {
      return;
    }

  if (ret < 0)
    {
      d->registered = false;
      echo_later(d, ECHO_AGAIN);
      return;
    }

  d->busy = true;
}

/* The made-up network, found 5 s after the start */

static void on_network(FAR struct pnut_loop_s *loop,
                       FAR struct pnut_timer_s *timer, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  d->search = NULL;
  d->up     = true;
  echo_next(d);
}

static void on_messages(FAR struct pnut_messages_client_s *client,
                        bool connected, FAR void *arg)
{
  FAR struct echo_s *d = arg;

  d->registered = false;          /* A connection's own */
  if (connected)
    {
      echo_next(d);
    }
}

static int echo_start(FAR struct pnut_module_s *module,
                      FAR struct pnut_loop_s *loop)
{
  FAR struct echo_s *d = (FAR struct echo_s *)module;
  int ret;

  ret = pnut_messages_connect(loop, "messages", on_messages, d,
                              &d->messages);
  if (ret < 0)
    {
      return ret;
    }

  ret = pnut_timer_start(loop, 5000, 0, on_network, d, &d->search);
  if (ret < 0)
    {
      pnut_messages_disconnect(&d->messages);
      return ret;
    }

  pnut_module_ready(module);
  return OK;
}

/* A module undoes what it set up: its timers, then its connection */

static void echo_stop(FAR struct pnut_module_s *module,
                      FAR struct pnut_loop_s *loop)
{
  FAR struct echo_s *d = (FAR struct echo_s *)module;

  pnut_timer_cancel(loop, d->timer);
  pnut_timer_cancel(loop, d->search);
  d->timer  = NULL;
  d->search = NULL;
  pnut_messages_disconnect(&d->messages);
}
```

The parts that are easy to get wrong:

- **It registers as `WAITING`,** as it has not found its network yet. What
  the owner sends meanwhile is queued, and goes once `SetState` says `READY`.
- **The step outlives the connection.** Should Messages' program start again
  while a message is on its way, the module registers and takes again, with
  no credit, and then reports the message: it is delivered, not
  `UNCONFIRMED`.
- **Only a credit asks for the next message,** and it is given once the last
  one's echo is delivered.
- **The key** is made from the message's id, so the same message delivered
  again after a timeout is stored once.
- **A network without receipts** reports `SENT` and stops there.

### Trying it

The simulator runs it ([Building](../getting-started/building.md)). As a
program of its own it needs what any program has: a `main()` that runs the
module on a loop
([`src/radios/main.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/radios/main.c)
is a short one), its option in `configs/sim/fragment.config`, a `service`
block in `etc/init.d/pnut.rc`, and the line of `etc/pnut/programs` above. Its
`name` is `echo`, its `start` and `stop` the last two functions. Then, in the
simulator's shell, the log lines left out:

```text
nsh> messages transports
org.example.echo  Echo, EC: waiting
  to a peer: up to 160 bytes
nsh> messages send org.example.echo rowan Is the hut open?
Now queued: message 1 in conversation 1, stored in 0 ms
nsh> messages show 1
1    out queued
  Is the hut open?
```

And five seconds after the start:

```text
nsh> messages transports
org.example.echo  Echo, EC: ready
  to a peer: up to 160 bytes
nsh> messages show 1
2    in  unread
  Is the hut open?
1    out delivered (acknowledged)
  Is the hut open?
```

## What is refused

The code is `pnut.MessagesError`'s, in the error's detail
([IPC](../architecture/ipc.md#messages)).

| Status, code | When | Do |
|---|---|---|
| *Denied*, `DENIED` | no permission for this, or for this transport | nothing: it does not change while you run |
| *Unavailable*, `DENIED` | who calls cannot be told now | ask again in a moment |
| *Busy*, none | too many wait, or eight transports are registered | ask again in a moment |
| *Denied*, `UNREGISTERED` | a transport's request on a connection that has not registered it | register |
| *Busy*, `UNREGISTERED` | the transport is being removed | wait for `RemoveTransport`'s answer |
| *Unavailable*, none | `RemoveTransport`, when the transport registered again before it was done | nothing: it is registered. To remove it, ask again |
| *Invalid*, `INVALID` | something needed is missing, a peer in `Describe` among them; a kind of conversation the transport has not; `SendAgain` for a message that neither failed nor is `UNCONFIRMED`; no transport named on a connection that carries several | change the request |
| *Invalid*, `TOO_LONG` | the text is over the limit | shorten it |
| *Invalid*, `BAD_TEXT` | a character is broken, or one that nobody sees, and the transport takes only [clean texts](#clean-texts) | take it out |
| *Denied*, `READ_ONLY` | sent to a transport that was removed | nothing |
| *Unavailable*, `FULL` | the store has no room | a transport keeps the message, and delivers it later |
| *Not found*, `NOT_FOUND` | no such conversation or message, or not one you may see | drop it |
| *Internal*, `STORE` | the flash failed, or the store cannot be read | ask again later |

## Sending from an app

1. The app's line in `etc/pnut/programs` has `+messages.send.<transport>`.
2. `Transports` says which there are, how each is, its limits, and whether it
   takes only clean texts (`clean`). Any program may ask. Read it again when the
   topic says `states`.
3. `Send` gives the transport, the peer, the text, and `group` for the first
   message into a group. A conversation that is there already is what it is, and
   one to come what its transport [described](#6-describe-groups), whatever
   `Send` says.
4. The answer comes once the message is stored, and does not wait for the
   network. Its `status` is `QUEUED`, `SENDING`, or `FAILED` with the
   `reason`.

A transport nobody registered yet is waited for: the message is queued.

### The limit

`max` counts what `unit` says: `BYTES`, the text's UTF-8, or `SMS_PARTS`. 0
means only Messages' own 1530 bytes, which are the most in any case. A longer
text is refused, `TOO_LONG`, and not stored.

A message queued before its transport was there to say its limits is checked
as it would go: it fails with `too-long`, with `bad-text`, or with `unsupported`
for a group where the transport has none.

`pnut_sms_count()` counts a text as SMS, for a counter under a field:

```c
#include <inttypes.h>
#include <stdio.h>

#include <pnut/sms.h>

static void counter(FAR const char *text, FAR char *out, size_t size)
{
  struct pnut_sms_count_s count;

  pnut_sms_count(text, &count);   /* "54/160": one part, count.parts is 1 */
  snprintf(out, size, "%" PRIu32 "/%" PRIu32, count.used, count.limit);
}
```

A text with only GSM's characters has 160 in one part, and 153 in each of
several. One letter outside them, a Polish or a Cyrillic one, and the whole
text counts 70, or 67.

### Clean texts

SMS takes any text. A mesh does not: its nodes would show a broken character as
something else, or drop the whole text. Its transport says so as it registers
(`clean`). `Send` then refuses a text that is not clean, `BAD_TEXT`, and stores
nothing, so whoever wrote it sees that at once. A clean text is

- valid UTF-8,
- with no character under U+0020 but the new line, so **without a tab**,
- and none of U+007F to U+009F.

Characters above those that nobody sees either, such as a zero width space, are
taken.

- **Look before you send,** by the `clean` of `Transports`, or say what the
  refusal says: "Not sent" alone does not tell the owner why, as the character
  may not show. The Messages app says "Not sent: character not allowed".
- **One queued before its transport registered,** and one from before this rule
  that is sent again, are checked as they would go. `Send` and `SendAgain` have
  answered OK by then, and the message fails a moment later, `bad-text`.
- **Texts that come in** are not held to it: they are put right by whoever
  delivers them.

## Who may do what

| Caller | May |
|---|---|
| the system UI, the Messages app, a developer's shell | everything, but be a transport |
| a transport's program, once it registered | read, mark read, delete, send and send again in its own transports' conversations; another's is *Not found* |
| a program with `messages.read` | list and read every conversation, SMS among them |
| a program with `messages.send.<transport>` | send over that transport |
| a program with `messages.carry.<transport>` | be that transport |
| any program | `Transports`, and the topic |

Messages asks Service states' Who
([Service states](service-states.md#the-methods)). A transport's own requests
(`Deliver`, `Take`, `Report`, `SetState`…) are not asked about again: the
connection it registered on vouches for it.

## The topic

`messages` says that something changed: the conversation's id, how many
messages are unread in all, whether the store is full, and a number that goes
up with each message on the topic. Any program can read a topic, so it has no
peer, no title and no text.

It also has each transport's name, label, state and reason, so a reason
says nothing private. When only those changed, `states` is set, and a reader
need not read any conversation again. A message on it is about 1.4 KB.

## Groups

A group keeps its newest **300** messages (`STORE_GROUP_MAX`). The older ones
go, read or not.

Unread messages in a group are notified on a channel of their own, `groups`,
which starts Quiet; those from a peer on `new`
([Notifications](notifications.md#messages)).

!!! info "Why a most for groups alone"
    Without a limit of its own, a busy public channel would push the owner's
    SMS out of the store.

## The files

In `CONFIG_PNUT_MESSAGES_DIR`: `/var/lib/messages` on the T-Deck Max,
`/tmp/messages` by default (lost at a restart).

- **Each conversation is a log,** in files of up to 128 KB:
  `<conversation>-<number>.log`, both in hexadecimal. A record is added at
  the end for a message, a status, a mark of read, a deletion, and a change
  of what the conversation is. Each has its length and a CRC-32.
- **At start** every file is read, on a worker. Messages is ready once they
  are; requests wait. A file whose last record is cut short, or damaged, is
  cut back to the last whole one.
- **Everything is answered once it is on flash,** one job at a time.
- **The limit** is `CONFIG_PNUT_MESSAGES_LIMIT`, 1024 KB by default. Past it,
  the oldest messages that may go do so: those read, and those sent, delivered,
  failed or unconfirmed. Never an unread one, nor one that still has to go.
  With none left that may, the store is **full**: messages in and out are
  refused, `FULL`, and the owner is notified.
- **A store that cannot be read** answers `STORE` to every request that needs
  it, and is read again after 30 s, the wait doubling up to 8 minutes. From the
  fourth try on, a file that cannot be read is set aside as `<name>.bad`, and
  the rest works.

!!! warning "Trap: SQLite"
    Tried, measured, dropped: on littlefs a commit rewrote nearly the whole
    database (12 s at 232 KB). See [Storage layout](../architecture/storage.md).

### Going back to an older firmware

The firmware from before groups reads these files. What it does not know, it
passes over:

- it shows a peer or a sender of more than 32 bytes cut, and no titles, hops
  or receipts;
- what is sent to a mesh there stays queued, as no transport takes it. On the
  newer firmware again, it goes, or fails if the mesh is quiet;
- a file it writes anew, to make room, loses what it does not know. A channel
  then comes back as a conversation with a peer, until its transport describes
  it or delivers to it.

!!! warning "Trap: a record the older firmware cannot decode"
    It cuts a file at that record, and loses what follows. So whoever adds to
    the records follows the rule above `MessagesRecord` in
    [`messages.proto`](https://github.com/pnut-labs/pnut-os/blob/master/proto/pnut/messages.proto):
    a field never grows, a record is never longer than 1739 bytes
    (`STORE_RECORD_MAX`), and what is new goes into new fields and kinds.
    `test_store` reads what the store writes with the older records' own
    definitions, `tests/proto/pnut/test/messages1.proto`: never change that
    file.

## From the shell

`messages` lists the conversations; `messages transports` says how messages
can travel, and how each way is now; `messages show` gives a conversation's
messages with their status, hops, signal and receipt. `messages send` and
`messages again` say what became of the message: "Now queued", or "Now failed"
with the reason. `messages send -g` begins a conversation with a group that its
transport has not described. On a phone in use both really send. See
[The shell](../getting-started/shell.md#messages).

A text, a peer, a sender and a title are never logged, at any level.

## Testing

- `tests/unit/test_transports.c`: a program that plays a mesh, with two
  transports. Registering, the limits, clean texts, each state, a connection
  that goes, removal while the flash fails, and who may do what, by a programs'
  table of the test's own. A new transport's tests can start from it.
- `tests/unit/test_messages.c`: the service with SMS, its store and its
  notifications.
- `tests/unit/test_store.c`: the files: cut, damaged, full, rewritten, a
  group's oldest gone, and read as the older firmware reads them.
- `tests/unit/test_mesh_carry.c`: the mesh layer's transports against the real
  Messages, which is busy, fails to write, and starts again at every step.
- `tests/unit/test_messages_cmd.c`: the shell's command.
- `tests/unit/test_sms.c`: the count of an SMS, among them.
