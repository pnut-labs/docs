# The mesh layer

The mesh layer (the service `mesh`, in a program of its own, `pnut_mesh`)
stands between Messages and the programs that speak a LoRa mesh on the air,
its **providers**
([RFC 0039](https://github.com/pnut-labs/design/blob/master/rfcs/0039-mesh.md)).
It keeps what every mesh needs and no protocol owns: the nodes heard, the
channels, the owner's identities. There is one provider today,
[MeshCore](meshcore.md)'s.

This page is for whoever writes an app, or a page of the system UI, that
shows a mesh or changes it. To speak another mesh on the air, see
[Writing a mesh provider](mesh-provider.md).

Interface: [Mesh](../interfaces/mesh.md), with every field and its limit.
Code:
[`src/mesh/`](https://github.com/pnut-labs/pnut-os/tree/master/src/mesh).

| You want to | Use |
|---|---|
| send a text, or read one | [Messages](messages.md#sending-from-an-app), never this interface: a mesh is a transport there, named by its provider's id (`org.pnut.mesh.mc`) |
| see the nodes heard | `Nodes`, `Node` |
| see, join or leave a channel | `Channels`, `AddChannel`, `RemoveChannel` |
| see the owner's node, make its identity, tell others of it | `MyNode`, `NewIdentity`, `Advertise` |
| know whether a mesh is on | the topic [`mesh`](#the-topic) |
| choose the mesh | Radio's setting `radio.lora.app` ([Who gets the radio](radio.md#who-gets-the-radio)) |

Today only the developer's shell calls it, with the command
[`mesh`](../getting-started/shell.md#mesh). Its source,
[`src/commands/mesh.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/mesh.c),
makes every call.

## One mesh at a time

There is one LoRa radio, so one mesh is on: the one that `radio.lora.app`
names. The others' nodes, channels and identities stay, and can be read.

Each request names its mesh by the provider's id. An empty `mesh` means the
one that is on. `NewIdentity` alone must name it. The mesh that is on may be
another one than you think, and with `replace` the owner would lose the
identity of the wrong mesh.

A mesh is known once its program has run on this phone. After that it is
known at each start, before its program is there.

## Who may

| Permission | Calls | Programs that have it |
|---|---|---|
| `mesh.nodes` | Nodes, Node | the system UI, Messages, Phone, Weather |
| `mesh.manage` | the other six | the system UI, Messages |

So far none of these programs calls it: they have the permission for later.

The layer asks Service states who calls, by
[the programs' table](service-states.md#the-programs-table). A command typed
in the developer's shell has both. Any program may read the topic.

The service takes **6 connections** (`MESH_CONNS` in
[`mesh.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/mesh/mesh.h)),
2 at most from one program: enough for three programs that stay connected, each
with an old connection that was not seen to close yet. One more is closed at
once, and its client tries again later
([IPC](../architecture/ipc.md#connections)).

## The calls

| Call | Answers | Give it |
|---|---|---|
| `Nodes` | 16 nodes a page, the one heard last first; `after` is the `order` of the last row you have | 5 s, the library's own time |
| `Node` | one node, by its whole id | 5 s |
| `MyNode` | the owner's node, and whether it has an identity | 5 s |
| `Channels` | all of them, 32 at most, never their keys | 5 s |
| `AddChannel` | the channel, once its key is on flash | **30 s** |
| `RemoveChannel` | OK, once the channel and its key are gone | **30 s** |
| `Advertise` | OK, once the advert is on the air | **30 s** |
| `NewIdentity` | the owner's new node, once its key is on flash | **60 s** |

The first four are answered from memory. The others are work for the mesh's
own program, which must be running. The mesh need not be on, but for
`Advertise`.

### What is easy to misread

- **A name proves nothing.** It is what the node sent, and nobody checked it.
  `contact` says that the node is one of a contact's: whose, says Contacts'
  [Match](contacts.md#lora-nodes), by the whole id.
- **`hops` left out** means "not known". 0 means heard directly.
- **A node's `heard` 0** means never heard: a contact's node, or one that the
  owner only wrote to. Such nodes come last.
- **How many were heard:** the answer's `heard`, the same number as the topic's.
  Its `count` is the whole list, those never heard too: 3 heard and 2 contacts'
  not heard yet are a `count` of 5.
- **A channel without a name:** the layer lost its list and has only the key.
  Show its id. Joined again, it takes the name given then.
- **`MyNode`'s id** may be empty for a moment after a new identity.
- **A node heard while you read pages** moves to the top, so it may be on none
  of the later ones. The topic's `changes` moves then: read again.

### The nodes kept

**350** for each mesh (`CONFIG_PNUT_MESH_NODES`). The contacts' nodes are
among them from the start, heard or not. When the table is full, a new node
takes the place of another, in this order:

1. one that is no contact's and that the owner never wrote with, the one
   heard longest ago;
2. one the owner wrote with, the oldest text first;
3. a contact's: never.

A node that only told of itself can push out another 20 times in an hour, no
more. Else a stranger with made-up nodes would empty the table in minutes.

## Refusals

The code is `pnut.MeshError`'s, in the error's detail
([IPC](../architecture/ipc.md#messages)).

| Code | Means | Do |
|---|---|---|
| `NOT_YET` | the layer is starting: its files, its keys, or who calls are not known yet | ask again after `wait_s`, 1 s |
| `NO_MESH` | no mesh of that id has ever run here; or none is on, and you named none | name one, or wait for the topic |
| `NOT_RUNNING` | the mesh's program is not there, or went before it was done | look, then ask again after `wait_s`, 5 s |
| `NO_ANSWER_YET` | no answer of it in time: it may still be done | [look, do not ask again](#no-answer-in-time) |
| `NOT_ON` | `Advertise`: LoRa is off, or another mesh or program has the radio | wait for the topic |
| `NO_IDENTITY` | the owner has none on this mesh | `NewIdentity` |
| `HAS_IDENTITY` | there is one, and `replace` is not set | ask the owner first |
| `KEYS_LOST` | the file of the owner's keys does not open | `NewIdentity` with `replace`, once the owner agreed ([below](#a-new-identity)) |
| `KEYS_NEWER` | a newer pnut-os wrote that file | nothing: it works again after the update |
| `BAD_CHANNEL` | neither a name, a key nor a link of this mesh's; or its [name](#names-that-nobody-can-read) is too long, or cannot be read | tell the owner |
| `FULL` | as many channels as there may be | leave one first |
| `BUILT_IN` | the mesh's own public channel cannot be left | nothing |
| `NOT_FOUND` | no such node or channel | read the list again |
| `BUSY` | a channel is being added, or an identity made | wait for its end |
| `AIRPLANE`, `NO_REGION` | nothing is sent now | tell the owner |
| `NO_CLOCK` | the clock is not set: others would drop the advert | wait for the time ([Time](time.md)) |
| `CHANNEL_BUSY` | others were sending all the time | ask again, or don't |
| `AIR_TIME` | the hour's air time is used up | it fits after `wait_s` |
| `STORE` | it was not kept: nothing changed | ask again later |
| `RADIO` | the radio failed, or there is none | nothing now |
| `NO_RANDOM` | no random numbers, so no key was made | ask again later |
| `DENIED` | without the permission | nothing: it does not change while you run |

## No answer in time

`AddChannel`, `RemoveChannel`, `Advertise` and `NewIdentity` wait for the
mesh's own program, and that program may hang, or its flash be slow. So the
layer answers at a limit: 57 s after a `NewIdentity` came, 27 s after any of the
other three. That is a little less than the time in the table above, so you
hear a word and not silence. The code is **`NO_ANSWER_YET`**, with the status
`TIMEOUT`, and `wait_s` is 0. Only these four calls have it.

**It means "not known", not "failed".** What you asked for is still under way.
It may be done a moment later. Tell the owner that, and not that it failed.

- **Do not ask again.** Until the program has reported, another `AddChannel`,
  or another `NewIdentity`, on that mesh is `BUSY`.
- **Look.** `Channels` and `MyNode` say what there is. The topic's `changes`
  moves when something changed. Nothing says whether an advert went.
- **Never repeat `NewIdentity` with `replace` unseen:** if the first one was
  done after all, the second makes yet another identity.

A `TIMEOUT` without a code is libpnut's own, when the layer said nothing
either. Treat it the same way.

`NOT_RUNNING` is another thing: the program is not there, and is started again
after 5 s. But if it went in the middle of the work, that work may be done all
the same. Look first here too.

**An app that closes does not take its order back.** The channel whose key was
typed just before is joined all the same, and `Channels` has it the next time.

!!! info "Why the layer looks for itself"
    A provider reports "done" or "failed", and the layer does not take its
    word. A channel counts as joined once it is in the list on flash, with its
    key; as left once both are gone; an identity as new once its key is there.
    So an OK for a channel or an identity is true whatever the provider is
    worth, and a failure reported after the work was done does not hide it.
    Only of an advert the layer knows no more than it was told.

## Joining a channel

`AddChannel` takes one of three things:

| Given | Fields |
|---|---|
| a name anyone may know, `#fieldtest` | `name` |
| a key, and what the owner calls the channel | `key`, `name` |
| a link, as the mesh's own apps share one | `link` |

The mesh's program reads them, so what is a key or a link is
[its protocol's to say](meshcore.md#channels). The answer has the channel's
`id`, which is the peer for Messages: send with `group` set.

- **One that is joined already** is answered as it is. It keeps its name: to
  rename a channel, leave it and join it again.
- **Show a channel's `kind`** beside its name. A private channel may be called
  "Public", or anything else that the owner likes: only the kind `PUBLIC` is the
  mesh's own.
- **A channel that was left** keeps its conversation. A text written there
  fails (`not-sent`).
- **A key and a link are secrets.** Do not log them, and wipe your copy with
  `pnut_wipe()` once the call is made. The layer wipes its own as the call
  ends.

### Names that nobody can read

A channel's name is often a stranger's choice, as in a link. What the owner
agrees to has to be what they see. So a name is refused, `BAD_CHANNEL`, where it

- shows as nothing, or begins or ends with a space that is not a plain one (the
  plain spaces, tabs and new lines around it are left out first);
- has a character that nobody sees, or one that turns the writing's direction;
- is no valid UTF-8, or has more than 32 bytes.

Names in any script are taken, written from right to left too, and so are emoji.
The unseen joiners that Persian and many of India's languages are spelled with
are taken where a word has them, and refused elsewhere. A channel joined before
there was this rule keeps its name.

**For a name of your own,** from a link, a file or the air, libpnut has the
same check:
[`pnut/name.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/name.h).

```c
#include <pnut/name.h>

  if (!pnut_name_readable(name))
    {
      return -EINVAL;             /* Refused, never put right */
    }
```

- **Refuse such a name, do not repair it.** With the unseen character taken out
  it would be another name than the one that was sent.
- **Leave out the spaces around typed text before the call:** it takes none at
  either end, a plain one neither. Between letters it takes any.
- **It goes by Unicode 15.1:** control and format characters, and all others
  that Unicode says to leave out of the picture. Those that an emoji is made
  with are taken where an emoji has them, and the two joiners (U+200C, U+200D)
  where the rule for the names of the Internet has them
  ([RFC 5892](https://www.rfc-editor.org/rfc/rfc5892), Appendix A.1 and A.2),
  within one script. The comment above the function says which are taken, and
  which honest names it refuses all the same: a few spellings of Marathi,
  Bengali, Odia and others, and the flags of England, Scotland and Wales.
- **It does not say** that the name is short enough, that a font has its letters
  ([How a name is shown](../system-ui/fonts.md#how-a-name-is-shown)), or that no
  other name looks the same.

## A new identity

The identity is a pair of keys. On MeshCore its public half **is** the node,
so with a new identity the owner is a new node, and others have to add them
again.

- **The first one:** `NewIdentity` with the mesh's id. Until there is one the
  mesh waits. No program makes one by itself.
- **Another one:** `replace` has to be set, and says that the owner agreed to
  lose the old one. The old one is used until the new one is on flash.
- **Keys that are lost:** with `replace` the whole file is given up, and with
  it every channel's key and the other meshes' identities. Tell the owner so
  before.

**Before the call,** have the owner shake the phone, for the first identity and
for each new one ([A shake for a new key](../apps/shake.md)). Make the identity
unless they cancelled. The layer does not check it: that is its caller's part.

The first identity ever takes longer, about 2 s in the simulator: the secret
that seals the file goes to the flash before anything is sealed with it.

## The topic

`mesh` ([MeshInfo](../interfaces/mesh.md#meshinfo)) says which mesh is on, its
state, the owner's node written short, and how many nodes were heard. It has no
text, no position and no name, since any program can read a topic.

- **`changes`** moves when a node, a channel or the owner's node changed: read
  again what you show.
- **At most every 2 s.** Right after a change it may still say what was before.
  Messages' `Transports` has a mesh's state at once.
- **`state` is the first line of its list that is so.** `NO_REGION` means that
  the mesh hears, but sends nothing. `KEYS_LOST` stands for a newer system's
  file too: `MyNode` says which.

!!! warning "Trap: the last word of a program that died"
    As the mesh program stops, it says one last word: no mesh, `STARTING`. A
    program that crashed says none, and its old word stays until it runs again,
    5 s later. To know whether it is there, connect to `mesh`.

## An example

How many nodes are heard directly, counted again each time something changes.
It reads the pages one after another, and starts anew if the table changed
meanwhile.

```c
#include <string.h>

#include <pnut/log.h>
#include <pnut/module.h>
#include <pnut/msg.h>
#include <pnut/timer.h>

#include "pnut/mesh.pnut.h"
#include "pnut/mesh.topics.h"

struct near_s
{
  struct pnut_module_s module;    /* First: its handlers cast it back */
  struct pnut_mesh_client_s mesh;
  struct pnut_mesh_info_reader_s topic;
  FAR struct pnut_timer_s *later; /* To ask again, or NULL */
  bool reading;                   /* A page is on its way */
  bool again;                     /* Something changed since */
  int so_far;
  int near;                       /* What a screen would show */
};

static void near_page(FAR struct near_s *d, uint32_t after);

/* From the first page on; or once more, after the reading under way */

static void near_read(FAR struct near_s *d)
{
  if (d->reading)
    {
      d->again = true;
      return;
    }

  d->so_far = 0;
  near_page(d, 0);
}

static void on_later(FAR struct pnut_loop_s *loop,
                     FAR struct pnut_timer_s *timer, FAR void *arg)
{
  FAR struct near_s *d = arg;

  d->later = NULL;
  near_read(d);
}

static void on_nodes(FAR struct pnut_mesh_client_s *client, int status,
                     FAR const pnut_mesh_nodes_t *out,
                     FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct near_s *d = arg;
  int i;

  d->reading = false;
  if (d->again)
    {
      d->again = false;           /* This page may be of the time before */
      near_read(d);
      return;
    }

  if (status != PNUT_STATUS_OK)
    {
      /* NOT_YET says when to ask again.  NO_MESH does not: none is on, and
       * the topic says when one is.
       */

      d->near = 0;
      if (err != NULL && err->wait_s > 0 && d->later == NULL &&
          pnut_timer_start(d->module.loop, err->wait_s * 1000, 0, on_later,
                           d, &d->later) < 0)
        {
          d->later = NULL;
        }

      return;
    }

  for (i = 0; i < out->nodes_count; i++)
    {
      d->so_far += out->nodes[i].has_hops && out->nodes[i].hops == 0;
    }

  if (out->more && out->nodes_count > 0)
    {
      near_page(d, out->nodes[out->nodes_count - 1].order);
    }
  else
    {
      d->near = d->so_far;
      pnut_log(&d->module, PNUT_LOG_INFO, "%d of %lu heard directly",
               d->near, (unsigned long)out->count);
    }
}

static void near_page(FAR struct near_s *d, uint32_t after)
{
  pnut_mesh_nodes_request_t in;

  memset(&in, 0, sizeof(in));     /* An empty mesh: the one that is on */
  in.after   = after;
  d->reading = pnut_mesh_nodes(&d->mesh, &in, 0, on_nodes, d) >= 0;
}

/* The topic comes only when something in it is new */

static void on_info(FAR struct pnut_mesh_info_reader_s *reader,
                    FAR const pnut_mesh_info_t *msg, FAR void *arg)
{
  near_read(arg);
}

/* A call that was under way as the connection went has had its answer */

static void on_mesh(FAR struct pnut_mesh_client_s *client, bool connected,
                    FAR void *arg)
{
  if (connected)
    {
      near_read(arg);
    }
}

static int near_start(FAR struct pnut_module_s *module,
                      FAR struct pnut_loop_s *loop)
{
  FAR struct near_s *d = (FAR struct near_s *)module;
  int ret;

  ret = pnut_mesh_connect(loop, "mesh", on_mesh, d, &d->mesh);
  if (ret < 0)
    {
      return ret;
    }

  ret = pnut_mesh_info_subscribe(loop, on_info, d, &d->topic);
  if (ret < 0)
    {
      pnut_mesh_disconnect(&d->mesh);
      return ret;
    }

  pnut_module_ready(module);
  return OK;
}

static void near_stop(FAR struct pnut_module_s *module,
                      FAR struct pnut_loop_s *loop)
{
  FAR struct near_s *d = (FAR struct near_s *)module;

  if (d->later != NULL)
    {
      pnut_timer_cancel(loop, d->later);
      d->later = NULL;
    }

  pnut_mesh_info_unsubscribe(&d->topic);
  pnut_mesh_disconnect(&d->mesh);
}
```

The program needs `+mesh.nodes` on its line of `etc/pnut/programs`. The
client's struct holds a page of nodes, about 3 KB: keep it on the heap, never on
a stack.

## What Messages is told

The layer registers one transport for each mesh that has run here, once Radio
says that the device has a LoRa radio. Its state is the first of these that is
so:

| What is so | State in Messages |
|---|---|
| the choice, the keys' file, the meshes' files or Radio are not known yet | waiting |
| LoRa is off | quiet, `off` |
| another mesh or program is chosen | quiet, `switched <name>` |
| the keys are a newer system's, or lost | quiet, `keys-newer`, `keys-lost` |
| no identity on this mesh | quiet, `no-identity` |
| airplane mode | quiet, `airplane` |
| no region | quiet, `no-region` |
| its program is not there, or has not got the radio | waiting |
| none of these | ready |

What is not known is "waiting", never "quiet": quiet fails every text that
waits ([Say how it is](messages.md#3-say-how-it-is)).

When a mesh's program stops or crashes, a text that was on its way becomes "not
known to be sent", unless it was reported before. What still waits goes once the
program is back. One that the owner sent in that very moment may fail,
`not-sent`: nothing of it went out. When the owner turns the mesh off, all of
them fail with the reason.

**Each mesh's transport takes only clean texts** (`clean`): another one is
refused as it is sent, `BAD_TEXT`, before anything is stored
([Messages](messages.md#clean-texts)). Nodes would show a broken character as
something else, or drop the text.

## Its files

In `CONFIG_PNUT_MESH_DIR`: `/var/lib/mesh` on the T-Deck Max, `/tmp/mesh` by
default. In `/tmp` all of it is lost at a restart, the owner's identities too.

| File | Holds | Written |
|---|---|---|
| `keys` | every identity and every channel's key, of all meshes, in one [sealed file](../architecture/crypto.md#keys-in-a-sealed-file); its secret is the setting `mesh.keys` | before the call is answered |
| `<digits>.about` | what a mesh is, its channels, the owner's node | 5 s after a change; a new list of channels before it is answered |
| `<digits>.nodes` | its nodes | a minute after a node, a name or a mark changed, 10 minutes after the last write at the earliest; an hour after a time alone |

`<digits>` are the first 8 hexadecimal digits of the SHA-256 of the provider's
id. Both files are written too as the program is asked to stop.

- **A reset of the settings keeps `mesh.keys`:** without it the keys' file
  never opens again.
- **A damaged `.nodes`** keeps the nodes before the damage. A damaged or lost
  `.about` costs the channels' names, not the channels: their keys are in
  `keys`.
- **A file of a newer version** is neither read nor written over. A new field
  does not raise the version.

!!! warning "Trap: a new kind of key in the file"
    The names there are `<digits>.id` for an identity and
    `<digits>.<channel's id>` for a channel's key. An older system takes
    whatever follows `<digits>.` for a channel, and removes it if the mesh has
    no such channel. So a new kind of key needs a name of another form.

## Testing

Each file of the layer has its test: `test_mesh_nodes`, `test_mesh_files`,
`test_mesh_keys`, `test_mesh_nets`, `test_mesh_choice`, `test_mesh_radio`,
`test_mesh_contacts`, `test_mesh_carry` (against the real Messages),
`test_mesh_link` (the providers' side). `test_mesh` runs the layer whole, and
`test_mesh_calls` its eight calls, with the programs' table that the system
ships. `test_name` has the names that can be read and those that cannot.

Two whole phones that talk: [MeshCore](meshcore.md#two-simulators-that-talk).
