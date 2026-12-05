# Twofold

Twofold, `org.pnut.twofold`, is a slide-and-merge number puzzle of its
own, a program of its own, `pnut_twofold`, which the system UI starts when
the owner opens its tile in Menu › Games
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
It is drawn on the [Grid](../system-ui/templates.md#grid) template: rows by
columns of short cells under a status line.

| Part | Code |
|---|---|
| The game, pure, tested on the computer | [`src/apps/twofold/fold.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/twofold/fold.c) |
| The app: the board on a Grid, its sheets, the game kept | [`foldapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/twofold/foldapp.c) |
| The program, its manifest (Grid, Confirm, Choice) | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/twofold/manifest.toml) |
| The Grid template | [`src/ui/tpl_grid.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/ui/tpl_grid.c) |

## The rules

- A square board, 4 by 4 or 5 by 5; its tiles are **levels** 1, 2, 3 and
  on.
- A move slides every tile one way as far as it goes. Two tiles of a
  level that meet become one tile of the next level. Each tile merges at
  most once a move: the pair nearest the edge first, and a tile made by a
  merge stays as it is.
- A merge into level n scores **n points**.
- After a move that moved a tile, a new tile comes on an empty square: a
  1, or one time in 8 a 2. A new game starts with two tiles.
- **One move** can be undone: its new tile goes, its points come off; a
  best score it reached is kept.
- There is no tile to reach: the game goes on until no move is left.
- The best score of each board size is kept.

The random numbers are the device's generator's (`arc4random_buf()`);
`fold.c` takes them from its caller, so the tests script them.

## What the owner sees

The board fills the screen under the header: an empty square is a thin
outline, a tile its level in bold, a tile of level 6 and up inverted
(black, its number white), so the large ones stand out on e-paper. The
status line under the header says "Score … · Best …", the best of this
board's size.

| Key | Does |
|---|---|
| W, A, S, D, or a swipe across the screen (24 px or more) | a move |
| Enter, E, the middle softkey (Undo), U | undo the last move (the softkey is off when there is none) |
| N, or Options › New game | a new game; asks "Start a new game?" first while a game is under way (a move made, and one left) |
| B, or Options › Board size | a Choice of 4 × 4 and 5 × 5, each with its best; another size is a new game, asked first while a game is under way |
| Back | leaves the app |

The letters work on the board itself, as in Options. A key held makes one
move: its repeats make none.

With no move left, a sheet says "No moves left", the points and the best:
**New game**, or Cancel, which leaves the board as it is, to undo.

Each move is answered with the board at once, the same board when nothing
moved, or when a sheet is open. Undo or an option that reaches the app
while one of its sheets is open (chosen just before the sheet came; the
system UI sends none while it is up) is dropped: the sheet's answer would
undo it. The Grid sends one move at a time: the
last one made meanwhile is told once the answer comes, and only the
cells that changed are drawn again, one partial refresh a move.

## Where its data lives

The game is kept in `/var/lib/apps/org.pnut.twofold/data/game`: 78 bytes,
little-endian (`fold_save()`), with both sizes' best scores, and read back
at the start only when it holds together (`fold_load()`). Opened again,
after Back or a restart of the phone, the game is as it was left.

A change is written **two seconds** after it (`FOLDAPP_KEEP_DELAY`), with
the changes made meanwhile, and at once when the app leaves (Back, the
system UI's Stop) or its loop stops however it ends. A write that fails
leaves the game marked unwritten, so the next chance writes it again.

!!! warning "Trap: a write on every move"
    The game was first written whole after every move, on the app's loop.
    On the phone that held each move for a quarter to half a second, and
    a flash write holds the whole phone while it lasts, so moves typed
    quickly waited on it. Hence the two-second delay: a burst of moves is
    one write. The cost: a restart of the phone within those two seconds
    loses those moves.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_fold.c` | the game: slides and merges each way, one merge a tile a move, scripted new tiles, the points, the best of each size, the undo, no move left, the game saved |
| `tests/unit/test_foldapp.c` | the app against a fake system UI: each move answered with the board, the game kept and restored, the delayed write and a write retried, Undo, New game, Board size, no moves left |
| `tests/unit/test_ui_twofold.c` | the screens as the system UI draws them (`tests/screens/twofold*.png`), and the app on the test's loop played with a key |
| `tests/unit/test_ui_grid.c` | the Grid template: 4, 5 and 8 a side, moves by keys and swipes, taps, letters, one partial refresh a move (`tests/screens/app-grid-*.png`) |
