# Part 4: into the system, its strings

Tally's service, its program's line, its tile and its option, then its
strings in Polish and French. Part of [Your first app](index.md).

## Into the system

Four changes to files the system already has.

**Its service**, in `etc/init.d/pnut.rc`, after the other apps.
`norestart` because an app's life is the system UI's; it is never started
at boot ([Who an app is](../../system-ui/apps.md#who-an-app-is)):

```text
#ifdef CONFIG_PNUT_APP_TALLY

/* The Tally app: as Messages, started by the system UI when the owner
 * opens its tile in Menu's Tools
 */

service org.example.tally pnut_tally
   norestart
#ifdef CONFIG_SYSTEM_NXINIT_CONTROL
   notify
#endif
   gentle_kill
#endif
```

**Its program's line**, in `etc/pnut/programs`: the id as both the
program and its only service. `tests/tools/test_programs_table.py`
checks that every service of `pnut.rc` is in this table, and that
Service states has room for them all (`PNUT_STATES_SERVICES`):

```text
org.example.tally   org.example.tally
```

**Its tile**, in `src/ui/apps.c`: a name, the icon, no folder, and the
app's id. Tally goes in Menu › Tools, in `g_tools` after Calculator and
before Recorder:

```c
#define UI_ID_TALLY     "org.example.tally"
```

```c
  { N_("Tally"),      UI_ICON_TICK,       NULL, false, UI_ID_TALLY },
```

`tests/unit/test_ui_screens.c` checks Menu's order, folder by folder
(`test_menu_order`): add `"Tally"` to its list of Tools, `tools`, at the
same place, after `"Calculator"` and before `"Recorder"`, and make 4 into
5 in three places: the list's size (`tools[5]`), the count checked
(`folder->count, 5`) and the loop (`i < 5`).

**Its option**, in `configs/tdeck-max/fragment.config`
([Part 1](program.md#the-folder-and-its-build)):

```text
CONFIG_PNUT_APP_TALLY=y
```

## Its strings

The app translates in its own domain, its id
([Adding a domain](../../system-ui/languages.md#adding-a-domain)):

1. Add it to `I18N_DOMAINS` in the top Makefile:

    ```makefile
    I18N_DOMAINS += org.example.tally:src/apps/tally
    ```

2. `make po` writes `po/org.example.tally/pl.po` and `fr.po` with every
   string marked, and the app's name from its manifest
   ([The name in other languages](../index.md#the-name-in-other-languages)).
   Give each new catalogue the `Language:` and
   `Plural-Forms:` lines of the other catalogues of its language
   (`po/org.pnut.twofold/pl.po`): `make po` writes a new catalogue
   without them, and a plural needs them.
3. Translate every string, in both. `make test` fails on one left out
   ([Adding a string](../../system-ui/languages.md#adding-a-string)).
   An agent may write the translations; the pull request then says they
   are machine-written, so that a native speaker can check them
   (pnut-os's [CONTRIBUTING.md](https://github.com/pnut-labs/pnut-os/blob/master/CONTRIBUTING.md)).

The tile's name, `N_("Tally")` in `src/ui/apps.c`, is the system UI's
string, not the app's: `make po` adds it to `po/pnut-ui/pl.po` and
`fr.po`, and it is translated there too, in the same words as in Tally's own
catalogue, or `test_ui_names` fails. Without its line in `I18N_DOMAINS` the app
would be in English, and `make test` fails. Tally's Polish catalogue:

```po
msgid "Tally"
msgstr "Licznik"

msgid "Cups of tea"
msgstr "Filiżanki herbaty"

msgid "Glasses of water"
msgstr "Szklanki wody"

msgid "Flights of stairs"
msgstr "Piętra po schodach"

msgid "Birds seen"
msgstr "Widziane ptaki"

msgid "Add"
msgstr "Dodaj"

msgid "Reset"
msgstr "Wyzeruj"

msgid "Reset %s?"
msgstr "Wyzerować: %s?"

msgid "Its count, %lu, goes back to 0."
msgstr "Stan licznika, %lu, wróci do 0."
```

!!! warning "Trap: a translation longer than its field"
    A field's size is in bytes, and a letter outside ASCII takes two.
    The Confirm's answer has 16: French's "Remettre à zéro" is 17 bytes
    and would be cut, so Tally's French says "Réinitialiser".

---

Previous: [Part 3: the counts kept, Reset, its place](keeping.md) ·
Next: [Part 5: the tests](tests.md)
