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
| The system UI's side | `src/ui/notif.c` (banner, indicator, the question), `scr_notif.c` (centre, history), `scr_notif_set.c` (settings), `ui.c` (Alt+N, when the glass shows a draw) |
| Messages posting | `src/data/messages.c`; the app opening a conversation: `src/apps/messages/msgapp.c` |
| The shell | `notify` (`src/commands/notify.c`) |

## Who may post

An **app** posts for itself only: a caller whose program has a manifest in
`/etc/apps` is that app. A program with no manifest there is a
**service** and may post, and take back, for any app (the data program
posts for Messages). A caller whose manifest is there but cannot be read
(no memory or descriptor left, a damaged file) is told *Unavailable*; it
is never taken for a service.

The channel must be one the app's manifest declares (`[[channels]]`, 8 at
most, each with its level). A manifest that does not decode, or gives a
channel a level none of the four, is a damaged one: nothing is posted for
that app (its own posts are told *Unavailable*, a service's *Not found*).
Only the system UI and the developer's shell read what was posted.

What `Post` answers:

| Answer | When |
|---|---|
| OK, with the id | Posted, or replaced (the id kept) |
| OK, id 0 | Held for the owner's answer (see [Asked first](#asked-first)) |
| *Not found* (`NOT_FOUND`) | No notification in the call, no readable manifest for the app, or a channel it does not declare |
| *Denied* | A task that is no program, or an app posting for another |
| *Denied* (`NOT_ALLOWED`) | The owner answered *Don't allow* for the app |
| *Unavailable* | The caller or its manifest cannot be read now, 8 apps already wait for an answer, or the notification could not be held or kept |

!!! info "Why services may post for an app"
    Messages' notifications come from the data program, which receives the
    SMS while the app is not running. The notification belongs to the
    app: its icon, its channels, the owner's answer about it.

!!! info "Why a manifest that cannot be read makes no service"
    A service may post and take back for any app. Taking a program whose
    manifest failed to read for a service would hand an app that power
    whenever flash or memory ran short.

## Posting

- One of the same app, channel and **group** (not empty) is replaced, its
  id kept. Without a group every post is a new one.
- A post marked **`quiet`** (a service telling again what still holds,
  as at its start) never alerts. Replacing one, it keeps that one's place
  and level, and its time unless it carries its own `time` (when what it
  tells happened), which Notifications takes, never later than now.
- A post not marked quiet becomes the newest, stamped with the service's
  time, its level decided anew.
- An **`ongoing`** one is not dismissed by X, Clear all or Open;
  `Cancel` or the owner's *Don't allow* takes it away.
- `Cancel` takes one back by its id, or every one of a group (id 0). A
  group's lines in the history go too; `Cancel` by id touches only posted
  ones.
- A **`private`** one is shown by its `public_text` only, everywhere (see
  [In the system UI](#in-the-system-ui)).
- A title, text, public text or lead cut by its poster in the middle of a
  character ends before that character.

## Asked first

The first time an app posts, its notifications are **held** and the owner
is asked: *Allow*, *Allow quietly* (every channel Quiet at most) or
*Don't allow*. Built-in apps are asked too. The answer is kept in
Notifications' settings; it can be changed in Settings › Notifications.

While held:

- `Post` answers OK with id 0;
- up to **4** are held for each app: one of the same channel and group
  replaces the held one, otherwise the oldest held one is dropped;
- up to **8** apps wait at once; a post of another app is told
  *Unavailable*;
- held ones are in memory only: a restart of the system program before
  the answer loses them, and the app has to post again;
- a held post keeps whether it was posted quietly, and is posted so once
  the owner allows it;
- a `Cancel` of a group takes its held ones back too; with none left, the
  app is no longer asked.

Posts that come before Notifications has read its settings are held the
same way, then posted, dropped or asked about as the answers say.

*Don't allow* refuses the app's posts from then on: the poster is told
*Denied* (`NOT_ALLOWED`), the owner is told nothing. It also takes back
everything the app had posted, ongoing ones too, gone as a `Cancel` goes,
not to the history; what is already in the history stays.

An answer is written to Settings before it is told OK. One Settings cannot
take now (busy, not reached) is refused (*Unavailable*) and the slot is
left as it was, so the question comes back. With all 64 apps' slots taken
it is refused (*Unavailable*, `FULL`) and logged.

In the system UI the question is a sheet over whatever is on screen:

- never while the owner types; asked once the field is left;
- never over an open Options menu; asked once it closes;
- the letters are **Y**, **U** and **N**;
- it takes no key or tap until the glass has shown it, and for **500 ms**
  after that;
- **Back** answers nothing: that app is asked again only once it posts
  again. Each question carries the topic's `held` at its app's latest
  post; the system UI keeps the apps sent away (8 at most) with that
  count, and forgets one once it no longer waits, or when Notifications
  or the system UI starts again;
- closed by a change of screen (Home, Alt+N, an app opening), it is asked
  again over the new screen.

!!! info "Why Y, U and N, not the design's A and Q"
    In the key map A moves left and Q is Back. An option's letter is never
    a steering letter (RFC 0037); with Q as "Allow quietly", a Back press
    would grant a permission.

!!! info "Why the wait"
    The sheet comes on its own. A key pressed for the screen beneath as it
    appears — Enter, with Allow focused — would answer it, and an app could
    time its first post to a keypress.

!!! warning "Trap: timed from the draw, not from the glass"
    The first guard ran 500 ms from when the sheet was made. The e-paper
    shows a draw about 0.7 s after it is sent (1.0 s for a full refresh),
    and a draw sent while a refresh runs waits for it, so the guard ran out
    before the owner could see the question. The display now tells the UI
    when a draw went to the screen; the UI keeps when the refresh under way
    ends and when the one waiting will, and counts the glass from those
    (720 ms and 1020 ms by default: the refreshes and the driver's 20 ms
    wait).

!!! warning "Trap: one app remembered for all"
    Back was first kept for one app, against the topic's `held`, which
    moves with any app's post. With two apps waiting, Back on each brought
    the other back without end, and any app's post asked a declined one
    again; hence a `held` in each question.

## How loud

Each channel has a level, the manifest's or the owner's:

| Level | Does |
|---|---|
| Silent | in the centre only |
| Quiet | also the header's indicator, no sound |
| Normal | also a banner, and a vibration |
| Urgent | also wakes the screen at once (a full refresh) |

The level is Quiet at most for an app allowed quietly and while the owner
types, and Silent under **Do not disturb** (`notifications.dnd`, Settings
› Focus modes; no exceptions yet). It is decided when the notification is
posted (or replaced by a post not marked quiet) and kept: one that came
under Do not disturb stays Silent, in the centre only, after it ends.
Vibrations are gathered: at most one in 5 s, for all apps together; an
Urgent one has a pattern of its own. A `quiet` post never alerts, a held
one included.

## Kept through restarts

Each posted notification is a file under `PNUT_NOTIFICATIONS_DIR`
(`/var/lib/notifications/now/` on the device). 64 are kept, **16 of them
at most for one app**: past its 16 an app's own oldest goes to the
history, never another app's. Past 64 the oldest Silent one goes, else the
oldest Quiet one, else the oldest.

The history keeps the dismissed ones (X, Clear all, opened) and those
pushed out, 200 at most, the oldest going first. Each is a line: the
title and the start of the text, 128 bytes each (a private one's public
text), kept on flash. Lines go after 7 days, counted only once the clock
is set; one dismissed before the clock was set (stamped before 2024)
goes only past the 200. The owner's *Clear history* empties it, and a
poster's `Cancel` of a group takes that group's lines out. Held ones are
not kept (see [Asked first](#asked-first)).

Ids are reserved ahead in a file, so after a restart they jump (by up to
64): never reused.

The owner's answers and channels' levels are Notifications' settings, in
slots: **64 apps' answers and 63 channels' levels** (the owner's changes
only), and `dnd`. In a new slot the answer (or level) is written first,
the app's id (or channel's key) after, so a slot never names an app whose
answer was not taken; a changed answer is one write, taken or refused
whole.

!!! info "Why 64 and 63"
    A settings owner may have 256 settings; the library adds each
    service's log level as one of them. 64 × 2 (app, answer) + 63 × 2
    (channel, level) + `dnd` = 255.

!!! warning "Trap: an answer told OK that Settings never got"
    Answers were first told OK whatever became of their writes. With 8
    writes in flight, a burst of answers lost half of them at the next
    start, and a *Don't allow* could come back as *Allow*. A write is now
    checked before the answer is told OK.

## The topic

`notifications` tells the system UI that something changed. It carries
counts, ids and app ids, never a title or a text; but any native program
can read a topic (RFC 0005), so any can tell which apps have
notifications and when they come. Beside `version`, `count`, `newest`,
`asking` and `dnd` it carries:

- `arrived`, `arrived_level` and `arrived_id`: the posts that alerted
  since the start — Normal and louder, not quiet, a replacement too — and
  the last one's level and id. The banner counts arrivals by `arrived`
  and shows the one `arrived_id` names.
- `held`: posts held for an answer since the start, any app's. `Questions`
  gives, for each app waiting, the value `held` took at its latest post.
- `noted`: the apps of the newest Quiet and louder notifications, newest
  first, each once, three at most: the indicator.

!!! warning "Trap: the newest id is not an arrival"
    The first version counted an arrival whenever the topic's newest id
    changed. Dismissing the newest one changes it too — a banner came for
    the one before it — and a replacement (a new message in the same
    conversation keeps its notification's id) changed nothing, so it would
    have raised none. Found on the phone; hence `arrived`.

!!! warning "Trap: the banner showed the newest line"
    The banner took its words from the newest line, whatever its level: a
    Quiet post that came after the one that alerted was bannered in its
    place. Hence `arrived_id`.

## In the system UI

**The banner** replaces the header's title row: the app's icon, the
sender in bold, the text. It shows the notification that alerted
(`arrived_id`), looked for page by page; when that one is gone before the
banner goes up, there is none. Arrivals are gathered: one banner at most
every 5 s, several as "N new"; an Urgent one at once. A post made while
the owner types is lowered to Quiet and never bannered, then or after;
one that alerted before the owner began to type waits until the field is
left. One waiting is dropped if its app is opened meanwhile. The banner
has no timeout: it stays until the glass has shown it, and then the
owner's next key, or a tap anywhere, takes it down. At start, and when
Notifications restarts, what is already posted raises no banner.

**Private ones** show a lock icon and their public text ("Private
notification" when they have none), in the banner, the centre and the
history alike: the lines Notifications gives never carry a private one's
text.

**The indicator**, after Wi-Fi's icon: the `noted` apps' icons, then a
moon under Do not disturb.

**The centre** (Alt+N outside a text field, or a tap on the header): a
heading per app, the app of the newest first; each row its initials or the
app's icon, title, text and time — no time when the clock was not set
then (stamped before 2024) or the zone is unknown. *Open* asks
Notifications for the action, which leaves the notification posted, then
starts the app with Welcome's reason `NOTIFIED`; an app already running
gets the event `Notified` (a warm one `Shown` first). Once the app was
started or told, the notification is dismissed (an ongoing one stays) and
the centre goes, so Back from the app returns where the owner was. If the
app cannot be started, the centre and the notification stay, and a line
at the top says "Couldn't open *app*" until Open is tried again. *X*
dismisses one; Options: the focused one's second action, Clear all,
History. From the history, Alt+N or a tap on the header returns to the
centre under it; over the SIM PIN screen they do nothing.

**The history**: the dismissed ones, newest first, 20 read at first and
20 more as the focus nears the end, up to 200, read again as the topic
moves. Options › *Clear history* asks first: *Yes, clear it* or *No, keep
it*.

**Settings › Notifications**: each app, its channels' names and the
owner's answer; an app's permission and its channels; a channel's level,
and Options › *Reset to the app's level*. **Settings › Focus modes**: Do
not disturb.

An app's words are drawn as the templates draw them: a character the
text fonts do not draw as such (a control character, an invisible or
direction-changing one, the backslash, one of the system's icons) is
shown as its bytes, `\xNN` each.

!!! info "Why an app's words are escaped"
    The lock is a glyph of the system's icons. Drawn as it came, an app's
    title or text could show the lock and look like a private
    notification, or carry a line break into the banner.

!!! warning "Trap: one manifest read per line"
    Every line's icon and every heading read the app's manifest from flash:
    the UI's loop ran 311–718 ms against its 250 ms budget on the phone,
    and a full centre would take seconds. The last eight apps' icons and
    names are kept (`NOTIF_APPS_KEPT`). Settings › Notifications did the
    same at every post, reading every page of `Apps` and each app's
    manifest again; its screens now read again only when they come back on
    top, after their own change, when the apps waiting for an answer
    change, when Notifications starts again, or after a read that failed.

## Messages

Messages posts on three channels, all Normal in its manifest:

| Channel | Group | Title, text | Posted | Taken back |
|---|---|---|---|---|
| `new` | the conversation's id | the peer, the newest message's start | while the conversation has unread messages | once none is unread, or the conversation is deleted |
| `failed` | `failed-` and the id | the peer, "Couldn't send" | a message's transport reports a failure, or a queued message cannot be read back | the conversation is opened, a message is sent into it again, or it is deleted |
| `full` | `full` | "Messages", "A message could not be kept" | the store becomes full | once room is made |

The main action is `open` with the conversation's id in 8 bytes, least
significant first (0 for `full`: the inbox). A delivery posts loudly; any
other change of a conversation with unread messages posts it again
quietly, carrying its newest message's time. Taking a group back also
takes its lines out of the history, so a conversation's lines leave the
history once it is read or deleted. None is private: the peer and the
start of the newest message show in the centre, and in the history until
then.

When Notifications is reached (at start, after it restarted), Messages
brings every conversation in step, quietly and the oldest first, so that
the newest ends up listed first: unread ones posted with their newest
message's time, read ones taken back. The storage-full one is posted
again quietly while the store is full, and taken back while it is within
its limit. Calls go as the client has room (8 in flight). A change that
finds no room waits, in the order made, and goes at the next answer,
before the re-sync's; past 8 waiting, the oldest is given up with a
warning. While Notifications is away only what the re-sync cannot make up
for waits: taking back a deleted conversation's notifications, or a
"Couldn't send"; a failure while away is not told.

Its own texts ("Couldn't send", "A message could not be kept") are
translated in the app's catalogue, `org.pnut.messages`.

!!! warning "Trap: Shown and Notified at once"
    With Messages kept warm in a thread, opening a notification sends
    `Shown` and then `Notified` at once. `Shown` began reading the thread
    again; `Notified` opened the notified conversation while a page of
    that read was out, and the late pages were added to the new thread:
    bubbles out of order, or another conversation's under the notified
    name. The app now has one read out at a time, and drops the answer of
    one that `Notified` replaced.

## Testing

- `tests/unit/test_notifications.c` — the service with Settings, a fake
  Haptics and a temporary directory: who may post, asking and holding
  (quiet ones too), Don't allow, levels, Do not disturb, the flood (50
  posts, one vibration), the indicator's apps, 64 apps' answers and 63
  channels' levels sent in bursts, an answer taken or refused whole, the
  topic's counts.
- `tests/unit/test_notifs_store.c` — the store alone, in a temporary
  directory: replacing by group (quietly too), each app's 16 and the 64,
  levels, the history, its age and Clear history, ids and files across
  restarts, damaged files.
- `tests/unit/test_ui_notify.c` — banner, indicator and the question with
  a fake Notifications: gathering, the one that alerted, typing, Back
  with two apps, the guard. The test shortens the times through
  `struct ui_config_s`: `notif_gather` (500 ms instead of 5 s), `armed`,
  `glass` and `glass_full`.
- `tests/unit/test_ui_centre.c` — the centre and the history on the fake
  app harness (`fake_app.h`), with a fake Notifications serving pages:
  Open (and an app that cannot be opened), Clear all, Clear history,
  paging, Alt+N.
- `tests/unit/test_ui_notif_set.c` — the settings screens with the real
  Settings module.
- `tests/unit/test_messages.c` (`test_messages_notify*`) — Messages'
  posting, the re-sync, "Couldn't send" and the storage-full one, with a
  fake Notifications that can go away and come back;
  `tests/unit/test_msgapp.c`
  (`test_msgapp_*notified*`) — the app opened for a notification, cold
  and warm.
- Screens: `banner*.png`, `notifications*.png`, `history.png`,
  `permission.png`, `notif-*.png`, `focus-modes.png`.

On the phone: `notify post <app> <channel> <title> <text>` as a made-up
app whose manifest is staged in a test image (never the real Messages);
the shell's `keys` and `screen`, which `tools/device/uiscreen.py` runs and
saves as a picture.

!!! warning "Trap: double quotes in an NSH command line"
    `notify post` takes exactly four words after `post`: the title and the
    text are one word each. A double-quoted text of several words left the
    command without its prompt, and the next command looked hung.
