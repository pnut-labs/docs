# Chess

Chess, `org.pnut.chess`, is played against the phone. It is a program of its
own, `pnut_chess`, which the system UI starts when the owner opens its tile
in Menu › Games. The rules, the notation and the engine are its own code.

It is the app to read for a board game: it is drawn on the
[Board](../system-ui/templates.md#board) with
[pictures of its own](../system-ui/templates.md#its-pictures), takes
[typed moves](../system-ui/templates.md#moves-typed), and thinks in a
[background job](../architecture/loop.md#background-jobs).

![The games: each with its level, whose move it is or how it ended; a damaged one; New game](chess-games.png){ .screen width="240" }
![A knight picked up on f3: its squares marked, the cursor on g5, "Cursor · knight f3 → g5?"](chess-cursor.png){ .screen width="240" }
![Nd2 typed, which two knights can play: both in dashed frames, "Nbd2 or Nfd2? Type b or f"](chess-typed.png){ .screen width="240" }
![The phone's turn: "7. Ng5" and "thinking…" in white on black under the board](chess-thinking.png){ .screen width="240" }

| Part | Code |
|---|---|
| The app: what each key, tap and text does, the worker's jobs | [`chessapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/chessapp.c) |
| Its screens, built from its state | [`chesswords.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/chesswords.c) |
| The rules, positions as text (FEN), the notation and what is typed | [`chess.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/chess.c), `chessfen.c`, `chesssan.c` |
| A game: its draws and ends, its bytes | [`chessgame.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/chessgame.c) |
| The engine: the search, and what a position is worth | [`chessengine.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/chessengine.c), `chesseval.c` |
| The games on flash | [`chessstore.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/chessstore.c) |
| The pieces, drawn in text; the manifest | [`chess.txt`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/chess.txt), [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/chess/manifest.toml) |
| The shell's `chessbench`, which measures the engine | [`src/commands/chessbench.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/chessbench.c) |

The design is
[RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)
(the Board) and
[RFC 0023](https://github.com/pnut-labs/design/blob/master/rfcs/0023-service-library.md)
(background jobs). The one interface it uses is [UI](../interfaces/ui.md).

## What the owner sees

- **The games,** the last changed first, then New game. Options: New game
  (`n`), Delete (`x`, asks first). Up to 199 are kept: with New game, the 200
  rows a List holds.
- **New game:** the level, 1 to 8 (3 at first), and the colour, random at
  first. Enter and the middle key start; E or a tap opens a row.
- **The board,** turned for Black. The header's tag has the move and the
  owner's colour, "7 · white". The line under the board has the last move,
  and "your move", "Check" or "thinking…"; at the end, how it ended.

| The owner | Does |
|---|---|
| types `e4`, `Nf3`, `exd5`, `O-O`, `e2e4` or `e8=Q`, then Enter | plays it. `n`, `r`, `q` and `k` need no Shift; `b` is the b-file |
| presses Space, then W, A, S, D | moves the cursor; Enter or E picks a piece up, then plays the move |
| taps a piece, then a square; or drags it | the same |
| presses Back with a piece picked up | puts it down |
| makes a pawn's last step | is asked what it becomes, the queen first |

Options on the board: Undo (`u`), Hint (`h`), Moves (`m`), Flip the board
(`f`), Offer a draw (`o`) or, where one may be claimed, Claim a draw (`c`),
Resign (`r`, asks first), Level (`l`).

- **Undo** takes back the owner's last move and the phone's after it; while
  the phone thinks, the owner's alone.
- **A hint** is the same search on the owner's turn. The piece is shown picked
  up, and the middle key plays it.
- **A draw offered** is answered with the phone's next move. It agrees only
  when it stands clearly worse, a pawn and a half by its own count. It never
  resigns.

## On the Board

The app sends the whole board each time, and the system UI draws what
changed ([Board](../system-ui/templates.md#board)). Chess needs little more
than a letter and a byte of marks for each square:

| On the Board | In Chess |
|---|---|
| `squares` | `KQRBNP` for White's pieces, `kqrbnp` for Black's, `.` for none |
| `BRACKETS` | the last move, both its squares |
| `PICKED_UP`, `BOX`, `TRIANGLES` | the piece picked up or hinted, where it can go, what it can take |
| `DASHED` | each piece that what is typed can mean; their squares marked as for one picked up |
| `accept` | the characters of moves (`CHESS_INPUT_CHARS`), while the game goes on |
| `line` | the last move, or what is typed or under the cursor means; `inverted` on the phone's turn |

- **The board turned** is one step both ways: square `i` of the game, counted
  from a1, is `i ^ 56` on a board seen by White and `i ^ 7` on one seen by
  Black, counted from the top left (`chessapp_flip()`).
- **What is typed is read again at each key** against the position
  (`chess_input()`): it is nothing yet, no move, the start of one, one move,
  several, or a promotion without its piece. The marks and the line follow
  from that. The owner may type ahead while the phone thinks; the middle key
  is then off, and the text is read once it is the owner's turn.
- **The serial goes back at once:** each square and each text is answered
  with the board as it then stands. The phone's move comes later, in an
  Update that names no serial.
- **Updates, not a Show:** the middle key's label and the tag when they
  changed, then the board. Only new options need a Show: the game is over, or
  a draw may be claimed.

!!! warning "Trap: a burst of answers"
    A client has 8 calls under way at most (`CONFIG_PNUT_LIB_INFLIGHT`).
    Quick steps of the cursor, each answered with an Update, can take them
    all. An answer that is not sent leaves the system UI waiting for the app.
    So Chess keeps the serial it owes, and once a call is answered it sends
    the board as it then stands (`chessapp_answer()`).

!!! warning "Trap: a Show closes the sheet over it"
    The phone's move, or a file's error, may come while a sheet asks
    something. A Show of the board would close that sheet, and the owner's
    next key would answer something else. Under a sheet Chess sends the board
    as an Update, and does the rest once the sheet is answered. Each kind of
    sheet has an id of its own, so that a late answer to one is not taken for
    an answer to another.

### Its pieces

`chess.txt` has twelve pictures of 20 × 20, drawn for Chess, which
`tools/mkpictures.py` makes into `chess.pic`; with their edge of paper they
are 22, the most a square of the T-Deck Max holds beside the cursor's frame.
The manifest names them:

```toml
[[pictures]]
name = "chess"
file = "chess.pic"
size = 22
letters = "KQRBNPkqrbnp"
keep_colours = true
```

`keep_colours`, because whose piece it is lies in its colour
([Colours](../system-ui/templates.md#its-pictures)).

## The phone's move

The owner's move is answered at once. Then the app's one worker does, in this
order:

1. **the game is written,** with the owner's move;
2. **the phone thinks,** in a background job;
3. its move is shown, and **the game is written again.**

So a think of 20 s holds neither a key nor the screen, and a crash in the
middle of it loses nothing: opened again, the game is as the owner left it,
and the phone thinks anew.

- **Behind** another app the phone thinks on. Its move is there once the
  owner is back.
- **Told to stop** by Undo, by a move made during a hint, by leaving the game
  and by the app's end: the cancel flag is set, `pnut_job_hurry()` is called,
  and what the think found is dropped
  ([Telling it to stop](../architecture/loop.md#telling-it-to-stop)). The
  engine looks at the flag at every position it reaches.
- **Without memory** for the engine the line says "waiting for memory", and
  it is tried again every 5 s; so it is if a think gives no move.

### One worker, in order

With one worker, what is to be written and what is to be thought of share a
queue. `chessapp_pump()` keeps that queue itself: it hands the worker one job
at a time, and each job's `done` calls it again to choose the next. The same
for a small game:

```c
struct game_job_s                 /* What a job is handed, a copy */
{
  FAR struct game_s *app;         /* For the loop alone */
  struct moves_s moves;
  int ret;                        /* The write's error, or the move found */
  atomic_bool cancel;
};

struct game_s
{
  struct pnut_module_s module;    /* First: its handlers cast it back */
  struct moves_s moves;           /* The game, the loop's */
  bool changed;                   /* Since it was last written */
  bool thinking;                  /* The phone is to move */
  bool stopping;                  /* The system UI's Stop came */
  bool busy;                      /* The worker has the job */
  struct game_job_s job;          /* One at a time */
};

static void game_pump(FAR struct game_s *d);

static void game_write(FAR void *arg)         /* On the worker */
{
  FAR struct game_job_s *j = arg;

  j->ret = pnut_file_replace(GAME_PATH, &j->moves, sizeof(j->moves));
}

static void game_think(FAR void *arg)         /* The same, below the rest */
{
  FAR struct game_job_s *j = arg;

  j->ret = game_search(&j->moves, &j->cancel);
}

static void game_written(FAR struct pnut_loop_s *loop, FAR void *arg)
{
  FAR struct game_job_s *j = arg;

  j->app->busy = false;
  if (j->ret < 0)
    {
      game_say(j->app, "Not saved");          /* The next move writes it */
    }

  game_pump(j->app);
}

static void game_thought(FAR struct pnut_loop_s *loop, FAR void *arg)
{
  FAR struct game_job_s *j = arg;

  j->app->busy = false;
  if (!atomic_load(&j->cancel))               /* Else nobody wants it */
    {
      j->app->thinking = false;
      game_play(j->app, j->ret);
      j->app->changed = true;
    }

  game_pump(j->app);
}

/* The next job, once the worker is free */

static void game_pump(FAR struct game_s *d)
{
  FAR struct pnut_loop_s *loop = d->module.loop;

  if (d->busy)
    {
      return;                     /* Its done handler comes back here */
    }

  d->job.app   = d;
  d->job.moves = d->moves;
  atomic_store(&d->job.cancel, false);
  if (d->changed)
    {
      d->busy = pnut_job_submit(loop, game_write, game_written,
                                &d->job) == 0;
      d->changed = !d->busy;
    }
  else if (d->stopping)
    {
      game_leave(d);
    }
  else if (d->thinking)
    {
      d->busy = pnut_job_submit_background(loop, game_think, game_thought,
                                           &d->job) == 0;
    }
}

/* What the phone thinks is not wanted: a move taken back, Stop */

static void game_halt(FAR struct game_s *d)
{
  d->thinking = false;
  atomic_store(&d->job.cancel, true);
  pnut_job_hurry(d->module.loop);
}
```

A move sets `changed` and `thinking`, then calls `game_pump()`; Stop sets
`stopping`, then calls `game_halt()` and `game_pump()`. Whatever comes when,
what changed is written first, and the app leaves only when nothing is left to
write. An app needs a `finish` handler too, for a SIGTERM
([Telling it to stop](../architecture/loop.md#telling-it-to-stop)).

No submit fails here: there is one job at a time, and its place in the queue
is free again before its `done` is called. An app that has other jobs under
way can find the queue full (`-EBUSY`), and then nothing would call
`game_pump()` again. Chess is ready for that: when a file's job is not taken
it calls the `done` handler itself, and it tries a think again after 5 s.

!!! info "Why one worker"
    With two, a game could be written while the phone thinks, for a second
    stack of 16 KB. With one, all there is to write is written before the
    think starts. Only the board turned, the level changed and a draw offered
    during the think wait for its end, 20 s at most at level 8, and longer
    while other programs keep the phone busy.

!!! info "Why it writes at every move"
    A flash write holds the whole phone while it lasts, and
    [Twofold](twofold.md#where-its-data-lives) waits two seconds for that
    reason. Chess writes at every move all the same, so that a crash loses at
    most the move being written. It answers the owner first and writes on the
    worker, and what changes during a write goes into the next, one for all of
    it. How long such a write holds the phone has not been measured.

## The engine

An alpha-beta search, deepened one half-move at a time, with a table of
positions it has seen (`CONFIG_PNUT_APP_CHESS_TABLE_KB`). `chess_think()` is
a plain function made for a background job: it is handed a copy of what it
needs, allocates nothing, logs nothing, takes no lock, and gives a legal move
even when it is stopped early.

| Level | Looks ahead | Mistakes on purpose | At most |
|---|---|---|---|
| 1 | 1 half-move | within 3 pawns of the best move | 2 s |
| 2 | 1 | 1.5 pawns | 2 s |
| 3 | 2 | 0.8 | 5 s |
| 4 | 3 | 0.4 | 5 s |
| 5 | 4 | 0.15 | 5 s |
| 6 | as far as its time goes | none | 5 s |
| 7 | the same | none | 10 s |
| 8 | the same | none | 20 s |

- **Mistakes on purpose:** at levels 1 to 5 the phone chooses at random among
  the moves within that distance of the best one it found. At levels 6 to 8
  only a game's opening varies a little, so that two games do not start alike.
- **Captures are followed to their end** at every level, past the depth.
- **A turn of the phone's** is three calls: `chess_think_game()` copies the
  game, `chess_think()` runs in the job, `chess_think_play()` plays its move,
  or claims a draw where the phone stands worse and may.

`chessbench`, in the shell, measures its speed and its levels
([The shell](../getting-started/shell.md#chessbench)).

## Its games on flash

Each game is a file, `/var/lib/apps/org.pnut.chess/data/games/<number>.game`:
30 bytes and 2 for each half-move, with a version and a CRC-32
(`chess_game_save()`). It is replaced whole at each change
(`pnut_file_replace()`), so a power cut loses at most the move being written.

What a file may be when the app starts:

| Found | The app |
|---|---|
| `7.game.new`, whole | it was written, but had not taken the old one's place yet: it does now |
| `7.game.new`, half | removes it; the old one is the game |
| a file that holds no game | a row "Damaged game". Opened, it asks whether to delete it. No game is deleted unasked |
| a game of a later version of Chess, or against a person | a row that says so. Opened, it says why it cannot be, and does not offer to delete it: an older firmware put back must not cost a good game |

- **The list needs a file's header alone,** and checks its CRC-32
  (`chess_game_peek()`). The moves are played again, and each checked, when a
  game is opened (`chess_game_load()`).
- **Not written** (no room, say): the line says so, and the next move tries
  again. A sheet says it when the owner leaves the game.
- **The resume token** is the open game's number, so an app stopped behind
  opens again on its board.
- **A game deleted** goes with the file beside it: that one alone would bring
  it back.

## Configuration

| Option | Default | What |
|---|---|---|
| `CONFIG_PNUT_APP_CHESS` | n | the library: the rules, a game, the engine; and the shell's `chessbench` |
| `CONFIG_PNUT_APP_CHESS_TABLE_KB` | 256 | the engine's table of positions, KB; halved, down to 32, when memory is short, then left out |
| `CONFIG_PNUT_APP_CHESS_ENGINE_STACKSIZE` | 16384 | the worker's stack, and that of `chessbench`'s thread, bytes: the search calls itself up to 64 deep |
| `CONFIG_PNUT_APP_CHESS_UI` | n | the app, `pnut_chess` |
| `CONFIG_PNUT_APP_CHESS_STACKSIZE` | 8192 | the program's stack, bytes |

The T-Deck Max has both on. The app's state takes about 49 KB of heap, and
from the first think on the engine takes 43 KB and its table: the sizes the
compiler gives for the ESP32-S3, not measured on the phone.

## Tests

| Test | Covers |
|---|---|
| `test_chess`, `test_chesssan`, `test_chessgame`, `test_chessengine` | the rules, against a second move generator of the tests' own; the notation; a game and its bytes; the engine |
| `test_chesslimits` | the engine compiled again with far smaller arrays: more legal moves than it keeps, a line as deep as it goes, its stack of moves full. It stays inside them and still gives a legal move |
| `test_chessstore` | the games on flash, and each thing a crash may leave of them |
| `test_chessapp` | the app against a fake system UI and a fake engine: each way to move, a restart in the middle of a think, a folder that takes no writes, a sheet that stays; and with the real engine, that it leaves within a second in the middle of a level 8 think |
| `test_ui_chess` | its screens (`tests/screens/chess-*.png`), and a whole game by keys alone on the real system UI |
| `test_ui_langs` | its screens in Polish and French (`pl-chess-*`, `fr-chess-*`) |

- **The fake engine** is a function in the app's state (`brain.think`), so a
  test says when the phone has thought, and what.
- **The app's clock, its random numbers and its folder** are in its state too:
  a test chooses the colour that comes out "at random".

## Known gaps

- Games are against the phone only.
- A game cannot be saved as a file of its own, for another program to read.
