# E-paper redraw rules

The panel is a 240 x 320 e-paper (UC8253): a partial refresh takes about
0.8 s, a full one 1.0 s, and partial refreshes leave ghosting. The system
UI draws by one rule (`redraw.c`, RFC 0019):

- Keys pressed within **500 ms** of the first are drawn once, at the end:
  one redraw per decision.
- A change no key caused (a topic, the clock) is drawn at once, or with
  the keys when they are being gathered.
- A **full refresh** is due after **5** partial ones. It is taken at the
  next change of screen, or with the answer to the owner's own action
  ([below](#clearing-ghosts)) — **never while typing**.
- Only what differs from the panel is sent.

!!! info "Why gather keys"
    Every action costs a redraw of most of a second. Drawn after each key,
    W W W S would take four seconds and flicker; gathered, it is one.

!!! warning "Trap: a full refresh inverts the screen"
    A full refresh flashes the whole panel black and white. That is why it
    waits for a change of screen or the owner's own action, and never
    comes while the owner types.

!!! warning "Trap: a refresh that never happened"
    NuttX's framebuffer layer discards the e-paper driver's answer to a
    refresh: a failed one shows no error. Time it instead (about 1 s is a
    real refresh).

## Clearing ghosts

A game or a calculation stays on one screen for a long time. There the
full refresh that is due comes with the redraw that answers something the
owner did:

| Brings it | Never brings it |
|---|---|
| a move; a cell or a date chosen | a step of the cursor or the focus |
| an option, a view, the middle key | a level's step, a switch, a chart's window moved |
| a row opened | a change the app makes by itself, such as the other side's move |
| a value or a text submitted | an answer that changes nothing on the screen |
| | anything while the owner types (below) |

**Typing** is a text field with the keys: a Form's row, an Editor or a
sheet's field, even an empty one. A Conversation's composer, a Readout's
line and a Board's have the keys all the time, so there it is typing only
while they hold typed text.

**On a Board** the app's answer decides when the full refresh comes: only
the app knows whether a square chosen was a move or a piece picked up:

- While it still marks a square picked up, a full refresh that is due waits.
  Once it marks none and a square changed, its picture or its marks, it
  comes with that answer. So it comes with a move, with a stone placed and with the last
  jump of a run, never with a piece picked up, nor with words alone
  ("Nothing to play there").
- **Typed moves:** it never comes with a key's answer, nor with anything
  while the line holds text, the cursor shown or not. It comes with the
  answer that plays the move and empties the line.

**A Confirm's answer chosen** counts, as *Confirmed* does.

**Apps do nothing for it.** There is no field to ask for a refresh, and
an app cannot tell when one comes: another screen may not need any. The
system UI only has to see which change answers the owner:

- Answer an action **within 200 ms**, or before the 500 ms window of the
  key that caused it ends. The full refresh can then come with your
  answer.
- A later answer is drawn as a partial refresh, and the full one waits for
  the next action. Nothing says what a late change answers.
- A Show of the template already on screen counts as a change in place,
  unless it answers Back.

`redraw.c` holds the rule, and `host_action()` in
[`src/ui/host.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/host.c)
lists the actions that count; a Board's are judged in `tpl_board.c`. **A new
kind of input counts only once it is named there.** `test_ui_ghosts` runs a
made-up app through each case.

!!! info "Why not after a few seconds of rest"
    The flash would come while the owner reads or thinks, with no cause
    they can see. With their own action, the screen is about to change
    anyway.
