# Phone

Phone and Contacts are one app, `org.pnut.phone`, behind two tiles: a
program of its own, `pnut_phoneapp`, which the system UI starts when the
owner opens either
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md),
[RFC 0038](https://github.com/pnut-labs/design/blob/master/rfcs/0038-contacts.md)).
This page has its **Dial** and **Recent** views; the contacts' list, a
contact and Edit are on [Contacts](contacts.md).

| Part | Code |
|---|---|
| The connections, the events, the views, the screens' order, a call asked | [`src/apps/phone/phoneapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/phone/phoneapp.c) |
| Dial, and emergency numbers | [`phone_dial.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/phone/phone_dial.c) |
| Recent, and a number's screen | [`phone_recent.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/phone/phone_recent.c) |
| The contacts' list, a contact, Edit | `phone_contacts.c`, `phone_edit.c` ([Contacts](contacts.md)) |
| The words: initials, a number grouped or as dialled, a call, a time | `phone_words.c` |
| The program, its manifest | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/phone/manifest.toml) |
| The call history fed from Telephony, the missed-call notification | `src/data/contacts_feed.c`, `src/data/contacts_notify.c` |

It uses three services: the system UI, Contacts (the contacts and the
calls, [Contacts](../subsystems/contacts.md), interface
[Contacts](../interfaces/contacts.md)) and Telephony, to dial
([Telephony](../subsystems/telephony.md), interface
[Telephony](../interfaces/telephony.md)). It also reads Telephony's state
and call topics, the contacts topic and Time's topic for the zone.

## Its views

| Opened from | Shows |
|---|---|
| Menu's or Home's Phone tile | Dial (the tile names the view `dial` in Welcome) |
| Menu's Contacts tile, Home's right softkey | the contacts' list (`contacts`) |
| A missed call's notification | Recent, on that call |
| No view named | Recent |

The three views, **Dial**, **Recent** and **Contacts**, are the header's
view menu on each view's first screen: the title is marked ▾, and a tap on
it, or Options › View, opens the menu. A tile opened while the app is kept
warm switches to its view, unless Edit holds changes.

## Dial

A [Readout](../system-ui/templates.md#readout) (the template the Calculator
uses too): the number is typed in its line, up to 32 characters, and
drawn in threes while it holds digits alone. The letter keys type their
digit; the line takes digits, `*`, `#` and `+`. Under the line:

- the **Call row**: "Call …", the number as typed, and under it "Number as
  typed", or why no call can be made now;
- up to **three contacts** whose numbers hold what is typed (Contacts'
  MatchPart), each its name and number, asked again as the line is
  echoed.

Enter, or the middle softkey (its icon a phone), calls the row focused:
the Call row the number as submitted, a contact's row the number it
shows. Telephony places the call.

The call itself is never the app's screen: the system UI shows it, from
Telephony's call topic, on its own full screen, where it is answered or
ended, muted, held, and tones are sent
([Calls on screen](../system-ui/calls.md)).

The Call row says why no call can be made, from Telephony's state topic,
and Enter then does nothing:

| Call row says | When |
|---|---|
| Airplane mode | the modem on, off the air |
| No SIM | no SIM, a SIM failed, or the modem off for want of one |
| Phone off | the modem off for another reason |
| SIM locked | the SIM asks for its PIN or PUK, or is blocked |
| No network | registered neither at home nor roaming |
| Codes come later | a code ending in `#` (USSD), not sent |

Alt + Backspace, tapped, clears the line. Dial comes back as the owner
left it, after another view too, and the resume token carries the line
while the app is behind.

## Emergency numbers

The app treats **112** and **911** as emergency numbers
(`phoneapp_emergency_number()`). What the code does with them:

- In Dial, a row that would call one (the Call row, or a contact whose
  number is one) is marked, and the hint says "Hold Enter to call.".
  Enter tapped there calls no one. Enter, or the middle softkey's key
  (F2), **held half a second** asks Telephony at once, whatever the state
  the Call row shows. The other rows call as ever.
- From a row with no line to hold Enter in (Recent, a number's screen, a
  contact), a Confirm asks first: "Call …?", "This calls the emergency
  services.".
