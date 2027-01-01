# Keys and input

Input, a module of the ui program, is the only reader of the keyboard,
the function keys and the touch layer the board's description names
([RFC 0027](https://github.com/pnut-labs/design/blob/master/rfcs/0027-input.md)). Keys become actions through RFC 0019's
key map ([`keymap.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/keymap.c)); Input
([`input.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/input.c),
`input_dev.c`) repeats and holds them. Apps never read keys: they are told
what the owner did ([Templates](templates.md)).

| Key | Outside a text field |
|---|---|
| W, S, A, D | up, down, left, right |
| E, Enter | the primary action (Open, Select); on a List's row of its own action, Enter runs the action and E opens the row; on a call's screen, E flips a tile and Enter answers or opens the keypad |
| Q, Backspace | back |
| Alt + Backspace | held 0.5 s, **Home** (never the app's); let go sooner, back |
| Alt + Enter | the screen's options |
| Alt + N | the notification centre |
| Space, Shift + Space | the next page, the previous; on a Board, either hides its cursor or shows it |
| F1, F2, F3 (touch keys under the screen) | the left, middle and right softkeys: options, the primary action, back |
| a digit; Alt + a letter key on the Q20 | that digit, for the pickers (Time, a Date's year) |
| any other letter | a command letter of the options open; on a Grid, and on a Board without a typed line, of the screen's options |

In a text field the letters type; Backspace deletes (Alt + Backspace
too, but in a Readout's line and a Board's); Enter confirms a one-line
field and makes a new line in an Editor; Alt + Enter still opens the
options. **Find** (Sym, right of Space) held with a steering letter steers
in a field too: Find + W, A, S, D move (an Editor's cursor; a Readout's rows
with W and S), Find + E is the primary action (Done, Send, submit), Find + Q
leaves the field with its text kept (an Editor's Cancel; on a Readout and a
Board, Back).

A Board's typed line is a text field too, while the board's cursor is
hidden ([Moves typed](templates.md#moves-typed)): Enter submits it, Space
shows the cursor, Find + W, A, S, D shows and moves it, and Alt + N still
opens the notification centre.

Options opened over a text field (Alt + Enter) come with the letters as
letters: W and S move in them, E chooses, Q closes them.

!!! info "Why letters steer"
    The Q20 keyboard has no arrows. W, A, S, D (and Q, E) steer, so a
    command letter is never one of them.

!!! info "Digits on the Q20"
    The digits are printed on letter keys; where a field wants a number
    (the SIM PIN, a Number sheet), those letters type their digits
    (`keymap_digit()`). A Readout's line types every symbol printed on a
    letter key (`keymap_printed()`): digits, `* / + - ( ) . , #`.

## Repeats and holds

The steering keys (W, S, A, D), Space and Backspace repeat while held:
after half a second, 20 times a second. A letter being typed does not.

Three screens take a held key as **one press**, its repeats none: a Grid
(each steering key is a move the app plays), a Detail's level or chart (each
A or D is a step sent to the app), and a Board, whose Space hides or shows
its cursor once; its steering keys repeat. Input marks each repeat
(`input_repeated()`); every other screen repeats as ever.

Some keys have a **hold**: they send nothing when pressed, then either
their hold, once held long enough, or their short press when let go
sooner.

| Key | Where | Held | Let go sooner |
|---|---|---|---|
| Alt + Backspace | outside a text field | 0.5 s: Home | back |
| Alt + Backspace | a Readout's line, a Board's | 0.5 s: Home | the line cleared |
| Enter, F2 | a Readout's line | 0.5 s: the line submitted marked `held` | the line submitted |
| Enter, F2 | the alarm ringing screen | 1 s: Stop | as any other key on that screen |
| Enter, F2 | a call's screen ([Calls on screen](calls.md#keys-and-taps)) | 1 s: as let go sooner | answers a call ringing here; once answered, opens the keypad, and F2 hides it. Over the keypad Enter has no hold: it hides the keypad as it is pressed |

Another key pressed while a hold waits drops it, but Enter or F2 in a
Readout's line: it was tapped, and is sent first, so a sum's Enter typed
over by the next key is not lost.

!!! warning "Trap: a tap taken as held"
    Keyboard events carry no time, and the loop may come to a hold's
    timer after the key's release is already waiting. Before a hold acts,
    Input reads what the keyboards hold: a key already let go was tapped.
    A tap on Enter in Dial never calls an emergency number as held.

## Keys from the shell

The developer shell's `keys` command
([The shell](../getting-started/shell.md#keys)) writes to a device of its
own, the uinput keyboard (`/dev/ukeyboard`, named by
`CONFIG_PNUT_UI_KEYS_DEVICE`). The keyboard, the function keys and the
touch layer take no writes: the image leaves `CONFIG_INPUT_INJECT` off,
so no task can make a key look like the owner's.

Input marks every key from the virtual keyboard as the shell's, and the
mark stays with it through a hold, its repeats and a short press sent
when it is let go. Each source keeps its own Shift, Alt and Find, and its
own held key: a Find the shell leaves down never turns the owner's next
E into the primary action. A key of the shell's never ends a key the
owner holds. Any key the owner presses, a modifier included, ends
whatever the shell holds or repeats, and nothing more is sent for it.

A screen reads the mark with `input_injected()` while a key is handed out. The
events an app gets say it as `by_hand` (below), and a key of the shell's brings
no [shake for a new key](../apps/shake.md#when-it-is-refused). On a
[permission's sheet](../apps/permissions.md) a key of the shell's neither
allows nor highlights an answer: it may only refuse, or go back.

## Typed text and apps

An app never sees keys typed: the field is the system UI's, and the app
is sent the text as a **Text** event (up to 480 bytes), with these marks:

| `Text` | When |
|---|---|
| `submitted` | Enter, the middle softkey or Find + E in a Form's text row, a Conversation's composer, a Readout's line or a Board's; also a Readout's enter key and a tap on its row |
| `live` | an echo while typing, at most every 0.5 s, for a field the app marks live (a counter, Dial's matches); a Board's line at each key, once the one before is answered; never submitted |
| neither | a Form's text row left without Enter: Back, W or S with Find, a tap elsewhere, the Options key, a sheet or the views' menu over it. Nothing typed is lost, and the app can tell it from Enter |
| `held` | a Readout's line submitted by Enter or F2 held 0.5 s |

`row` names a Form's row or a Readout's focused row (0: the composer, or
no row). An Editor's text is not sent this way: it goes up as **Edited**
and is read back in chunks ([Editor](templates.md#editor)). Typed text is
never logged, and the fields' buffers are wiped when they close.

**`by_hand`.** A Text event and an Input event (a row opened, an
option, a Confirm) say whether a person's own key or tap made them:
true only while the system UI handles a key of a real keyboard, a tap,
or a finger on the glass. A key from the shell gives false, and so does
an event sent with nothing in hand, such as an echo from a timer. A
field left unset reads false, so anything that misses the mark fails
closed. Phone places no call, Messages sends no SMS, and the SIM PIN
screen sends no code without it.

## Touch

A tap is a block's id sent to its screen: a row, a tile, an item. A tap
on a softkey sends its key, as F1 to F3 would. A tap on the header opens
the notification centre, but on an app's title marked ▾, which opens its
views' menu.

Some templates read touches themselves:

- **A Detail's level:** a tap on the left half of its bar steps it down, on
  the right half up.
- **A Grid:** a touch that moves **24 px** or more between press and
  release is a swipe, sent as a move its way; less is a tap on the cell
  under it.
- **A Board:** a touch let go on another square than it was pressed on is a
  drag from the one to the other; less than half a square away, a tap.
- **A Date or a Month:** a tap on a day focuses it; on the day focused,
  chooses it.
