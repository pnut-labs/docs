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
| Icons | 11, 12, 14, 16, 18, 20 |

Two more packs draw some roles in other fonts: DINish Condensed draws the
text and large in its own font, ttyp0 the text only (its large is Pnut
Large). Small, the Numerals and big are Pnut's in every pack, and every
pack's lines are Pnut's, 16 and 20 px
([Fonts](fonts.md#font-packs-and-settings-font)).

!!! info "Why pinned wheels"
    freetype-py and PyMuPDF bring their own FreeType and MuPDF, so the
    glyphs come out the same on every computer — and so do the screens'
    images the tests compare.

!!! warning "Trap: an icon added shifts the others"
    Icons are numbered in the order of their files. Adding one moves the
    code points of those after it; a test that pins a code point changes
    with it.
