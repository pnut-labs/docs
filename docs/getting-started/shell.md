# The shell over serial

The T-Deck Max's NuttShell is on its USB Serial/JTAG port,
`/dev/ttyACM0` on Linux. Any terminal works (`picocom /dev/ttyACM0`); for
scripts and tests, two tools in pnut-os's `tools/device/` (they need
pyserial):

```sh
python3 tools/device/nsh.py "uname -a" "free" "logs warning"
python3 tools/device/uiscreen.py -o shot.png "keys alt+enter" "keys s"
```

`nsh.py` sends each command and prints its output up to the next prompt.
It stops at the first command whose prompt does not come back within
`--timeout` (10 s), lists the commands not sent, and exits with 1; a
command that fails on the device does not change the exit status.
`uiscreen.py` runs its commands, then saves what the screen shows as a
PNG; when a command prints a `keys:` or `nsh:` error, it stops there and
saves nothing. Close any other serial monitor first.

Screenshots and command output stay on your computer: they can show
neighbours' network names, real messages, contacts and positions.

## What a command may do

A command typed in a **developer's shell** may do what the system UI may
([RFC 0012](https://github.com/pnut-labs/design/blob/master/rfcs/0012-developer-access.md)):
read and change every setting, but never learn a secret's value.
Telephony's Hold, which puts a call on hold, is not the shell's: only
the system UI may. The developer's shells are NxInit's services `console` and `adbd`
(`CONFIG_PNUT_SETTINGS_SHELLS`); a command counts as theirs when Service
states finds the shell among its parents.

Most of pnut-os's commands are a client of one service, with an event
loop of their own: each asks, prints the answers, and ends. `keys` and
`screen` work on the devices directly, `adbkeys` on adbd's files,
`radiobench` on the network, and `chessbench` only computes. A command's
stack, 8192 bytes, is taken from the heap only while it runs
(`CONFIG_PNUT_COMMANDS_STACKSIZE`). They are built with
`CONFIG_PNUT_COMMANDS`; some only with the program they talk to.

Some act for real: `messages send` and `messages again` send, `radio send` and
`mesh advert` transmit, `mesh identity new replace` makes the owner another
node, whom others have to add again, `telephony pin` hands the SIM a code,
`telephony answer` and `telephony hangup` answer and end a call, and
`telephony at` reaches the modem, with commands that only read. `contacts`,
`messages` and `location` print the owner's data. On a phone in use, keep to
made-up data and to commands that only read.

What came from outside the phone, a name or a text, is printed with each
control character and each broken one as `?`, since a terminal would obey some
of them
([`outside.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/outside.h)).

NuttX's own commands work as usual: `free` shows both heaps
([Memory](../architecture/memory.md)), `dmesg` the RAM log.

## pnut-os's commands

The code is in
[`src/commands/`](https://github.com/pnut-labs/pnut-os/tree/master/src/commands),
one file each. Given arguments it does not take, a command prints its
usage, shown below as the code prints it; "always" means whenever the
commands are built.

| Command | Does | Built with |
|---|---|---|
| [`adbkeys`](#adbkeys) | the computers adb lets in | adbd's key check (`CONFIG_ADBD_AUTH_PUBKEY`) |
| [`audio`](#audio) | what plays, a built-in sound, a stream, the media volume | the media program |
| [`alarm`](#alarm) | Time's alarms: listed, set, removed, stopped, snoozed, tried | always |
| [`chessbench`](#chessbench) | Chess's engine, measured | Chess's library |
| [`clock`](#clock) | the time, where it came from, and the time set | always |
| [`contacts`](#contacts) | the address book and the call history | the data program |
| [`haptics`](#haptics) | the vibration motor | always |
| [`keys`](#keys) | keys pressed as the keyboard's driver gives them | the system UI |
| [`location`](#location) | where the device is | the sensors program |
| [`logs`](#logs) | the log kept in files, and the crash reports | always |
| [`mesh`](#mesh) | the LoRa mesh: its state, nodes, channels, the owner's node | the mesh program |
| [`messages`](#messages) | the messages store | always |
| [`motion`](#motion) | what the motion sensors tell | Motion |
| [`notify`](#notify) | notifications | always |
| [`radio`](#radio) | the LoRa radio | the radios program |
| [`radiobench`](#radiobench) | the Radio app's network and decoder, measured | the Radio app's library |
| [`screen`](#screen) | the framebuffer as a picture | the system UI |
| [`settings`](#settings) | any program's settings | always |
| [`telephony`](#telephony) | the modem, the SIM's PIN, an AT command, a call answered or ended | always |
| [`uidemo`](#uidemo) | an app showing one of the system UI's templates | the system UI |
| [`wifi`](#wifi) | Wi-Fi's state, a scan, a network joined and left | always |

### adbkeys

```text
Usage: adbkeys
       adbkeys allow <n>
       adbkeys clear
       adbkeys forget
```

adbd keeps the key a new computer offers in `keys.new`, beside the others
waiting; one is let in once its line is in `/var/lib/adb/keys`. With no
arguments, the computers let in and those waiting, numbered, each with
its fingerprint: the MD5 of the key, as Android shows it. On the
computer:

```sh
cut -d' ' -f1 ~/.android/adbkey.pub | base64 -d | md5sum
```

`allow <n>` lets in the one waiting with that number; `clear` drops
those waiting; `forget` lets none in any more, and asks first.
See [adb over Wi-Fi](adb.md).

### alarm

```text
Usage: alarm [list [<app>]]
       alarm add <app> <id> <HH:MM>|+<s>|@<utc> [<option>...]
       alarm remove <app> <id>|all
       alarm stop [<app> [<id>]]
       alarm snooze <app> <id> [<min>]
       alarm test [<s>] [notify]
  options: days=mon,tue,...|weekdays|daily date=YYYY-MM-DD notify
           snooze=<min> label=<text> channel=<name> off
```

Any app's alarms. When: `HH:MM`, a wall time in the phone's zone;
`+<s>`, a timer; `@<utc>`, an instant. `stop` ends a ring or a snooze,
or all of them. `test` sets the Clock app's alarm 9999 to ring in 10
seconds, or the seconds given. See [Time](../subsystems/time.md).

### audio

```text
Usage: audio
       audio play <sound> [<use>] [loop]
       audio stream <http://url> [<use>]
       audio stop <handle>
       audio volume <0-10>
  sounds: ls /usr/share/sounds (click error notification ring alarm)
  uses: media interface notification ring alarm (a stream: media)
  a stream replaces the one playing; audio says how it goes
  volume: the media volume, as an app sets it; prints the volume in effect
  volumes, 0-10: settings set audio volume.ring|volume.media <n>
```

What plays, a built-in sound played (its handle printed) and stopped, a
stream of MP3 played from an `http://` URL at a public address, and the
media volume set as an app sets it. See [Audio](../subsystems/audio.md#the-shell).

### chessbench

```text
usage: chessbench [-t kb]
       chessbench [-t kb] levels [1-8]
```

[Chess](../apps/chess.md#the-engine)'s engine on six fixed positions, without
the app. With no arguments, each is searched to a fixed depth, and it prints
the positions looked at, the time and the positions a second. The counts are
the same on any computer; only the time differs. `levels` asks for a move at
each level, or at the one given, as a game would: the time, the depth
reached, the move. At levels 6 to 8 a move takes up to 5, 10 and 20 s, so all
of them take a few minutes. `-t` sets the engine's table, in KB (0 for none).
The search runs on a thread of its own, whose stack is as large as the app's
worker's (`CONFIG_PNUT_APP_CHESS_ENGINE_STACKSIZE`, 16384 bytes). Ctrl-C does
not stop it on the phone (below).

### clock

```text
usage: clock                        the time
       clock <seconds since 1970>   set it
```

The time in UTC, the seconds since 1970, and where it came from:

```text
nsh> clock
2026-06-01 12:00:07 UTC (1780315207), from NTP
```

It may also be `from the mobile network`, `from the satellites`,
`set by the owner`, `kept from before the power went`, or `not set`. With a
number it sets the time as the owner would, from 1 January 2020 to 1 January
2100; the next reading of a source takes its place. On a computer `date +%s`
prints the number. See [Time](../subsystems/time.md).

### contacts

```text
usage: contacts                           every contact
       contacts show <id>                 one, whole
       contacts add <name> [<number>|<mesh>:<node>]...
       contacts delete <id>
       contacts match <number>
       contacts match <mesh> <node>
       contacts calls [<n>]               the newest n
       contacts forget <call>|all
```

`add` takes numbers and [LoRa nodes](../subsystems/contacts.md#lora-nodes), a
node as its mesh, a colon and its id (`org.example.mesh:hut-7`,
`org.pnut.mesh.mc:<64 digits>`). The first
number is the contact's default. `match` names the contact a number, or a node,
is. `show` prints a node's id whole. `calls` shows the newest 20 calls, or n.
See
[Contacts](../subsystems/contacts.md).

### haptics

```text
Usage: haptics
       haptics effect <name> [<use>]
       haptics pattern <ms>:<strength 0-100> ...
       haptics stop [<use>]
  effects: tick click double notification ring alarm success error
  uses: app interface notification ring alarm
  strength: settings set haptics strength weak|medium|strong
```

With no arguments, what plays. An effect plays as its own use by default
(ring, alarm and notification theirs, the others `app`), a pattern as
`app`. See [Haptics](../subsystems/haptics.md).

### keys

```text
usage: keys <key>...
  a character; enter bs space find f1 f2 f3;
  alt+<key> shift+<key> find+<key>; hold+<either>;
  text <word>
```

Keys are written to the shell's virtual keyboard, the uinput keyboard
(`/dev/ukeyboard`), one event at a time. Input marks each as the shell's
([Keys from the shell](../system-ui/input.md#keys-from-the-shell)).
`hold+` holds a key or a chord for 0.6 s (`hold+alt+bs`: Home);
`text <word>` types the word's characters. The image needs
`CONFIG_UINPUT_KEYBOARD`, as the T-Deck Max's has; without it, `keys`
says so.

A key from the shell never places a call, sends an SMS or sends the
SIM's PIN: Phone, Messages and the SIM PIN screen act only on a
person's own key or tap. Nor does it answer a call, send a tone, or mute
or hold one; it may end or decline one
([Calls on screen](../system-ui/calls.md#keys-from-the-developers-shell)).
The shell's own `telephony pin`,
`telephony puk`, `telephony answer`, `telephony hangup` and
`messages send` stay, as commands a developer types.

### location

```text
usage: location
       location now [<metres>] [<seconds>] [approximate]
       location follow <seconds> [<for seconds>]
```

With no arguments, the receiver's state. `now` waits for a position at
least as accurate as asked (any by default), within the time given (60 s
by default). `follow` prints positions at an interval, for 60 s or the
time given (0 for ever). Positions are precise unless asked
`approximate`. See [Location](../subsystems/location.md).

### logs

```text
Usage: logs [<level>] [<service>]
       logs crashes
       logs crash <name>
  level: debug, info, notice, warning, error, crit, alert, emerg
```

The lines Log kept across restarts, oldest first: those of a level and
worse, of a service or program as named in them. `crashes` lists the
crash reports, newest first; `crash <name>` shows one whole. `dmesg`
shows the RAM log. See [Logging](../architecture/logging.md).

### mesh

```text
usage: mesh [-m <mesh>] nodes [<n>]
       mesh [-m <mesh>] node <id>
       mesh [-m <mesh>] channels
       mesh [-m <mesh>] add "#name"
       mesh [-m <mesh>] add <name> <key>
       mesh [-m <mesh>] add <link>
       mesh [-m <mesh>] leave <id>
       mesh [-m <mesh>] advert [near]
       mesh [-m <mesh>] identity
       mesh -m <mesh> identity new [replace]
       mesh                                the one that is on
```

[The mesh layer](../subsystems/mesh.md) from the shell. `-m`, before the rest,
names a mesh by its id, such as `org.pnut.mesh.mc`; without it, it is the one
that is on.

- **`mesh`** alone: which mesh is on and its state, the owner's node, how many
  nodes were heard: those never heard do not count. It may say what was before
  for up to 2 s; `messages transports` is right at once. With no mesh program it
  says so after 5 s.
- **`nodes`** shows the newest 20, or n, the one heard last first. A node
  takes two lines, its whole id first, to be copied into `contacts add` or
  `messages send`. Times are UTC. A node that was never heard says so, and comes
  last: a contact's, or one you only wrote to. They count in the "n of m nodes"
  at the end.
- **`channels`:** each one's id, name and kind. The id is the peer for
  `messages send`.
- **`add`** joins a channel by
  [one of three things](../subsystems/meshcore.md#channels). One that is joined
  already is answered the same way. A `#name` stands in quotes, and so does a
  key with spaces. A name that
  [nobody can read](../subsystems/mesh.md#names-that-nobody-can-read) is
  refused.
- **`leave`** takes the id. The conversation stays.
- **`advert` transmits:** it tells the whole mesh of the owner's node, or with
  `near` the nodes in range. It needs the time (`clock`).
- **`identity new`** makes the owner's identity at once, on a phone too:
  typing the command stands for the shake that a screen asks for. **With
  `replace` the old one is lost for good.** Where the file of the keys does
  not open, `replace` gives up all that is in it: every channel's key, and the
  other meshes' identities.

`add`, `leave`, `advert` and `identity new` that get
[no answer in time](../subsystems/mesh.md#no-answer-in-time) say that it may
still be done, and which command shows it.

A key or a link is never printed, and is wiped from the command's memory once
it is read. But a shell with a history keeps the line: the simulator's has 16,
which arrow-up brings back; the phone's image has none.

### messages

```text
usage: messages                             the conversations
       messages show <conversation> [<n>]   its newest n
       messages send [-g] <transport> <peer> <text>...
                                            -g: into a group
       messages again <conversation> <message>
       messages transports
       messages read <conversation>         mark it read
       messages delete <conversation> [<message>]
```

`show` gives the newest 20 messages, or n, with their status, and a mesh's
hops and signal. `send` stores a message to send, its words joined with a
space, and prints how it is now ("Now queued") and how long the store took.
With `-g` a new conversation is with a group, such as a mesh's channel; it is
not needed where the transport
[described](../subsystems/messages.md#6-describe-groups) the channel, and
changes nothing of a conversation that is there. `again` sends one that
failed, or is not known to be sent, once more. **Both really send.**
`transports` lists how messages can travel, how each way is now, and how long
a text it takes. `delete` deletes a message, or the whole conversation. See
[Messages](../subsystems/messages.md).

To a mesh, a text with a tab or a broken character is refused, and nothing is
stored ([Clean texts](../subsystems/messages.md#clean-texts)):

```text
messages: not sent: a character of the text is broken or cannot be seen, such as a tab
```

### motion

```text
usage: motion
       motion watch [<for seconds>]
```

With no arguments, what Motion can tell: still or moving, the facing,
today's steps, the activity. `watch` prints their changes and the
gestures as they come, for 60 s or the time given (0 for ever). See
[Motion](../subsystems/motion.md).

### notify

```text
Usage: notify [history|clear|asks]
       notify post <app> <channel> <title> <text>
       notify dismiss <id>
       notify answer <app> deny|ask
Only the owner allows an app, on the screen.
```

With no arguments, the notifications posted. `history` lists the
dismissed ones; `clear` dismisses all but the ongoing ones; `asks` lists
the apps waiting for an answer; `answer` refuses one (`deny`), or has the
owner asked again (`ask`). Nothing typed here allows an app
([Permissions](../apps/permissions.md#testing)). Do not disturb is
a setting: `settings set notifications dnd true`. See
[Notifications](../subsystems/notifications.md).

### radio

```text
usage: radio
       radio listen <MHz> <kHz> <sf> [<option>...]
       radio send <MHz> <kHz> <sf> <text> [<option>...]
options: cr=<5-8> sync=<byte> pre=<symbols> power=<dBm>
         crc=on|off iq=normal|inverted
         duty=<listen ms>:<sleep ms> time=<s>
```

With no arguments, the radios' state. `listen` prints the packets heard;
`send` sends one packet. The defaults: `cr=5`, `sync=0x12`, `pre=16`,
`power=14`, `crc=on`, always listening, and listening for 60 s (`time=0`
for ever, a day at most). The radio is the first Board names.

The shell may open it only while no program has LoRa
(`settings set radio lora.app off`), and Radio sends nothing before a
region is set (`settings set radio region EU868`); then it checks each
send against the region's band plan. **`send` really transmits**, but in the
simulator, where it goes to the
[other copies](../subsystems/radio.md#the-simulated-radio). See
[LoRa](../subsystems/radio.md).

### radiobench

```text
Usage: radiobench list
       radiobench search <words>
       radiobench play <n|url> [seconds, 20]
  n: a station's number in list; url: an http:// stream, a local one too
```

The [Radio app](../apps/radio.md)'s network and MP3 decoder, measured
without its screens and without Audio's output. `list` gives the Radio Browser directory's
most voted stations, `search` those whose name has the words. `play`
fetches a station of `list` (its number) or a stream's `http://` URL and
decodes it for 20 s or the seconds given, its samples thrown away; once a
second and at the end it prints what came and what it cost, as if a
player's 2-second buffer were played. Ctrl-C does not stop it on the
phone (below).

The directory's servers and its stations are reached at public addresses
only; a URL typed here may be a local one. Wi-Fi is not checked: the
stream goes over whatever link Network gives, mobile data too.

### screen

```text
screen [<device>]
```

What the screen shows: the framebuffer (`/dev/fb0` by default) as a
1-bit PBM picture (P4), in base64 between `-----BEGIN SCREEN-----` and
`-----END SCREEN-----`, for a computer to read from the console
(`uiscreen.py` does). It is what the system UI drew last; on e-paper, the
glass catches up within a refresh. It prints no usage.

### settings

```text
usage: settings list <owner>
       settings get <owner> <key>
       settings set <owner> <key> <value>
       settings reset <owner> [<key>]
```

`list` gives every key of an owner and its value, `set` takes a value as
its type takes it, `reset` puts one key, or all, back to the default. An
owner's settings exist once the owner has registered them; a secret's
value is never shown. One that `list` shows as `(secret, kept on a reset)`
stays when the owner's settings are reset. See
[Settings](../subsystems/settings.md).

### telephony

```text
usage: telephony                     the state
       telephony pin <PIN>           the SIM's PIN
       telephony puk <PUK> <PIN>     its PUK, and a new PIN
       telephony at <command> [<ms>] one AT command
       telephony answer              answer the call ringing here
       telephony hangup              hang up, or decline, the call
```

`answer` and `hangup` act for real, on the call under way (id 0):
`answer` takes the call ringing here, `hangup` ends the call, or declines
one ringing here. Each prints `The modem took it: the call topic says
what follows`, or Telephony's refusal, such as no call. The shell never
dials, and Hold is the system UI's alone.

`at` passes one AT command through and prints its answer, waiting 10 s,
or the milliseconds given (1 to 180000). Only commands that read pass:
`AT` and `ATI`; `AT+<NAME>?` and `AT+<NAME>=?`, but not `AT+COPS=?`; and
`AT+CSQ`, `AT+CLCC`, `AT+SPIC`, `AT+CEER`, `AT+CGMR`, `AT+CGMI` and
`AT+CGMM`. Anything else is refused *Invalid*: a set form, a dial, a
second command after `;`, a space. The phone's and the SIM's identities
and the network's supplementary services never pass, in any form. See
[Telephony](../subsystems/telephony.md) and the modem's traps in
[Device and tooling traps](../traps.md).

### uidemo

```text
usage: uidemo list|detail|empty|confirm|busy|conversation|form|choice|editor|reader|month
```

An app from the shell, `org.pnut.demo`, showing one of the system UI's
templates with made-up content; it prints every event, and Back on its
screen leaves. What each argument shows is in
[Templates](../system-ui/templates.md#trying-them-uidemo).

### wifi

```text
Usage: wifi
       wifi scan
       wifi join <name> [<passphrase>]
       wifi leave
       wifi known
       wifi forget <name> [open]
  on and off: settings set wifi enabled true|false
```

With no arguments, the state. `known` lists the known networks, last
used first. A known network is joined with its own passphrase:
`wifi join <name>`. `forget` forgets a known one, secured or (`open`)
open. A passphrase typed here may stay in the shell's history. See
[Network and Wi-Fi](../subsystems/network.md).

## Traps

!!! warning "Trap: `#` starts a comment"
    NSH treats `#` at the start of a word as a comment: the rest of the
    line is lost. Quote it, as in `mesh add "#fieldtest"`, or avoid it in test
    data.

!!! warning "Trap: double-quoted arguments"
    A double-quoted argument (`"two words"`) once left the
    command without its prompt, and the next command looked hung. Keep test
    arguments to plain words.

!!! warning "Trap: a command's length"
    A line is 256 bytes at most, and 64 arguments (`CONFIG_LINE_MAX`,
    `CONFIG_NSH_MAXARGUMENTS`; the board's own configuration has 128 and
    16): over them NSH prints an error but still runs the command, cut.
    In the simulator what is past 255 characters runs as a command of its own.
    `messages send` to a MeshCore node takes 96 of them before the text, so
    159 bytes are the longest text that can be typed, of the 160 there may be.
    `--pace 32` (both tools) types a long line slowly: the console drops
    characters of a fast one.

!!! warning "Trap: background output"
    A background command (`cmd &`) writes to the console whenever it likes,
    which breaks the prompt detection: a later command looks hung. Redirect
    it: `cmd > /dev/null &`.

!!! warning "Trap: `nsh> ` in a command's output"
    The tools take a command as finished when what they have read ends
    with `nsh> `. Output that holds `nsh> ` itself and pauses there ends
    the command early: the next command is sent while it still runs, and
    the rest of its output shows under the next one. Keep `nsh> ` out of
    test data.

!!! warning "Trap: Ctrl-C does not stop `radiobench` or `chessbench`"
    The T-Deck Max's configuration leaves `CONFIG_TTY_SIGINT` unset, so the
    console sends no SIGINT, and Ctrl-C does not stop them on the
    phone (pnut-os #191). `play` runs for its seconds, 20 unless given, and
    `chessbench levels` for minutes: give the tools a `--timeout` longer than
    that, or the next command finds no prompt.

!!! warning "Trap: `radiobench` lists real stations"
    `list` and `search` print real stations' names. Keep their output out
    of issues, pull requests and these pages; examples use made-up
    stations, as the tests do.

!!! warning "Trap: a hung command"
    When a command never returns, the tools give up after `--timeout`, but
    the command still runs on the board: the next run finds no prompt.
    Look with a raw serial read, or reset the board.