- The Call row says "Emergency number", or the state it may fail in
  ("…, the call may fail"), or, with the modem off, "… · can't call".
- Asked while another call is under way, that call is hung up, its end
  waited for (10 s at most, `PHONEAPP_HANG_UP_MS`), and the number asked
  again, once.
- A call Telephony does not place is never only logged: Dial comes up
  with the number in the line, its Call row saying "Couldn't call" and
  why ("In a call", "Try again", or the state).

**Only by hand.** The app places a call, any number, only on an event a
person's own key or tap made (`by_hand`,
[Keys from the shell](../system-ui/input.md#keys-from-the-shell)). From
the developer shell's keys, a number submitted, 112 held, a Confirm, a
Recent row or a contact's number calls no one, and the app logs "call
refused: not by hand" at info, with no number. An emergency number is
refused before anything is latched, so no call under way is hung up for
it.

!!! info "Why held, not tapped"
    One key pressed must not reach the emergency services. A row of
    Recent or a contact has no line to hold Enter in, so it asks first
    instead.

!!! warning "Trap: no call with the modem off"
    The app asks whatever the state, and Telephony decides. With the
    modem on, Telephony makes no SIM, network or airplane check for an
    emergency number and leaves the call to the modem. With the modem
    off it places none, and a missing SIM turns the modem off: without a
    SIM, an emergency number reaches no one yet. The Call row says so.

!!! warning "Trap: a late tap taken as held"
    A tap the loop came to late once looked held. Input now reads the
    keys waiting before a hold acts: see
    [Keys and input](../system-ui/input.md#repeats-and-holds).

## Recent

The calls Contacts keeps, newest first, read whole when shown (up to
200). Each row: the contact's initials, or a phone; the contact's name,
the number grouped, or "Unknown caller"; what the call was ("Missed",
"Declined", "Incoming · 3 min", "Outgoing · no answer"; under a minute in
seconds); and its time. A missed call is bold.

| Key | Does |
|---|---|
| E, Enter, the middle softkey, a tap | open the call: its contact, or the number's screen |
| C, or Options › Call back | call it back |
| O, or Options › Open | open it |
| N, or Options › Add to contacts | a new contact with that number (a number not in contacts) |
| X, or Options › Remove from Recent | forget that call |
| L, or Options › Clear all | asks "Clear all calls?" ("Recent is emptied on this phone. Contacts stay."), then forgets them all |

With no calls: "No calls", "Calls stay here for 90 days.", and Dial on the
middle softkey. When the calls could not be read: "Couldn't read calls",
"They are read again when you come back."

**A number's screen** (a call with no contact): titled with the number
grouped; the number (E calls it) and its last 5 calls, each what it was
and when ("12:41" today, the day and month and time this year, the date
before). Options: Call (C), Add to contacts (N), Remove from Recent (X).
A hidden number's screen is "Unknown caller", with nothing to call or
add.

!!! info "Why a tap opens a call, never calls"
    A stray touch on Recent must call no one. Calling back is in
    Options, or on the number's or the contact's screen.

## Missed calls

The data program keeps the call history from Telephony's call topic and
posts each missed call for the app on its one channel, **Missed calls**
(`missed`): see
[Contacts](../subsystems/contacts.md#the-missed-call-notification).
Opened, the notification starts the app on Recent, on that call.

## Its place

The resume token keeps the view, the screen, the screen a contact goes
back to, the contact's or the call's id, a number's screen's number, or
Dial's line as typed. The contacts topic's counts tell when contacts or
calls changed: the screen on top is read again, Dial's matches asked
again; behind, nothing until Shown. Names, numbers and addresses are
never logged.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_phoneapp.c` | the app against a fake system UI, Contacts and Telephony: views, Dial and its matches, can't call, emergency numbers held or asked, a call under way hung up first, Recent, a number's screen; nothing reaches a modem |
| `tests/unit/test_ui_phone.c` | the screens as the system UI draws them: `tests/screens/phone-*.png` |
| `tests/unit/test_ui_readout.c` | the Readout template: the line, its rows, a row held |
| `tests/unit/test_contacts_feed.c`, `test_contacts_notify.c` | the call history fed from Telephony, the missed call posted |
