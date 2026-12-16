# Calls on screen

A call is shown on the system UI's own screen, never an app's: a full
screen of layer 5
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)),
over every other screen, the alarm's ringing screen included, until the
call ends. It reads Telephony's `call` topic
([RFC 0030](https://github.com/pnut-labs/design/blob/master/rfcs/0030-telephony.md),
[Telephony](../subsystems/telephony.md#calls)): a call ringing here and a
call the Phone app dials ([Phone](../apps/phone.md)) both come up on it.
From it the owner answers, declines or ends a call, mutes it, holds it,
steps the call volume and sends tones.

| Part | Code |
|---|---|
| The call screen: the topic read, its states, keys and taps, the ring, Call ended | [`src/ui/callscr.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/callscr.c), [`callscr.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/callscr.h) |
| Full screens on the stack: `ui_under()`, `ui_arm()`, `ui_by_hand()` | [`src/ui/ui.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/ui.c), [`ui.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/ui.h) |
| The key in flight forgotten (`input_forget()`) | [`src/ui/input.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/input.c) |
| An alarm ringing answered for the call (`ring_snooze()`) | [`src/ui/ring.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/ring.c) |
| The words | `src/ui/text.h`, `po/pnut-ui/` |

Interfaces: [Telephony](../interfaces/telephony.md),
[Contacts](../interfaces/contacts.md), [Audio](../interfaces/audio.md),
[Haptics](../interfaces/haptics.md).

## Over every screen

The call screen is a **full** screen, as the alarm's ringing screen is
([Clock](../apps/clock.md#when-it-rings)):

- **It takes every key.** Home (Alt + Backspace held) and the
  notification centre (Alt + N, a tap on the header) do nothing while the
  call is under way; on Call ended they close it, as any key does. No
  options open over it.
- **It goes over every screen,** the ringing screen included. An alarm
  that rings during a call goes beneath the call's screen, and shows
  once the call's screen goes.
- **A screen that comes while it is up goes beneath it** and every other
  screen of layer 5, not between them (`ui_under()`): an app's first
  screen, its Opening, its failure, the SIM PIN. Notifications' questions
  wait until layer 5 is gone.
- **The stack has three places past its 8** (`UI_DEPTH_OVER`), for
  layer 5: a call's screen, the ringing screen and the SIM PIN beneath
  them. Only a full screen is pushed into them; another screen takes one
  only when it goes beneath a screen of layer 5.
- **It comes and goes with a full refresh.** While it is up it keeps one
  layout, changed in place as the call moves on. Only what differs
  reaches the glass: a key that changes nothing costs no refresh.
- **Once it goes,** the screen beneath takes no key or tap until the
  glass shows it and 500 ms more.

## Which call it shows

The topic carries the call under way, or else the last one. A new reader
gets the topic's last event, however old.

- **A call seen under way** (ringing here, dialled, ringing there or
  answered) is the one shown. The screen stays up until the call ends,
  then shows Call ended (below).
- **A call that ended before the screen saw it under way** is never
  shown. So when the UI starts, the topic's last call shows only if it
  is still under way.
- **The number** is Telephony's `CallInfo`, asked at each new call. The
  caller's number can come after the ring: the topic then announces the
  call again with `number_known`, and the screen asks again.
- **The name** is Contacts' `Match` on that number
  ([Matching a number](../subsystems/contacts.md#matching-a-number)),
  asked again when the number changes. A number no contact holds has no
  name.
- **The first draw waits for the name,** 0.3 s at most
  (`CALLSCR_NAME_MS`). Then the screen comes up with the number, and the
  name is drawn in place when it comes. A call that ends while its name
  is awaited shows Call ended at once, unless it was missed or declined:
  then it is never shown.
- **An answer for another call,** or one that comes once the call's
  screen has gone, changes nothing; one that comes while Call ended
  shows is drawn on it. The screen counts the calls it saw under way,
  since Telephony's ids start from 1 again when it restarts.

!!! info "Why wait for the name"
    Drawn at once, the screen would show the number, then the name a
    moment later: a second redraw, most of a second on e-paper
    ([E-paper redraw rules](epaper.md)).

## Its states

Each state is one of the design's boards (its name in the Board column).
Every state has the header, with a phone for its icon, and the softkeys;
the left softkey is blank.

| The topic's state | Board | Title | Under the header | Softkeys |
|---|---|---|---|---|
| `INCOMING`, ringing here | T15 | "Incoming call" | "CELLULAR", the name, the number, in the middle of the screen | Answer, Decline |
| `DIALING` | PH17 | "Call" | "CALLING · CELLULAR", the name, the number, "Calling…"; the tiles | the Keypad (grey), End |
| `ALERTING`, ringing there | PH18 | "Call" | "RINGING · CELLULAR", the name, the number, "Ringing…"; the tiles | the Keypad (grey), End |
| `ACTIVE`, in a call | PH6 | "Call" | "IN A CALL · CELLULAR", the name, the number, "Started 14:05 · 2 min"; the tiles | the Keypad, End |
| The keypad, over a call answered | PH21 | the name, and the minutes at the right | the number and "in a call", the tones sent, the 12 keys | Hide, End |
| `ENDED` | PH19 | "Call" | how it ended, the name, the number, when; no tiles | Close |

- **The other end:** the name in large, the number under it. With no
  name, the number takes the name's place; with no number, "Private
  number". The number is grouped as the Phone app groups it: after a
  `+`, two digits for the country code, then threes from the end. One
  with other marks, or of under 5 digits, is shown as it is.
- **"Started …"** says when the call was answered, by the wall clock, and
  how long it has lasted: "under 1 min", "4 min", "1 h 12 min". The time
  it was answered is worked out once, so the wall clock set mid call (the
  network's time came) leaves it as it was; the length is the monotonic
  clock's. The line changes once a minute, at the call's minute, not the
  clock's. With the clock not known yet, the time is "—".
- **"Calling…" and "Ringing…"** are bold. Ringing here has no such line.

## Keys and taps

| Key or tap | Ringing here | Dialled, ringing there, in a call |
|---|---|---|
| Enter, or the middle softkey (F2) | answers | opens the keypad, once answered; before, nothing (its softkey grey) |
| Q, Backspace, or the right softkey (F3) | declines | ends the call |
| E | nothing | flips the tile focused: Mute, or Hold once answered; nothing on Volume |
| A, D | nothing | the focus to the tile on the left or right, stopping at the ends |
| W, S | nothing | the call volume a step up or down |
| A tap on a tile | (no tiles) | focuses it and flips it, as E |
| A tap on a softkey | its key | its key |
| Any other key | nothing | nothing |

- **Enter and F2 act when let go,** or once held a second (the full
  screen's hold, as on the ringing screen): either way they answer, or
  open the keypad.
- **E is not Enter here.** Elsewhere Enter is E's primary action; on a
  full screen it stays Enter, so E flips a tile and Enter opens the
  keypad. E never answers.
- **Alt + Backspace** held half a second is Home, which does nothing
  here. Let go sooner it is back, as Backspace, and ends or declines the
  call.

### The tiles

Mute, Volume and Hold are under the call from the moment it is dialled
or answered, never while it rings here. Mute is focused at first; the
tile focused is inverted.

| Tile | Shows | E, or a tap |
|---|---|---|
| Mute | "On" or "Off", as the topic's `muted` says | asks Telephony's Mute, the other way |
| Volume | the call volume in fives: "3 / 5" | nothing: W and S step it |
| Hold | "Not yet", grey, until the call is answered; then "On" or "Off", as the topic's `held` says | asks Telephony's Hold, the other way, once answered |

- **Mute and Hold show what the topic says,** never the key: the tile
  changes once Telephony has done it. A request Telephony refuses is
  logged with its call's id, and the tile stays as it was.
- **The call volume** is Audio's setting `volume.call`, 0 to 10, 6 by
  default ([Volumes](../subsystems/audio.md#volumes)). W and S step it
  by 2, never past 0 or 10, and write it through Settings, so the next
  call keeps it; Telephony sets the modem's speaker gain from it. The
  tile shows it in fives, (volume + 1) / 2. A step is shown at once; one
  Settings refuses goes back to the setting's value. Without Settings
  the tile shows the default, and a step is not taken.
- **Grey** is the design's light grey: at one bit, a dotted frame. The
  Keypad softkey, nine dots, is grey the same way until the call is
  answered.

### The keypad

Enter or the middle softkey, once the call is answered, opens the keypad
over it (PH21). The header has the other end's name (or number) and the
minutes; under it the number and "in a call", "TONES SENT" ("letter keys
send digits"), the last 10 tones sent, and the 12 keys with their
letters.

- **The keys type while it is open:** a letter comes as itself, and never
  repeats when held.
- **A letter key sends the digit or symbol printed on it,** as Phone's
  Dial types it (`keymap_printed()`): W 1, E 2, R 3, S 4, D 5, F 6, Z 7,
  X 8, C 9, A `*`, Q `#`. A letter whose symbol is not a tone sends
  nothing, O's `+` among them.
- **A tap on one of the 12 keys** sends its tone.
- **Each key is one `SendTones` of one tone,** and goes only once the
  call is answered and only from a person's own key or tap (below).
- **Enter, or the middle softkey (Hide), hides it.** The tones stay for
  the call and show again when it opens. The right softkey ends the
  call. Q is `#` here, not End; W and S step no volume; Backspace does
  nothing.
- **The tones sent are kept for the call** (the last 32) and shown (the
  last 10). They are wiped when the call ends, when a new call comes,
  and when Telephony goes. A new call closes the keypad, its typing with
  it.

## The ring

A call ringing here rings until it stops ringing: answered, declined,
missed or ended.

- **The sound** is Audio's built-in `ring`, of the use `RING`
  ([The built-in sounds](../subsystems/audio.md#the-built-in-sounds)):
  played at once, then again every 2.5 s (`CALLSCR_RING_MS`), never
  looped. Once the call stops ringing, the last sound is stopped by its
  handle.
- **The vibration** is Haptics' ring effect, of the use `RING`
  ([Haptics](../subsystems/haptics.md)), started once and stopped by its
  use.
- **Under Do not disturb**
  ([How loud](../subsystems/notifications.md#how-loud)), a call rings
  silently: no sound and no vibration, the screen as ever. The screen
  reads Do not disturb from Notifications' topic, and looks again before
  each 2.5 s ring: switched on mid ring, it stops the ring.
- **An alarm ringing** when a call rings here is answered as any key on
  its screen would answer it (`ring_snooze()`): an alarm snoozed, a timer
  stopped, an alarm with no snooze left still ringing. The call's screen
  goes over the alarm's.
- **Haptics reached with nothing ringing:** its ring is stopped, should a
  system UI before this one have left it on. As the UI stops, a ring is
  stopped.

!!! info "Why again every 2.5 s, never looped"
    A ring played again by the system UI stops when the UI does: it can
    never outlive it
    ([RFC 0032](https://github.com/pnut-labs/design/blob/master/rfcs/0032-audio.md)).

## Call ended

Once a call seen under way ends, Call ended (PH19) says how it ended,
who, and when.

| The topic's reason | Label |
|---|---|
| `BUSY` | "BUSY · CELLULAR" |
| `NO_ANSWER` | "NO ANSWER · CELLULAR" |
| `FAILED` | "CALL FAILED · CELLULAR" |
| `LOST`, the call never answered | "CALL FAILED · CELLULAR" |
| `LOST` once answered, and every other | "CALL ENDED · CELLULAR" |

- **When:** for a call answered, from and to by the wall clock, and how
  long: "14:05 – 14:09 · 4 min". For one never answered, the time it
  rang or was dialled.
- **No tiles and no middle softkey;** the right one is Close.
- **It closes after 5 s** (`CALLSCR_ENDED_MS`), or at any key, Close
  among them; a tap on the header or the softkeys is a key too, and a
  tap elsewhere does nothing. It takes no key in its first 500 ms on the
  glass (below).
- **A call missed or declined** shows no Call ended: the screen goes at
  once. Contacts posts the missed call
  ([The missed-call notification](../subsystems/contacts.md#the-missed-call-notification)).
- **A new call over Call ended** takes its place, armed afresh.

## Armed: no key pressed before it

A full screen takes no key or tap until the glass shows it and
**500 ms** more (`UI_ARMED_MS`), and none pressed before it
(`ui_arm()`, `input_forget()`): neither the short press of a key let go
after it came, nor its hold, nor a repeat, nor a tap whose finger was
down before it. The call screen is armed:

- as it comes up;
- when a new call comes while it shows another, or the last one's Call
  ended: the same screen, made new;
- when Call ended first shows.

Once it goes, the screen beneath takes nothing until the glass shows it
and 500 ms more.

!!! info "Why"
    A key meant for the screen beneath, or for the last call, must not
    act on this one. Enter pressed to snooze an alarm must not answer
    the call that comes over it; Enter pressed as the other end hangs up
    must not answer the next call.

!!! warning "Trap: armed when the key came, not when it was pressed"
    The arming was first checked when a key was handed out. On a full
    screen Enter and the middle softkey send their short press only when
    let go, so Enter pressed to snooze an alarm just as a call came, and
    let go once the call's screen took keys, answered the call.
    `input_forget()` now drops the key in flight, and a touch under way,
    whenever a full screen is armed.

## Keys from the developer's shell

A key from the shell's virtual keyboard
([Keys from the shell](input.md#keys-from-the-shell)) **may end or
decline a call, never answer one.** Answering, opening the keypad, a
tone, Mute and Hold ask `ui_by_hand()`, true only while the system UI
handles a person's own key or tap
([RFC 0027](https://github.com/pnut-labs/design/blob/master/rfcs/0027-input.md)).

| Refused from the shell | Taken from the shell |
|---|---|
| Answer: Enter, the middle softkey, either held | Decline and End: Q, Backspace, the right softkey |
| The keypad opened: Enter, the middle softkey | The focus: A, D |
| A tone: a letter on the keypad | The call volume: W, S |
| Mute and Hold: E | Hide, and Close |

A refused key does nothing, and logs nothing. Taps cannot come from the
shell, and a softkey tapped sends its key while the tap is handled, by
hand. The shell's own `telephony answer` and `telephony hangup`
([telephony](../getting-started/shell.md#telephony)) ask Telephony
directly, as commands a developer types; the screen shows what the topic
then says.

!!! info "Why"
    Answering, tones, Mute and Hold reach the other end or the call, so a
    key the shell types does none of them: only a person's own key or tap
    does. End and Decline only stop a call; the focus, Hide and Close
    change this screen alone, and W and S the call volume's setting.

## When Telephony goes

- **Telephony gone with a call under way:** its connection lost, no
  topic will say that the call ended. The screen takes the call as lost
  and shows Call ended ("Call ended" if answered, else "Call failed"),
  closed after its 5 s, so the full screen, which takes even Home, is
  never left up. A call ringing here is lost the same way, its ring
  stopped.
- **Telephony started again:** its ids start from 1 again. A call under
  way with the id of one that ended, or ringing or dialled after its call
  had moved on, is a new call: its number asked again, the screen armed
  afresh.
- **A stale call when the UI starts:** the topic's last event can be a
  call under way whose Telephony is gone. The screen shows it, and if
  Telephony is not reached within **5 s** of the UI's start
  (`CALLSCR_REACH_MS`), takes it as lost: Call ended, then closed.
- **The UI started again mid call:** the call is shown again, with its
  minutes and its name.
- **Contacts gone** while its `Match` is out: the call shows its number,
  and the name is asked again once Contacts is back. A `CallInfo` cut off
  the same way is asked again once Telephony is back.

## Logging and the tones

- **The tones are never logged,** at any level, nor written anywhere:
  they are often a bank's or a voicemail's PIN. Kept in memory for the
  call alone, they are wiped (`explicit_bzero()`) when it ends.
- **The number** is logged at debug only; the name is not logged
  ([What never goes in the log](../architecture/logging.md#what-never-goes-in-the-log)).
- **Warnings** carry at most a status and the call's id: never its
  number.

## Languages

Every word of the call screen is marked in `src/ui/text.h` and
translated into Polish and French in `po/pnut-ui/`. The translations are
machine-written, for a native speaker to check. `test_ui_langs` draws the
screen in both, to see that the longer words fit: ringing here, in a
call, the keypad with tones sent, and Call ended for a call never
answered (`tests/screens/pl-call-*.png`, `fr-call-*.png`). See
[Languages](languages.md).

## Timings and limits

| What | Value |
|---|---|
| The first draw waits for the name | 0.3 s at most |
| The ring played again | every 2.5 s |
| Call ended shown | 5 s, or until a key |
| A full screen made new takes no key or tap | until the glass shows it, and 500 ms more |
| Enter or the middle softkey held | 1 s |
| Telephony not reached after the UI starts: a call under way lost | 5 s |
| A request to Telephony, Contacts, Audio or Haptics, its time-out | 5 s |
| A step of the call volume | 2 of 10; shown in fives |
| The number; the name | 32 bytes; 64 bytes |
| Tones kept; shown | the last 32; the last 10 |
| Screens of layer 5 past the stack's 8 | 3 |

The times are `CALLSCR_*` in `src/ui/callscr.h`, `UI_ARMED_MS` in
`src/ui/ui.h` and `KEYMAP_HOLD_MS` in `src/ui/keymap.h`.

## Tests

[`tests/unit/test_ui_callscr.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_ui_callscr.c)
runs the screen on the test's loop against a fake Telephony, Contacts,
Audio, Haptics, Notifications and Time, and a real Settings with Audio's
settings registered. Nothing dials, and the numbers and names are made
up.

| Test | Covers |
|---|---|
| `test_call_incoming`, `test_call_decline` | ringing here: E does not answer; Enter, the middle softkey tapped, Enter held a second answer; Q and the right softkey decline |
| `test_call_outgoing` | dialled, ringing there, answered: one screen, changed in place |
| `test_call_private`, `test_call_waits`, `test_call_match_late`, `test_call_info_late` | "Private number", the number known late, the wait for the name, late answers dropped |
| `test_call_restart`, `test_call_unreached`, `test_call_tel_gone`, `test_call_contacts_back` | the UI started with a call ended or under way; Telephony not reached; Telephony gone and back, its ids from 1; Contacts back |
| `test_call_minute`, `test_call_started_kept` | the minute's tick; the answered time kept as the wall clock moves |
| `test_call_tiles` | Mute, Hold (grey before the answer), the volume through Settings |
| `test_call_keypad` | the keypad: letters and taps as tones, Hide, End |
| `test_call_ended` | Call ended: its reasons, its arming, its 5 s |
| `test_call_ring`, `test_call_snooze`, `test_call_beneath_both` | the ring, silent under Do not disturb; an alarm snoozed, or beneath the call; an app's screen beneath both |
| `test_call_rearm`, `test_call_forget` | a new call over the screen; a key pressed before the screen was armed |
| `test_call_quiet` | only what changes reaches the glass |
| `test_call_shell_keys` | the shell's keys end and decline, and answer, open, tone, mute or hold nothing |

The pictures, in `tests/screens`: `call-incoming.png` and
`call-incoming-private.png` (T15), `call-calling.png` (PH17),
`call-ringing.png` (PH18), `call-active.png` and
`call-active-muted-held.png` (PH6), `call-keypad.png` (PH21),
`call-ended.png` and `call-ended-busy.png` (PH19).
