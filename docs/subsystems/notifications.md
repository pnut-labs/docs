# Notifications

Notifications keeps what apps and services post for the owner, decides how
loudly each one is told, and lets the system UI show them: a banner over
the header, an indicator of apps' icons, the centre, the history, the
question asked before an app may post, and the settings. Design:
[RFC 0020](https://github.com/pnut-labs/design/blob/master/rfcs/0020-notifications.md);
the interface: [Notifications](../interfaces/notifications.md).

| Part | Code |
|---|---|
| The service, in the system program | `src/system/notifications.c`, its store `notifs_store.c` |
| The system UI's side | `src/ui/notif.c` (banner, indicator, the question), `scr_notif.c` (centre, history), `scr_notif_set.c` (settings) |
| Messages posting | `src/data/messages.c`; the app opening a conversation: `src/apps/messages/msgapp.c` |
| The shell | `notify` (`src/commands/notify.c`) |

## Who may post

An **app** posts for itself only: a caller whose program has a manifest in
`/etc/apps` is that app. Any other program is a **service** and may post
for an app (the data program posts for Messages). The channel must be one
the app's manifest declares (`[[channels]]`, 8 at most, each with its
level). Only the system UI and the developer's shell read what was posted.

!!! info "Why services may post for an app"
    Messages' notifications come from the data program, which receives the
    SMS while the app is not running. The notification belongs to the
    app: its icon, its channels, the owner's answer about it.

## Asked first

The first time an app posts, its notifications are **held** and the owner
is asked: *Allow*, *Allow quietly* (every channel Quiet at most) or
*Don't allow* (refused from then on, quietly). Built-in apps are asked
too. The answer is kept in Notifications' settings; it can be changed in
Settings › Notifications.

In the system UI the question is a sheet over whatever is on screen:

