# Messages

Messages, `org.pnut.messages`, was the first native app: a program of its
own, `pnut_msgapp`, which the system UI starts when the owner opens its
tile in Menu or on Home, or one of its notifications
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
NxInit never starts it at boot and never restarts it. It shows the inbox
and the threads of the messages store, which the data program keeps
([Messages](../subsystems/messages.md),
[RFC 0029](https://github.com/pnut-labs/design/blob/master/rfcs/0029-messages.md)):
SMS, and whatever other network a
[transport](../subsystems/messages.md#being-a-transport) brings.

| Part | Code |
|---|---|
| The app: its events, what it loads, sending, deleting | [`src/apps/messages/msgapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/messages/msgapp.c) |
| Its pages, each in a file that answers the page's own keys: the inbox, a thread, a message read whole | [`msg_inbox.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/messages/msg_inbox.c), [`msg_thread.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/messages/msg_thread.c), [`msg_whole.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/messages/msg_whole.c) |
| What it shares with Phone: initials, a number's grouping, a contact's name; the page for a LoRa node's key | [`src/apps/common/words.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/words.c), [`nodepage.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/nodepage.c) |
| An SMS's length, as the composer writes it | [`sms.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/messages/sms.c), by libpnut's count ([`pnut/sms.h`](../subsystems/messages.md#the-limit)) |
| The Editor's text, written down and read back | [`src/apps/common/edtext.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/edtext.c) |
| The program, its manifest | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/messages/manifest.toml) |
| The store, and the notifications it posts for the app | `src/data/messages.c` |

Its manifest lists the List, Conversation, Confirm, Empty, Busy and Editor
templates, and four notification channels: **New messages** (`new`), **Couldn't
send** (`failed`) and **Storage full** (`full`), Normal at first, and **LoRa
channels** (`groups`), Quiet at first; Settings shows these names in the
phone's language. The data program posts on them for the app, as a message
comes while the app is not running (see
[Notifications](../subsystems/notifications.md)).

## The inbox

A List of the conversations, newest first. Each row:

- a lead: for a number, its last two digits; for any other name, its
  first two letters or digits, in capitals (the app reads no contacts
  yet);
- its title (a channel's name), or the peer when it has none; the newest
  text, and its time, which the system UI writes:
  the clock today, the weekday for the six days before, then the day, and
  the year alone for another year. In a thread the clock stands beside them
  ("Mon 18:20");
- bold while it has unread messages.

The conversations are read whole when the inbox is shown, up to 200 (the
rows the system UI keeps), so its pages of 20 are answered from memory.
With none: "No messages", "Messages that come by SMS show here."

| Key | Does |
|---|---|
| E, Enter, a tap | open the conversation |
| R, or Options › Mark read | mark it read |
| X, or Options › Delete conversation | asks "Delete the conversation with …?" and how many messages go, then deletes it |
| Back | leaves the app |

When the conversations cannot be read (Messages refused, or did not
answer in time while it reads its files at start), the inbox says
"Couldn't read messages", "Trying again in a moment.", once, not "No
messages", and they are read again every 2 s until they can be.

!!! warning "Trap: a row named by its place"
    Inbox rows were first named by their place in the list. A key pressed
    as an SMS came in, the inbox read again in a new order, could act on
    another conversation. A row's id is now its conversation's id, and the
    Confirm names the peer.

## A thread

A [Conversation](../system-ui/templates.md#conversation): the messages as
bubbles, six a page, the newest at the foot, older ones a page above as
the owner scrolls up. The owner's bubbles carry their mark: sending
(queued, sending, or not confirmed), sent, delivered, or failed. The
title is the conversation's, or the peer. In a group each bubble has its
sender.

The **composer** at the foot sends to the thread's peer, over the thread's own
transport, which it names: "SMS", or the transport's label, or its name while
it is not registered:

- its counter is the text's length against the transport's limit. For SMS,
  as `54/70` reads: GSM 7-bit characters against 160, or, once the text
  holds any other letter, UTF-16 units against 70; longer, against parts of
  153 or 67 each. A character of GSM's extension table counts two. For a
  transport that counts bytes, the text's bytes against its most; none
  without one. The text is always sent as typed: this only counts. The
  counter is a quiet update, drawn with the next redraw (RFC 0037's e-paper
  rules);
- the composer has the keys first: letters type, and **Send** (the middle
  softkey) or Enter sends what is typed, never an empty text. Its bubble is
  added and the field cleared; the bubble says failed at once when the
  transport is quiet. One send is out at a time; a refusal (a text over the
  limit among them) says "Not sent" under the field, one for a character that
  the thread's transport does not take
  ([Clean texts](../subsystems/messages.md#clean-texts)) "Not sent: character
  not allowed", no answer in time "Not confirmed". It sends only on a submit a
  person's own key or tap made (`by_hand`): submitted from the developer
  shell's keys, nothing is sent and the field keeps its text;
- what is typed is kept for its thread, from the composer's live echoes:
  given back whenever that thread is shown again (after the centre, the
  SIM PIN, Home and back, or a notification of it), until it is sent,
  the conversation is deleted, or another thread is opened;
- a conversation whose transport was removed has no composer, and Send is
  off: it is there to read.

What the transports are, and their limits, the app asks Messages when it
starts, and again when the topic says that they changed (`states`).

| Key | Does |
|---|---|
| Find + W (or Find + Q) in the composer; then W and S | onto the newest bubble, and along them; W past the oldest asks for an older page, S past the newest goes back to the composer |
| Enter or E on a bubble | reads its message whole, in the Editor's read-only mode, titled by the peer; Back from it is the thread |
| X, or Options › Delete message | asks "Delete this message?", quoting the message's start, then deletes it; from the composer, the newest bubble on screen |
| Back | the inbox |

A thread is **marked read** up to the newest message shown, as it opens
(which also tells Messages it was opened), and as new messages come while
it is on top.

!!! info "Why a message is read whole in the Editor"
    A bubble holds 320 bytes; RFC 0029 allows a message 1530. A longer
    one is cut with an ellipsis, and Enter reads it again from Messages
    and shows it whole.

!!! info "Why nothing is marked read behind"
    The app is told **Hidden** when it goes behind (kept warm, or its
    screen under one of the system UI's own) and **Shown** when it is on
    top again. A message that came into the open thread meanwhile is
    shown but not marked read until Shown: the owner has not seen it.

!!! warning "Trap: Delete message deleted another"
    After a bubble was replaced, "Delete message" could name, and delete,
    the wrong message. The app keeps each bubble on screen by its
    message's id and first words: the Confirm quotes them, and the id
    deleted is the one named.

!!! warning "Trap: Not sent, then sent twice"
    A send not answered in time may still have been queued by Messages,
    whose bubble then comes with the topic. Saying "Not sent" would have
    the owner send it again: it says "Not confirmed".

## Its place and its notifications

- **Its place**: the thread open (its id, transport and peer, and its title
  and kind where it has them), or nothing for the inbox. The system UI gives it
  back if the app was stopped behind; a thread that is gone by then shows the
  inbox. The reply being typed is not in it: a stop behind loses it, while being
  kept warm does not.
- **A notification** opened (Welcome's reason `NOTIFIED`, or the event
  Notified while it runs) carries the action `open` and the
  conversation's id, 8 bytes, least significant first: the inbox is read,
  then that conversation opened.
- The `messages` topic says which conversation changed: the thread open
  is read again, or the inbox.

The app keeps no files of its own. Messages lets it in by name, as it does the
system UI and the developer's shell; any other program needs a permission
([Who may do what](../subsystems/messages.md#who-may-do-what)). A message's
text, a peer and a number are never logged.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_msgapp.c` | the app against a fake system UI and a fake Messages: the counter, the inbox and its pages, Empty, a thread and its older pages, sending, deleting asked first, the reply kept, Back, started again in its thread, Hidden and Shown, a change; a mesh's thread, its title, label and counter (`test_msgapp_mesh`), and one only to read (`test_msgapp_read_only`) |
| `tests/unit/test_ui_messages.c` | the inbox, a thread and a message read whole, drawn by the real system UI: `tests/screens/messages-*.png` |
| `tests/unit/test_ui_conv.c` | the Conversation template: bubbles, the composer, older pages, options on a bubble |
| `tests/unit/test_messages.c` | the service; among its tests, who may read, send and delete |
