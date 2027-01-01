# Languages

English is built in. One more language can sit beside it as a **pack**,
copied into a slot in the system partition; the owner picks it in
Settings › Language, and the device restarts in it. Strings are
translated with gettext, the English text being each string's id.
Design: [RFC 0017](https://github.com/pnut-labs/design/blob/master/rfcs/0017-i18n.md)
(catalogues, plurals) and
[RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)
(a change of language restarts the device).

| Part | Code |
|---|---|
| The language a program uses, the packs in the slot, the check of a pack | [`src/lib/language.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/language.c), `pnut/language.h` |
| The days' and months' names, for the system UI and the apps | [`src/lib/daynames.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/daynames.c), `pnut/daynames.h` |
| The units' names ("m/s"), for the apps | [`src/lib/units.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/units.c), `pnut/units.h` ([Numbers in your own text](apps.md#numbers-in-your-own-text)) |
| The system UI's strings, all in one place | [`src/ui/text.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/text.h), `text.c` |
| Settings › Language | [`src/ui/scr_language.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/scr_language.c); the row in `scr_settings.c` |
| The restart | Power's `Restart`, `src/system/power.c`; interface: [Power](../interfaces/power.md) |
| The catalogues | [`po/`](https://github.com/pnut-labs/pnut-os/tree/master/po): `po/<domain>/<code>.po`, and `po/languages`, the packs built |
| Finding, checking and compiling the strings | [`tools/i18n.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/i18n.py), `make po`, `make packs` |

## What the owner sees

- **Settings** has a **Language** row; its line is the language in use,
  by its own name.
- **The Language screen** lists English first, then each pack in the slot
  by its own name, in the order of their codes. A square at the left of
  each row is filled for the language in use. Softkeys: *Select* in the
  middle, *Back*.
- A language's name is never translated: English's is written in the
  code, a pack's comes with the pack.
- Choosing the language in use does nothing. Choosing another opens the
  options: *Restart in Polski* (the pack's name) or *Cancel*.
- Confirmed, the choice is written, Power is asked to restart, and the
  screen says *Restarting…*. If Power refuses, does not answer or is not
  there, the choice is put back and the screen says *Could not restart:
  the language stays*. The device never runs with a language saved but
  not in use.
- With no pack in the slot, English shows alone, with the line *No other
  language installed*.
- Up to 8 packs are listed. The one in use is always listed, in place of
  the last if there are more.
- A tile's name (Menu, a folder) takes the largest font it fits in:
  focused, the text's bold, else the text, else Small; not focused, the
  text, else Small ([Fonts](fonts.md#shrink-to-fit)). One too long for
  all of them is cut with an ellipsis. Translations are often longer than
  the English.

!!! info "Why a restart"
    Every program reads its language once, as its loop is made. A
    restart is the only way the system UI, the services and the apps all
    change together, and no program has to watch for the change
    (RFC 0037 weighed an event instead, and chose the restart for a change
    made rarely).

Only the system UI may ask Power to restart (any other caller is
denied, the developer's shell too). Power answers first, then stops the
other programs as for a power-off at a low battery, and resets the device.

## Packs and the slot

The slot is `/var/lib/locale` (`CONFIG_LIBC_LOCALE_PATH`, gettext's own
path), in the system partition:

| Path | What |
|---|---|
| `/var/lib/locale/<code>/LC_MESSAGES/<domain>.mo` | the pack's catalogues, one per domain |
| `/var/lib/locale/<code>/name` | the language's name in itself, its first line; the code where it has none |
| `/var/lib/locale/language` | the code of the language in use, one line; no file for English |

- A **code** is two or three lowercase letters, perhaps followed by `_`
  and two capitals (`pl`, `pt_BR`). Of a **name**, the first 32 bytes
  are read.
- The choice is written to `language.new`, then renamed over
  `language`.
- **Nothing installs packs yet.** `make packs` builds every pack in
  `build/packs/<code>/`, in the slot's layout; it is copied into the slot
  from outside, by hand.
- **A new firmware needs its own packs.** A text new in the firmware is in
  English until the pack that has it is copied. A pack from before the apps'
  names were translated leaves "Clock", "Phone" and "Radio" in English in
  Settings, in the notification centre and on the permission sheets, while Menu
  says "Zegar" and "Telefon"; the kinds of notifications are in English too.
- The packs built are listed in `po/languages`, one line each: the code,
  a space, the name in itself. Today: `pl Polski`, `fr Français`.
- A pack holds 14 catalogues: the system UI's, libpnut's (the days',
  months' and units' names), and one per app. Compiled from master's `po/`,
  Polish's come to about 70 KB.

## How a program picks its language

`pnut_loop_create()` calls `pnut_language_apply()` as it makes the
loop, so before anything is drawn or asked and without waiting for any
service:

1. It reads `/var/lib/locale/language`. No file, or a code whose pack is
   not in the slot: English.
2. It checks the pack, every catalogue in it read whole (below). A pack
   refused: English.
3. It sets `LANG` to the code, or unsets it for English.

A pack refused, or a code that is no language's, logs the warning *The
language chosen is refused (<error>): English*. A missing pack logs
nothing.

Each program then translates in its own **domain**, set with
`textdomain()` in its `main()`:

| Domain | Whose strings | Sources (`I18N_DOMAINS` in the Makefile) |
|---|---|---|
| `pnut-ui` | the system UI | `src/ui` |
| `pnut` | the days', months' and units' names, read by the system UI and every app whatever its own domain | `src/lib/daynames.c`, `src/lib/units.c` |
| an app's id (`org.pnut.messages`, …) | that app | the app's folder, and the services that post for it |

A service that writes text for an app's notification translates it in
the app's domain with `dgettext()`: Messages' service in
`org.pnut.messages`, the missed calls' notices in `org.pnut.phone`,
Time's alarm notices in the app the alarm is for.

A file that two apps build, such as `src/apps/common/words.c`, has its strings
in the catalogue of each: list it in `I18N_COMMON`, which both domains name. A
test of the tools fails for an app whose Makefile builds such a file without it.

`pnut/daynames.h` gives each name in four forms: short ("Tue", "Sep"),
full ("Tuesday"), the initial over a month's grid ("T"), and a month's
name inside a date, which some languages decline (Polish "września").

## The check of a pack

A pack comes from outside, and its translations are printf formats.
Each program reads every catalogue of the chosen pack whole as its loop
is made, and refuses the whole pack if one is:

- not a file, shorter than its header, or larger than 1 MB;
- malformed: no strings, a table or a string past the end of the file,
  a string or the file not ending in a NUL, the originals not in sorted
  order;
- a plural with another number of forms than its header's
  `Plural-Forms` gives (2 where it gives none);
- a translation taking other printf arguments than its English.

A format is read as the device's printf reads it: each argument's class
(an int, a long, a long long, a size, a double, a pointer, a string, a
`*` width's int) must be the English's, in the same order, 16 at most.
These refuse the pack even where the English has them: a conversion
printf does not know (`%n`), a format ending inside a conversion, `%p`
followed by `B`, `V`, `S` or `s`, a numbered argument (`%1$s`), a width or
precision past 254, a digit after a `*`.

Settings › Language leaves a refused pack out of its list.

!!! info "Why the check"
    NuttX's gettext trusts the sizes inside a catalogue, and printf
    trusts its format: a wrong pack could crash the system UI at every
    start. Refused, the program runs in English instead.

**Plurals are checked again as they are used.** Nothing in a pack says
which keys the code asks for as plurals, so a plural keyed as a singular
passes the check, and gettext then counts a plural form on into the next
strings of the file. `pnut_language_ngettext()`, behind every `NG_()`,
shows the English when what gettext found takes other arguments than the
singular.

## Marking strings

| Mark | For |
|---|---|
| `_("text")` | a text, translated where it stands |
| `N_("text")` | a text kept in a table: marked there, translated with `_()` where it is drawn |
| `NG_("one", "many", n)` | a plural; both strings take the same printf arguments, since gettext finds either by the first |
| `C_("context", "text")` | a text in a context: the same English with another meaning, or a pattern (`C_("date", "%s, %d %s")`) |
| `NC_("context", "text")` | the same, kept in a table (the weekdays' and months' names) |

- The system UI's strings are all in `src/ui/text.h`, as `UI_T_*`. An
  app defines the marks in its own header, translating in its own domain;
  without gettext (the unit tests) each gives the English. Twofold's, with
  its `NG_()`, are in [Writing an app](../apps/index.md#its-strings).
- The system UI's translators and `pnut_language_ngettext()` carry
  `format_like` (GCC's `format_arg`): the compiler checks a format's
  arguments against the English.
- `tools/i18n.py` finds the marks in the C sources, string literals only
  (literals side by side are joined; C's escapes are read). `_(name)`
  translates but marks nothing: mark the literal with `N_()` or `NC_()`
  where it is written.
- A context goes into the key as `context\004text`. Untranslated, gettext
  gives the key back, and the helpers then give the English.

!!! info "Why a context"
    The softkey *Open* and an open Wi-Fi network were one string, so an
    open network was described with the verb ("Otwórz", "Ouvrir"). The
    network's is now `C_("network", "Open")`: "Otwarta", "Ouvert".

!!! warning "Trap: arguments keep their order"
    Numbered arguments (`%3$s`) are off on the device
    (`CONFIG_LIBC_NUMBERED_ARGS`), and a translation using one refuses the
    pack. A pattern's arguments come in the order the code gives them:
    the date's weekday, day, month, then the rest. A language that puts
    the month first needs numbered arguments turned on first.

!!! warning "Trap: a letter the fonts lack is left out"
    The text fonts are made from 414 characters: ASCII, Latin-1, Latin
    Extended-A, the Cyrillic of Russian, Ukrainian and Belarusian, and
    – — ‘ ’ ‚ “ ” „ • … € ← → − and the narrow no-break space (U+202F,
    French's). Pnut Pixel, Large and Small lack 68 of them, Œ and œ among
    them ([Fonts](fonts.md#coverage-the-translations-and-cyrillic)). In
    the system UI's own strings, a letter no font has is dropped without
    a sign (LVGL's placeholder is off). An app's text shows it as its
    bytes instead; an app's own name shows the low quotes, the minus sign
    and the narrow no-break space as bytes too
    ([Fonts](fonts.md#how-a-name-is-shown)). A language written with
    other letters needs them in the fonts first (`tools/mkfont.py`), and
    for the apps' texts in the list in `src/ui/describe.c` too.

## Adding a string

1. Mark it, as above.
2. `make po` writes every string marked since, and those of an app's manifest,
   into each language's catalogue, `po/<domain>/<code>.po`, keeping what is
   translated and the header. The manifest's have no mark: the app's
   [name](../apps/index.md#the-name-in-other-languages), its
   [reasons](../apps/permissions.md#translations), and its notification
   channels'
   [names and descriptions](../apps/index.md#its-notification-channels-in-other-languages).
   A translated string no longer marked moves to the end as obsolete (`#~`).
3. Translate it in every catalogue (Polish and French today).
4. `make test` runs `tools/i18n.py check` on every catalogue. It fails on
   a string not translated, a translation of a string no longer marked,
   a translation taking other printf arguments than its English, and an app's
   name of more than 32 bytes. `make test` fails too for an app of `src/apps`
   that has no line in `I18N_DOMAINS`. CI's unit job runs all of it, so a pull
   request that adds a string adds its translations.
5. If the string shows on a screen that `test_ui_langs` draws in each
   language (`tests/screens/pl-*.png`, `fr-*.png`), keep the screens
   again with `make screens`.

Changing an English text makes it a new string: its translations must
follow, or the check fails.

**Every form of a plural** takes the English's printf arguments, the
singular's: a Polish or French "one item" keeps its number (`%lu`), or
the check fails with *arguments differ from the English's*.

!!! warning "Trap: `make po` drops a translator's comment"
    A line `# …` in a catalogue is not kept: put it back after each `make po`.
    Phone's French catalogue has one, on "Noeud".

!!! warning "Trap: a translation longer than its field"
    An app's text goes into a field of its message, whose size is in
    bytes (`max_size` in `proto/pnut/ui.proto`, its NUL included): the
    middle softkey's label (`middle`) and a Confirm's answer (`confirm`)
    hold 16 bytes, a title 48. A letter outside ASCII takes two bytes or
    more. The app copies its text in with `strlcpy()` or `snprintf()`,
    which cut what is longer, and `make test` does not check a translation's
    length by itself: count the bytes, and draw the app's screens in each
    language, as `test_ui_weather` does for Weather and `test_ui_langs` for
    Chess.

`tools/i18n.py compile` leaves out a string without a translation, or
with a wrong one, so the English shows; the check fails on both anyway.

### Sentences with an app's name

The system UI says an app's name in sentences of its own. In its code
`app_name()`
([`src/ui/app.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/app.c))
is the one function that gives the name as it is shown: use it for any new
place. It takes the app's id and its manifest's name.

**Such a sentence has to read right with any name,** a plural too: "Wiadomości",
"Przypomnienia", "Pliki". In Polish:

- one whose verb goes with the name begins with "Aplikacja": "Aplikacja
  Wiadomości nie odpowiada";
- any other has the name by itself after a colon: "Otwieranie: Wiadomości…".

`test_ui_names` holds the six sentences of the first kind to it. Add a new one
there.

**A list of names** is in the order of `describe_order()`
([`src/ui/describe.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/describe.c)),
by the names as they are shown, the same in every language: capitals and
accents do not count ("Échecs" comes before "Fichiers"), but the nine letters
of the Polish alphabet each come after the plain one ("Łan" after "Luty").
Settings › Notifications uses it. Contacts and Files do not: there a name that
begins with Ł, Ś or É comes after Z.

## Adding a language

1. Add a line to `po/languages`: the code, a space, the language's name
   in itself.
2. `make po` writes a catalogue for it in every domain.
3. Give each catalogue's header its `Language:` and its `Plural-Forms:`
   line (`nplurals=…; plural=…;`), as `po/pnut-ui/pl.po` has. Without it,
   gettext and the tools take 2 forms.
4. Translate every string: `make test` checks them all.
5. `make packs` builds the pack. Check its letters against the fonts.
6. `test_ui_langs`, `test_ui_names`, `test_ui_weather`, `test_weather_words`,
   `test_daynames` and `test_units` name their languages: add the new one
   there to see its screens, the apps' names in it, its words, its dates and its
   units.
7. Weather asks for places' names in the languages `fetch_lang()` lists
   ([`weather_fetch.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_fetch.c)):
   add the new one if the service has it. Until then it asks for the English
   names.

## Adding a domain

An app translates in its own domain, its id:

1. Add `<domain>:<sources>` to `I18N_DOMAINS` in the Makefile, the
   sources comma-separated: a folder or a file, the app's and those of
   any service that writes text for it
   (`org.pnut.messages:src/apps/messages,src/data/messages.c`).
2. Call `textdomain(<id>)` in the app's `main()`, before
   `pnut_loop_create()`, as the apps do.
3. `make po` writes its catalogues, with no `Language:` and no
   `Plural-Forms:` lines in their headers. Add them, as the other
   catalogues of each language have them (`po/org.pnut.twofold/pl.po`),
   then run `make po` again: it gives each plural the number of forms
   the header names, three in Polish.
4. Translate them.

!!! warning "Trap: a plural short of a form"
    Without the second `make po`, a Polish plural has two forms where its
    header names three. `tools/i18n.py check` passes it, and
    `make packs` leaves it out of the pack: the English shows.

## Tests

| Test | What |
|---|---|
| `test_language` | the language chosen and applied, the packs listed, the check of a pack, plurals as they are used |
| `test_ui_lang` | Settings › Language: the offer, the restart, Power refusing or not answering, cancelling, no pack, several packs |
| `test_ui_langs` | the system UI drawn in each pack's language from the packs `make packs` builds: Home, Menu, a folder, Settings, the Language offer, an alarm ringing, a call's screens ([Calls on screen](calls.md#languages)), Chess's screens; plurals and dates; a pack refused |
| `test_ui_names` | the apps' names and their notification channels in each pack's language: the rule, with made-up apps; every built-in app's in its own catalogue, its name the same as Menu's, each channel's line whole; an app that opens, hangs, stopped or cannot be opened, the notification centre, Settings › Notifications and its order; the Polish sentences with a name |
| `test_messages` | among its tests, the notification that storage is full in Polish: its title, which is the app's name, and its text |
| `test_ui_weather`, `test_weather_words` | Weather's screens and its words in each pack's language, and that each fits its place |
| `test_daynames`, `test_units` | the days' and months' names, and the units', in English and in each pack's language |
| `tests/tools/test_i18n.py` | `tools/i18n.py`: the marks found, a catalogue checked, the `.mo` written |

The tests with gettext on read the packs through
`tests/unit/fake_gettext.c`, a gettext of their own that reads
catalogues as NuttX's does: the computer's gettext translates nothing in
the C locale, and other locales may be missing. They compile the
sources themselves, with gettext on ([Testing](../testing/index.md)).

## Traps

!!! warning "Trap: a catalogue mapped by a program that exits"
    NuttX's gettext mapped each catalogue with `mmap()`. On littlefs the
    mapping was freed when the program that made it exited, so an app started
    again came back in English. The NuttX fork's gettext now reads each
    catalogue whole into the heap (the PSRAM), once, kept for every program,
    and never freed. So what the system UI asks for stays too: Settings ›
    Notifications names every app, and leaves all their catalogues in memory,
    about 50 KB in Polish or in French. English reads none.

!!! warning "Trap: English searched the flash at every string"
    English runs with `LANG` unset. NuttX's gettext still looked for a
    catalogue at every `_()`, on the flash file system, every time, and
    every screen built in English was slower for it. The fork's gettext
    now gives the text back at once in the C locale and remembers a
    catalogue that is not there.

!!! warning "Trap: a catalogue with no strings"
    NuttX's gettext searches a catalogue with no strings forever, and
    reads past one whose sizes lie. pnut-os refuses such a pack before
    gettext sees it.
