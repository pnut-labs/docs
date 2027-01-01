# Fonts

The system UI draws its text in the **Pnut fonts**, pnut-labs' own pixel
fonts, in which the design's boards are drawn. A screen names a **role**
(the text, Small, the Numerals…), never a font; a **font pack** says which
font draws each role. Three packs are built, and the owner picks one in
Settings › Font; the phone restarts in it. This page goes from the roles
to a pack of your own, and what to check on the way. Design:
[RFC 0019](https://github.com/pnut-labs/design/blob/master/rfcs/0019-system-ui.md)
(themes and fonts).

| Part | Code |
|---|---|
| The roles, the packs, the choice's file | [`src/ui/theme.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/theme.h), [`theme.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/theme.c) |
| Settings › Font | [`src/ui/scr_font.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/scr_font.c); the row in `scr_settings.c` |
| The fonts, where each comes from, their licences | [`src/ui/theme/fonts`](https://github.com/pnut-labs/pnut-os/tree/master/src/ui/theme/fonts), its `README.md` |
| A font turned into a 1-bit LVGL font | [`tools/mkfont.py`](https://github.com/pnut-labs/pnut-os/blob/master/tools/mkfont.py) |
| The fonts built: files, sizes, cells, fallbacks | `UI_FONTS` in the top-level [`Makefile`](https://github.com/pnut-labs/pnut-os/blob/master/Makefile) |
| The licences on the device, `/usr/share/licenses/fonts` | [`tools/stage-usr.sh`](https://github.com/pnut-labs/pnut-os/blob/master/tools/stage-usr.sh) |
| A name or an app's text, shown as every font draws it | `describe_name()` and `describe_text()` in [`src/ui/describe.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/describe.c) |
| Tests | `test_ui_theme`, `test_ui_lang`, `test_ui_describe` |

Commands below run from pnut-os's root. `UI_PYTHON` names the Python
with the pinned packages of `tools/requirements.txt`, in the venv the
[Building](../getting-started/building.md#what-you-need) page makes:

```sh
export UI_PYTHON="$HOME/.cache/pnut-ui/bin/python3"
```

## The type system

Every role is a macro of `theme.h`: `g_ui_text` is
`*g_theme_pack->text`, the text of the pack in use. In the default pack,
Pnut Pixel:

| Role | Face | Size | Line: up, down | Draws |
|---|---|---|---|---|
| `g_ui_text` | Pnut Pixel Regular | 13 px | 16: 13, 3 | rows' titles and details, fields' values, the editor and the reader, messages and notes, the options' rows |
| `g_ui_text_bold` | Pnut Pixel Bold | 13 px | 16: 13, 3 | the header's title, banners, softkeys, sheets' and confirms' titles, rows' values and ON/OFF; a row's title while focused or unread |
| `g_ui_large`, `g_ui_large_bold` | Pnut Large | 16 px | 20: 15, 5 | the bold: the Readout's result and a headline's value, when big is too wide; a grid's bold cell of 3 characters; the regular is built and used nowhere yet |
| `g_ui_small` | Pnut Small | 10 px | 13: 11, 2 | the status bar, the header's page tag, footers, stamps, rows' meta, options' key letters, initials, a conversation's senders, the month's initials and day numbers; a chart's days, times and words; headings in capitals, 1 px apart (`theme_caps()`) |
| `g_ui_num_s` | Pnut Numerals S | 19 px | 19: 16, 3 | the PIN's dots, the dialled number, a grid's bold cell of 1 or 2 of their characters |
| `g_ui_num_m` | Pnut Numerals M | 32 px | 32: 28, 4 | Home's clock, the time picker, a headline's value |
| `g_ui_num_l` | Pnut Numerals L | 55 px | 55: 48, 7 | an alarm ringing |
| `g_ui_big` | Pnut Pixel Bold, each pixel doubled | 26 px | 32: 26, 6 | the Number field, the time picker's colon, the Readout's result, a headline's value with letters or a %, a code or a number too long for Numerals S, the boot picture's word |

The Numerals hold digits and the few signs of a clock, a PIN and a number,
no letters. The icons are fonts of their own (11 to 20 px,
[Theme](theme.md)), the same in every pack.

!!! info "Why one size of text"
    The boards draw titles, rows, details and softkeys all at 13 px,
    titles and softkeys in bold: weight and Small set them apart, not
    sizes. The sizes the code had before (sans 11 to 16) all became the
    text.

!!! info "Why a line is the whole cell"
    An LVGL label clips its glyphs to its line. A browser does not, so a
    board can show an accent that the phone would cut. Each Pnut face's
    line is its whole **cell**, every glyph inside it but seven of Small's
    ([Traps](#traps)). The other packs' fonts are put on Pnut's lines,
    16 px for the text and 20 for large, so a screen's rows are as high in
    every pack ([Cells](#cells-and-the-report)).

### Shrink to fit

Where a text may not fit, the code tries the roles in turn, the largest
first:

| Where | Tries | Too long for all |
|---|---|---|
| A tile's name (Menu, a folder) | focused: text bold, text, Small; else text, Small | cut with an ellipsis |
| A grid's bold cell | Numerals S (2 characters at most, all theirs), large bold (3 at most), text bold, Small | cut at the cell's sides |
| A grid's plain cell | text, Small | cut at the cell's sides |
| The Readout's result | big, large bold, text bold | its end after an ellipsis |
| A headline's value | Numerals M, big, large bold, text bold: the first that draws all of it and has room | cut with an ellipsis |
| The dialler's typed line | Numerals S while they draw all of it and it fits, else big | its end after an ellipsis |

A tile's fonts are chosen once, from its name as given. A name that fits
the text but not its bold stays regular when focused (Polish
"Przypomnienia"). A grid's cell takes the largest font whose line and text
fit inside its outline. In a bold cell, the Numerals S and large bold
also count characters, as the Game-2048 board draws its tiles: 2 to 64 in
the Numerals S, 128 and 512 in large bold, 1024 in the text's bold
(`tests/screens/app-grid-2048.png`). Fit alone would choose otherwise: in
Twofold's 52 px cell, 46 px wide inside its outline, "128" in the
Numerals S is 36 px.

## Font packs and Settings › Font

| Pack | Its id | Text, text bold | Large, large bold | Its line in Settings › Font |
|---|---|---|---|---|
| Pnut Pixel, the default | `pnutpixel` | Pnut Pixel, 13 px | Pnut Large, 16 px | *13 px, Small 10, numerals · default* |
| DINish Condensed | `dinish` | DINish Condensed, 13 px | DINish Condensed, 16 px | *13 px, large 16* |
| ttyp0 | `ttyp0` | ttyp0, 13 px; bold 15 px | Pnut Large, 16 px | *13 px, bold 15* |

- Small, the Numerals and big are Pnut's in every pack.
- Every pack's text and bold are on Pnut Pixel's 16 px line, and its
  large on Pnut Large's 20 px line ([Cells](#cells-and-the-report)).
- What a pack's font lacks, the Pnut face of its role draws
  ([the fallback](#the-fallback-between-faces)).
- A pack is a row of `g_theme_packs` in `theme.c`, a pointer for every
  role: which roles a pack changes is a matter of that table.

### What the owner sees

- **Settings** has a **Font** row, its line the name of the pack in use.
  The design puts it under Display, which is not built yet.
- **The Font screen** lists the packs, Pnut Pixel first. Each row is
  54 px high, or more if its lines need it, and holds three lines, 2 px
  apart: the pack's name, in the UI's text as every row's title, bold for
  the pack in use, whose mark at the left is filled; what the pack draws,
  in Small; a sample in the pack's own text, "Zażółć · Їжак · 14:07".
  Focused, a row is inverted and keeps its fonts. Softkeys: *Select* in
  the middle, *Back*.
- A pack's name is never translated; the line under it is.
- Choosing the pack in use does nothing. Choosing another opens the
  options: *Restart with ttyp0* (the pack's name) or *Cancel*.
- Confirmed, the choice is written, Power is asked to restart, and the
  screen says *Restarting…*. If the choice cannot be written, the screen
  says *Could not restart: the font stays*. If Power refuses, does not
  answer or is not there, the pack in use is written back first, and the
  screen says the same.

!!! info "Why a restart"
    The system UI reads the pack once, as it starts, before
    `theme_init()` copies the text into the marks' font. So a screen's
    fonts never change under it, and a restart changes them all together,
    as it does for a language ([Languages](languages.md)).

### The choice's file

`/var/lib/ui/font`, the system UI's own:

- one line, the pack's id: `pnutpixel`, `dinish` or `ttyp0`;
- written to `font.new` beside it, then renamed over it; its folder is
  made if missing;
- read once, at the start: its first 16 bytes, up to a newline. No file,
  or a word that is no pack's id, is Pnut Pixel. A file written by hand
  is read the same, with a newline or without.

A system UI started without that path (`font` in `struct ui_config_s`
NULL, as in tests that do not set it) uses Pnut Pixel, and Settings ›
Font cannot change it.

## Choosing a font: the licence first

A font goes to every phone with the firmware: converted, cut down to the
characters the UI draws, and shown by its name in Settings › Font. Read
its licence before anything else.

1. **It may be changed and shipped.** The SIL Open Font License 1.1 (the
   Pnut fonts, DINish) and the ttyp0 License allow both. The build
   always changes the font, so a licence that does not allow both rules
   it out.
2. **Reserved Font Names.** The OFL names them after the copyright line
   at the top of the licence. IBM Plex's, the fonts before Pnut, reads
   `with Reserved Font Name "Plex"`. The OFL calls a font in another
   format a Modified Version ("by changing formats"), and the build always
   makes one: a 1-bit LVGL font of the UI's characters. A Modified Version
   may not use a Reserved Font Name as the name it is presented to users
   by (the OFL's condition 3): with one, the pack's name in Settings ›
   Font must be another, unless its holder gives written permission. The
   Pnut fonts and DINish reserve no name.
3. **A new name for a glyph added or changed.** The ttyp0 License asks a
   font whose glyphs are changed, or which gains glyphs, to be renamed,
   and never to carry "UW". pnut-os draws ttyp0's bitmaps as they are and
   adds none: what ttyp0 lacks, Pnut draws, through the fallback. Never
   copy glyphs into such a font.
4. **Attribution.** Both licences ask for the copyright notice and the
   licence with every copy:
    - `mkfont.py` writes the font's copyright notice (a TrueType font's
      name ID 0, a BDF's `COPYRIGHT`) and its licence's SPDX identifier
      into the comment of each font it makes;
    - the licence's text sits beside the font in `src/ui/theme/fonts`, a
      `.txt`; `tools/stage-usr.sh` copies every `.txt` there into the
      image's `/usr/share/licenses/fonts`, on a target with the system UI.
5. **The fonts made keep their licence.** pnut-os is Apache-2.0, but
   `build/ui/pnut_text.c` is OFL-1.1 and says so: the OFL keeps a font,
   changed or not, under the OFL (its condition 5).
6. **Its source.** `src/ui/theme/fonts/README.md` says where each file
   came from, its version, its licence's file and the sizes built.

`mkfont.py` refuses a font whose file name starts with none of the entries
of its `LICENCES` table, so a font gets in only once its licence has been
read:

| File name starts with | SPDX identifier |
|---|---|
| `Pnut` | `OFL-1.1` |
| `DINish` | `OFL-1.1` |
| `ttyp0-` | `LicenseRef-ttyp0` |

## Coverage: the translations and Cyrillic

`mkfont.py`'s **text** set has 414 characters:

| Block | Characters |
|---|---|
| ASCII | U+0020 to U+007E |
| Latin-1 | U+00A0 to U+00FF |
| Latin Extended-A | U+0100 to U+017F |
| Cyrillic: Russian, Ukrainian, Belarusian | А to я, Ё ё, Є є, Ѕ ѕ, І і, Ї ї, Ј ј, Ў ў, Ґ ґ |
| Punctuation and signs | – — ‘ ’ ‚ “ ” „ • … € ← → −, and the narrow no-break space (U+202F) |

A font made with it holds those of them it has; nothing outside the set
is built.

- **Pnut Pixel, Large and Small**: 346 of the 414. They lack 17 signs
  and letters of Latin-1 (¤ ¦ ¨ ª ¬ ¯ ´ ¶ ¸ º ¼ ½ ¾ Ð Þ ð þ) and 51
  letters of Latin Extended-A, Œ and œ among them.
- **DINish Condensed**: 405. It lacks ← →, the narrow no-break space, the
  soft hyphen, ĸ, Ŀ ŀ, ŉ and ſ. Pnut draws the arrows, the narrow
  no-break space and the soft hyphen for it; the other five, no font.
- **ttyp0**: all 414.

What the languages need:

- **Polish**: every letter is in every text font. The apps' catalogues
  open a quote with „ (U+201E), which every Pnut face draws. An app's
  text shows it, its screens' titles too; a name shows it as its bytes
  ([How a name is shown](#how-a-name-is-shown)).
- **French**: everything but Œ and œ is in Pnut. The one word with œ,
  the Phone app's "Nœud LoRa" (a Detail item's label), is written "Noeud
  LoRa" until the Pnut faces draw œ: as an app's text, drawn in Small,
  which lacks it, its œ would show as bytes in every pack
  ([How a name is shown](#how-a-name-is-shown)). French also puts a
  narrow no-break space (U+202F) before a colon or a question mark, and
  inside « », and the catalogues do. Every Pnut face draws it, and
  DINish takes it from Pnut. The system UI's own strings and an app's
  text show it, its screens' titles too; a name shows it as its bytes
  ([How a name is shown](#how-a-name-is-shown)).
- **Cyrillic**: no language pack uses it yet; Settings › Font's sample
  does ("Їжак"). The Pnut faces, DINish and ttyp0 all have the set's
  Cyrillic. In a name, a word mixing Latin and Cyrillic letters, or one
  whose Cyrillic letters are all drawn as Latin ones are, shows its
  Cyrillic ones as bytes.
- **Greek** is in no font's set. A Greek letter in a name shows as its
  bytes, `\xNN`.

The **numerals** set is the Numerals' own 19 characters: the space,
`+ , - . 0-9 :`, ° (U+00B0), − (U+2212) and ● (U+25CF).

In the system UI's own strings, a character that no font of the chain
draws is left out, without a box or a gap: LVGL's placeholder is off, on
the device and in the tests. (An app's text goes through
`describe_text()`, which shows such a character as its bytes instead.) A
translation is not checked against the fonts, so check a language's
letters by hand. This lists the characters of the translations, in the
catalogues given, that a font lacks:

```sh
"$UI_PYTHON" - src/ui/theme/fonts/PnutPixel-Regular.ttf po/*/fr.po <<'EOF'
import sys

import freetype

face = freetype.Face(sys.argv[1])
seen = set()
for path in sys.argv[2:]:
    translated = False
    for line in open(path, encoding="utf-8"):
        if line.startswith("msgstr"):
            translated = True
        elif not line.startswith('"'):
            translated = False
        if translated:
            seen.update(ch for ch in line if ord(ch) > 0x7e)
lacks = sorted(ch for ch in seen if face.get_char_index(ord(ch)) == 0)
print(" ".join("U+%04X" % ord(ch) for ch in lacks) or "none")
EOF
```

For Pnut Pixel and French it prints `U+0153`, the œ; for Polish, `none`.
It looks at one font alone, not its fallback: for DINish and French it
prints `U+202F U+2192`, which Pnut then draws.

## Three kinds of font file

`mkfont.py` draws every glyph with FreeType (freetype-py) for a 1-bit
target; what the e-paper shows is what FreeType drew. How depends on the
file:

| Kind | Here | Drawn | At | Line without `--cell` |
|---|---|---|---|---|
| A pixel-grid TrueType font | the Pnut fonts | exactly, without hinting (`FT_LOAD_NO_HINTING`) | its own size, or twice it | its ascender and descender, and every glyph |
| An outline font | DINish Condensed | with FreeType's auto-hinter (`FT_LOAD_FORCE_AUTOHINT`), or without hinting with `--unhinted` | any size | its ascender and descender, and every glyph |
| Bitmaps drawn by hand: a BDF, or a TrueType font's strikes | ttyp0 | its own bitmaps | a size it is drawn at, only | its ink, every glyph |

- **A pixel-grid font** has every point of its outlines on a pixel's
  corner at its size, so FreeType draws it as it was drawn. Hinting could
  only move points: the auto-hinter bends its arrows and symbols (← → ●
  −).
- **An outline font** is fitted to whole pixels by the auto-hinter, its
  advances too. LVGL places each glyph on a whole pixel, so fractional
  advances would be rounded glyph by glyph, and the letters would drift
  apart. Without a cell, DINish's lines come out at 18 px at 13 px, and
  21 px at 16; the build gives it Pnut's lines, 16 and 20
  ([Cells](#cells-and-the-report)).
- **A bold at a small size** can lose its counters to the auto-hinter:
  at 13 px it fills DINish Condensed Bold's n, u and m solid, so "Menu"
  reads as two letters and two blots. `--unhinted` (`unhinted` in
  `UI_FONTS`) draws the font's outlines as they are, each advance
  rounded up to a whole pixel (rounded to the nearest, many letters ran
  into the next); the build draws DINish's bold at 13 px so.
  `test_theme_counters` checks that n, u, m and o keep an open counter
  in every pack's text and large.
- **A hand-drawn font** is used only at a size it is drawn at: at
  another, FreeType would scale a TrueType font's outlines instead of
  using its bitmaps. Without a cell, ttyp0's lines are its ink: 13 px
  for its 13 px font, 15 px for its 15 px bold; the build puts both on
  Pnut Pixel's 16 px line.

!!! info "Why a strike is matched by its height"
    A BDF may state a 13 px font at 75 dpi as 13.5, which FreeType would
    not match to 13. `mkfont.py` matches a strike by its rows' height or
    its nominal size, and sets a font of bitmaps alone to the strike
    itself.

## Drawing your own pixel font

`mkfont.py` treats a TrueType font as a pixel font when it finds a grid in
it (`grid_size()`):

- **outlines only**: no bitmap strikes in the file;
- **no curves**: every point of every outline on the curve, every segment
  straight, in every glyph a character maps to;
- **on the grid**: every point's coordinates and every advance a whole
  number of grid squares, the em divided evenly. The size is the coarsest
  such grid. The Pnut fonts use 100 units a pixel: Pnut Pixel's em is 1300
  units, a 13 px font; Numerals L's 5500, 55 px.

Then, for a font of your own:

1. Choose its size and its **cell**: how many pixels above the baseline
   and below it the line holds. Draw every glyph inside it, the accents
   over capitals and the marks under letters too. Pnut Pixel's ink
   reaches 13 px up (the rings of Å and Ů, the accent of ĺ) and 3 down.
2. Draw the text set's Latin, its Cyrillic and its signs, or those you
   need; the report counts them (414 is all).
3. Write the copyright in name ID 0: `mkfont.py` copies it into every font
   it makes, and writes "none stated" without one. The Pnut fonts give
   their licence in IDs 13 and 14 too.
4. Name the file with a start that `LICENCES` knows, or add one there.
5. Check that it is seen as a pixel font (after step 4: `mkfont.py`
   checks the licence first): ask for a size one more than its own. A
   pixel font is refused, with the size found:

    ```text
    mkfont.py: src/ui/theme/fonts/ExamplePixel-Regular.ttf is a pixel font of 13 px, drawn at 13 or 26 px only, not 14
    ```

    If it is drawn instead, `mkfont.py` found no grid and used the
    auto-hinter, without a word: look for a curve or a point off the grid.
    If the size it names is twice yours, a point lies on half a pixel.

6. Make it at its size with the cell, and read what leaves it
   ([below](#cells-and-the-report)).

## mkfont.py

### Its command line

```text
mkfont.py FONT SIZE NAME text|numerals OUT.c [--cell UP/DOWN] [--fallback FONT]
          [--unhinted]
```

| Argument | |
|---|---|
| `FONT` | a `.ttf` or a `.bdf`, its file name starting with an entry of `LICENCES` |
| `SIZE` | in pixels: a pixel font's own size or twice it, a hand-drawn font's drawn size, any for an outline font |
| `NAME` | the C name of the font made, `const lv_font_t NAME;` |
| `text`, `numerals` | the characters to take ([Coverage](#coverage-the-translations-and-cyrillic)) |
| `OUT.c` | the C file to write |
| `--cell UP/DOWN` | the line: `UP` pixels above the baseline, `DOWN` below |
| `--fallback FONT` | the LVGL font that draws what this one lacks, at run time |
| `--unhinted` | an outline font drawn without the auto-hinter ([Three kinds of font file](#three-kinds-of-font-file)) |

By hand:

```sh
"$UI_PYTHON" tools/mkfont.py src/ui/theme/fonts/PnutSmall.ttf 10 \
  g_ui_pnut_small text /tmp/small.c --cell 11/2
```

### Cells and the report

- With `--cell UP/DOWN`, the line is `UP` + `DOWN` pixels and the
  baseline `DOWN` above its foot (LVGL's `line_height` and `base_line`).
  Each glyph that leaves the cell is printed on stderr, and by how much: a
  label would cut it there.
- Without, the line holds the font's ascender and descender and every
  glyph; for a hand-drawn font, its ink.
- Last, on stdout: the glyphs, the bitmaps' bytes and the line.

The command above prints:

```text
mkfont.py: g_ui_pnut_small: 7 glyphs leave its cell of 11 up, 2 down: U+0122 1 down, U+0136 1 down, U+0137 1 down, U+013B 1 down, U+013C 1 down, U+0145 1 down, U+0146 1 down
g_ui_pnut_small: 346 glyphs, 1414 bytes, line 13 px
```

The cells built:

| Font | Cell: up, down | Line |
|---|---|---|
| Pnut Pixel, regular and bold | 13, 3 | 16 |
| Pnut Large, regular and bold | 15, 5 | 20 |
| Pnut Small | 11, 2 | 13 |
| Numerals S, M, L | 16, 3; 28, 4; 48, 7 | 19, 32, 55 |
| big | 26, 6 | 32 |
| DINish Condensed and ttyp0: text and bold | 13, 3, as Pnut Pixel | 16 |
| DINish Condensed: large and large bold | 16, 4 | 20, as Pnut Large |

No glyph of DINish's or ttyp0's leaves these cells, so the build prints
nothing for them.

### Twice the size

A pixel font asked for at twice its size is drawn at its own, each pixel
doubled. That is big: Pnut Pixel Bold at 26 px, every glyph's advance, box
and offsets exactly twice the 13 px bold's. Its cell is given in doubled
pixels (`--cell 26/6`). Twice only: any other size is refused.

### The guards

Each stops `mkfont.py` with an error, and the build with it:

| Asked for | It says |
|---|---|
| A pixel font at another size than its own or twice it | `mkfont.py: src/ui/theme/fonts/PnutPixel-Regular.ttf is a pixel font of 13 px, drawn at 13 or 26 px only, not 14` |
| A hand-drawn font at a size it is not drawn at | `mkfont.py: src/ui/theme/fonts/ttyp0-13.bdf is drawn at 13 px only, not 14` |
| A font whose file name `LICENCES` does not know | `mkfont.py: ExampleSans-Regular.ttf has no licence in LICENCES` |

!!! info "Why refuse another size"
    At another size FreeType would scale a pixel font's grid, or use a
    TrueType font's outlines instead of the bitmaps drawn for it: what
    came out would not be the font that was drawn, and nothing would say
    so.

### What it writes

One C file defining `const lv_font_t NAME;`, in LVGL 9's text format at
1 bit, with `extern` for its fallback. Its comment says where it comes
from:

```c
/* g_ui_pnut_big: PnutPixel-Bold.ttf at 13 px, each pixel doubled, 1 bpp, 346 glyphs; made by tools/mkfont.py.
 *
 * PnutPixel-Bold.ttf: Copyright 2026 pnut-labs
 *
 * The licences: src/ui/theme/fonts (README.md); on the device,
 * /usr/share/licenses/fonts.
 * SPDX-License-Identifier: OFL-1.1
 */
```

### In the build

Each font is an entry of `UI_FONTS` in the top-level Makefile:
`name:file:size:characters`, then options.

```make
UI_FONTS  := pnut_text:PnutPixel-Regular:13:text:cell=13/3 \
             ...
UI_FONTS  += dinish_text:DINishCondensed-Regular:13:text:cell=13/3:fallback=g_ui_pnut_text \
             ...
             ttyp0_text:ttyp0-13.bdf:13:text:cell=13/3:fallback=g_ui_pnut_text \
```

- `name` makes the C name `g_ui_<name>`, in `build/ui/<name>.c`.
- `file` is in `src/ui/theme/fonts`, `.ttf` added unless it has a dot
  (`ttyp0-13.bdf`).
- Each option becomes `--option`: `cell=13/3`, `fallback=g_ui_pnut_text`,
  `unhinted`.
- Each font takes flash: about 2 to 4 KB of bitmaps for a text font, and
  a table of 8 bytes a glyph that describes them. The text fonts built
  take 6 to 7.5 KB each in the device build.
- The fonts are made in `build/ui` at build time, for `make test` and a
  target with the system UI, and never committed. They are made again
  when a font's file, the list, `mkfont.py`, `mkicons.py` or
  `tools/requirements.txt` changes.
- The ui program and the unit tests compile every `.c` in `build/ui`:
  there is no other list to add a font to.
- The build throws away `mkfont.py`'s last line, but shows what leaves a
  cell. A glyph out of its cell does not stop the build; `test_ui_theme`
  does ([Checking it](#checking-it)).

## The fallback between faces

An LVGL font has a `fallback`: asked for a glyph it lacks, it asks that
font. `--fallback` sets it.

- Each pack's font falls back to the Pnut face of its role: DINish's text
  to Pnut Pixel, its bold to Pnut Pixel Bold, its large and large bold to
  Pnut Large's; ttyp0's text and bold to Pnut Pixel's.
- The glyph found is drawn by its own font, on the label's baseline:
  DINish draws ← → and the narrow no-break space from Pnut Pixel.
- The Pnut faces and the Numerals have none: what they lack is left out.
- The marks' text (`g_ui_text_marks`, a detail with the lock in it) is the
  pack's text, then the 11 px icons, then the text's own fallback: one
  chain, made by `theme_init()`.

!!! info "Why a fallback, not glyphs copied in"
    Each LVGL font is made from one file, under one licence, and says so.
    Copying Pnut's arrows into ttyp0 would add glyphs to it, and its
    licence would then ask for a new name; a font made of two would carry
    two licences in one file.

## How a name is shown

What comes from outside is shown by one of two rules. **A name** goes
through `describe_name()`: a network's, an operator's, an app's own name, in the
phone's language where the app's catalogue has it (the system UI's own screens
that show it call it as `app_name()`). **An app's text**
goes through `describe_text()`: the titles it gives its screens, its
rows, messages, notifications, questions and hints (the templates call
it as `app_text()`). A title often holds the owner's own words, a
contact's name or a note's first line, and an app could title a screen
"Settings" in plain Latin anyway, so a title is text.
A name's character is shown as it is only when all three hold:

1. **It is in the list** the code keeps, whatever the fonts have:
   printable ASCII but the backslash; Latin-1 and Latin Extended-A but
   the no-break space and the soft hyphen; the Cyrillic of Russian,
   Ukrainian and Belarusian; and – — ‘ ’ “ ” • … € ← →. The minus sign,
   the low quotes „ ‚ and the narrow no-break space are left out: in a
   name they would look like a hyphen, commas and a space.
2. **Every font a name may be drawn in has it**, itself or through its
   fallback: the pack's text, bold, large and large bold, Small and big.
   Small draws a conversation's sender and meta and a List row's value
   and initials, among others.
3. **Its word could not pass for another.** A word is all up to a
   space, so "Guest-5G" is one. Its Cyrillic letters show as bytes when
   it also has Latin ones ("Home" with a Cyrillic о shows as
   `H\xd0\xbeme`), or when every Cyrillic letter in it is a twin, drawn
   as a Latin letter or a digit is: "HOME" written in Cyrillic shows as
   `\xd0\x9d\xd0\x9e\xd0\x9c\xd0\x95`. The twins are А В Е З К М Н О Р
   С Т Х Ё І Ї and а е о р с у х ё і ї, which a Pnut face draws pixel
   for pixel as A B E 3 K M H O P C T X Ë I Ï and a e o p c y x ë i ï:
   most in every face, З as 3 only in Pnut Large and its bold. The list
   is the same in every pack. A word with one Cyrillic letter that is not
   a twin shows as it is, and so do words in one script each, side by
   side.

An app's text keeps 1 and 2, with four more characters in its list: the
narrow no-break space, „, ‚ and −. It has no rule on words, so
"USB-кабель" shows as written, and so does a word of twins.

Any other character shows as its bytes, `\xNN` each: a byte that is not
UTF-8, a control, an invisible or direction-changing character, another
script (Greek, Kazakh's Ғ), an emoji.

In the packs built, a name or a text shows the same in every pack. Small and big
are Pnut's in every pack, the Pnut faces of text and big have one set
(`test_theme_pnut_one_set`), and every pack's font falls back to them.
So what Small lacks is bytes in every pack: œ, which DINish Condensed
and ttyp0 have, shows as `c\xc5\x93ur`; so does ¤, in the list but in no
Pnut face. A new pack's characters outside the list never show in a
name.

The Readout's lines are shown another way, by `readout_text()` in
`tpl_readout.c`: each line against its own font alone, with no list and
no rule on words. The history is checked against Small, the keys against
the text's bold, the typed line against its font, and the result against
big, the first of its ladder. A character that font draws shows as it
is, the low quotes and the narrow no-break space too. The backslash, a
control, the no-break space, the soft hyphen and what the font lacks show
as bytes. The Readout's rows, its small line, its hint and its tag go
through `describe_text()`.

The system UI's own strings go through neither: they are drawn as they
are ([Coverage](#coverage-the-translations-and-cyrillic)).

!!! info "Why a name is stricter than a text"
    With the Cyrillic in the fonts, "Home" with a Cyrillic о, or "HOME"
    written all in Cyrillic, would look like the Latin name: one network,
    operator or app could pass for another. So a name is checked word by
    word, at a cost: a real word made only of twins shows as bytes too
    ("Море"), and so does a one-letter word ("у" in "Кафе у моря"). A
    message passes for no one, and Russian joins Latin words to Cyrillic
    ones ("SMS-код"), so an app's text has no rule on words.

    Not every look-alike is caught. A Cyrillic letter only near a Latin
    one shows as it is; DINish Condensed draws two more twins, г as r in
    its bolds and п as n in its text, which are left as they are; and in
    some fonts a few allowed characters share a glyph (Õ and Ő in Pnut
    Pixel). `test_describe_twins` checks the twins against the fonts, so
    a redrawn letter that makes a new one fails it.

## Adding a pack, step by step

The steps for a made-up outline font, Example Sans: `ExampleSans-Regular.ttf`
and `ExampleSans-Bold.ttf`, under the OFL 1.1 with no Reserved Font Name,
for the text at 13 px and large at 16 px.

**1. The files.** Put both fonts in `src/ui/theme/fonts`, and the licence
beside them as `OFL-ExampleSans.txt`: a `.txt`, and a name of its own,
since every `.txt` there is copied to the same folder of the device.

**2. The README.** Add an entry to `src/ui/theme/fonts/README.md`, as
DINish's: where the files come from (the release and its version), the
licence and its file, a Reserved Font Name if there is one, the sizes
built.

**3. The licence in `mkfont.py`.**

```python
LICENCES = (("Pnut", "OFL-1.1"),
            ("DINish", "OFL-1.1"),
            ("ExampleSans", "OFL-1.1"),
            ("ttyp0-", "LicenseRef-ttyp0"))
```

**4. Try it.** Before the build, make one size by hand and read the
report:

```sh
"$UI_PYTHON" tools/mkfont.py src/ui/theme/fonts/ExampleSans-Regular.ttf 13 \
  g_ui_example_text text /tmp/example.c --cell 13/3 --fallback g_ui_pnut_text
```

- **The glyphs:** fewer than 414, and Pnut draws the rest, but for the 68
  it lacks too.
- **The line:** give every pack font a cell on Pnut's lines: 13/3, a
  16 px line, for the text and its bold; 16/4 (or Pnut Large's 15/5), a
  20 px line, for large. `test_theme_packs` fails on any other line
  (step 9).
- **The cell:** the report names each glyph that leaves it. Labels cut
  such a glyph, and `test_ui_theme` fails on it.

How the font looks is seen on the phone ([Checking it](#checking-it)).

**5. `UI_FONTS`.** In the top-level Makefile, after the packs:

```make
UI_FONTS  += example_text:ExampleSans-Regular:13:text:cell=13/3:fallback=g_ui_pnut_text \
             example_text_bold:ExampleSans-Bold:13:text:cell=13/3:fallback=g_ui_pnut_text_bold \
             example_large:ExampleSans-Regular:16:text:cell=16/4:fallback=g_ui_pnut_large \
             example_large_bold:ExampleSans-Bold:16:text:cell=16/4:fallback=g_ui_pnut_large_bold
```

A pack that keeps Pnut Large, as ttyp0 does, leaves out the last two.

**6. `theme.h`.** One more pack: `#define THEME_PACKS 4`.

**7. `theme.c`.** Declare the fonts, then add the pack's row to
`g_theme_packs`:

```c
THEME_FONT(example_text);
THEME_FONT(example_text_bold);
THEME_FONT(example_large);
THEME_FONT(example_large_bold);
```

```c
  {
    "example", "Example Sans", UI_T_FONT_ABOUT_EXAMPLE,
    &g_ui_example_text, &g_ui_example_text_bold,
    &g_ui_example_large, &g_ui_example_large_bold,
    &g_ui_pnut_small,
    &g_ui_pnut_num_s, &g_ui_pnut_num_m, &g_ui_pnut_num_l,
    &g_ui_pnut_big
  }
```

- **The id** is what the choice's file holds: shorter than 16 bytes and
  no other pack's (`test_theme_packs` checks both), lowercase by custom
  (nothing checks it), and never changed once shipped.
- **The name** is shown as it is in Settings › Font, never translated, and
  not a Reserved Font Name of the font.
- The rows' order is Settings › Font's; Pnut Pixel stays first, the
  default.

**8. Its line in Settings › Font.** In `src/ui/text.h`, beside the others:

```c
#define UI_T_FONT_ABOUT_EXAMPLE N_("13 px, bold 13, large 16")
```

Then `make po`, and translate it in `po/pnut-ui/pl.po` and `fr.po`: the
language check of `make test` fails on a string not translated
([Languages](languages.md#adding-a-string)).

**9. The tests.**

- `tests/unit/test_ui_theme.c`: declare the new fonts; in
  `test_theme_packs`, the pack's id, name and pointers; in
  `test_theme_fallback`, each new font's fallback, and a glyph it lacks
  drawn from Pnut. The loops over `THEME_PACKS` check the rest of the pack
  by themselves, its lines of 16 and 20 px among them.
- `tests/unit/test_ui_lang.c`: `font_rows()` checks `THEME_PACKS == 3`,
  each row's fonts and the line under its name, and that the row is
  54 px; add the new row. A row is 54 px, or as high as its lines with
  2 px between them: the title (16), Small (13) and the sample. Without
  its cell, a text line over 21 px makes the pack's row taller; once the
  pack is in use, its name is in its bold too, and lines over 18 px do.
  Either way `font_rows()` fails.
- The pack drawn from the start: `test_font_started` (`test_ui_lang.c`)
  starts the UI in each other pack and checks Settings › Font's rows in
  it; `test_screens_packs` (`test_ui_screens.c`), `test_list_packs`
  (`test_ui_app.c`) and `test_conv_packs` (`test_ui_conv.c`) draw Home,
  Menu, Settings, a list and a conversation in it, the list's rows
  checked at 40 px. Each names the other packs' ids itself: add the new
  id to each.
- `make screens` draws Settings › Font again
  (`tests/screens/settings-font.png`, `settings-font-confirm.png`) and the
  new pack's pictures (`example-home.png`, `-menu-1`, `-settings`,
  `-list`, `-conversation`, `-font`): look at the pictures, then keep
  them.

**10. The README.** pnut-os's own `README.md` counts the packs, in its
`src/ui/` row.

## Checking it

| Run | It checks |
|---|---|
| `make test UI_PYTHON="$UI_PYTHON"` | the fonts made (a guard stops it); the unit tests below; every screen against its picture; the catalogues |
| `make screens UI_PYTHON="$UI_PYTHON"` | draws the screens again and keeps them, for a change meant to show ([Testing](../testing/index.md#screens)) |
| `make style` | the C code's style |
| `make tdeck-max UI_PYTHON="$UI_PYTHON"` | the device build ([Building](../getting-started/building.md)); the licences staged in `build/usr/tree/share/licenses/fonts` |

`test_ui_theme` checks the fonts themselves:

- every pack's font for every role; Small, the Numerals and big Pnut's in
  each; ids and text fonts each a pack's own;
- every pack's text and bold on a 16 px line, its large and large bold
  on a 20 px line;
- the Pnut faces of text, and big, holding one set of characters, which
  `describe_name()` and `describe_text()` rely on;
- in every pack's text, text bold, large, large bold, Small and big: ą · •
  … ← → − × Ї ж and the narrow no-break space, through the fallback if
  need be;
- the fallbacks: DINish draws ← → from Pnut, its own glyphs not holding
  them; the narrow no-break space too; œ in DINish, not in Pnut Pixel;
- the marks' text in every pack;
- the choice's file written and read back, and anything else in it read
  as Pnut Pixel;
- the Numerals' characters, and nothing else, with no fallback;
- each Pnut face's line and baseline, and no glyph outside them but
  Small's seven;
- big exactly twice Pnut Pixel Bold;
- every glyph of every pack's fonts decoded as LVGL draws it, inside its
  line.

`test_ui_lang` drives Settings › Font: the three rows, 54 px, their
titles in the UI's text and their samples in each pack's, the offer, the
restart asked, Power refusing or not there, *Cancel*, the last pack. It
also starts the UI from a font file naming DINish Condensed, then ttyp0
(`test_font_started`). `test_ui_describe` shows names under Pnut Pixel
and DINish, and an app's text; its `test_describe_twins` compares every
pack's fonts with the list of twins. `test_ui_grid` checks the Game-2048 board's tiles, each in
its font (`app-grid-2048.png`).

!!! warning "Trap: most pictures are in Pnut Pixel"
    Every screen's picture is drawn with the default pack, but for Home,
    Menu, Settings, a list, a conversation and Settings › Font, drawn
    again in DINish Condensed and in ttyp0 (`dinish-*.png`,
    `ttyp0-*.png`). The rest of a pack is seen on the phone alone.

**On the phone.** Choose the pack in Settings › Font and confirm. After
the restart, look at:

- Home and its clock, Menu and a folder (long names in Polish);
- Settings, a list with values, an options sheet;
- the calculator's Readout, a conversation;
- the system UI in French, for the narrow no-break space: in Settings ›
  Language, choose another language, and the offer reads *Redémarrer :*
  and the language's name, the space before its colon; choose *Annuler*.

In the shell, `ls /usr/share/licenses/fonts` lists the licences.
Choosing Pnut Pixel again, or removing `/var/lib/ui/font`, brings the
default back at the next start.

## Traps

!!! warning "Trap: accents over capitals leave the ascender"
    Pnut Pixel's own ascender is 12 px, but the rings of Å and Ů and the
    accent of ĺ reach 13. A cell of 12 up and 4 down cut them by 1 px, so
    its cell is 13 and 3: the same 16 px line, the baseline 1 px lower
    than the boards'.

!!! warning "Trap: Small's comma-below letters"
    Small's cell, 11 up and 2 down, keeps the accented capitals in a 13 px
    line, but Ģ Ķ ķ Ļ ļ Ņ ņ reach 1 px under it and lose their lowest
    row. `mkfont.py` prints them at every build; `test_ui_theme` allows
    those seven and no other.

!!! warning "Trap: one curve, and a pixel font is hinted"
    A single point off its curve, in any glyph a character maps to, and
    `mkfont.py` no longer sees a pixel font: it draws it with the
    auto-hinter, at any size, without a word. Ask for a wrong size to
    check ([Drawing your own pixel font](#drawing-your-own-pixel-font)).

!!! warning "Trap: a point on half a pixel doubles the grid"
    The size is the coarsest grid that holds every point. One point on
    half a pixel makes a 13 px font a 26 px one, and 13 px is refused.

!!! warning "Trap: a missing letter leaves no sign"
    LVGL's placeholder is off, so a character no font of the chain has is
    left out: no box, no gap. The system UI's own strings, translated, are
    drawn as they are, not escaped as an app's texts are; check a
    language's letters against the fonts
    ([Coverage](#coverage-the-translations-and-cyrillic)). An app's
    texts go the other way: `describe_text()` shows what is not in its
    list as bytes, even a character every Pnut face draws.

!!! warning "Trap: an app's name is a name"
    The app's own name, from its manifest or its catalogue, goes through
    `describe_name()`,
    as a network's name does, wherever the system UI shows it: the
    notification permission question, Settings › Notifications, the
    notification centre (its headings and its "Couldn't open" line), and
    the screens while it opens (Opening, Waiting, "isn't responding",
    "Couldn't open"). A name with a narrow no-break space or „ shows them
    as bytes there, and so does a word in it made only of Cyrillic twins.
    Its screens' titles show the same words as they are.

!!! warning "Trap: the Numerals have no letters"
    And no fallback. Home's clock shows "--:--" before the time is known,
    the PIN's dot is ● (U+25CF) rather than •, and the dialler draws a
    code with `*` or `#` in big. A text for a Numerals label must be made
    of their 19 characters.

!!! warning "Trap: a dot in a font's file name"
    In `UI_FONTS`, a file with a dot in its name is taken as the whole
    name, extension included: `Example-1.0` is not read as
    `Example-1.0.ttf`.

!!! warning "Trap: every .txt is a licence"
    `tools/stage-usr.sh` copies every `.txt` of `src/ui/theme/fonts` to
    the device's licences. Notes go in the README, not in a `.txt`.

!!! warning "Trap: a pack's id is on the phones"
    The choice's file holds the id. A pack renamed or taken out sends the
    phones that chose it back to Pnut Pixel, at their next start.

!!! warning "Trap: a font change moves what fits"
    Fonts set what fits. `g_ui_big` advances 14 px a digit where the mono
    26 px font before it advanced 16, so the Number field holds 11
    characters beside a unit, not 10; a tile's name steps differently.
    Tests that pin a cut text, and every picture that shows the role,
    change with the font.

!!! warning "Trap: the boot picture follows the fonts, MCUboot's does not"
    `tests/screens/boot.png` is drawn in the UI's fonts, its word in big,
    and becomes the device's `/etc/pnut/boot.pbm`. MCUboot's "pnut" is
    drawn apart, by the NuttX fork's `mktext.py`, still in IBM Plex Mono
    Bold at 58 px, so the word now differs between the two screens
    ([Start-up](../subsystems/startup.md#changing-the-picture)).
