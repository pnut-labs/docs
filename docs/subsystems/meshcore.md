# MeshCore

`pnut_meshcore`, the program `org.pnut.mesh.mc`, speaks
[MeshCore](https://github.com/meshcore-dev/MeshCore) on the LoRa radio
([RFC 0039](https://github.com/pnut-labs/design/blob/master/rfcs/0039-mesh.md#meshcore)).
It is a [provider](mesh-provider.md) of [the mesh layer](mesh.md): texts come
and go through [Messages](messages.md), and the radio through
[Radio](radio.md).

Its settings: [Meshcore](../interfaces/meshcore.md). Code:
[`src/meshcore/`](https://github.com/pnut-labs/pnut-os/tree/master/src/meshcore).

| File | Does |
|---|---|
| `mc.c` | the program's life: the layer, Radio, the settings, the keys, the channels |
| `mc_traffic.c`, `mc_hear.c`, `mc_say.c`, `mc_announce.c` | what is heard, the owner's texts, the adverts |
| `mc_queue.c` | what goes on the air next, the tries and their waits |
| `mc_packet.c`, `mc_text.c`, `mc_advert.c` | the packets, read and written |
| `mc_crypt.c`, `mc_channel.c`, `mc_presets.c` | the cryptography, the channels, the presets |
| `mc_peers.c`, `mc_seen.c` | the nodes known and the ways to them; the packets heard lately |

The code is pnut-os's own, written from the protocol's facts. Only the two
functions of `mc_utf8.c` are ported from MeshCore (MIT, its notice is in the
file): whether another node takes a text depends on their exact rules.

## What it speaks

| | Sent | Heard |
|---|---|---|
| a text to a node (a DM) | yes, 160 bytes at most | yes |
| a text into a channel | yes, 160 bytes with the node's name and ": " before it: 152 beside a name of 6 | yes |
| a receipt, alone or inside a returned path | yes | yes |
| a returned path, which tells a node the way to its sender | yes | yes |
| an advert, by which a node tells of itself | yes | yes: its id, its name and its kind |

It passes no other node's packets on, as MeshCore's own phones do not.

**Not there yet:**

- **screens** for the choice, the identity, the channels and the nodes: they are
  the shell's today. A conversation that is there is read and answered in the
  [Messages app](../apps/messages.md#a-thread) like any other;
- a name for the owner's node of the owner's own choice, and an identity taken
  from another device or given to one;
- positions, in adverts or asked for: neither sent nor kept;
- room servers, a repeater's or a sensor's own commands: such a text is
  dropped, without a receipt;
- region codes: a packet that carries them is read, none is sent with them;
- a channel (frequency, bandwidth, spreading factor) beside the presets.

## Turning it on

Its program starts with the phone and is ready at once, whatever is missing.
Then it waits for three things, which the shell gives today:

```text
settings set radio region EU868
mesh -m org.pnut.mesh.mc identity new
settings set radio lora.app org.pnut.mesh.mc
```

- **The region:** without one it listens, and nothing is sent.
- **An identity.** It makes none by itself.
- **The owner's choice.** Until then, and whenever another is chosen, it does
  not open the radio.

An advert needs [the time](#adverts) as well; a text does not.

## Settings

Of the owner `org.pnut.mesh.mc`
([Settings](../getting-started/shell.md#settings)). They take effect at once:
the radio is set up anew between two packets.

| Key | Is | Default |
|---|---|---|
| `preset` | the channel, one of the nine below | `eu-narrow` |
| `coding_rate` | 5 to 8: 4/5 to 4/8. Others need not have the same | 5 |
| `power` | -9 to 22 dBm at the chip; the region's limit is Radio's to keep | 14 |
| `advert_hours` | how often the node tells the whole mesh of itself, 0 to 168; 0: only by hand ([Adverts](#adverts)) | 12 |

Two nodes hear each other only on the same frequency, bandwidth and spreading
factor:

| Preset | MHz | kHz | SF | Bytes by which a repeater writes itself into a path |
|---|---|---|---|---|
| `eu-narrow` | 869.618 | 62.5 | 8 | 1 |
| `eu-old` | 869.525 | 250 | 11 | 1 |
| `czechia` | 869.432 | 62.5 | 7 | 2 |
| `hungary` | 869.618 | 62.5 | 7 | 2 |
| `netherlands` | 869.618 | 62.5 | 7 | 1 |
| `limburg` | 869.618 | 62.5 | 8 | 2 |
| `portugal` | 869.618 | 62.5 | 7 | 2 |
| `slovakia` | 869.618 | 62.5 | 7 | 2 |
| `switzerland` | 869.618 | 62.5 | 8 | 1 |

All of them have the sync word `0x12`, a CRC, and a preamble of 32 symbols up
to SF 8 and 16 above. All lie in 869.40 to 869.65 MHz, where EU868 allows 10 %
of an hour. They are MeshCore's own that fit the radio's band
([`mc_presets.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/meshcore/mc_presets.c)).

A new preset is a row there and a choice in
[`proto/pnut/meshcore.proto`](https://github.com/pnut-labs/pnut-os/blob/master/proto/pnut/meshcore.proto);
`test_mc_channel` fails while only one of the two has it. A phone whose preset
is taken out goes back to `eu-narrow`.

!!! info "Why coding rate 4/5"
    MeshCore's presets say 4/8. Each packet says its own in its header, so both
    kinds hear each other, and 4/5 takes less time on the air.

## Channels

Up to 32, Public among them. A channel **is** its key: whoever has it reads and
writes there, and two with one key are one channel, whatever each is called.

| Given | Is | Kind |
|---|---|---|
| nothing: **Public** is there from the start | MeshCore's own, which every node has. It cannot be left | public |
| `#fieldtest` | the key is made of the name, so anyone who knows the name is in. It counts to the letter: `#Fieldtest` is another | named |
| a key of 32 hexadecimal digits, and a name of the owner's choice | spaces and new lines in the key are left out | private |
| a link, `meshcore://channel/add?name=…&secret=…` | as MeshCore's own app shares one. Parts it does not know are passed over | private |

- **A key of 64 digits is refused** (`BAD_CHANNEL`): MeshCore's phones take
  none. So is a link without a name or a whole key, or with either of them
  twice, and a name over 32 bytes or one that
  [nobody can read](mesh.md#names-that-nobody-can-read).
- **A private channel may be called "Public",** or "#rain" with a key of its
  own. Its kind stays `private`: `mesh channels` shows it beside the name.
- **A `#name` needs something to read after the `#`.** "# rain" is a name too,
  and another channel than "#rain".
- **The id** is `ch:` and 16 hexadecimal digits, the first 8 bytes of the key's
  SHA-256. So a channel left and joined again is the same conversation.
- **A sender in a channel is a name in the text, which nobody checks.** One that
  is longer than a node's can be (31 bytes) is none: the text shows whole.
- **There is no receipt.** A text into a channel ends as "sent".
- **Texts into channels go one after another,** whichever channel each is for,
  in the order they were written. One that waits for a
  [free channel](#a-busy-channel) holds back the next.

## The owner's node

Its id is its public key, 64 hexadecimal digits. Its name is made of the key,
"M-7F3A", and never of the owner's name: it goes on the air in the clear.
Written short it is "7F3A".

### Adverts

By an advert others learn the node's key and name. It is signed, and carries a
time.

| | When |
|---|---|
| to the nodes in range | 5 to 30 s after the mesh starts, after a new identity, and after another preset |
| across the mesh | every `advert_hours` since the last, over restarts too; the first a minute after the one above |
| by hand | `mesh advert`, `mesh advert near` |

- **None goes** while the clock is not set, without a region, or in airplane
  mode. The 5 to 30 s begin once all is there. The wait is random, so that
  phones that get the time at the same moment do not all send at once.
- **`advert_hours` 0** stops only those across the mesh. The one to the nodes in
  range still goes.
- **On a busy channel** one that goes by itself tries again a minute later, five
  times. Without air time it waits for it.
- **They go to Radio as [spare](radio.md#a-packet-that-nobody-waits-for),** in
  half of the hour's air time. One by hand may use the other half.

!!! info "Why not without the clock"
    A node passes over an advert older than the last one it heard from the same
    key. One sent with a wrong time far ahead would hide the owner's node until
    then.

## A text to a node

**The other side has to know you.** A packet names its sender with one byte of
the key, so a node can open it only if it has that key: from an advert, or
because the owner added it. A text from a node that is not known is dropped,
on both sides, without a word. So both add each other to the contacts, or hear
each other's advert first. In Contacts a node may be there before it was ever
heard.

**Three tries.** A receipt for any of them ends it.

1. Along the way that worked last, if one is known.
2. The same again.
3. To everyone: each repeater passes it on. The way that failed is dropped.

With no way known all three go to everyone. The ways are in memory alone:
after a restart the first answer brings one back.

Each try waits for its receipt from when the packet has gone out: 500 ms and 16
times its time on the air, to everyone; 500 ms, then 6 times its air and 250 ms
for each hop and one more, along a way. At `eu-narrow` and 4/5, calculated:

| Text | On the air | Waits, to everyone | Waits, for a neighbour | Three tries to everyone |
|---|---|---|---|---|
| up to 11 bytes | 0.31 s | 5.4 s | 2.6 s | 17 s |
| up to 27 bytes | 0.39 s | 6.7 s | 3.1 s | 21 s |
| 160 bytes | 1.12 s | 18.5 s | 7.5 s | 59 s |

- **Four texts at once,** channels' among them, and one at a time to each
  node. So they arrive in order, and four long ones to somebody out of reach
  hold up all others for about four minutes.
- **A receipt up to 10 minutes after the failure** still makes the message
  delivered.
- **A text waits up to half a second** while a receipt or a returned path of
  ours is due: with the way told first, the other side's receipt need not go
  to everyone.

**What is first on the air:** receipts and returned paths, texts to nodes, texts
into channels, an advert by hand, adverts sent by itself. One packet at a time.

### A busy channel

Before each packet Radio waits up to 4 s for the channel to be free
([LoRa](radio.md)). While others send all that time, nothing goes out.

- **That counts as one of a text's three tries,** and the phone goes on by
  itself: the next try comes after the same wait as if this one had gone out.
  Until one try went out, the message shows as being sent.
- **`radio-busy`** means that it was so all three times: nothing of the message
  went out. At `eu-narrow` that comes after about 23 s where the last packet
  sent was a short one, and after 45 s where its program has sent nothing yet:
  it then takes a packet's time on the air for 1 s.
- **`no-answer`** means that at least one try went out, and no receipt came.
- **A text into a channel** gets the same three, until one goes out.
- **Radio's other refusals** do not wait: no air time left, no region, airplane
  mode or a radio that failed end a text of which nothing went out yet, each
  with its own reason.

### A text's time

A text carries a time to the second, and the other side takes the same text with
the same time for a repeat. So each has another second than all before it, over
restarts too.

- **The clock not set:** it goes all the same, with the best time there is.
- **After a restart** a text sent soon after the last one may carry a time up to
  two minutes ahead of the clock, since the last ones used may not have been on
  flash yet.

### What is not sent

A text with a broken character or a control character, a tab among them, is
refused before it is a message at all
([Clean texts](messages.md#clean-texts)): others would see something else in its
place, or their nodes would drop it.

## A text that comes

- **The receipt goes back once the text is on flash,** about 0.2 s after the
  packet's end where that was quick. When Messages has no room, none goes, and
  the sender tries again.
- **A sender's three tries** are one message, and each gets its receipt. The
  very same packet, played again within 10 minutes, gets none.
- **What is no letter** shows as "�", one for each run of such bytes. A DM
  passes MeshCore's own check first; one that fails it is dropped, as on any
  of its nodes.
- **Hops** are known only of a packet that went to everyone. One that came
  along a way has none.
- **A room's post and a command** are dropped.

## The log

At info it says what happened, never whose:
`A DM: 16 bytes, try 1 of 3, to everyone`, `A DM came: 16 bytes, 0 hops`. Once
a minute at most, at debug, it says how many packets were nothing for this
node.

| Line | Means |
|---|---|
| `Nothing can be sent: the settings do not fit, or the radio failed (code n)` | Radio refused a packet for the band, the power or the setup. Look at `preset` and `power`. Once for each time the radio is opened |
| `The radio does not take the settings` | it goes on as before, and asks again every 30 s |
| `The owner's key is none` | the key file has something else in its place: as without an identity |

## Two simulators that talk

Two copies of the [simulator](radio.md#two-that-hear-each-other), started in one
folder, are two phones in range of each other. In each, once it has started for
two seconds:

```text
nsh> settings set radio region EU868
nsh> mesh -m org.pnut.mesh.mc identity new
org.pnut.mesh.mc: 7f3a5c…e1
  M-7F3A, written short 7F3A
  last told the whole mesh of itself: never
nsh> settings set radio lora.app org.pnut.mesh.mc
nsh> mesh
org.pnut.mesh.mc: on
The owner's node: 7F3A
Nodes heard: 0
```

The ids here are cut; the shell prints and takes them whole. `mesh` may say what
was before for up to 2 s. **A channel** needs nothing more:

```text
nsh> mesh add "#fieldtest"
ch:39c0e08f4ab1727e  #fieldtest, named
nsh> messages send -g org.pnut.mesh.mc ch:39c0e08f4ab1727e Is the hut open?
Now sending: message 1 in conversation 1, stored in 1 ms
```

The other one joined it by the same name before, and has the text:

```text
nsh> messages show 1
1    in  unread, from M-7F3A, 0 hops, -96 dBm, SNR 24.00 dB
  Is the hut open?
```

**A text to a node** needs each to know the other. So add a contact **on both**,
each with the other's id:

```text
nsh> contacts add Rowan org.pnut.mesh.mc:<the other's id>
Added: contact 1
```

Then send from one of them. With the contact on the sender's side alone, the
text fails after its three tries, `failed: no-answer`.

```text
nsh> messages send org.pnut.mesh.mc <the other's id> Is the hut open?
Now sending: message 2 in conversation 2, stored in 1 ms
nsh> messages show 2
2    out delivered (acknowledged)
  Is the hut open?
```

**An advert** needs the time, which the simulator never has by itself. Type
`clock`, with the seconds that `date +%s` prints on the computer, on both. Then
`mesh advert`, and the other lists the node with its name.

- [`tools/lora-air.py watch`](radio.md#toolslora-airpy) shows each packet;
  `rule` takes the two apart, or loses packets.
- **The files are in `/tmp`,** in the simulator's memory: identity, contacts and
  messages are gone at the next start.
- **With LoRa off** a text fails at once: `Now failed, off`. **With MeshCore's
  program stopped** (`svc stop org.pnut.mesh.mc`) it is queued, and goes once
  the program is back.
- **To try a phone that does not know the time:**
  `date -s "Jun 01 12:00:00 2020"` moves the clock, and `clock` still says
  "not set".

## Testing

| Test | Of |
|---|---|
| `test_mc_packet`, `test_mc_text`, `test_mc_advert`, `test_mc_crypt`, `test_mc_channel` | the formats and the cryptography, against [MeshCore's own packets](../testing/index.md#test-vectors-and-broken-packets) |
| `test_mc_queue`, `test_mc_peers`, `test_mc_seen` | the tries and their waits to the millisecond, the nodes, the repeats; no radio, no clock |
| `test_mc_traffic`, `test_mc_hear`, `test_mc_say`, `test_mc_announce` | the whole provider, with the real Radio on a simulated air |
| `test_meshcore` | its life: a layer and a Radio that come, go, refuse and say nothing |
| `test_mc_fuzz` | 200,000 broken packets, under the compiler's checks |
| `tools/sim-mesh-test.py` | two whole simulators that talk, in `make sim test` ([Testing](../testing/index.md#two-simulators-that-talk)) |
