# Motion

Motion, in the sensors program, reads the BHI260AP sensor hub's virtual
sensors through NuttX's uORB topics ([RFC 0036](https://github.com/pnut-labs/design/blob/master/rfcs/0036-motion.md)),
each open only while wanted.

- Still or moving; the facing (up, down, upright, on its side) from three
  accelerometer readings, on the `motion` topic.
- Today's steps, kept in `/var/lib/motion/steps` (saved every 10 minutes
  while they change), started again at local midnight; the activity.
- Gestures (picked up, lifted to look) on the `gestures` topic, for the
  system UI.
- Settings `motion.steps`, `motion.wake`, `motion.face_down`.

Interface: [Motion](../interfaces/motion.md). Code: `src/sensors/`.

## A shake for a new key

Before a key that has to last is made, the owner is to shake the phone, so
that the movement goes into the system's random numbers
([RFC 0039](https://github.com/pnut-labs/design/blob/master/rfcs/0039-mesh.md),
[RFC 0023](https://github.com/pnut-labs/design/blob/master/rfcs/0023-service-library.md)).
**`Shake`** is the stream that counts how much there was. The accelerometer is
on for as long as it is open. The stream never has a reading.

This is the part under the screen that the owner sees. An app, or a page of the
system UI, asks for that screen and never calls this:
[A shake for a new key](../apps/shake.md).

!!! warning "The readings are not mixed in yet"
    That part is the sensor's driver's, in the NuttX fork, and the NuttX that
    pnut-os builds with does not have it. So a shake makes a key no better today
    ([Cryptography](../architecture/crypto.md#the-calls)).

An item comes every 250 ms, while you give credit:

- `moved_ms`: movement so far, its pauses left out, from the start of this
  stream;
- `still_ms`: how long without any. It is 0 while the phone moves, and for the
  first half second after.

Both are 0 in a stream's first half second: it is not known yet whether the
phone moves. Hold on to what the stream before said.

**It lasts 2 minutes at most.** Then Motion ends the stream, whether the phone
moves or not, with the status `ENDED`: its time is over, and nothing failed. A
screen that still needs it asks again at once, and adds up what the streams
said, since `moved_ms` begins at 0 in each. Without that limit a caller that
hangs would leave the accelerometer on for good.

**What counts.** A reading is strong when its size is 0.2 g or more away from
gravity's. Two strong ones within 500 ms are movement, and so is the time
between them. A single knock is none, nor is turning the phone over. Along
gravity 0.2 g is enough; across it, it takes 0.66 g. So a phone that lies flat
and is moved gently sideways counts as still. An accelerometer that says
nothing counts as still too.

!!! info "Two numbers are guesses"
    0.2 g and 500 ms (`MOTION_JOLT` and `MOTION_PAUSE_MS` in
    [`motion.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/sensors/motion.c))
    have not been tried on a phone yet.

**No app sees the movement.** While the stream is open the topic `motion` says
unknown, once; no gesture is published; `FollowSteps` and `FollowActivity`
wait, and give their newest item right after; `Steps` and `Activity` answer
with what was known before. After 2 minutes, between two streams of one long
shake, they hear for a moment what is so.

**A few steps may be counted** while the phone is shaken: the hub counts by
itself, and takes some of the movement for walking. They are in today's count
afterwards.

**Who may:** a program with `motion.shake`, the system UI alone, and a command
typed in the developer's shell. Motion asks Service states.

| Answer | When |
|---|---|
| *Unavailable*, `NOT_ABLE` | no accelerometer, or the hub failed. The key is made without a shake |
| *Unavailable*, none | who calls cannot be told now: ask again in a moment |
| *Denied* | without the permission |
| *Busy*, `BUSY` | another connection has it. A second call of the same connection takes the place of its first, which ends so |
| the stream ends, *Ended* | its 2 minutes are over: ask again if it is still needed |
| the stream ends, *Unavailable* | the accelerometer failed, or Motion stops |

## Traps

!!! warning "Trap: the first open uploads the hub's firmware"
    The hub has no firmware of its own: the first sensor opened uploads
    Bosch's image, which takes long enough that it runs on a worker. The
    image is fetched at build time at a pinned commit.

!!! warning "Trap: the interval is no pointer"
    NuttX's `SNIOC_SET_INTERVAL` and `SNIOC_BATCH`, on a uORB topic, take the
    microseconds as the argument itself, although `nuttx/sensors/ioctl.h` says a
    pointer to them. Given a pointer, they take the address for the time.
