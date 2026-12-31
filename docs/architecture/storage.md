# Storage layout

The system partition is littlefs, at **`/var/lib`** (2 MB, see
[Flashing](../getting-started/flashing.md)). A flash keeps it.

| Path | What |
|---|---|
| `/var/lib/settings/` | Settings' files, one per owner, and `secrets.key` |
| `/var/lib/log/` | the log's warnings and errors, and the crash reports |
| `/var/lib/messages/` | Messages' store, appended to |
| `/var/lib/location/state` | GNSS: the last fix and the orbit data it dumped |
| `/var/lib/motion/steps` | today's steps |
| `/var/lib/time` | Time's state: the last good time, and where it came from |
| `/var/lib/contacts/` | Contacts: a file per contact, an index per folder, and the calls ([Contacts](../subsystems/contacts.md)) |
| `/var/lib/mesh/` | the mesh layer: the owner's keys, sealed, and for each mesh its channels and its nodes, up to 64 KB of them ([The mesh layer](../subsystems/mesh.md#its-files)) |
| `/var/lib/alarms` | the apps' alarms, one file ([Time](../subsystems/time.md)) |
| `/var/lib/locale/` | the language pack in use and the code of the language chosen ([Languages](../system-ui/languages.md)) |
| `/var/lib/ui/font` | the system UI's font pack chosen in Settings › Font ([Fonts](../system-ui/fonts.md#the-choices-file)) |
| `/var/lib/ui/permissions` | the owner's answers on the internet and location, a line for each app ([Permissions](../apps/permissions.md#testing)) |
| `/var/lib/apps/<id>/data/` | a built-in app's own files: Calendar's `events` and `alerts`, Reminders' `reminders` and `lists`, Notes' notes, Clock's `timers` and `stopwatch`, Twofold's `game`, the Radio app's `favourites` and `last`, Weather's `places` and a `forecast-<n>` for each place ([Weather](../apps/weather.md#its-files)), Chess's `games/`, a file for each ([Chess](../apps/chess.md#its-games-on-flash)) |
| `/usr/` | read only, a ROMFS in the image: the built-in sounds in `share/sounds` ([Audio](../subsystems/audio.md)), the system UI's fonts' licences in `share/licenses/fonts` ([Fonts](../system-ui/fonts.md#choosing-a-font-the-licence-first)), the pictures of a built-in app's Boards in `lib/apps/<id>` ([Its pictures](../system-ui/templates.md#its-pictures)) |
| `/var/lib/adb/keys`, `keys.new` | the keys of the computers adb lets in, and of those waiting (`adbkeys`) |
| `/var/run/` | services' sockets (not on the flash) |
| `/media/sd<n>` | a card, mounted FAT only, never formatted |

Each place is a Kconfig option. Settings, Log, Messages, Time and the mesh
layer use `/tmp/...` by default, on the computer (tests, `sim`); the T-Deck
Max's `fragment.config` moves them to `/var/lib` (`CONFIG_PNUT_SETTINGS_DIR`,
`CONFIG_PNUT_LOG_DIR`, `CONFIG_PNUT_MESSAGES_DIR`, `CONFIG_PNUT_TIME_STATE`,
`CONFIG_PNUT_MESH_DIR`). Location's and Motion's
(`CONFIG_PNUT_LOCATION_DIR`, `CONFIG_PNUT_MOTION_DIR`) are in `/var/lib`
by default. The apps' folders are fixed paths in each app's code, not
Kconfig options: see each app's page under Apps. So are the system UI's
font file (`UI_FONT` in `src/ui/main.c`) and its permissions' (`PERM_FILE`
in `src/ui/perm.h`).

!!! info "Why files written whole, and seldom"
    littlefs rewrites a file's blocks on every commit, and a small flash
    wears. Settings gather a burst of changes into one write a second
    after it; Messages appends; a store rewrites a file only when it must,
    writing beside the old one and renaming.

!!! warning "Trap: SQLite on littlefs"
    Measured in October: a commit rewrote nearly the whole database — 3.7 s
    for an empty one, about 12 s at 232 KB, 35–50 s at 1 MB. Stores here are
    files.
