# Radio

The Radio app, `org.pnut.netradio`, plays internet radio from the Radio
Browser directory. It is a **remote for [Audio](../subsystems/audio.md)**:
the stream plays in Audio, in the media program, whichever app is open.
The app asks Audio to play or stop a station's stream and to set the
media volume, and follows the `audio` topic for how it goes. Leaving the
app, or the system UI stopping it, never stops the stream.

It is an app of [RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md),
drawn by the system UI's templates (see
[Templates and app hosting](../system-ui/apps.md)). It has nothing to do
with the [LoRa radio](../subsystems/radio.md), whose service and
interface are also named Radio.

| Part | Code |
|---|---|
| Connections, topics, events, the worker, playing and stopping | [`netradio_app.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_app.c) |
| The screens | [`netradio_show.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_show.c) |
| The directory's client, on libpnut's [JSON reader](../architecture/json.md) | [`netradio_dir.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_dir.c) |
| Stations' words as the fonts draw them | [`netradio_name.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_name.c) |
| Its files | [`netradio_store.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_store.c) |
| The program, its manifest | [`main.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/main.c), [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/manifest.toml) |
| Its tile in Menu | [`src/ui/apps.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/apps.c) |
| Its translations (French, Polish) | `po/org.pnut.netradio/` |
| The shell's `radiobench` | [`src/commands/radiobench.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/radiobench.c) |

Interfaces it uses: [UI](../interfaces/ui.md),
[Audio](../interfaces/audio.md), and the `network` topic
([Network](../interfaces/network.md)).

## Opening it

**Menu › Radio**, the tile after Music, with its own icon. The system UI
starts the program, `pnut_netradio`, through Service states.

It opens on:

- the place it was in, if the system UI stopped it behind and starts it
  again (its view, its screen, the row focused, the words last
  searched); Playing only if a station was asked for;
- else **Playing**, if Audio's stream plays, connects or buffers;
- else **Favourites**, if it holds any;
- else **Popular**.

A stream Audio plays that the app did not ask for, or asked for under
another handle (`audio stream` from the shell, say), shows as playing,
its station not known: the title is "Station".

## The views

Three views, in the header: **Popular**, **Search** and **Favourites**
(with its count). A tap on the title, or Options › View, opens their
menu.

- Each lists up to **50** stations. A Show carries the first 20 rows;
  the app answers the system UI's pages with the others, 20 rows at
  most each.
- A row: the station's name; under it up to 3 of its tags, as many as
  fit, and its bitrate when the directory knows it
  (`news, talk · 128 kbps`). The station playing is marked **Playing**.
- **Enter** on a row plays it and opens Playing. On the row playing, it
  opens Playing without asking Audio again.
- While the directory answers: a Busy, "Finding stations…" or
  "Searching…", with Cancel.

Options, with their letters:

| View | Options |
|---|---|
| Popular | Add to favourites (`f`), Refresh (`r`) |
| Search | Add to favourites (`f`), New search (`n`) |
| Favourites | Remove from favourites (`r`) |

Once a station has been asked for (the `last` file keeps it across
restarts), a view's list or Empty also offers **Now playing** (`p`); the
Busy and the search's Form do not. It opens Playing for the station last
asked for while its stream plays or connects; else for the stream Audio
plays, if any; else for the station last asked for, stopped.

In place of a list, an Empty:

| When | Says | Its action |
|---|---|---|
| no Wi-Fi (any view) | "Connect to Wi-Fi to play radio" | none |
| the directory not reached | "Can't reach the station directory" | Try again |
| Popular empty | "No stations" | Try again |
| Search found none | "No stations found" | New search |
| no favourites | "No favourites yet" | Popular |

**Back**: from Playing to its view; from the search's Form to the
results, if there are any, else the app leaves; from a view the app
leaves. Back, or Cancel, on Search's Busy stops the search and goes back
to the Form; on Popular's Busy the app leaves.

## Playing

A Detail of the station last asked for, its name as the title:

