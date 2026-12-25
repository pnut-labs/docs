# LoRa

Radio, in the radios program, drives the LoRa radio (an SX1262) through
NuttX's SX126x driver
([RFC 0034](https://github.com/pnut-labs/design/blob/master/rfcs/0034-radio.md)).
A program opens it, hears packets and sends them. It never touches the
driver, so no program breaks the region's rules by mistake.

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

## Refusals

The code is `pnut.RadioError`'s, in the error's detail
([IPC](../architecture/ipc.md#messages)).

| Code | Means | Do |
|---|---|---|
| `NOT_YET` | Open only: Radio is starting, cannot tell yet who calls, or the radio still ends the last program's packet or switches its antenna | ask again after `wait_s` |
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
| `AIR_TIME` | the hour's share is used up | it fits in `wait_s` seconds; 0: never, it is longer than the whole share |
| `AIRPLANE` | airplane mode | wait: the stream stays open |
| `FAILED` | the radio failed | open it again later |

## Listening

`RADIO_LISTEN_ALWAYS` hears everything. `RADIO_LISTEN_DUTY_CYCLE` listens
for `listen_us` and sleeps for `sleep_us`, in turn; it hears only senders
whose preamble lasts longer than one sleep and one listen. Open sets it,
and Configure changes it.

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

!!! info "MeshCore's parameters"
    MeshCore's public channel (EU): 869.618 MHz, 62.5 kHz, SF8, CR 5, sync
    word `0x12` (private), preamble 32 for SF8 and below.

## Testing

`tests/unit/test_radio.c` runs Radio against a fake radio, a fake Service
states and the real Settings; `test_radio_rules.c`, the region's rules
alone. The fake radio has a channel: with `t->clear` set to 0, somebody is
sending. Nothing goes on the air.
