# Audio

Audio, in the media program beside [Haptics](haptics.md), plays sound on
the speaker: the built-in sounds by name, and one stream of MP3 from the
network, mixed together, each by its **use**. It keeps the volumes, and
gives the speaker to the modem for a call (**Route**).
Design: [RFC 0032](https://github.com/pnut-labs/design/blob/master/rfcs/0032-audio.md);
the interface: [Audio](../interfaces/audio.md). See also
[Where it differs from RFC 0032](#where-it-differs-from-rfc-0032).

| Part | Code |
|---|---|
| The service: calls, topic, volumes, built-in sounds, a call's route | [`src/media/audio.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/media/audio.c) |
| The mixer | [`src/media/mixer.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/media/mixer.c) |
| The output, on NuttX's audio driver; the call's switches written | [`src/media/output.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/media/output.c) |
| WAV files | [`src/media/wav.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/media/wav.c) |
| A stream: its reader and decoder threads | [`src/media/stream.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/media/stream.c) |
| libpnut's MP3 decoder (minimp3) and HTTP client | [`src/lib/mp3.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/mp3.c), [`src/lib/http.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/http.c) |
| The media program | [`src/media/main.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/media/main.c) |
| The built-in sounds and `/usr` | [`tools/gen-sounds`](https://github.com/pnut-labs/pnut-os/blob/master/tools/gen-sounds), [`tools/stage-usr.sh`](https://github.com/pnut-labs/pnut-os/blob/master/tools/stage-usr.sh), [`src/system/main.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/system/main.c) |
| The shell | `audio` ([`src/commands/audio.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/audio.c)) |

## What it does so far

| Call | Does |
|---|---|
| **Play** (1) | a built-in sound by name, with its use, once or looping; answered with a handle once it is mixed in |
| **Stop** (2) | a sound, or the stream, by its handle |
| **PlayStream** (3) | an `http://` URL of MP3, with its use; answered with a handle at once, before it connects |
| **SetMediaVolume** (4) | the media volume, 0 to 10; answered with the volume now in effect |
| **Route** (5) | the speaker to the modem for a call, and back; Telephony's alone ([Calls: Route](#calls-route)) |

- The `audio` topic says which uses play, how the stream goes, the
  media volume, and whether a call has the speaker
  ([What the topic says](#what-the-topic-says)).
- So far Audio's callers are the [Radio app](../apps/radio.md) (a
  station's stream, the media volume), [Telephony](telephony.md)
  (Route), the system UI's call screen (the `ring` of a call ringing
  here, played again every 2.5 s) and the shell's `audio`. Nothing else
  plays a sound yet: an alarm or a timer ringing only vibrates, and so
  does a notification that alerts.
- Not built yet: a file handed over to play, the **Output** and **Input**
  streams of RFC 0032 (the microphone), Opus. MP3 plays in streams only.
- Route's caller is checked; no other caller is yet. Any caller may stop
  any handle or set the media volume, and nothing ties a sound to its
  caller. A looping sound plays until someone stops its handle, even
  after its caller has gone.

What Play and Stop refuse:

| Answer | When |
|---|---|
| *Invalid* | Play: a use there is not |
| *Not found* (`NO_SOUND`) | Play: no built-in sound of that name |
| *Unavailable* (`NO_SPEAKER`) | Play: no speaker, or it did not open |
| *Busy* (`FULL`) | Play: four sounds play already |
| *Not found* (`NOT_PLAYING`) | Stop: no sound nor stream of that handle |

## Uses, and what plays over what

Every sound and stream has a use. The highest use playing decides how
the lower ones are heard:

| Use | Volume | Over a lower use |
|---|---|---|
| **alarm** | ring, never below 1 | mutes it |
| **ring** | ring | mutes it |
| **notification** | ring | ducks it by 12 dB |
| **interface** | ring | mixed in as it is |
| **media** | media | — |

- An alarm over a ring mutes the ring too.
- A stream muted or ducked is still read at the output's pace, so it
  keeps its place in time.
- The topic's `uses` has a bit for each use playing (`1 << use`, media
  being 0). A stream's use counts once it plays, silent or not.
- There is no call use. While a call has the speaker
  ([Calls: Route](#calls-route)), every use is muted, the alarm too.

## Volumes

The volumes are Audio's settings (owner `audio`, see
[Settings](settings.md)), each 0 to 10, 6 by default:

| Key | For |
|---|---|
| `volume.ring` | ring, alarm (never below 1), notification and interface |
| `volume.media` | media; also what SetMediaVolume sets |
| `volume.call` | calls: the modem's speaker gain, which Telephony sets; never a level of the mixer |

- In the mixer, 10 is 0 dB and each step down is 3 dB less; 0 is
  silent. The default, 6, is 12 dB below full.
- A change of a setting takes effect in the mixer at once, on a stream
  playing from its next fill; it is heard behind the output's buffers
  (see [The output](#the-output)).
- Audio makes no use of `volume.call`. [Telephony](telephony.md) reads
  it, and gives the modem its speaker gain with `AT+COUTGAIN`, 0 to 7:
  the volume × 7 / 10, rounded, so the default 6 gives 4, the modem's
  own. It sets it as a call takes the speaker, and again when the
  setting changes during the call.
- The system UI has no Sound screen yet. Set them with
  `settings set audio volume.ring 5`, the media volume with
  `audio volume <n>`, or with the Radio app's Volume level, and the call
  volume, during a call, with the call screen's Volume tile.

## SetMediaVolume

An app's volume control (the Radio app's Volume level) sets the media
volume with **SetMediaVolume**:

- 0 to 10; above 10 is taken as 10.
- It takes effect in the mixer at once (heard behind the output's
  buffers), and the answer gives the volume now in
  effect; the topic's `volume_media` says it too, so another app's
  control follows.
- It is written to the setting `volume.media`, as if set in Settings.
  One write at a time: a volume set while one is under way takes effect
  at once, and is written once the first is answered. Meanwhile the
  setting's value read back is not taken: it is older than the caller's.
- While Settings cannot be reached, the request is refused
  (*Unavailable*) and nothing changes.
- If Settings does not keep a write, the volume goes back to the
  setting's, and any volume set meanwhile with it (logged as a warning).
- Any caller may set it, for now.

## Calls: Route

A call is heard through the modem. On the T-Deck Max a switch on the
board, in front of the speaker's amplifier, gives the amplifier either
the codec's output or the modem's, never both. The modem has its own
microphone: Audio records nothing for a call.

[Telephony](telephony.md) asks for the speaker with **Route**, `modem`
true, when it dials and when a call is answered, and gives it back,
`modem` false, when the call ends. While a call has the speaker:

- the switch goes to the modem (`/dev/audio_sel` on the T-Deck Max), and
  the amplifier is held on (`/dev/amp_en`);
- every use is muted in the mixer, the alarm too. What plays is still
  read at the output's pace: a stream keeps its place in time, and is
  heard again once the route is given back. A Play meanwhile is taken,
  and plays silent;
- the topic's `routed` is true. Its `uses` still has a bit for each use
  playing, muted or not.

Given back, the switch goes to the codec, and Audio sets the amplifier
as the output has it: on while the codec's output is reserved, else
off. A Route that asks for what already is answers OK, and changes only
the connection Audio watches (below): the one it came on.

Audio does not keep the chip out of light sleep for a call: Telephony
holds it awake, with `/dev/awake` on the T-Deck Max.

### Telephony's alone

Audio asks [Service states](service-states.md)' **Who** which program
sent the Route, from the caller's pid. What Route answers:

| Answer | When |
|---|---|
| OK | Telephony's; also when it asks for what already is |
| *Denied* | any other program, the system UI among them, or the shell; also a Who that fails in a way not under *Unavailable* (`for Telephony alone`) |
| *Unavailable* | Service states cannot be reached, or does not answer in time (`who calls cannot be told now`) |
| *Busy* | two Route requests already wait for Service states' answer |

### Given back by itself

The route is given back when Telephony's connection to Audio goes, so
that a Telephony that crashes cannot leave the speaker the modem's.

- Only a stream is told when its connection closes, and Route has none.
  While routed, Audio looks at the connection Route came on once a
  second (`AUDIO_ROUTE_MS`), with libpnut's `pnut_endpoint_open()`:
  true while that connection is open and is the same one, not a later
  connection in its place. The speaker comes back up to 1 s after the
  connection went.
- A connection that has gone already when Route is answered gives the
  route back at once.
- The media program stopping gives it back too.
- If Audio cannot have a timer for the look, a connection that goes is
  not noticed: the route is kept until given back (logged as a warning).

!!! info "Why the amplifier is switched on again after each release"
    The board's audio driver switches the amplifier off as the codec's
    output stops, and again as it is released (see
    [The output](#the-output)), call or not, and the call's sound would
    go with it. So while routed, the output's thread switches the
    amplifier on again at once, right after each release. It does so
    under Audio's lock, held across the driver's call: Route's switches
    are never written between the two. Should that write fail, Audio
    logs it as a warning. Nothing switches it on at the stop, which waits
    until the codec has played every buffer queued, about half a second:
    during a call the output still stops after a sound, the ring among
    them, about 2 s after the call is answered, and the other end is not
    heard for that half second.

!!! info "Why the switch goes to the codec at Audio's start"
    The board's lines keep their state. A media program that ended while
    a call had the speaker, without giving it back (a crash), left the
    switch at the modem. So as Audio starts it sets the switch to the
    codec. The amplifier it leaves to the driver.

A target without the two lines (`CONFIG_PNUT_AUDIO_SEL` or
`CONFIG_PNUT_AUDIO_AMP` empty, see [Configuration](#configuration))
still serves Route: it mutes what plays and says `routed`, and logs once
that it only mutes.

## The built-in sounds

Each `<name>.wav` in `/usr/share/sounds` (`CONFIG_PNUT_AUDIO_SOUNDS`) is
a built-in sound, read whole into memory as Audio starts: 8 at most, a
name of 15 bytes at most, a file of 1 MB at most. A WAV file is RIFF PCM,
mono or stereo, 8, 16 or 24 bits, at any rate; its samples become 16
bits.

`tools/gen-sounds` synthesizes five, the same bytes on every run: 16 kHz,
mono, 16 bits, every tone 700 Hz or higher, 132 KB in all.

| Name | Length | Sound |
|---|---|---|
| `click` | 25 ms | a short, high tick |
| `notification` | 0.5 s | two rising chimes |
| `ring` | 2.2 s | a rising arpeggio twice, then a pause; made to loop |
| `alarm` | 1.0 s | four quick beeps on two pitches, then a pause; made to loop |
| `error` | 0.4 s | two falling tones |

They come in the firmware's read-only **`/usr`**
([RFC 0010](https://github.com/pnut-labs/design/blob/master/rfcs/0010-file-layout.md)):

- `tools/stage-usr.sh` stages `build/usr/tree` and makes a ROMFS image
  of it, as a C array the system program compiles. The sounds are made
  only for a target whose `board.toml` has a speaker; every target has
  `/usr` (`share/` alone without a speaker).
- The system program mounts it read-only at `/usr`, from `/dev/ram3`
  (`CONFIG_PNUT_USR_DEVNO`), before it says it is ready, so before any
  other program starts.

!!! info "Why every tone is 700 Hz or higher"
    The phone's speaker is small: lower tones only shake it. For the same
    reason the mixer takes out everything below 300 Hz (see
    [The mixer](#the-mixer)).

## The mixer

The mixer is pure computation, tested on the computer; the output's
thread calls it with a buffer to fill.

- Up to **4** sounds at once, and the stream. A Play with four playing is
  refused (*Busy*, `FULL`).
- Each sound is resampled to **48 kHz** by linear interpolation, scaled by
  its use's volume, muted or ducked under a higher use (or muted
  whatever its use, while a call has the speaker), summed with the
  others, high-passed, and clipped to 16 bits.
- The high-pass: two first-order sections, 12 dB an octave below
  `CONFIG_PNUT_AUDIO_HIGHPASS` (300 Hz; 0 to 2000, 0 for none). What the
  speaker cannot play would only be heard as distortion.
- The output is mono, as RFC 0032 has for the first device: a stereo
  sound plays as its two channels averaged, (L + R) / 2.
- It mixes 256 frames at a time under its lock, so Audio's loop never
  waits long for it.
- A stream comes resampled already, into a ring its decoder fills and the
  mixer reads, neither waiting on the other.

## The output

The speaker is the one Board's description names
([RFC 0024](https://github.com/pnut-labs/design/blob/master/rfcs/0024-board.md)):
on the T-Deck Max the ES8311 at `/dev/audio/pcm0`.
`CONFIG_PNUT_AUDIO_DEVICE` names a device instead, for a target without
Board's description. Audio says it is ready once Board has answered,
with a speaker or without one; without one, Play is refused
(*Unavailable*, `NO_SPEAKER`).

- A thread of its own (`audio`, SCHED_FIFO, nine below its highest
  priority) feeds NuttX's audio driver **four buffers of 8184 frames**,
  170 ms each (16 368 bytes).
- A sound asked for while the output is stopped **starts at once**: its
  buffers are filled before the start. One asked for while the output
  runs, during a sound or the hold after it, **waits behind the buffers
  queued, 0.5 to 0.7 s**, and so do a Stop and a volume change.
- A sound's end (its handle among the ended, the uses published) is told
  as it is mixed, up to 0.7 s before the speaker goes quiet.
- The device is opened once, with its buffers, and kept. It is
  **reserved only while sounds play** and for **2 s** of silence after,
  counted as it is mixed (about 1.5 s of it heard before the stop):
  reserved, set to 48 kHz mono, 16 bits, the buffers filled and queued,
  started, the driver's volume set to its 0 dB (the volume is the
  mixer's); each buffer that comes back is filled and queued again; after
  2 s of silence it stops, waits for its buffers and is released.
- When the output stops, Audio logs at debug how fast the buffers came
  back: `Played <n> buffers, <us> us apart`. 8184 frames at 48 kHz are
  170 500 µs. (With the earlier buffers of 1024 frames, 21 333 µs, they
  came 21 378 µs apart over a 22 s session on the phone.)

When the output fails, every sound ends, the stream fails (*no
speaker*), the topic says so, and Audio logs a warning (`The speaker
failed`). It fails when:

- the driver cannot be reserved, configured or started, or takes no
  buffer;
- the driver ends by itself;
- buffers come back much faster than they play: each 16 are timed, and
  16 back in less than half their time (about 1.36 s) stop the output;
- a stop's buffers are not all back within 2 s. The output is then
  **broken**: the buffers the driver keeps are neither queued nor freed,
  and every later start fails until the media program starts again.

!!! info "Why reserved only while playing"
    While the codec is reserved, the board's audio driver keeps the
    amplifier on and the chip out of light sleep (see
    [Power management](../architecture/power.md)). The 2 s after the last
    sound keep a run of short sounds from switching it on and off each
    time. During a call Audio holds the amplifier on itself, without
    the codec (see [Calls: Route](#calls-route)).

!!! info "Why buffers of 170 ms"
    How well the speaker plays follows how many buffers a second the
    ESP32-S3's I2S driver is handed, not the rate: each hand-off
    glitches, since the driver starts each buffer's transfer afresh. In
    buffers of 1024 stereo frames (21 ms, 47 a second) every sound was
    distorted at every volume; in these, under 6 a second, the Radio was
    heard clean (2026-12-05). 16 368 bytes is within the most the driver
    takes, its 4 DMA descriptors (`CONFIG_I2S_DMADESC_NUM`) of 4095
    bytes, 16 380; the build checks it. RFC 0032 starts with 20 ms
    periods; 170 ms is the first device's, and its cost is the delay
    above. The I2S driver's copies of the two buffers in flight take
    32 KB of the kernel's heap; the four buffers, 64 KB of the media
    program's. Chaining the driver's DMA descriptors would remove the
    glitch: not yet tried
    ([pnut-os#211](https://github.com/pnut-labs/pnut-os/issues/211)).

!!! info "Why mono"
    The speaker is one, and the ES8311 has one output. Audio once sent
    stereo, both channels the same, since mono seemed to play twice as
    fast on this I2S driver; in the listening tests of 2026-12-05 mono
    played at its rate.

!!! warning "Trap: a fade at each start, a pop at each end"
    The ES8311 driver turned the DAC's soft volume ramp on at each start
    (`REG37` 0x48), and every stream faded in from near silence: a key's
    click was lost, and a notification its first chime. The board's
    driver switched the amplifier off only at the release or the last
    close, after the codec had powered its output down, and the
    amplifier played that step as a pop. The NuttX fork
    ([#70](https://github.com/pnut-labs/nuttx/pull/70)) starts the DAC
    with no ramp, as Espressif's own driver does, and switches the
    amplifier off before the codec stops or shuts down, and on at a
    start. A stream that ends on a final buffer with no stop (nxplayer's)
    can still pop; Audio always stops first. Checked on the phone by its
    registers; not yet listened to.

!!! warning "Trap: a failing I2S looks like played buffers"
    When the kernel's internal heap is short, the I2S driver cannot
    allocate the buffer its DMA needs and hands each buffer straight
    back, emptied as a played one is, saying nothing else. The output's
    thread, high above the programs, queued them again with no wait and
    starved every thread below it, Audio's loop among them, which would
    have stopped the sound. Hence the timing of each 16 buffers, against
    windows rather than since the start: half an hour of radio would hide
    as long a failure.

!!! warning "Trap: a sound asked in the hold's last moment"
    A sound asked for in the last buffer of the 2 s hold was once lost:
    the output decided to stop before it was mixed. The buffer is now
    filled before the output decides.

## Streams: PlayStream

Audio plays a stream itself, so that it goes on whatever app is open:
the [Radio app](../apps/radio.md) is only a remote, and leaving it stops
nothing.

- The request: an `http://` URL of MP3 (255 bytes at most) and its use
  (the Radio app's: media).
- The answer: a handle, at once, before it connects; the topic says how
  it goes. Stop by that handle stops it.
- **One stream at a time.** A new one replaces the one playing: it is
  started first, and if it cannot be, the one playing goes on.

What PlayStream answers:

| Answer | When |
|---|---|
| OK, a handle | started; also for an `https://` URL and with no speaker, where the topic then says FAILED at once (`https`, `no speaker`); in every OK case the stream playing before stops |
| *Invalid* (`BAD_URL`) | empty, neither `http://` nor `https://`, `https://` with nothing after it, no host, a host too long, or a host that does not parse (a space in it, a user before it) |
| *Invalid* | a use there is not; a URL over 255 bytes, which does not decode |
| *Busy* (`FULL`) | three streams' threads still run (the one playing and those still ending), or its memory or threads cannot be had |
| *Not found* | built without `CONFIG_PNUT_AUDIO_STREAM`: Audio serves no PlayStream |

How a stream goes, on the topic:

| State | Means |
|---|---|
| NONE | none, or stopped |
| CONNECTING | asked, not yet heard |
| PLAYING | heard |
| BUFFERING | it ran dry: silent, waiting for the network |
| FAILED | ended; its reason says why |

### The reader and the decoder

A stream has two threads, its buffers and their stacks on the heap,
about **230 KB** while it plays:

- The **reader** (`audio-net`, a 12 KB stack, the default priority)
  GETs the URL with libpnut's HTTP client, its User-Agent
  `pnut-os/0.1`, no metadata asked for, following up to 3 redirects. It
  keeps about **4 s** of MP3 ahead in a **64 KB** ring, and always more
  than the decoder's 16 KB, waiting for the network as long as it has
  to. It waits **10 s** at most to connect, and for each byte.
- The **decoder** (`audio-mp3`, a 24 KB stack, SCHED_FIFO at 110,
  `CONFIG_PNUT_AUDIO_STREAM_PRIORITY`) decodes with minimp3, layer III
  only, a frame whenever the mixer's ring has room for one, resampled to
  48 kHz mono, a stereo stream's channels averaged, into a ring of
  **1 s** (48 000 frames, 96 KB). It tops
  its 16 KB input up only once half of it is free. It decodes in bursts
  of 20 ms, 100 ms while its ring is less than half full, then pauses
  5 ms; while it waits, it looks again every 40 ms.
- It **plays once about 2 s are buffered** (or the 64 KB ring is full,
  or the server is done) **and 0.85 s of it is decoded**: 40 920 frames,
  the output's four buffers, which it fills before it starts, and one
  more for the first that comes back. A stream whose server is done
  plays with less, if that is all there is. After running dry, the
  same again.
- Its **bitrate**, on the topic, is as decoded, on average: 0 until a
  frame is. To reckon how long the MP3 waiting lasts before then, a
  server's `icy-br` between 8 and 320 kbps stands in for it, else
  128 kbps.
- **Stop never waits** for the threads. They are asked to end and are
  freed once they have; Audio keeps up to three streams whose threads
  still run.

!!! info "Why two threads"
    The HTTP client's calls block. One thread cannot both wait for the
    network and decode on time: the decoder waits for nothing but a short
    tick, so a network falling behind never stops it while MP3 waits.

!!! info "Why Stop does not wait"
    A name being looked up (`getaddrinfo()`) cannot be interrupted, and
    takes as long as the DNS client's retries. A Stop that waited for
    the stream's threads would hold Audio's loop that long.

!!! info "Why the decoder is above the programs"
    At 110 it is above the programs (100), so that a busy one, the system
    UI drawing, does not keep it from decoding on time; it is below the
    output's thread. Once it has filled, the 1 s ring rides out the
    decoder kept from running for about 0.7 s, by a flash write elsewhere
    or a busier thread above it. Right after a start it may hold one
    buffer only, 170 ms.

!!! warning "Trap: a start smaller than the output's buffers"
    The output fills all four of its buffers before it starts, 32 736
    frames at once. With a ring of 0.5 s and 200 ms decoded at the
    start, a stream started from silence ran dry at once. Hence the
    start at five buffers, and the build's check that the decoder can
    reach it (`STREAM_PCM_READY` in `src/media/stream.h`, checked in
    `stream.c`).

!!! info "Why the top-up waits for half the input"
    A top-up moves the bytes the decoder holds to the start of its input.
    Done after every frame, it moved nearly 16 KB each time.

!!! warning "Trap: short bursts fell behind"
    With bursts of 20 ms alone, the decoder fell behind on the T-Deck Max
    and the ring ran dry every few seconds: the threads above it took
    their share of each burst. Hence the longer bursts while the ring is
    less than half full. It always pauses, so the programs below it and
    its reader still run when it cannot keep up.

!!! warning "Trap: Wi-Fi's receive thread below the programs"
    At priority 100, Wi-Fi's network device handed what it received to
    the network stack behind busy programs, and a stream starved and
    failed. The T-Deck Max's `fragment.config` sets the NuttX fork's
    `CONFIG_ESPRESSIF_WIFI_NETDEV_PRIORITY` to 120: above the programs
    and the decoder.

!!! warning "Trap: low bitrates went silent"
    At 32 kbps and less, 4 s of MP3 fit in the decoder's input, but it
    decodes a frame only with more bytes behind it. The reader, holding
    4 s, waited, and the stream went silent. The reader now reads on
    until more than the decoder's 16 KB are held.

!!! warning "Trap: a server's bitrate"
    A server's `icy-br` header can be wrong: in bits a second, or none of
    MP3's bitrates. Once frames are decoded, their own bitrate is used;
    an `icy-br` outside 8 to 320 kbps is never believed.

### Public addresses only

A stream's HTTP client connects to **public addresses only**: not the
phone's own, a local network's, or one no server on the Internet has
(the list is in
[`pnut/http.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/http.h)).
Each address of a host, the URL's or a redirect's, is checked; a host
with none it may use fails before anything is sent. Audio never lifts
this, even for a URL typed at the shell. A station at a local address
fails with the reason *no network*.

!!! info "Why public only"
    Anyone can add a station to a directory. A URL from the network could
    name the owner's router or the phone itself.

!!! warning "Trap: a test server on your network"
    `audio stream http://<your computer>/...` fails with *no network*:
    the address is local. The unit tests reach their server on
    127.0.0.1 through a `--wrap` of `pnut_http_init()` (see
    [Tests](#tests)); `radiobench play` takes a local URL.

!!! warning "Trap: Audio does not look at the link"
    A stream asked from the shell goes over whichever link Network gives,
    mobile data too. Only the Radio app keeps to Wi-Fi.

### Failure reasons

| Reason | When |
|---|---|
| `NO_NETWORK` | no address for the name, no connection, no answer; a station at a local address; after it played, the network failing (no byte for 10 s) |
| `HTTP` | an answer other than 200 (`stream_http` holds its status); also, once a status came, more than 3 redirects or a redirect that cannot be followed |
| `NOT_MP3` | the answer is not HTTP, or no MP3 frame came in the first 32 KB, or it ended with none |
| `HTTPS` | an `https://` URL, or a redirect to one: not yet |
| `ENDED` | after it played, the server closed or reset the connection, once all that came has played |
| `NO_SPEAKER` | no speaker, or the output failed |

The [Radio app](../apps/radio.md#playing) puts each in plain words.

## What the topic says

`audio`, `AudioInfo`:

| Field | Says |
|---|---|
| `uses` | a bit for each use playing (`1 << use`) |
| `stream` | the stream's handle; 0 for none |
| `stream_state`, `stream_reason` | how it goes, and why it failed |
| `stream_http` | the HTTP status, with the reason `HTTP` |
| `stream_kbps` | its bitrate as decoded |
| `stream_buffered_ms` | what waits to be played, MP3 and decoded, to a tenth of a second |
| `stream_underruns` | the times the mixer found its ring dry while it played (not at its end) |
| `volume_media` | the media volume in effect |
| `routed` | the speaker is the modem's, for a call ([Calls: Route](#calls-route)) |

- Published when anything in it changes. While a stream goes, its
  figures are looked at once a second and at each change of its state.
- A failed stream stays on the topic, its handle, FAILED and its reason,
  until another stream is asked or Stop is called with its handle.

!!! warning "Trap: 0 underruns is not a clean sound"
    `stream_underruns` counts the times the mixer found the stream's ring
    dry while it played, and nothing else. It says nothing of how the
    sound was heard: listen.

## Logs

Audio logs the speaker found (`Speaker: /dev/audio/pcm0, 5 sounds`) or
`No speaker`, and each stream's course at info: it connects, plays (with
its bitrate), buffers (with its underruns), failed (with its reason),
stopped. A stream's URL and the media volume set are logged at debug
only.

A call's route, at info: `The speaker is the modem's, for a call: what
plays muted`, `The speaker given back`, and `Telephony's connection
went: the speaker given back`. On a target without the switches, once:
`No switches for a call's audio: Route only mutes what plays`. As
warnings: a switch not written (`<device> not set: <error>`),
`No timer for the route: kept until given back: <error>`, and, at
start, `No Service states: <error>; Route refused`.

## The shell

```text
audio                                  what plays, the media volume, the stream
audio play <sound> [<use>] [loop]      prints the handle
audio stream <http://url> [<use>]      prints the handle; replaces the stream playing
audio stop <handle>
audio volume <0-10>                    the media volume, as an app sets it; prints it
```

- `audio play` without a use takes it from the name: `ring`, `alarm`,
  `notification` their own, `click` and `error` interface, any other
  media. A stream's use is media unless given.
- The volumes are settings: `settings set audio volume.ring 5`.
- `audio` does not say whether a call has the speaker, and the shell
  cannot route it: Route is Telephony's alone.
- Each waits 3 s for Audio: `Audio does not answer (is the media program
  running?)`.

With a made-up station:

```text
nsh> audio stream http://radio.example/stream
7
nsh> audio
playing: media
media volume: 6
stream 7: playing, 128 kbps, 4.6 s buffered, 0 underruns
nsh> audio stop 7
```

## Configuration

| Option | Default | What |
|---|---|---|
| `CONFIG_PNUT_AUDIO` | y | Audio in the media program (needs NuttX's `AUDIO`) |
| `CONFIG_PNUT_AUDIO_DEVICE` | empty | the speaker's device, Board not asked |
| `CONFIG_PNUT_AUDIO_SEL` | empty | the switch in front of the amplifier, a GPIO device: 1 the modem's audio, 0 the codec's |
| `CONFIG_PNUT_AUDIO_AMP` | empty | the amplifier's switch, a GPIO device, held on for a call |
| `CONFIG_PNUT_AUDIO_SOUNDS` | `/usr/share/sounds` | the built-in sounds' directory |
| `CONFIG_PNUT_AUDIO_HIGHPASS` | 300 | the speaker's high-pass, Hz; 0 for none |
| `CONFIG_PNUT_AUDIO_STREAM` | y | PlayStream (needs TCP and name lookups; brings libpnut's MP3 decoder) |
| `CONFIG_PNUT_AUDIO_STREAM_PRIORITY` | 110 | the decoder thread's priority |
| `CONFIG_PNUT_USR`, `CONFIG_PNUT_USR_DEVNO` | y, 3 | `/usr`, and the RAM disk it is mounted from |

With `CONFIG_PNUT_AUDIO_SEL` or `CONFIG_PNUT_AUDIO_AMP` empty, Route
only mutes what plays. The T-Deck Max's
[`fragment.config`](https://github.com/pnut-labs/pnut-os/blob/master/configs/tdeck-max/fragment.config)
sets them to `/dev/audio_sel` and `/dev/amp_en`, two lines of its XL9555
I/O expander. Audio opens the device at each write and closes it after.

The top-level Makefile fetches minimp3 (`make minimp3`), pinned, for a
target with streams or the Radio app.

## Tests

- `tests/unit/test_mixer.c` — the mixer and the WAV reader, no device:
  WAV formats and refusals, pass-through, uses and volumes, the limits,
  resampling, a stream's ring.
- `tests/unit/test_audio.c` — Audio on a real loop with Settings, a fake
  output and sounds written by the test; the test mixes as the output's
  thread would: play and the topic (`test_audio_plays`), the errors and
  the four-sound limit, the volumes and the alarm's floor, no speaker;
  a call's route (`test_audio_route`), with a fake Service states and
  the switches written to fake lines: the switch set to the codec at
  start, Route refused to the system UI and the shell, Telephony's
  muting every use, the alarm too, the amplifier switched on again after
  a release, the route given back as asked and once Telephony's
  connection closes (within 5 s); the media volume
  (`test_audio_media_volume`), refused, and without Settings; streams
  from a server of the test's own on 127.0.0.1 serving
  silent MP3 frames: refused (`test_audio_stream_refused`), playing,
  replaced, the speaker failing, no speaker; streams whose names are
  looked up for ever, stopped and replaced without the loop waiting
  (`test_audio_stream_ending_*`); the output's clock, steady, much
  faster, failing after a long time, held off (`test_audio_clock_*`).
- `tests/unit/test_stream.c` — a stream against the same server: its
  states, redirects, an HTTP status, `https` refused, what is not MP3,
  the server ending it, running dry and back, cancelled while it connects
  and while it reads, low and high bitrates, an `icy-br` too low or not
  MP3's, how often the decoder is topped up.
- `tests/unit/test_mp3.c` — libpnut's decoder on silent MPEG-1 and MPEG-2
  layer III frames built by the test, whole, in pieces, among bytes that
  are not MP3.
- `tests/unit/test_http.c` — the HTTP client, the public-only rule among
  it (`test_http_public`, `test_http_local`, `test_http_redirect_local`,
  `test_http_redirect_trust`).

`test_audio` and `test_stream` reach their server through the linker's
`--wrap` of `pnut_http_init()` (`tests/unit/Makefile`), which lets the
client reach 127.0.0.1. Without it they fail on the public-only rule.

## Where it differs from RFC 0032

- **Buffers of 170 ms**, where the RFC starts with 20 ms periods: see
  [The output](#the-output).
- **A stream's decoded ring** holds 1 s, where the RFC has half a
  second: see [The reader and the decoder](#the-reader-and-the-decoder).
- **The amplifier:** the RFC has Audio switch it, powered only while
  something plays. On the T-Deck Max the board's audio driver switches it
  while the codec is reserved, so Audio holds the reservation only while
  playing. Audio switches it itself only for a call.
- **The switch and the amplifier's line** are named by the build's
  options (`CONFIG_PNUT_AUDIO_SEL`, `CONFIG_PNUT_AUDIO_AMP`), not by
  Board's description, and a target without them still has Audio, its
  Route muting only. The RFC has Board list them, and no Audio without
  them.
- **No call use:** the RFC lists one, at the call volume. A call is
  Route instead, which mutes every use, and the topic says it with
  `routed`, not with a bit of `uses`. The call volume is the modem's
  speaker gain, which Telephony sets, as the RFC has it.
- **No worker:** the RFC decodes on the media program's worker; the
  media program has none. The built-in sounds are read whole at start,
  and a stream is decoded on its own thread.
- **Not yet:** Output, Input, a file handed over, Opus; the topic does
  not say a stream is muted (during a call only `routed` says that
  everything is), nor that the microphone records; no caller but
  Route's is checked.
