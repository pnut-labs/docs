# LoRa

Radio, in the radios program, drives the LoRa radio (an SX1262) through
NuttX's SX126x driver
([RFC 0034](https://github.com/pnut-labs/design/blob/master/rfcs/0034-radio.md)).
A program opens it, hears packets and sends them. It never touches the
driver, so no program breaks the region's rules by mistake. No phone? Two
copies of the simulator [hear each other](#the-simulated-radio).

Interface: [Radio](../interfaces/radio.md). Code:
[`src/radios/`](https://github.com/pnut-labs/pnut-os/tree/master/src/radios).

## Who gets the radio

One program at a time, and the owner says which:

1. The program has the permission `radio.lora`: `+radio.lora` on its line
   of `etc/pnut/programs`
   ([The programs' table](service-states.md#the-programs-table)).
2. The setting `lora.app` of `radio` names it, by its name in that table.
   It starts as `off`.

While it is `off`, only the system UI (for its Diagnostics) and the
developer's shell may open the radio. While it names a program, the shell
may not either: set it to `off` first. When a program is refused for the
choice, the log names it beside the one chosen, which shows a misspelt
name.

A new choice ends the stream of the program it leaves out, with the status
`DENIED`, and the radio sleeps. That program then waits: the setting is
public, and the `settings` topic says when it changes. The `radio` topic
says who has the radio (`program`, or `shell`).

The program chosen opens the radio when it hears of the choice. Be ready
for `NOT_YET` then: the radio may still be ending the last program's packet.
Ask again after `wait_s`. To give the radio back, a program cancels the
stream that Open gave it, or ends.

## Before anything is sent

- **A region.** `region` of `radio` starts as `unset`, and until it is set
  every send is refused, the shell's too. Listening is allowed. The topic's
  `suggested` names the plan that matches the radio's band, for a screen to
  offer.
- **The region's rules,** at every send: the channel wholly within a
  sub-band, the power at the antenna, and the sub-band's air time over the
  last hour. `EU868` is the one plan so far
  ([`src/radios/rules.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/radios/rules.c)).
- **A clear channel.** While somebody else is sending, Radio waits, up to
  4 s, then refuses. It never sends a refused packet later: send it again,
  or don't. While a packet waits, a second Send or a Configure is refused
  (`SENDING`).

!!! warning "The channel is not checked yet"
    Radio asks NuttX's driver whether the channel is clear
    (`SX126XIOC_CHANNELBUSY`), and the driver master builds with does not
    have that call. So a packet goes out without the check, and the log
    says so once: `The driver cannot tell whether the channel is clear`.
    The driver still lets a packet it is hearing end first. Handle
    `CHANNEL_BUSY` all the same: it comes with the driver's call.

**Give Send a timeout of 20 s,** not a call's default 5 s: up to 4 s for
the channel, up to 5 s more for a packet the radio begins to hear just
then, and the packet itself (9 s for 255 bytes at 125 kHz, SF12 and 4/5). A
send that timed out may still go on the air, so do not send it again at
once.

A region unset, airplane mode or a new choice stops a packet that waits. One
already handed to the radio goes out.

## A packet that nobody waits for

An advert, or another node's packet passed on: set **`spare`** in
`RadioSendRequest`. Such a packet may use half of the sub-band's air time for
the hour, whatever used that half. So there is always room for what the owner
sends.

| Sub-band of EU868 | In an hour | A spare packet, within |
|---|---|---|
| 869.4 to 869.65 MHz (10 %) | 360 s | 180 s |
| 865 to 868, 868 to 868.6, 869.7 to 870 MHz (1 %, each for itself) | 36 s | 18 s |
| 863 to 865, 868.7 to 869.2 MHz (0.1 %, each for itself) | 3.6 s | 1.8 s |

Past the half it is refused, `AIR_TIME`, with `wait_s` until it fits in the
half again. With `wait_s` 0 it never does: it is longer than the half. The
same packet without `spare` may still go. Do not send it so: it is the owner's
room.

The count is Radio's, so a program that starts again does not start it anew.

## Refusals

The code is `pnut.RadioError`'s, in the error's detail
([IPC](../architecture/ipc.md#messages)).

| Code | Means | Do |
|---|---|---|
| `NOT_YET` | Open only: Radio is starting, cannot tell yet who calls, the radio still ends the last program's packet or switches its antenna, or your own Open before this one is still under way | ask again after `wait_s` |
| `PERMISSION` | the program has no `radio.lora` | nothing: it does not change while you run |
| `OFF` | the owner chose no program | wait for the setting |
| `BUSY` | another program has the radio, or is the one chosen | wait for the setting, or the `radio` topic |
| `NOT_OPEN` | you have not opened the radio, or it was taken from you | open it, when the choice is yours |
| `NO_RADIO` | the device has no radio of that name | nothing |
| `CONFIG` | a configuration the radio cannot take | change it |
| `NO_PLAN` | no region yet | tell the owner |
| `BAND`, `POWER` | the channel is outside the region's sub-bands or the radio's band; the power is over the limit | change the configuration |
| `SENDING` | your send before is not finished, or the radio is being set up | wait for its answer |
| `CHANNEL_BUSY` | somebody sent for the whole wait | send again, or don't |
| `AIR_TIME` | the hour's share is used up, or for a `spare` packet half of it | it fits in `wait_s` seconds; 0: never, it is longer than all it may use |
| `AIRPLANE` | airplane mode | wait: the stream stays open |
| `FAILED` | the radio failed | open it again later |

## Listening

`RADIO_LISTEN_ALWAYS` hears everything. `RADIO_LISTEN_DUTY_CYCLE` listens
for `listen_us` and sleeps for `sleep_us`, in turn; it hears only senders
whose preamble lasts longer than one sleep and one listen. Open sets it,
and Configure changes it.

A packet is heard only by those who set the same frequency, bandwidth,
spreading factor, sync word and IQ. **The coding rate need not match:** each
packet says its own in its header. So yours is how you send: 5 (4/5) takes the
least time on the air, 8 (4/8) repairs the most.

The packets heard come as a stream with
[credit](../architecture/ipc.md#streams-and-credit). Radio keeps the 8
newest for a slow reader.

## An example

The part of a program that listens, and says hello once:

```c
#include <string.h>

#include <pnut/log.h>
#include <pnut/module.h>
#include <pnut/msg.h>
#include <pnut/timer.h>

#include "pnut/radio.pnut.h"

struct hello_s
{
  struct pnut_module_s module;      /* First: its handlers cast it back */
  struct pnut_radio_client_s radio;
  FAR struct pnut_timer_s *again;   /* To open once more, or NULL */
  uint16_t stream;
};

static void hello_open(FAR struct hello_s *d);

static void on_sent(FAR struct pnut_radio_client_s *client, int status,
                    FAR const pnut_radio_send_reply_t *out,
                    FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct hello_s *d = arg;

  if (err != NULL && err->code == PNUT_RADIO_ERROR_CODE_AIR_TIME)
    {
      pnut_log(&d->module, PNUT_LOG_INFO, "It fits again in %lu s",
               (unsigned long)err->wait_s);
    }
  else if (err != NULL && err->code == PNUT_RADIO_ERROR_CODE_CHANNEL_BUSY)
    {
      pnut_log(&d->module, PNUT_LOG_INFO,
               "Not sent: somebody else was sending");
    }
}

static void on_packet(FAR struct pnut_radio_client_s *client, int status,
                      FAR const pnut_radio_packet_t *item, FAR void *arg)
{
  FAR struct hello_s *d = arg;

  if (item == NULL)
    {
      return;     /* Over.  DENIED: the owner chose another, or off */
    }

  pnut_log(&d->module, PNUT_LOG_DEBUG, "Heard %u bytes, %ld dBm",
           (unsigned)item->data.size, (long)item->rssi_dbm);
  pnut_radio_open_credit(client, d->stream, 1);
}

static void on_again(FAR struct pnut_loop_s *loop,
                     FAR struct pnut_timer_s *timer, FAR void *arg)
{
  FAR struct hello_s *d = arg;

  d->again = NULL;
  hello_open(d);
}

static void on_open(FAR struct pnut_radio_client_s *client, int status,
                    FAR const pnut_error_t *err, FAR void *arg)
{
  FAR struct hello_s *d = arg;
  pnut_radio_send_request_t req =
  {
    .radio = "lora", .data = { 5, "hello" }
  };

  if (err != NULL && err->code == PNUT_RADIO_ERROR_CODE_NOT_YET)
    {
      pnut_timer_start(d->module.loop, (err->wait_s + 1) * 1000, 0,
                       on_again, d, &d->again);
      return;
    }

  if (status != PNUT_STATUS_OK)
    {
      return;     /* err->code says why, if err is not NULL: the table */
    }

  /* 20 s: until the channel is clear, and the packet itself */

  pnut_radio_send(client, &req, 20000, on_sent, arg);
}

static void hello_open(FAR struct hello_s *d)
{
  pnut_radio_open_request_t req =
  {
    .radio    = "lora",
    .has_lora = true,
    .lora     =
    {
      .frequency_hz = 869525000, .bandwidth_hz = 125000,
      .spreading_factor = 9, .coding_rate = 5, .sync_word = 0x12,
      .preamble = 16, .power_dbm = 14, .crc = true
    }
  };

  pnut_radio_open(&d->radio, &req, 4, 0, on_open, on_packet, d, &d->stream);
}

static void on_radio(FAR struct pnut_radio_client_s *client, bool connected,
                     FAR void *arg)
{
  FAR struct hello_s *d = arg;

  if (d->again != NULL)
    {
      pnut_timer_cancel(d->module.loop, d->again);
      d->again = NULL;
    }

  if (connected)
    {
      hello_open(d);
    }
}

static int hello_start(FAR struct pnut_module_s *module,
                       FAR struct pnut_loop_s *loop)
{
  FAR struct hello_s *d = (FAR struct hello_s *)module;

  return pnut_radio_connect(loop, "radio", on_radio, d, &d->radio);
}
```

Put the line `org.example.hello org.example.hello +radio.lora` in
`etc/pnut/programs`, and set the region and the program in the shell
**before the program starts**:

```text
settings set radio region EU868
settings set radio lora.app org.example.hello
```

The example opens the radio once and does not follow the choice: started
while `lora.app` names another program, it stays without the radio. A real
program reads the setting, and opens the radio when it changes to its name.

## From the shell

`radio` says who has the radio, which region is set and which one matches.
`radio listen` and `radio send` open it themselves, so `lora.app` must be
`off`; **`radio send` really transmits**
([the options](../getting-started/shell.md#radio)).

!!! warning "Trap: a phone from before the region was confirmed"
    `region` was once `auto`, assumed from the radio's band. That value is
    gone, and a flash keeps the settings: a phone that never set a region
    sends nothing until one is set. One set to `EU868` keeps it.

!!! info "To hear MeshCore with it"
    `radio listen 869.618 62.5 8 pre=32` listens on the channel of its preset
    `eu-narrow` ([its presets](meshcore.md#settings)).

## The simulated radio

The `sim` target runs the whole radios program with a stand-in for the LoRa
radio ([RFC 0022](https://github.com/pnut-labs/design/blob/master/rfcs/0022-build.md)):
**copies of the simulator hear each other**, so a mesh provider is tried
without a phone, one copy against another. Radio, its interface, its rules
and the `radio` command are the phone's own code. Only what is under
`struct radio_dev_ops_s` differs.

**The air is a file,** `build/lora-air` in the folder the simulator was
started in. Copies started in one folder share an air. A clone has `build/`
after a build; elsewhere, make that folder first.

!!! info "Why a file"
    NuttX's simulator already reaches a folder of the computer's, so the air
    needs no change to NuttX, no server and no network. The computer's time
    stamp on the file is the copies' common clock. And a file can be read,
    kept, and written beforehand.

### Two that hear each other

Build once, then start two copies from the clone, each in a terminal of its
own:

```sh
make sim
nuttx/nuttx          # and the same in the second terminal
```

The first listens:

```text
nsh> radio listen 869.618 62.5 8 time=60
Listening
```

In the second, a send is refused until a region is set, as on a phone. The
simulator keeps its settings in memory: set it after each start.

```text
nsh> radio send 869.618 62.5 8 hello
radio: no region confirmed, so nothing is sent (settings set radio region EU868)
nsh> settings set radio region EU868
nsh> radio send 869.618 62.5 8 hello
Sent 5 bytes, 156.672 ms on the air
```

The first prints it, once the packet has ended:

```text
2350 ms: 5 bytes, -96 dBm, SNR 24.00 dB: 68 65 6c 6c 6f
```

The programs' log lines come in between; they are left out here. `poweroff`
leaves a simulator.

### tools/lora-air.py

[`tools/lora-air.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/lora-air.py)
works on the same file, in a third terminal, from the clone. `--air FILE`
names another air.

| Command | Does |
|---|---|
| `tools/lora-air.py watch` | prints packets, radios that join, and rules as they come; with `--all`, those already in the file first |
| `tools/lora-air.py send <MHz> <kHz> <sf> <text>` | sends one packet, and waits until it has gone out. `hex:<bytes>` in place of a text sends bytes. The options are the `radio` command's (`cr=`, `sync=`, `pre=`, `power=`, `crc=`, `iq=`), and `from=<n>` to play a radio of that number |
| `tools/lora-air.py rule [from=<n>] [to=<n>] ...` | says what the way from one radio to another is like |

```text
$ tools/lora-air.py watch
radio 2 joined
05:28:52.515 radio 2, packet 1: 869.618 MHz, 62.5 kHz, SF8, CR 5, sync 0x12, 14 dBm, 157 ms, 5 bytes: 68 65 6c 6c 6f  hello
```

The region's rules and the look at the channel are Radio's: the tool's
packets skip both.

**Radios are numbered** in the order they first open the radio, from 1 in a
new file; the tool is 0. In a file kept from before, the count goes on. A
copy's log says its own: `Simulated: radio 2 of the air's file`. It keeps
that number until it ends, or its file does.

### A bad air

| Rule | Means | Without a rule |
|---|---|---|
| `path=<dB>` | what the way takes off the power: 14 dBm arrive as -96 dBm | 110 |
| `noise=<dB>` | how far the noise is over the receiver's own (-120 dBm at 62.5 kHz, -117 at 125 kHz, -114 at 250 kHz) | 0 |
| `lose=<percent>` | packets lost | 0 |
| `damage=<percent>` | packets with one wrong bit: `crc_error`, if they were sent with a CRC | 0 |
| `seed=<number>` | which ones are lost or damaged, on every way | 0 |

```sh
tools/lora-air.py rule from=1 to=3 path=200    # 1 and 3 do not hear each
tools/lora-air.py rule from=3 to=1 path=200    # other: 2 has to relay
tools/lora-air.py rule lose=30 seed=7          # and three in ten get lost
```

- **From and to:** without them, a rule is for any radio. Each direction is a
  way of its own.
- **The later rule wins,** a general one over a particular one too: give the
  general ones first.
- **A rule is for the packets after it in the file.** One sent before it is
  judged without it, however late a busy copy reads the file. So a test may
  change a rule right after a packet.
- **The same each time.** Nothing is drawn at random. Whether a packet is lost
  follows from the seed, its sender's number, that sender's count of packets,
  and the receiver's number. A test that starts without the file, opens the
  radios in a set order and sends the same packets loses the same ones.

**The file is a script too.** It is text;
[`src/radios/sim_air.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/radios/sim_air.c)
says what its lines mean. A packet's time may lie ahead, so a test can write
down beforehand who sends when, to the millisecond, with rules in between.
A radio keeps 32 packets that are on the air or still to come, and 64 rules,
one for each value a line sets; a later one for the same way and value takes
its place. One more of either is passed over, with a warning in the log. Write
a longer script in parts.

### Why was it not heard?

The log says it, at the level debug (`settings set radio log.level debug`):

```text
radio: Radio 2's packet 3 not heard by radio 1: too weak
```

| The log says | Because |
|---|---|
| another channel or configuration | the packet and the listener differ in more than they may (below) |
| it began before this radio listened | listening started, or a Configure came, with fewer than 5 symbols of the preamble left |
| its preamble is too short for the duty cycle | it has to last longer than one sleep and one listen |
| this radio was sending | a radio does not hear while it sends |
| too weak | the SNR is under the spreading factor's limit: -10 dB at SF8, 2.5 dB lower for each above, -20 dB at SF12 |
| it collided with another | another packet of the same bandwidth and spreading factor, on a channel that overlaps, was on the air at the same time, and strong enough here to be heard by itself. Neither is heard |
| lost by a rule | `lose=` |

A packet needs the listener's bandwidth, spreading factor, sync word and IQ,
and a frequency within a quarter of the bandwidth. The coding rate may be any:
a receiver reads it in the packet's header.

### For a mesh provider

- **Two copies that talk over a whole mesh:**
  [MeshCore](meshcore.md#two-simulators-that-talk).
- **A new one's program** joins the simulator as any other: its option in
  `configs/sim/fragment.config`, beside `CONFIG_PNUT_MESHCORE=y`
  ([What it needs](mesh-provider.md#what-it-needs)). In each copy
  set the region, and `settings set radio lora.app org.example.mesh`. The
  shell's `radio listen` and `radio send` are then refused, as on a phone.
- **The clear channel is checked here.** A copy that finds another sending
  waits up to 4 s, then gets `CHANNEL_BUSY`. Two that look at the same moment
  both send, and collide.
- **In a script:**
  [`tools/sim-lora-test.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/sim-lora-test.py)
  starts two copies in a folder of their own, types on their consoles and runs
  the tool.
  [`tools/sim-mesh-test.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/sim-mesh-test.py)
  takes that from it, and has the two talk over MeshCore. Copy its way.
- **In a unit test:** `tests/unit/test_sim_radio.c` has several radios in one
  process (`g_radio_sim`, each with a `struct sim_radio_s`), sharing the file
  they are opened with, on a clock of the test's own.

!!! warning "What is not as on the air"
    - Two packets at once, both strong enough to be heard, are both lost. On
      the air the stronger one often gets through.
    - Another spreading factor on the same channel does not disturb at all.
    - A packet is given up to 10 ms after its end: that is how often a copy
      looks at the file. A Configure in that time loses it.
    - The look at the channel takes no time, and never misses a sender strong
      enough to be heard.
    - Copies agree on the time to a few milliseconds, by the file's time
      stamps. Do not start them with NuttX's `--sim-rt-ratio`.

!!! warning "Trap: the air's file stays"
    `build/lora-air` keeps every packet and rule until it is removed:
    yesterday's `lose=` still loses packets, and the radios' numbers go on
    from yesterday's. Remove it before you start the simulators;
    `watch --all` shows what it holds. `make clean` removes it with `build/`.

    Emptied or removed while a copy listens, that copy hears nothing more, and
    its log warns: `The air's file was emptied or removed: nothing is heard
    until the radio is opened again`. Opened again, it joins the new file,
    which gives it its number.

!!! warning "Trap: no `build` folder"
    Where the simulator was started without one, the radio does not open:
    `radio: the radio failed`, and in the log `The radio does not listen: -2`.

**Never on a phone.** `PNUT_RADIOS_SIM` is no choice of a configuration: it is
on in NuttX's simulator and nowhere else. Its sources refuse to compile for a
device, and `tests/tools/test_lora_air.py` watches over both.

## Testing

`tests/unit/test_radio.c` runs Radio against a fake radio, a fake Service
states and the real Settings; `test_radio_rules.c`, the region's rules
alone. The fake radio has a channel: with `t->clear` set to 0, somebody is
sending. Nothing goes on the air.

`test_sim_radio.c` runs the simulated radio, and Radio whole with it against a
second one. `make sim test` has two simulators hear each other
(`tools/sim-lora-test.py`), and `tests/tools/test_lora_air.py` checks the tool.