| Item | Takes the focus | Shows |
|---|---|---|
| Now | yes | Connecting…, Playing, Buffering…, Stopped, or "Can't play this station" |
| Why | no | when it cannot play, why (below) |
| Volume | yes | the media volume, a level of 0 to 10; a dash until Audio's topic tells it |
| Bitrate | yes | while it plays or connects: its bitrate as decoded; a dash until then |
| Played | yes | while it plays or connects: the time since it was asked for, by the minute (`12 min`, `1 h 5 min`); a dash until it plays |
| Tags | no | up to 3 of its tags |
| Wi-Fi | no | without Wi-Fi, while nothing plays: "Connect to Wi-Fi to play radio" |

- The middle softkey is **Stop** while the stream plays, connects or
  buffers, else **Play** (off without Wi-Fi). **Enter** on any item that
  takes the focus does the same: stop, or play again.
- Options: Add to favourites or Remove from favourites (`f`); Stop (`t`)
  while it plays, connects or buffers.
- **Played** is shown again just after each minute.
- The items stay the same from Connecting on. What the stream does
  changes their values in place (an **Update** of each item), and the
  focus stays where the owner put it. Stopped or failed, Bitrate and
  Played go.
- Opened from a view, Playing focuses Now. Shown again after an option
  or a change of the stream, it keeps the focus on the item the owner
  last used, if it is still there, else Now.

Why it cannot play, in the owner's words:

| Audio's reason, or the app's | Says |
|---|---|
| `NO_NETWORK` | "The station didn't answer" |
| `HTTP` | "The station answered 404" (its status) |
| `NOT_MP3` | "It doesn't send MP3" |
| `HTTPS` | "It needs https: not yet" |
| `ENDED` | "The station ended the stream" |
| `NO_SPEAKER` | "The speaker isn't working" |
| Audio did not answer, or was not reached | "Audio isn't answering" |
| Audio serves no PlayStream (*Not found*) | "Audio can't play streams yet" |
| Audio refused the URL (`BAD_URL`) | "Audio can't play its address" |
| Audio refused it otherwise | "Audio refused it" |

