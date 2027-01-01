# Theme

The theme is the owner's design at one bit: the Pnut fonts, pnut-labs'
own pixel fonts, in the roles the design's boards draw them in, and the
owner's icons (`src/ui/theme/`). They are made at build time into
`build/ui` by `tools/mkfont.py` and `tools/mkicons.py`
(`make ... UI_PYTHON=`), with the pinned packages of
`tools/requirements.txt`. [Fonts](fonts.md) explains the roles, the font
packs of Settings › Font, and how to add a font.

| Fonts (the default pack, Pnut Pixel) | Sizes |
|---|---|
| The text: Pnut Pixel, regular and bold | 13 px, a 16 px line |
| Large: Pnut Large, regular and bold | 16 px, a 20 px line |
| Small: Pnut Small | 10 px, a 13 px line |
| The Numerals, S, M and L (digits and a few signs: the PIN, the clocks) | 19, 32 and 55 px |
| Big: Pnut Pixel Bold, each pixel doubled | 26 px, a 32 px line |
| Icons | 11, 12, 14, 16, 18, 20 and 44 px |

Two more packs draw some roles in other fonts: DINish Condensed draws the
text and large in its own font, ttyp0 the text only (its large is Pnut
Large). Small, the Numerals and big are Pnut's in every pack, and every
pack's lines are Pnut's, 16 and 20 px
([Fonts](fonts.md#font-packs-and-settings-font)).

!!! info "Why pinned wheels"
    freetype-py and PyMuPDF bring their own FreeType and MuPDF, so the
    glyphs come out the same on every computer — and so do the screens'
    images the tests compare.

## Icons

An app names an icon of the system's set, in at most 16 bytes; the system
UI picks its size. Each is one SVG in
[`src/ui/theme/icons`](https://github.com/pnut-labs/pnut-os/tree/master/src/ui/theme/icons),
drawn by `tools/mkicons.py` at every size, without grey: 11 to 20 px for
rows and headers, and 44 px for a
[headline](headline-chart.md#the-headline).

**Is an icon there?** An app may meet an older system UI, where a newer
icon's name draws nothing. Welcome, the first event of Open's stream,
gives the set's number in `icon_set`. Check it before naming an icon that
came later:

| `icon_set` | Adds |
|---|---|
| 0 | the set before the number was there |
| 1 | the weather conditions, and the 44 px size of every icon |
| 2 | `plus`, for a row that makes a new one |
| 3 | `shake`, a phone shaken |

**The weather conditions**, for any app that shows weather
([Weather](../apps/weather.md) does). They are drawn for 14 px and up:

| Icon | Shows | WMO weather codes |
|---|---|---|
| `wx-clear-day`, `wx-clear-night` | clear | 0, 1 |
| `wx-partly-day`, `wx-partly-night` | partly cloudy | 2 |
| `wx-cloudy` | cloudy | 3 |
| `wx-fog` | fog | 45, 48 |
| `wx-drizzle` | drizzle | 51, 53, 55 |
| `wx-freezing` | freezing drizzle or rain | 56, 57, 66, 67 |
| `wx-rain` | rain | 61, 63, 65 |
| `wx-snow` | snow, snow showers | 71, 73, 75, 77, 85, 86 |
| `wx-showers-day`, `wx-showers-night` | showers | 80, 81, 82 |
| `wx-thunder` | thunder | 95, 96, 97, 99 |
| `wx-unknown` | anything else | |

The codes are the ones most forecast services send. The icon does not
say how strong it is: say "light" or "heavy" in words.

**Adding an icon** is a change to the system UI: the SVG, `HOST_ICON_SET`
in `src/ui/host.h` raised by one, and its line in `UiWelcome`'s comment in
[`ui.proto`](../interfaces/ui.md).

!!! warning "Trap: an icon added shifts the others"
    Icons are numbered in the order of their files. Adding one moves the
    code points of those after it; a test that pins a code point changes
    with it.