- never while the owner types; asked once the field is left;
- the letters are **Y**, **U** and **N**;
- it takes no key or tap for **500 ms** after it appears;
- **Back** answers nothing: the app is asked again only once it posts
  again (the topic's `held` count moves);
- closed by a change of screen (Home, Alt+N, an app opening), it is asked
  again over the new screen.

!!! info "Why Y, U and N, not the design's A and Q"
    In the key map A moves left and Q is Back. An option's letter is never
    a steering letter (RFC 0037); with Q as "Allow quietly", a Back press
    would grant a permission.

!!! info "Why the half-second"
    The sheet comes on its own. A key pressed for the screen beneath as it
    appears — Enter, with Allow focused — would answer it, and an app could
    time its first post to a keypress.

## How loud

Each channel has a level, the manifest's or the owner's:

| Level | Does |
|---|---|
| Silent | in the centre only |
| Quiet | also the header's indicator, no sound |
| Normal | also a banner, and a vibration |
| Urgent | also wakes the screen at once (a full refresh) |

The level drops to Quiet at most while the owner types, and to Silent
under **Do not disturb** (`notifications.dnd`, Settings › Focus modes; no
exceptions yet). Vibrations are gathered: at most one in 5 s, for all apps
together. A `quiet` post (a service posting again what still holds, as at
its start) never alerts.

## Kept through restarts

Each posted notification is a file under `PNUT_NOTIFICATIONS_DIR`
(`/var/lib/notifications/now/` on the device); 64 are kept, the oldest
going to the history. The history keeps the dismissed ones (X, Clear all,
or opened) for 7 days, 200 at most. Ids are reserved ahead in a file, so
after a restart they jump (by up to 64): never reused.

The owner's answers and channels' levels are Notifications' settings, in
slots: **64 apps' answers and 63 channels' levels** (the owner's changes
only), and `dnd`.

!!! info "Why 64 and 63"
    A settings owner may have 256 settings; the library adds each
    service's log level as one of them. 64 × 2 (app, answer) + 63 × 2
    (channel, level) + `dnd` = 255.

## The topic

`notifications` tells the system UI that something changed. Beside the
counts it carries:

- `arrived` and `arrived_level`: the posts that alert since the start (a
  replacement too, never a quiet post), and the last one's level. The
  banner counts arrivals by this alone.
- `held`: posts held for an answer since the start: an app posting again
  while asked.
- `noted`: the apps of the newest Quiet and louder notifications, newest
  first, each once, three at most: the indicator.

!!! warning "Trap: the newest id is not an arrival"
    The first version counted an arrival whenever the topic's newest id
    changed. Dismissing the newest one changes it too — a banner came for
    the one before it — and a replacement (a new message in the same
    conversation keeps its notification's id) changed nothing, so it would
    have raised none. Found on the phone; hence `arrived`.

## In the system UI

**The banner** replaces the header's title row: the app's icon, the
sender in bold, the text; a private notification's public text after a
lock ("Private notification" when it has none). Arrivals are gathered:
one banner at most every 5 s, several as "N new"; an Urgent one at once.
None while the owner types; one waiting is dropped if its app is opened
meanwhile. It has no timeout: it goes with the owner's next key. At start,
and when Notifications restarts, what is already posted raises no banner.
An app's words are drawn as the templates draw them: a control character
or a glyph of the system's icons as its bytes, never as the lock.

**The indicator**, after Wi-Fi's icon: the `noted` apps' icons, then a
moon under Do not disturb.

**The centre** (Alt+N outside a text field, or a tap on the header): a
heading per app, the app of the newest first; each row its initials or the
app's icon, title, text and time — no time when the clock was not set
then (stamped before 2024) or the zone is unknown. *Open* asks
Notifications for the action and starts the app with Welcome's reason
`NOTIFIED`; an app already running gets the event `Notified` (a warm one
`Shown` first). The centre closes first, so Back from the app returns
where the owner was. *X* dismisses one; Options: the focused one's second
action, Clear all, History.

**The history**: the dismissed ones, newest first, 20 read at first and
20 more as the focus nears the end, up to 200.

**Settings › Notifications**: each app, its channels' names and the
owner's answer; an app's permission and its channels; a channel's level,
and Options › *Reset to the app's level*. **Settings › Focus modes**: Do
not disturb.

!!! warning "Trap: one manifest read per line"
    Every line's icon and every heading read the app's manifest from flash:
    the UI's loop ran 311–718 ms against its 250 ms budget on the phone,
    and a full centre would take seconds. The last eight apps' icons and
    names are kept (`NOTIF_APPS_KEPT`).

## Messages

Messages posts one notification per conversation (its group is the
conversation's id): the peer as the title, the newest text, the action
`open` with the conversation's id in 8 bytes, least significant first. A
delivery posts loudly; a read conversation is taken back. When
Notifications is reached again (at start, after it restarted), Messages
brings every conversation in step — unread ones posted quietly, read ones
taken back — as the client has room (8 calls in flight) and the rest as
answers come back. Its own texts ("Couldn't send", "A message could not be
kept") are translated in the app's catalogue, `org.pnut.messages`.

## Testing

- `tests/unit/test_notifications.c` — the service with a fake Haptics and
  a temporary directory: asking, holding, levels, Do not disturb, the
  flood (50 posts, one vibration), 64 apps' answers, the topic's counts.
- `tests/unit/test_ui_notify.c` — banner and indicator with a fake
  Notifications: gathering (a 500 ms window instead of 5 s:
  `ui_config.notif_gather`), typing, the question's letters and its
  half-second (`ui_config.armed`).
- `tests/unit/test_ui_centre.c` — the centre and the history on the fake
  app harness (`fake_app.h`), with a fake Notifications serving pages.
- `tests/unit/test_ui_notif_set.c` — the settings screens with the real
  Settings module.
- Screens: `banner*.png`, `notifications*.png`, `history.png`,
  `permission.png`, `notif-*.png`, `focus-modes.png`.

On the phone: `notify post <app> <channel> <title> <text>` as a made-up
app whose manifest is staged in a test image (never the real Messages),
`keys` and `screen` through `scripts/uiscreen.py`.

!!! warning "Trap: double quotes in an NSH command line"
    `notify post … "Still on for Thursday?"` left the command without its
    prompt, and the next command looked hung. Keep test texts to words
    without quotes.