A station at a local address is refused by Audio's public-only rule and
shows "The station didn't answer" (see
[Audio](../subsystems/audio.md#public-addresses-only)).

!!! info "Why Updates, not Shows"
    The system UI does not tell the app when the owner moves the focus,
    and a Show would move it, the volume's level with it. So while the
    stream connects and plays, Playing changes only its items' values,
    one Update each.

!!! info "Why most topic messages draw nothing"
    Audio tells the stream's buffer once a second. The app keeps each
    message, but builds Playing again only when what it shows changed:
    the stream, its state, reason, HTTP status or bitrate, the volume.

!!! warning "Trap: an app's own sheet sends no Shown"
    When the sheet saying the favourites are full goes, the system UI
    sends no `Shown`. The stream may have changed under it, so the app
    shows Playing again itself once the sheet is answered.

## The Volume level

Volume is a level the owner steps in place, below Now:

- With it focused, **A** and **D** step it down and up (a key held, one
  step); a tap on the left or right half of its bar does the same. The
  system UI draws each step at once and sends it to the app. It is heard
  0.5 to 0.7 s later, behind Audio's buffers, as is a Stop, and the old
  station's end when another is played.
- The app asks Audio for each step with **SetMediaVolume**, one request
  at a time: a step made meanwhile is asked for once Audio answers.
- The level shows what Audio's topic says, unless the owner's step is on
  its way, whose answer then says it. A volume set elsewhere
  (`audio volume`, `settings set audio volume.media`) shows here too. A
  step refused (Settings out of reach) goes back to the topic's volume.
- It is the media volume: every sound of the media use follows it, not
  only the radio.

!!! info "Why the app sends nothing back for a step"
    An Update of the level is drawn as given. One answering an older step
    would undo the steps the owner made since.

## Search

Search's first screen is a Form with one text row, **Station name**.

- **Enter** searches: the words, their spaces at either end trimmed,
  64 bytes at most. With no words the Form stays.
- Leaving the row without Enter (Back, the views' menu, Options) keeps
  the words in the row and searches nothing. Words typed but not
  searched are not kept once the app leaves.
- The results are the Search view: the stations whose name has the
  words. New search (`n`) opens the Form with them.
- Words changed while a search is read: that answer is not shown, and
  the search is read again when it is shown.

## Favourites

- Up to **50**. Add to favourites from a row (`f`) or from Playing
  (`f`); with fifty, a sheet says "Favourites are full".
- Remove from favourites takes one off at once, without asking.
- Kept in the app's data folder and written whole on each change:
  `/var/lib/apps/org.pnut.netradio/data/favourites`. The station last
  asked for is `last` beside it, with Audio's handle for it and when it
  was asked.
- A file is text: a line naming its kind (`pnut-radio favourites 1`,
  `pnut-radio last 1`), then a station a line, its fields apart by tabs
  (bitrate, country, uuid, URL, tags, name). A line that does not hold
  (a field too long, a URL not `http://`) is left out. Fifty favourites
  take about 8 KB.
- Each is written beside the old one (`favourites.new`) and renamed over
  it.

!!! warning "Trap: a rename on NuttX"
    NuttX removes the old file before it renames the new one over it:
    between the two, only `<name>.new` is there. A file not found is
    looked for as `<name>.new`.

## The directory

The stations come from the **Radio Browser** directory, over plain HTTP:

- The app asks `all.api.radio-browser.info` for the directory's servers
  and picks one of them (up to 8 named, chosen by the clock); when the
  list cannot be had, `de1.api.radio-browser.info`. After a reading
  that failed, the server is chosen anew for the next one.
- **Popular** is the most voted stations; **Search** the stations whose
  name has the words. Both ask for MP3 over `http://`, 128 kbps at most,
  working when the directory last checked, most voted first, 50 at most.
- A station not MP3, not `http://`, or whose URL is longer than 255 bytes
  is left out. A name or tags too long are cut at a whole character.
- Its User-Agent is `pnut-radio/0.1`, as the directory's guidelines ask;
  nothing else about the device or its owner is sent.
- The directory is read on the app's **one worker**, never on its loop,
  since HTTP blocks: one reading at a time, 10 s to connect, 15 s for
  each byte. One more list may wait for the worker.
- Like Audio's stream, the directory's client connects to public
  addresses only: the servers' names come from the network.
- Refresh reads Popular again; Try again reads the view again.

!!! warning "Trap: a list waiting, replaced"
    While the worker reads one list, a second one asked for waits; a
    third takes its place. The one replaced was once left on "Finding
    stations…" for good. It is now read again when it is shown again.

!!! warning "Trap: a cancel does not end a name's lookup"
    Back on a Busy cancels the reading, but a name being looked up ends
    only by NuttX's own timeouts. A cancelled client answers nothing more,
    so the app makes a new one once the reading returns.

## Station names

The system UI's fonts do not draw every script. Each station's name and
tags go through `netradio_name.c`:

- the characters the fonts have are kept; Cyrillic letters are spelled
  in Latin ones; any other character (Arabic, Greek, CJK, emoji) is
  dropped; spaces are tidied, empty brackets taken out;
- longer than its place, a name is cut at a whole character, an ellipsis
  at its end;
- a name left with fewer than two letters or digits is replaced by its
  country's code and its tags (`XY · news, talk`), or without tags
  "Station · XY", or "Station".

## Allowed first

Radio asks the owner for the internet
([Permissions](permissions.md)) before the first list it reads, the first
station it plays, and when it opens over a stream that plays already. Any
site: each station plays from a server of its own.

- **Without a yes,** *Popular* and *Search* show "Radio can't use the
  internet" and where to allow it, a station chosen is not played, and
  Playing says why. The favourites are listed all the same.
- **A refusal stops the stream,** also the one that played while another
  station was chosen. If Audio cannot be reached just then, the stop is sent
  once it can.
- **A *Don't allow* given in Settings** stops a stream while Radio runs. Given
  while Radio is closed, it stops the stream only when Radio is next opened
  ([pnut-os#274](https://github.com/pnut-labs/pnut-os/issues/274)).
- **No answer from the system UI** stops nothing: Playing goes back to the
  station that plays.

## Wi-Fi only

Radio plays over **Wi-Fi only, never over mobile data**:

- It reads the `network` topic: Wi-Fi is when the link in use is Wi-Fi;
  mobile data is not.
- Without Wi-Fi every view, Favourites too, shows "Connect to Wi-Fi to
  play radio" in place of its list, the directory is not asked, and no
  stream is asked of Audio; Playing's Play is off.
- The app checks when it asks: a stream already playing is not stopped
  when Wi-Fi goes.

The rule is the app's. Audio itself does not look at the link: a stream
asked from the shell goes over mobile data too.

## Logs

The app logs what it asks and what comes back at info: `directory asked:
popular`, `directory: 50 stations, 3 left out`, `stream 7 asked`, `stop
asked`, `wifi up`. Stations' names and URLs are logged at debug only.

## Configuration

| Option | Default | What |
|---|---|---|
| `CONFIG_PNUT_APP_NETRADIO` | n | the library: the directory's client and libpnut's MP3 decoder; the shell's `radiobench` |
| `CONFIG_PNUT_APP_NETRADIO_UI` | n | the app, `pnut_netradio` |
| `CONFIG_PNUT_APP_NETRADIO_STACKSIZE` | 6144 | the program's stack, bytes |
| `CONFIG_PNUT_APP_NETRADIO_WORKER_STACKSIZE` | 8192 | its worker's stack, bytes |

The T-Deck Max has both on, with Audio's streams.

## `radiobench`

`radiobench` measures the directory and the decoder from the shell,
without Audio:

```text
radiobench list                    the most voted stations
radiobench search <words>          those whose name has the words
radiobench play <n|url> [seconds]  a station of list's, or an http:// URL,
                                   fetched and decoded for 20 s (up to
                                   3600), its samples thrown away
```

`play` prints once a second what came and what it cost, against a 2 s
buffer played as a speaker would; Ctrl-C stops any of them. Unlike
Audio, it takes a URL at a local address, and it checks no Wi-Fi.

## Tests

Every station in the tests is made up; nothing reaches the internet.

- `tests/unit/test_netradio_app.c` — the app against a fake system UI, a
  fake Audio (answering PlayStream and Stop, publishing the topic), the
  network topic and a directory of the test's own on 127.0.0.1: Popular
  and its rows (`test_app_popular`), playing and stopping as Audio's
  remote (`test_app_play`), topic messages that change nothing
  (`test_app_quiet`), the reasons (`test_app_reasons`,
  `test_app_refused`, `test_app_no_audio`), a stream that plays when the
  app starts (`test_app_remote`, `test_app_foreign`), Wi-Fi only
  (`test_app_wifi`), the directory unreached (`test_app_unreachable`),
  the search (`test_app_search`, `test_app_search_enter`), the
  favourites (`test_app_favourites*`, `test_app_full_sheet`), pages
  (`test_app_pages`, `test_app_far_row`), Now playing (`test_app_now*`),
  a Show refused (`test_app_show_again`), its place
  (`test_app_place`), the volume (`test_app_volume`,
  `test_app_volume_steps`), the focus kept (`test_app_focus_kept`), a
  list waiting replaced (`test_app_pending_replaced`).
- `tests/unit/test_ui_radio.c` — the screens as the system UI draws
  them, built by the app's own code: `tests/screens/radio-*.png`.
- `tests/unit/test_netradio_dir.c` — the directory's reader on made-up
  answers, whole, split and cut at every byte; its requests; the
  public-only rule (`test_dir_public`).
- `tests/unit/test_netradio_store.c` — the files written and read back,
  lines that do not hold, the `.new` file found.
- `tests/unit/test_netradio_name.c` — names as the fonts draw them.

## Known gaps

- A list shown again with its focus past its 20th row starts at the top:
  a Show carries the first 20 rows only, and the system UI refuses a
  focus on a row it does not hold.
- During a call Audio mutes the stream
  ([Calls: Route](../subsystems/audio.md#calls-route)): it goes on,
  silent, keeping its place, and Playing still says Playing. The app does
  not read the topic's `routed`.
