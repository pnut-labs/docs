# Telephony

The telephony program drives the modem (an A7682E on the T-Deck Max)
([RFC 0030](https://github.com/pnut-labs/design/blob/master/rfcs/0030-telephony.md)):
the SIM, the network, SMS for Messages, mobile data, and calls, one at a
time. Interface: [Telephony](../interfaces/telephony.md). Code:
[`src/telephony/`](https://github.com/pnut-labs/pnut-os/tree/master/src/telephony);
the calls in
[`call.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/telephony/call.c).

## The modem

- The modem's UART and lines come from Board. It is powered up, and down
  in order (`AT+CPOF`, then the rail once it stops answering), also as the
  program stops.
- The UART is multiplexed with **27.010** from the start, by a
  multiplexer of the program's own on its loop: one channel for AT, one
  for mobile data.
- Its state, the SIM, registration, operator and signal are on the
  `telephony` topic; the network's time on `network_time`. The topic
  names no number.
- The SIM's PIN and PUK are taken from the system UI and the developer's
  shell only (`telephony pin <PIN>`). The modem's own restarts are
  followed, three an hour at most.
- **SMS** goes to and comes from [Messages](messages.md) as a transport.
- **Mobile data** (`telephony.data`, off by default): the data channel
  dials the default bearer (the AT channel held meanwhile, since the modem
  answers nothing on it), then carries PPP to NuttX's pppd through a raw
  pseudo-terminal; a failure hangs up and tries again after 30 s,
  doubling to 10 minutes.

Its settings, owner `telephony`:

| Setting | Default | Is |
|---|---|---|
| `enabled` | on | the modem on; off shuts it down in order and cuts its supply |
| `gsm` | off | GSM allowed besides LTE: on GSM the T-Deck Max's modem switches itself off |
| `data` | off | mobile data |
| `apn` | empty | the access point's name; empty for the network's |

There are no call settings yet: call waiting, holding and joining calls
come later (RFC 0030).

## Calls

One call at a time. The modem's list of calls (`AT+CLCC`) is what is
true: it is read each second while a call is under way, and at once
after a command or a line the modem sends about a call (`RING`, `+CLIP`,
`BUSY`, `NO ANSWER`, `NO CARRIER`…).

| Method | Does | Refused |
|---|---|---|
| Dial | `ATD<number>;`, answered with the call's id once the modem has it | *Busy* (`IN_CALL`) while a call is under way; *Invalid* for a number not allowed, or one ending in `#` |
| Answer | `ATA`, for the call ringing here | *Not found* (`NO_CALL`) when none rings here |
| HangUp | ends the call; one ringing here is declined | *Not found* (`NO_CALL`) |
| Mute | the microphone muted, or not, for the other end | *Not found* (`NO_CALL`) while it rings here |
| SendTones | DTMF tones in the call, one `AT+VTS` each | *Not found* (`NO_CALL`) unless answered |
| CallInfo | the other end's number: of the call under way, or else of the last one, until the next | |

Each is done once the modem has the command; what follows shows on the
`call` topic. While the modem is not on, Dial is refused *Unavailable*
(`NO_MODEM`), and the others find no call (`NO_CALL`: a call ends as the
modem goes). A command the AT channel's queue cannot take, or a Mute
while one is on its way, is refused *Busy* (`BUSY`). A call request names
its call by id, or 0 for the one under way.

- **A number** is 1 to 32 of digits, `*` and `#`, a `+` first perhaps.
  One ending in `#` is a code (USSD, the network's services), refused
  for now: "codes come later".
- **ATD and ATA** have 20 s for their answer. ATD refused ends the call:
  `BUSY` or `NO ANSWER` from the modem say why, anything else is
  `FAILED`.
- **A dialled call the modem never lists**, 5 s after ATD's answer, ends
  `FAILED`; `AT+CHUP` is sent in case the modem is only slow, unless it
  lists another call, which `AT+CHUP` would end.
- **The caller's number** comes from `+CLIP`, asked for (`AT+CLIP=1`) once
  the SIM is ready or its phone book read: the modem refuses it before.
  Otherwise `AT+CLCC` may give it; withheld, it stays empty.
- **A second call** that rings during the first is left alone (logged):
  it is neither taken up nor refused as busy. Once the first ends, a call
  the modem still lists as waiting rings here.
- **Telephony started again** with the modem left on takes up a call it
  finds there.
- **HangUp** sends `AT+CHUP`; refused, `ATH` follows. A hang-up the modem
  took that left the call up is sent again as `ATH` at the next HangUp.
  While one is out, HangUp answers OK and sends nothing more.
- **Mute** sends `AT+CMUT`. The modem keeps it across calls, so a call
  that ended muted is followed by `AT+CMUT=0`; refused outside a call, it
  goes at the next call's first answer; with the modem gone, once it is
  back.
- **Tones**: 1 to 32 of `0`-`9`, `*`, `#`, `A`-`D` per request; 32 wait at
  most (more is *Busy*). Those still waiting when the call is no longer
  answered are dropped.

### The `call` topic

It carries the call under way, or else the last one, until the next. It
names no number: CallInfo gives that to those who may read it (RFC 0005).

| Field | Is |
|---|---|
| `id` | from 1 since Telephony started; 0 before the first call |
| `state` | `IDLE` (no call yet), `INCOMING`, `DIALING`, `ALERTING` (ringing there), `ACTIVE`, `ENDED` |
| `incoming` | the other end called |
| `muted` | the microphone, for the other end |
| `began` | when it rang or was dialled, seconds since 1970 by the device's clock |
| `answered`, `ended` | ms of the monotonic clock; 0 if never, or while under way |
| `reason` | why it ended (below) |

| Reason | When |
|---|---|
| `HUNG_UP` | ended here, once answered or dialled |
| `REMOTE` | ended by the other end, once answered |
| `MISSED` | rang here; the caller gave up |
| `DECLINED` | rang here; declined here |
| `BUSY` | the other end was busy, or declined |
| `NO_ANSWER` | rang there; nobody answered |
| `FAILED` | not placed: the modem or the network refused it |
| `LOST` | the modem went off, restarted, or airplane mode came on |

[Contacts](contacts.md) keeps the call history from this topic and
CallInfo.

!!! warning "Trap: calls have no sound here yet"
    The modem's speaker output and the codec's share the speaker, through
    a switch that is Audio's (RFC 0032), and Audio is not built. Telephony
    asks for the speaker as a call is dialled or answered, and gives it
    back as it ends, but today that only logs ("The speaker wanted for a
    call: no Audio yet"). No screen of the system UI shows an incoming
    call yet either.

## Who may

Service states' Who names each caller (see [Service states](service-states.md)).

| Caller | May |
|---|---|
| The system UI, the developer's shell | every method |
| The Phone and Contacts app (`org.pnut.phone`) | the calls: Dial, Answer, HangUp, Mute, SendTones, CallInfo |
| The data program (Contacts) | CallInfo |
| Anyone | Status |

Others are told *Denied* (`DENIED`); a caller Service states cannot tell
now, *Unavailable*. Four requests may wait for Who at once.

**The AT command passed through** (Command, the shell's `telephony at`)
only reads, for every caller
([RFC 0030](https://github.com/pnut-labs/design/blob/master/rfcs/0030-telephony.md)).
Once an omitted `AT` is added and the case ignored, it passes only `AT`,
`ATI`, `AT+<NAME>?`, `AT+<NAME>=?` (not `AT+COPS=?`), and `AT+CSQ`,
`AT+CLCC`, `AT+SPIC`, `AT+CEER`, `AT+CGMR`, `AT+CGMI`, `AT+CGMM`.
`<NAME>` is a letter, then 1 to 15 letters or digits. Anything else is
refused *Invalid* and the line is wiped unlogged, so no script can dial,
answer, hang up, hold, send tones or send an SMS through it. Some names
never pass, in any form:

- the phone's and the SIM's identities: `SIMEI`, `CGSN`, `CIMI`, `CNUM`,
  `ICCID`, `CICCID`, `CCID`;
- the network's supplementary services, whose queries go out to the
  network: `CLIR`, `CLIP`, `COLP`, `COLR`, `CUSD`, `CLCK`.

`AT+COPS=?` is left out because a network scan holds the modem's one
queue of commands for minutes, ahead of an emergency call. Telephony's
own commands are not affected. Every name with special handling is in
one table in `telephony.c`, `g_tel_passes`.

## Emergency numbers

Telephony knows no emergency numbers, and refuses no number for the
SIM's or the network's state: with the SIM waiting for its PIN, the
network not found, or airplane mode on (the modem on, off the air), Dial
reaches the modem, which decides. With the modem off (its setting off,
or no SIM, which turns it off), Dial is refused `NO_MODEM`.

While another call rings or is under way, Dial answers `IN_CALL`, for an
emergency number too. The caller hangs that call up, waits for `ENDED` on
the `call` topic, and dials again.

The Phone and Contacts app knows the emergency numbers, and on `IN_CALL`
hangs the other call up and dials once more: see
[Phone](../apps/phone.md#emergency-numbers).

!!! info "Why Telephony does not end the other call itself"
    RFC 0030 leaves the decision to the modem: Telephony would have to
    learn the emergency numbers to tell them apart. It answers
    `IN_CALL` as for any number, and the app that knows the numbers does
    the rest.

!!! info "Why an emergency call may not get through on the T-Deck Max"
    Without a SIM, or with a locked one, there is no voice over LTE. Such
    a call falls back to GSM, where this modem switches itself off (RFC
    0030). With no SIM the modem is off already.

## Mobile data gives way

Mobile data's dial holds the AT channel from its probe to `CONNECT`. A
call's command (all but `AT+CLIP=1`) gives that dial up at once: channel
2 is hung up if it had dialled, and the dial is made again once no call
is under way, with no failure counted. A link already up holds nothing
and is left alone. No data dial starts while a call rings or is under way.

## Logging

No number is logged above debug. The calls' log lines name the call's id,
its state and why it ended; the AT channel's debug log has every command
and line, a dialled number and the caller's among them.

**Tones are never logged, at any level:** they may be a PIN. Each
`AT+VTS` goes as a secret command, logged as `(secret)` and wiped once
done, as `AT+CPIN` does; the request's `tones` are marked sensitive
(RFC 0026) and wiped once handled.

## Testing

- `tests/unit/test_call.c`: the calls against a fake AT channel that
  answers as the modem would: dialled and ringing there, ringing here,
  refused and failed, lost, a second call waiting, a hang-up tried again,
  an unmute owed, a call hung up to dial again (`IN_CALL`, then `ENDED`).
- `tests/unit/test_telephony.c` (`test_telephony_calls`,
  `test_telephony_emergency`, `test_telephony_data_call`): the calls
  through the interface with a fake Service states and a fake modem, who
  may, a number reaching the modem whatever the SIM's state, and mobile
  data giving way. `test_telephony_command_reads` and
  `test_telephony_command_refused`: the lines the pass-through takes and
  refuses, and that a refused one never reaches the modem.

Every call test runs on a fake modem with made-up numbers. On the phone,
nothing is dialled or answered by a test, and an emergency number is
never dialled.

!!! warning "Trap: `AT+ICF`"
    Never send it: `AT+ICF=3,0` cut the link until the modem was powered
    off and on. The modem's `2,2` matches the chip's 8N1.

!!! warning "Trap: band and mode experiments"
    `AT+CNMP`/`AT+CNBP` can leave the modem searching forever, drawing
    ~80 mA and not answering. The program's setup restores them at start.

!!! warning "Trap: a guessed PIN"
    Three wrong PINs block the SIM. Tests never send a PIN that is not
    known to be right.

!!! info "Why the modem does not sleep"
    Both ways of letting it sleep (its own and DTR's) proved unreliable:
    it missed wake-ups.
