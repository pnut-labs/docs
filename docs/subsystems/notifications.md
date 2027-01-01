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
| The system UI's side | `src/ui/notif.c` (banner, indicator, the question), `scr_notif.c` (centre, history), `scr_notif_set.c` (settings), `host.c` (an app opened for a notification: started, brought back or waiting to start, then shown, given up or failed; `Hidden` and `Shown`), `scr_opening.c` (the Busy's keys), `ui.c` (Alt+N, when the glass shows a draw), `redraw.c` (the Urgent banner's full refresh), `main.c` (the UI's descriptors) |
| Messages posting | `src/data/messages.c`; the app opening a conversation: `src/apps/messages/msgapp.c` |
| Missed calls posting | `src/data/contacts_notify.c` (see [Contacts](contacts.md)) |
| Alarms posting | `src/system/alarms_post.c` (see [Time](time.md#alarms-notifications)) |
| The shell | `notify` (`src/commands/notify.c`) |

## Who may post

An **app** posts for itself only: a caller whose program has a manifest in
`/etc/apps` is that app. A program with no manifest there is a
**service** and may post, and take back, for any app (the data program
posts for Messages and for Phone's missed calls, the system program for
Clock's, Calendar's and Reminders' alarms). A caller whose manifest is
there but cannot be read (no memory or descriptor left, a damaged file)
is told *Unavailable*; it is never taken for a service.

The channel must be one the app's manifest declares (`[[channels]]`, 8 at most,
each with its level). Their names and descriptions are translated in the app's
own catalogue
([Its notification channels in other languages](../apps/index.md#its-notification-channels-in-other-languages)).
A manifest that does not decode, is longer than one can be
(`PNUT_APP_MANIFEST_SIZE`, about 3 KB), or gives a channel a level none of the
four, is a damaged one: nothing is posted for that app (its own posts are told
*Unavailable*, a service's *Not found*). Only the system UI and the developer's
shell read what was posted.

What `Post` answers:

| Answer | When |
|---|---|
| OK, with the id | Posted, or replaced (the id kept); also when its file cannot be written (see [Kept through restarts](#kept-through-restarts)) |
| OK, id 0 | Held for the owner's answer (see [Asked first](#asked-first)) |
| *Not found* (`NOT_FOUND`) | No notification in the call, no readable manifest for the app, or a channel it does not declare |
| *Denied* | A task that is no program, or an app posting for another |
| *Denied* (`NOT_ALLOWED`) | The owner answered *Don't allow* for the app |
| *Unavailable* | The caller or its manifest cannot be read now, 8 apps already wait for an answer, or the notification could not be held |
| *Unavailable* (`FULL`) | No room: all of the app's 16, or all 64, are ongoing |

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
  as at its start) never alerts. Replacing one, it keeps that one's
  level, and its place and time unless it carries its own `time` (when
  what it tells happened). That time Notifications takes, never later
  than now, and places the notification among the others by it, as a
  restart orders them; a new quiet post carrying its time is placed so
  too.
- A post not marked quiet becomes the newest, stamped with the service's
  time, its level decided anew; so does a new quiet one carrying no time.
- An **`ongoing`** one is not dismissed by X, Clear all or Open, nor
  pushed out for room; `Cancel` or the owner's *Don't allow* takes it
  away.
- `Cancel` takes one back by its id, or every one of a group (id 0, on
  any of the app's channels), not to the history. With **`forget`**, a
  group's lines in the history go too (a group taken back for good, as a
  deleted conversation); without it, or by id, the history keeps them.
  `Cancel` by id touches only posted ones.
- A **`private`** one's text is shown by its `public_text` only,
  everywhere; its title still shows, in the banner and the centre too,
  so a private one keeps the secret out of its title (see
  [In the system UI](#in-the-system-ui)).
- A title, text, public text or lead cut by its poster in the middle of a
  character ends before that character.

## Asked first

The first time an app posts, its notifications are **held** and the owner
is asked: *Allow*, *Allow quietly* (every channel Quiet at most) or
*Don't allow*. Built-in apps are asked too. The sheet gives the app's
reasons, from its manifest
([Permissions](../apps/permissions.md#the-manifest)). The answer is kept in
Notifications' settings; it can be changed in Settings › Notifications.
Only a person allows: a command in the developer's shell may refuse, or
have the owner asked again.

While held:

- `Post` answers OK with id 0;
- up to **4** are held for each app: one of the same channel and group
  (not empty) replaces the held one, otherwise the oldest held one is
  dropped;
- up to **8** apps wait at once; a post of another app is told
  *Unavailable*;
- held ones are in memory only: a restart of the system program before
  the answer loses them, and the app has to post again;
- a held post keeps whether it was posted quietly, and is posted so once
  the owner allows it; a held one replaced is quiet only if both posts
  were, so a quiet re-post never silences one that was to alert;
- a `Cancel` of a group takes its held ones back too; with none left, the
  app is no longer asked.

Posts that come before Notifications has read its settings are held the
same way, then posted, dropped or asked about as the answers say.

*Don't allow* refuses the app's posts from then on: the poster is told
*Denied* (`NOT_ALLOWED`), the owner is told nothing. Once the answer is
handed to Settings, the app's held posts are dropped, never posted, and
everything it had posted is taken back, ongoing ones too, gone as a
`Cancel` goes, not to the history; what is already in the history stays.
A *Don't allow* written to Notifications' settings another way (the
shell's `settings set`, see [Settings](settings.md)), or read so at a
start, does the same.

An answer is handed to Settings before it is told OK. One Settings cannot
take now (busy, not reached) is refused (*Unavailable*) and logged, and
the slot is left as it was, so the question comes back. With all 64 apps'
slots taken it is refused (*Unavailable*, `FULL`) and logged.

In the system UI the question is a sheet over whatever is on screen:

- never while the owner types; asked once the field is left;
- never over an open Options menu, nor over an app's own sheet that waits
  for the owner; asked once it closes;
- never while the owner [shakes the phone](../apps/shake.md); asked once that is
  over;
- no answer is highlighted at first, so Enter does nothing until the owner
  moves to one; the letters are **Y**, **U** and **N**;
- it takes no key or tap until the glass has shown it, and for **500 ms**
  after that;
- **Back** answers nothing: that app is asked about again only once the owner
  opens it, from Home, Menu or a notification, however often it posts
  meanwhile. The system UI keeps that in memory (`perm.c`): it forgets it as
  it starts again;
- closed by a change of screen (Home, Alt+N, an app opening), it is asked
  again over the new screen.

!!! info "Why Y, U and N, not the design's A and Q"
    In the key map A moves left and Q is Back. An option's letter is never
    a steering letter (RFC 0037); with Q as "Allow quietly", a Back press
    would grant a permission.

!!! info "Why the wait"
    The sheet comes on its own. A key pressed for the screen beneath as it
    appears, a Y being typed, would answer it, and an app could time its
    first post to a keypress. For the same reason nothing is highlighted: an
    Enter would allow.

!!! warning "Trap: timed from the draw, not from the glass"
    The first guard ran 500 ms from when the sheet was made. The e-paper
    shows a draw about 0.7 s after it is sent (1.0 s for a full refresh),
    and a draw sent while a refresh runs waits for it, so the guard ran out
    before the owner could see the question. The display now tells the UI
    when a draw went to the screen; the UI keeps when the refresh under way
    ends and when the one waiting will, and counts the glass from those
    (720 ms and 1020 ms by default: the refreshes and the driver's 20 ms
    wait).

!!! warning "Trap: a Back undone by the next post"
    Back was first kept against the app's posts: one that posted after it
    was asked about again. So an app that posts often brought the sheet back
    again and again. What the owner does decides now: the sheet comes back
    once they have opened the app.

## How loud

Each channel has a level, the manifest's or the owner's:

| Level | Does |
|---|---|
| Silent | in the centre only |
| Quiet | also the header's indicator, no sound |
| Normal | also a banner, and a vibration |
| Urgent | also its banner at once, with a full refresh of the screen |

The level is Quiet at most for an app allowed quietly, and Silent under
**Do not disturb** (`notifications.dnd`, Settings › Focus modes; no
exceptions yet). Under it a call rings silently too: the call's screen
reads `dnd` from Notifications' topic, and plays no sound and starts no vibration
([The ring](../system-ui/calls.md#the-ring)). It is decided when the notification is posted (or
replaced by a post not marked quiet) and kept: one that came under Do not
disturb stays Silent, in the centre only, after it ends. While the owner
types, a post keeps its level, but nothing vibrates, then or after; the
system UI holds its banner until the field is left. Vibrations, through
[Haptics](haptics.md), are gathered: at most one in 5 s, for all apps
together; an Urgent one has a pattern of its own. A `quiet` post never
alerts, a held one included.

## Kept through restarts

Each posted notification is a file, `now/<id>.pb` in
`CONFIG_PNUT_NOTIFICATIONS_DIR` (`/var/lib/notifications` on the T-Deck
Max; `/tmp/notifications` by default, lost at a restart), beside the
history's file `history` and the ids' file `next`. 64 are kept, **16 of
them at most for one app**, and an **ongoing** one is never pushed out for
room. Past its 16 an app's own oldest that is not ongoing goes to the
history, never another app's. Past 64 the oldest Silent one goes, else the
oldest Quiet one, else the oldest, ongoing ones passed over each time.
With none that can go (all of the app's 16, or all 64, ongoing), a new
post is refused (*Unavailable*, `FULL`). The refusal is logged once while
refusals go on, for all apps together, and again only after a post of any
app has been taken (a replacement too). So four apps holding 16 ongoing
ones each fill all 64, and every other app's post is then refused until
one of them ends: a bound left for later, in pnut-os's
[issue 151](https://github.com/pnut-labs/pnut-os/issues/151). The oldest
is the first in the order kept: by time, as a restart reads them back.

The history keeps the dismissed ones (X, Clear all, opened) and those
pushed out, 200 at most, the oldest going first. Each is a line: the
title and the start of the text, 128 bytes each (a private one's public
text), kept on flash. Lines go after 7 days (looked at every hour, and
as the history is read), counted only once the clock is set; one
dismissed before the clock was set (stamped before 2024) goes only past
the 200. The owner's *Clear history* empties it, and a
poster's `Cancel` of a group with `forget` takes that group's lines out.
Held ones are not kept (see [Asked first](#asked-first)).

A file that cannot be written refuses nothing: what was asked holds for
this run. A post whose file cannot be written is kept, counted, published
and answered OK with its id. A notification's file is written whole
under another name and renamed into place, so a restart reads each as
last written: a new post is gone, and a replaced one still posted comes
back in the latest version of it that was written, under the same id,
or not at all if none was. A history that cannot be written (a line added,
Clear history, a `forget`) is kept in memory as asked, and its file is
written whole at the next history write that can be. The failure is
logged as a warning that carries no text, once while that file's writes
keep failing. A notification's file that does not decode is passed over
at every start and never removed, nor is the `.new` file a power loss
left beside one; with more than 64 files in `now/`, the first 64 in the
directory's order are read (pnut-os
[issue 162](https://github.com/pnut-labs/pnut-os/issues/162)).

Ids are reserved ahead in a file, so after a restart they jump (by up to
64); a restart also reads past every id in a notification's file or in
the history, so none kept on flash is given again. While the file of ids
cannot be written, ids are given from memory.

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
    checked as it is handed to Settings, before the answer is told OK.
    One that Settings takes and refuses later is still not seen: the
    answer (or level) holds for this run, and the old one is back after a
    restart (pnut-os
    [issue 162](https://github.com/pnut-labs/pnut-os/issues/162)).

## The topic

`notifications` tells the system UI that something changed. It carries
counts, ids and app ids, never a title or a text; but any native program
can read a topic (RFC 0005), so any can tell which apps have
notifications and when they come. Beside `version`, `count`, `newest`
and `newest_level` (the newest one's id and level), `asking` and `dnd` it
carries:

- `arrived`, `arrived_level` and `arrived_id`: the alerting posts since
  the start — Normal and louder, a replacement too, one made while the
  owner types too, never a quiet one — and the last one's level and id.
  The banner counts arrivals by `arrived` and shows the one `arrived_id`
  names.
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
banner goes up, there is none. A read that fails before that line is
found is tried once more, at the next change or after the gathering
window; when that fails too, the banner is given up (logged at debug).
Arrivals are gathered: one banner at most every 5 s, several as "N new";
an Urgent one at once, with a full refresh of the screen though it did
not change (`display_flash()`). None goes up while the owner types: the
arrivals wait, and once the field is left they are bannered as gathered
(the one that alerted last, or "N new"), if that last one is still there.
One waiting is dropped if its app is opened meanwhile (its tile, or one
of its notifications). The banner has no timeout: it stays until the
glass has shown it, and then the owner's next key, or a tap anywhere,
takes it down. At start, and when Notifications restarts, what is already
posted raises no banner.

!!! info "Why `display_flash()`"
    A switch's full refresh (`display_switch()`) is taken only when the
    screen changes, and the banner changes the header of the same screen.
    `display_flash()` makes the next draw a full one, the screen changed or
    not, never while the owner types.

**Private ones** show their title, a lock icon and their public text
("Private notification" when they have none), in the banner, the centre
and the history alike: the lines Notifications gives never carry a
private one's text.

**The indicator**, after Wi-Fi's icon: the `noted` apps' icons, then a
moon under Do not disturb.

**The centre** (Alt+N outside a text field, or a tap on the header): a
heading per app, the app of the newest first; each row its initials or the
app's icon, title, text and time — no time when the clock was not set
then (stamped before 2024) or the zone is unknown. *Open* asks
Notifications for the action, which leaves the notification posted, then
starts the app with Welcome's reason `NOTIFIED`. An app already running
gets the event `Notified`, after `Shown` when it is behind: kept warm, or
the open one under the centre (see *Hidden and Shown* below). An app
whose old task is still exiting, or that finds no slot free (4: the open
app, one kept warm, one opening, one stopping), waits: "Opening *app*…"
goes up over the centre at once, and the app starts as soon as it can,
its Welcome still `NOTIFIED`, with the action (`host_start_notified()`
answers `HOST_LATER`, and `host_next_due()` starts it).

The centre stays, under the UI's Busy if one goes up, until the app's
screen is on top (the app connected and showed one; a screen that goes
beneath the SIM PIN screen counts too); then the notification is
dismissed (an ongoing one stays) and the centre goes, so Back from the
app returns where the owner was. For the open app under the centre, its
screen up, that is at once: its screen is on top as the centre goes. An
open app with no screen yet is not behind: it gets `Notified` alone, and
the notification is dismissed once its first screen is on top.

An Open answered later (`HOST_LATER`) ends in one of three ways, as
`host.c` tells the centre (`scr_notif_opened()`):

| Told | When | Then |
|---|---|---|
| `UI_OPENED_SHOWN` | the app's screen is on top | the notification dismissed, the centre gone |
| `UI_OPENED_STOPPED` | the owner gave it up: Back or Cancel on "Opening *app*…" or "Waiting for *app*…", Back or Close on "*app* isn't responding", Home, or another app's tile | the notification stays, also once the app shows a screen later; no line, no warning |
| `UI_OPENED_FAILED` | it went any other way: its start refused or failed, no Open from it in time, the app stopped or taken off, or sent behind before it showed (as a program opened from the developer's shell does) | the notification stays; a warning is logged, and the centre, if it is still there, says "Couldn't open *app*"; nothing of it when a later Open took its place (below) |

An Open refused at its first checks — an app id not well formed, the app
disabled after crashing three times in a row, no readable manifest, no
apps served — or failing past them at the call (the app taken off as it
is told, its start failed) has the warning and the line at once. The
line is at the top of the centre until Open is tried again, the centre
is closed, or that notification is gone. The "Couldn't open *app*"
screen a tile shows is not shown for an app opened from a notification:
the centre's line says it, and with the centre already left, the warning
is all there is. A tile tap on the app being opened, or waiting to
start, keeps it waiting. Warnings about the app itself still come as for
any app: one that stopped answering is logged when "*app* isn't
responding" goes up, and one that does not stop in time is logged too.

*X* dismisses one; Options: the focused one's second action, Clear all,
History. From the history, Alt+N or a tap on the header returns to the
centre under it; over the SIM PIN screen they do nothing.

One opening is waited for at a time. A later Open that gets past its
first checks takes the place of one still waiting, which is given up
without a line or a warning, its notification left as it is: an app
still opening with nothing drawn (not a program typed in the developer's
shell) is cancelled for it, and so is one waiting to start; a warm app
brought back sends the open one behind; and an app taken off as it is
told gives up its own. When the later one then fails (taken off, or its
start failed), the line names its app. A later Open of the app being
opened, or waiting to start, takes over that wait: the app starts with
the later notification's action. A later Open refused at its first
checks leaves the one waiting as it was, and so does another app's tile
refused at the same checks.

**Hidden and Shown**: an app behind is told `Hidden`, and `Shown` once it
is on top again, which it answers with its screen. It is behind
when kept warm (Home, or another app opened over it), or when it is the
open app under a screen of the system UI's own: the centre, the SIM PIN
screen, another app's Busy, any other. It is told once: Home while it is
covered sends no second `Hidden`. Its own sheets and Options, the
permission question (a sheet too), a banner and the system UI's Busy for
the app itself ("Waiting for *app*…", "*app* isn't responding") cover
nothing, and no screen covers an open app that has none yet.

**The history**: the dismissed ones, newest first, 20 read at first and
20 more as the focus nears the end, up to 200, read again as the topic
moves. A page asked after a line that has gone meanwhile (expired,
cleared) comes back empty, the last: what is older than that line cannot
be told. Options › *Clear history* asks first: *Yes, clear it* or *No,
keep it*.

**Settings › Notifications**: each app, its channels' names and the owner's
answer; an app's permission, the internet and location if its manifest names
them ([Permissions](../apps/permissions.md)), and its channels, under the
heading *Channels*, which an app without any does not have; a channel's level,
and Options › *Reset to the app's level*. A permission's row opens its sheet,
the same as the app's ask brings. A permission or a level Notifications refuses
(Settings did not take it) leaves the old one, and a line under it says "Not
saved: Settings did not take it" until the next try. **Settings › Focus
modes**: Do not disturb.

**The list's order** is that of the names shown
([`describe_order()`](../system-ui/languages.md#sentences-with-an-apps-name)).
The apps' and the channels' names, and the channels' descriptions, are in the
phone's language, from each app's own catalogue. Notifications' `Apps` still
answers in the order of the apps' ids, and the system UI sorts what it shows.
When the list is read again the focus stays with its app, also when another was
installed or removed in between; it goes to the first row when its own app is
gone.

An app's words are drawn as the templates draw them (`describe_text()` in
`describe.c`): ASCII but the backslash, Latin-1 and Latin Extended-A but the
no-break space and the soft hyphen, the Cyrillic of Russian, Ukrainian and
Belarusian, and a few marks (dashes, the curly and low quotes, the bullet, the
ellipsis, the euro sign, the minus sign, two arrows, the narrow no-break space
the language packs use) pass as they are, when every font the words may be
drawn in has them. Any other character is shown as its bytes, `\xNN` each
([Fonts](../system-ui/fonts.md#how-a-name-is-shown)): a control character, an
invisible or direction-changing one, an emoji, one of the system's icons, a
letter the Pnut fonts lack (œ). The app's name, in the notification permission
question, in the notification centre and in Settings › Notifications, is
translated in the app's own catalogue
([The name in other languages](../apps/index.md#the-name-in-other-languages)),
and is shown as a network's name is (`describe_name()`): there the low quotes,
the minus sign and the narrow no-break space show as bytes, and so do the
Cyrillic letters of a word that also has Latin ones, or whose Cyrillic letters
are all drawn as Latin ones are.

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

!!! warning "Trap: the UI's descriptors"
    The system UI's loop watches a fixed number of descriptors, `UI_FDS`
    in `src/ui/main.c`: 31 of its own (Notifications' client and topic
    among them, the call screen's 7, and 2 while the phone is shaken for a
    key), one for each connection the apps' service takes
    (`CONFIG_PNUT_LIB_CONNS`, 8 by default) and 2 to spare, 41 in all.
    Past that a watch fails (`-EBUSY`): an app's connection is closed as
    it is accepted, logging nothing, and the app tries again later. A
    client or topic added to the system UI goes into that count (see
    [the loop](../architecture/loop.md)).

## Messages

[Messages](messages.md) posts on four channels. In its manifest `groups`
("LoRa channels") is Quiet, and the others are Normal:

| Channel | Group | Title, text | Posted | Taken back |
|---|---|---|---|---|
| `new` | the conversation's id | its title, or the peer; the newest message's start | while a conversation with a peer has unread messages | once none is unread, or the conversation is deleted |
| `groups` | as `new` | as `new` | while a group has unread messages | as `new` |
| `failed` | `failed-` and the id | its title, or the peer; "Couldn't send" | a message's transport reports a failure, is quiet, or was removed; or a queued message cannot be read back | the conversation is marked read (opened, or the inbox's Mark read), a message is sent into it, it is deleted, or its last failed message was sent or delivered after all |
| `full` | `full` | the app's name, "Messages"; "A message could not be kept" | the store becomes full | once room is made |

The main action is `open` with the conversation's id in 8 bytes, least
significant first (0 for `full`: the inbox). A delivery posts loudly; any
other change of a conversation with unread messages posts it again
quietly, carrying its newest message's time, by which it is placed among
the others. Only a deleted conversation's take-backs carry `forget`: its
lines leave the history with it, and a conversation read keeps them.
None is private: the title or the peer, and the start of the newest message,
show in the centre, and in the history until the conversation is deleted or the line
goes.

When Notifications is reached (at start, after it restarted), Messages
brings every conversation in step, quietly and the oldest first: unread
ones posted with their newest message's time, read ones taken back.
Notifications keeps 16 at most for an app, so only the newest unread ones
are posted again: 16 less the notices Messages has posted and not taken
back ("Couldn't send" ones, and "A message could not be kept"); older
unread ones get no call. Messages counts those notices itself: one the
owner dismissed, or one pushed to the history, still counts until its
conversation is read, sent into or deleted, or Messages starts again
(pnut-os [issue 154](https://github.com/pnut-labs/pnut-os/issues/154)).
The storage-full one is posted again quietly while the store is full, and
taken back while it is within its limit. Calls go as the client has room
(8 in flight). A change that finds no room waits, in the order made, and
goes at the next answer, before the re-sync's; past 8 waiting, the oldest
is given up with a warning. The storage-full one and its take-back wait
so too. While Notifications is away only what the re-sync cannot make up
for waits: taking back a deleted conversation's notifications, and a
"Couldn't send" posted or taken back; each is told quietly once
Notifications is back, so a send that failed meanwhile is posted then,
without an alert. Every "Couldn't send" carries the time its send failed,
stamped at the failure and kept while its call waits: one posted late and
quietly is placed among the others by that time, not by when it was
posted; one that waited only for room, still alerting, becomes the newest
as any alerting post does.

Its own texts ("Couldn't send", "A message could not be kept", and the app's
name over the second) are translated in the app's catalogue,
`org.pnut.messages`.

Behind (`Hidden`, see *Hidden and Shown* in [In the system
UI](#in-the-system-ui)), the Messages app marks nothing read of itself: a
message that arrives in its open thread is added to it but stays unread
until the app is on top again (`Shown`), when it reads the thread afresh
and marks it. A Mark read the owner chose while it was on top still
finishes. On top, it marks only what is on screen: while the owner has
gone up the thread so far that the newest bubbles were dropped for older
ones, a message that arrives is not added, and stays unread, its
notification up, until the newest are asked back and shown.

Every page the system UI asks of a thread is answered, with an empty page
when it cannot be read now: the UI owes a page as it owes any answer, and
puts "Waiting for Messages…" up without one.

The reply being typed in a thread is kept for it while the app runs, as
the composer's live echoes and its submit give it, and given back in the
composer, counted, whenever that thread is shown again: after the centre,
the SIM PIN screen, or Home and back, and for a notification of it. It
goes once it is sent, the conversation is deleted, or another thread is
opened. A sheet the app had open, as Delete's question, is not shown
again.

!!! warning "Trap: Shown and Notified at once"
    With Messages kept warm in a thread, or open in one under the centre,
    opening a notification sends `Shown` and then `Notified` at once.
    `Shown` began reading the thread again; `Notified` opened the
    notified conversation while a page of that read was out, and the late
    pages were added to the new thread: bubbles out of order, or another
    conversation's under the notified name. The app now has one read out
    at a time, and drops the answer of one that `Notified` replaced; a
    dropped read for the inbox's Mark read still marks its conversation
    read.

## Missed calls and alarms

Two more services post for apps that need not be running:

- **A missed call**, by Contacts in the data program, for the Phone and
  Contacts app: see [Contacts](contacts.md#the-missed-call-notification).
- **Alarms**, by Time's program, for Clock, Calendar and Reminders: see
  [Time](time.md#alarms-notifications).

Both wait for Notifications while it is not reached, as Messages does,
and both carry the call's or the alarm's id in their action's data, 4
bytes, least significant first.

## Testing

- `tests/unit/test_notifications.c` — the service with Settings, a fake
  Haptics and a temporary directory: who may post, asking and holding
  (quiet ones and replacements too), Don't allow (also set through
  Settings), levels, Do not disturb, typing, the flood (50 posts, one
  vibration), the indicator's apps, 64 apps' answers and 63 channels'
  levels sent in bursts, answers and levels taken or refused whole, the
  topic's counts, quiet posts placed by their time, no room and its
  refusals logged once a spell (`test_notif_no_room_logged`), writes that
  fail and a failure logged again after a success
  (`test_notif_unwritten_again`), a *Don't allow* found at the first
  settings read (`test_notif_deny_at_start`), a History cursor that is
  gone.
- `tests/unit/test_notifs_store.c` — the store alone, in a temporary
  directory: replacing by group (quietly too), each app's 16 and the 64
  (ongoing ones spared), quiet posts placed by their time, levels, the
  history, its age and Clear history, ids and files across restarts,
  damaged files, writes that fail.
- `tests/unit/test_ui_notify.c` — banner, indicator and the question with
  a fake Notifications: gathering, the one that alerted, typing, a read
  refused, the glass estimate, Back, which holds until the app is opened
  (`test_permission_back_*`), the guard. The test shortens the times through
  `struct ui_config_s`: `notif_gather` (500 ms instead of 5 s), `armed`,
  `glass` and `glass_full`.
- `tests/unit/test_ui_centre.c` — the centre and the history on the fake
  app harness (`fake_app.h`), with a fake Notifications serving pages:
  Open (once the app shows, an app that cannot be opened at the call or
  later, a newer Open, the "Couldn't open" line), the open app under the
  centre told `Hidden` and `Shown` (`test_centre_covers_app`,
  `test_centre_covered_home`, `test_centre_other_busy_covers`,
  `test_centre_other_busy_goes_under`; taken off as it is told:
  `test_centre_cover_takes_off`, `test_centre_uncover_takes_off`), Open
  on that app (`test_centre_open_app_notified`; one with no screen yet:
  `test_centre_open_app_unshown`), the owner stopping an opening with no
  line, on the Busy (`test_centre_open_cancelled`,
  `test_centre_open_waiting_cancelled`, `test_centre_open_hung_closed`)
  and with Home or another app's tile, the log counted for no "not
  opened" warning
  (`test_centre_open_home_first`, `test_centre_open_home_cold`,
  `test_centre_open_tile_cold`, `test_centre_open_tile_connects`,
  `test_centre_open_tile_warm`), a program from the developer's shell
  sending the app behind, which keeps the line and the warning
  (`test_centre_open_shell_hides`), an app that waits for its old task
  and starts with its notification (`test_centre_open_waits_task`), that
  wait given up by Home or another app's tile
  (`test_centre_open_waits_home`, `test_centre_open_waits_tile`), a
  newer Open of another app (`test_centre_open_newer_wins`) or of the
  app still opening (`test_centre_open_while_opening`), one refused at
  the call while another opens (`test_centre_open_other_refused`), the
  app taken off as it is told (`test_centre_open_taken_off`), the centre
  left before the start fails: no line, no tile's screen, the warning
  (`test_centre_left_then_fails`), Clear all, Clear history, paging,
  Alt+N.
- `tests/unit/test_ui_life.c` — the SIM PIN screen over the open app:
  `Hidden`, then `Shown` once it is skipped (`test_pin_covers_app`); over
  an app whose first screen goes beneath it: `Hidden`, and no `Shown`
  while it stays (`test_opening_under_pin`); the app's own Busy, which
  sends neither (`test_back_waiting`).
- `tests/unit/test_ui_redraw.c` (`test_redraw_flash`) — the Urgent
  banner's full refresh on the same screen, and none while the owner
  types.
- `tests/unit/test_ui_notif_set.c` — the settings screens with a fake
  Notifications and the real Settings: answers and levels, "Not saved",
  when they read again, the apps in the order of their names, and the focus that
  stays with its app when others come and go.
- `tests/unit/test_ui_names.c` — the apps' and the channels' names in each
  pack's language, in the centre and in Settings
  ([Languages](../system-ui/languages.md#tests)).
- `tests/unit/test_ui_perm.c` — the permission sheets: when each comes and
  waits, Back, the shell's keys, the hosts, the answers' file.
- `tests/unit/test_messages.c` (`test_messages_notify*`) — Messages'
  posting, the re-sync and its newest 16, "Couldn't send" and the
  storage-full one, with a fake Notifications that can go away and come
  back; a "Couldn't send" posted late with the time its send failed
  (`test_messages_notify_failed_away`); the storage-full one in Polish
  (`test_messages_notify_full_polish`).
- `tests/unit/test_msgapp.c` (`test_msgapp_*notified*`,
  `test_msgapp_hidden*`, `test_msgapp_mark_*`, `test_msgapp_draft*`) —
  the app opened for a notification, cold, warm and from under the centre
  (`test_msgapp_covered_notified`), nothing marked read while hidden, a
  Mark read kept past a thread opened; the reply kept across a re-Show
  (`test_msgapp_draft`), an echo that comes after `Hidden`
  (`test_msgapp_draft_late_echo`), a notification of that thread or of
  another (`test_msgapp_draft_notified`), the thread opened again
  (`test_msgapp_draft_reopened`), Mark read on another conversation
  (`test_msgapp_draft_marked`), sent (`test_msgapp_draft_sent`) and
  deleted (`test_msgapp_draft_deleted`); a message that arrives while the
  newest are dropped, marked once shown (`test_msgapp_window_unread`);
  every page ask answered (`test_msgapp_page_*`).
- `tests/unit/test_ui_conv.c` (`test_conv_draft_given`) — the reply a
  Show gives back in the composer, and what is typed next going on after
  it.
- Screens: `banner*.png`, `notifications*.png`, `history.png`,
  `permission.png`, `notif-*.png`, `focus-modes.png`.

On the phone: `notify post <app> <channel> <title> <text>` as a made-up
app whose manifest is staged in a test image (never the real Messages);
the shell's `keys` and `screen`, which `tools/device/uiscreen.py` runs and
saves as a picture (see [The shell over serial](../getting-started/shell.md)).
For a post refused for no room (`FULL`), `notify post` prints
`notify: no room: the app's 16, or all 64, are ongoing` and ends with an
error; a post held for the owner's answer prints `held: the owner is
asked first`. `notify` alone lists what is posted, a line each (its id,
app and channel, level and title; ongoing and private ones marked), and
`notify history`, `clear`, `asks`, `dismiss <id>` and
`answer <app> deny|ask` call `History`, `Clear`, `Questions`, `Dismiss` and
`Answer`. None allows an app: that takes a person, on the sheet.

!!! warning "Trap: double quotes in an NSH command line"
    `notify post` takes exactly four words after `post`: the title and the
    text are one word each. A double-quoted text of several words left the
    command without its prompt, and the next command looked hung.
