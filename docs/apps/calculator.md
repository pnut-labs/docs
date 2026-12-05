# Calculator

Calculator, `org.pnut.calculator`, is a program of its own,
`pnut_calcapp`, which the system UI starts when the owner opens its tile
in Menu › Tools
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
It has one screen, a [Readout](../system-ui/templates.md#readout), and
keeps nothing on flash.

| Part | Code |
|---|---|
| The evaluator, pure, tested on the computer | [`src/apps/calculator/calc.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calculator/calc.c) |
| The app: its screen, the line, the history, its place | [`calcapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calculator/calcapp.c) |
| The program, its manifest (Readout, Confirm) | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/calculator/manifest.toml) |

## What the owner sees

One screen, from top to bottom:

- the **header**: *Calculator*, and at its right the language's code and
  its decimal separator, for the language in use (the `LANG` the app's
  loop gives gettext; Welcome's, which says English for now, without
  one);
- the **history**: up to 6 lines, each a sum and its result
  (`= …`), the newest at the bottom; the oldest goes when it is full;
- the **line**, where the sum is typed;
- the **large line**: `0` with nothing typed; once the sum holds an
  operator, a percent or a bracket and is whole, what it comes to
  (`= …`), updated as it is typed; empty while it is not whole;
- the **small line** under it: why a sum gives no result;
- a hint while the history is empty: "Letter keys type digits · Enter is =";
- the **touch row**: `(` `)` `%` `÷` `×` `−` `+` and `=`.

| Key | Does |
|---|---|
| The letter keys | type what is printed on them: the digits, `.`, `,`, `(`, `)`, `+`, and `*`, `/`, `-` as `×`, `÷`, `−` |
| The touch row | types its sign; `%` is typed there only |
| Enter, the middle softkey (`=`), the touch row's `=` | calculate |
| Alt + Backspace, tapped | clear the line (held: Home, as everywhere) |
| Options › Clear history (H) | asks "Clear the history?", then empties it; the large line stays |
| Back | leaves the app |

**Enter** puts the sum, tidied (`×` and `÷`, a space each side of an
operator between two numbers, the language's separator), and its result up
into the history, and leaves the result in the line, carried on into the
next sum. A sum that gives no result leaves the large line empty, says why
under it, and stays in the line to fix:

| Small line | When |
|---|---|
| Can't calculate this | not a sum: `5 +`, `* 3`, `1,2,3`, or `2(3)` with the times left out |
| A bracket is missing | a bracket not closed, or not opened |
| Can't divide by 0 | |
| Too large | the result is not finite |
| Too long | over 64 characters |

## How it calculates

`calc.c`'s rules, each checked by `test_calc`:

- `×` and `÷` before `+` and `−`, left to right; brackets first. A
  missing `)` is an error, never closed for the owner.
- **Percent the shop's way**: after `+` or `−`, `b%` is b percent of what
  comes before it (`200 + 10%` is 220); anywhere else `b%` is b / 100
  (`200 × 10%` is 20).
- Binary floating point, shown to **12 significant digits**, with no
  grouping; from 1E+12, and under 0.0001, in E notation.
- **Both separators are read** (`1,5` and `1.5`); the result is written
  with the language's. The languages that write `1,5` are a table in
  `calc_separator()`, from CLDR's decimal sign; Polish and Ukrainian are
  among them.
- A result carried on is calculated with by **its value, not its 12
  digits**, while the line still starts with it: `1 ÷ 3`, then `× 3`, is
  1, not 0.999999999999. Edited or cleared, the line forgets it.

!!! info "Why each + and − rounds to 15 digits"
    Binary floating point leaves crumbs where a sum of prices cancels: a
    total that should be 0 comes out as something like 1E-15. Each `+`
    and `−` rounds its result to 15 significant digits of its larger
    operand, so such sums show 0. The cost: digits past the 15th of the
    larger operand are lost, so `1E+15 + 1 − 1E+15` is 0 too.

## Where its data lives

Nowhere on flash. The history lives in memory. While the app is behind
(kept warm, or stopped behind another), its **resume token** keeps the
line as typed and the history's lines, newest first, as many as fit; the
system UI gives it back when the app starts again. Back out of the app,
and both are gone. Sums are never logged.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_calc.c` | the evaluator: precedence, brackets, percent, both separators, the errors, 12 digits, the history's tidied sums, a result carried on by its value |
| `tests/unit/test_calcapp.c` | the app against a fake system UI: its screen, sums submitted and echoed, Options, its place |
| `tests/unit/test_ui_calc.c` | the screen as the system UI draws it: `tests/screens/calc*.png` |
| `tests/unit/test_ui_readout.c` | the Readout template itself, shared with Phone's Dial |

See also: [Phone](phone.md), whose Dial is the other Readout;
[Templates](../system-ui/templates.md#readout).
