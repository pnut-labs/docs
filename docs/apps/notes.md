# Notes

Notes, `org.pnut.notes`, is a program of its own, `pnut_notesapp`, which
the system UI starts when the owner opens its tile in Menu
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
A note is one Markdown file in the app's data folder; it is read and
typed in the system UI's [Editor](../system-ui/templates.md#editor).

| Part | Code |
|---|---|
| The app: the list, a note read or typed, saves, its place | [`src/apps/notes/notesapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/notes/notesapp.c) |
| The store: the notes' files, on a worker | [`notestore.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/notes/notestore.c) |
| The Editor's text, written down and read back | [`src/apps/common/edtext.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/edtext.c) |
| The program, its manifest (List, Confirm, Empty, Editor) | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/notes/manifest.toml) |

## The list

The notes, **pinned first** (marked with a pin), then the newest. Each
row: the note's first line with text, the next one, and when it was last
written. Pages of 20.

| Key | Does |
|---|---|
| E, Enter, a tap | read the note |
| N, or Options › New note | type a new note |
| P, or Options › Pin | pin the note, or unpin a pinned one; its text and its time stay as they are |
| X, or Options › Delete | asks "Delete …?" ("The note is removed from this phone. This can't be undone."), then deletes it |
| Back | leaves the app |

With none: "No notes", "Notes you write are kept here.", and New on the
middle softkey. When they could not be read: "Couldn't read notes", "They
are read again when you come back."

A pin, a delete or an opening that fails says so over the list: "Couldn't
pin the note", "Couldn't delete the note", "Couldn't open the note" ("A
note holds 32 KB at most." for one too large), with "The phone's storage
is full." or "Try again in a moment.".

!!! warning "Trap: a key on an older listing"
    A row's id carries the listing's generation above its index, so that
    a key pressed on a row of an older listing finds no note, rather than
    another one.

## Reading and typing

A note opened is **read**: the Editor's read-only mode, titled by its
first line, its raw text in whole-line pages (Space and Shift + Space,
or W and S, turn them). The middle softkey, **Edit**, types it.

**Typing** ("Editing", or "New note" with "Title on the first line" for
a new one) is raw Markdown, from where typing was. Enter is a new line;
Find (Sym) held with W, A, S, D moves the cursor.

- The Editor sends the text up after a **pause** in typing, on **Done**
  and before it goes; the app reads it back and saves it at once, a save
  after the one before. A note is kept at every pause.
- **Done** (the middle softkey, or Find + E) shows the note read. A new
  note's Done is off until it holds text.
- **Cancel** (the right softkey, or Find + Q), when the note was typed
  into, asks first:
  "Discard your changes?" ("The note goes back to how it was when you
  opened it."), or for a new note "Discard this note?" ("What you wrote
  isn't kept."). Discard puts the note back as it was opened, or deletes
  a new one's file.
- A save that fails says so on the line under the text: "Not saved: no
  room", "Full: a note holds 32 KB", "Not saved: try again". A note
  emptied is not saved; on Done, a new one never saved is left with
  nothing kept.

Its place is its resume token: the note, read or typed (a new one: only
that it was new), and where typing was. Stop waits for the last text to
be saved.

## Where its data lives

The folder `/var/lib/apps/org.pnut.notes/data`, one `.md` file a note:

- A file is named after the note's **first line** with text (`#` marks
  left out), cut to 60 bytes, characters unsafe in a file name replaced
  by `-`, and " 2", " 3"… added when the name is taken. A changed first
  line renames it.
- **Pinned** is `pinned: true` in the file's front matter: `---` lines at
  the very start, within 512 bytes. The Editor never sees it: reading
  gives the text after it, and a save keeps it, with any other lines
  there.
- A save writes `.save` and renames it over the note.

| Limit | |
|---|---|
| Notes | 200 |
| A note's text | 32 KB |
| All notes' files together | 256 KB |
| A file name | 64 bytes (littlefs's) |

Every call touches flash, so the app runs the store on a worker, one job
at a time: list opens each note, and a save rewrites a whole file. A
note's text, title and file name are never logged.

!!! warning "Trap: NuttX's rename"
    NuttX's `rename()` removes the file it replaces before it renames the
    new one. A save whose rename failed once the old file was gone leaves
    the new text in `.save` as the note's only copy. The next list, save
    or pin puts it in place, named after its first line (or removes it
    when it has no text), and saves and pins fail until that can be done,
    rather than lose it.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_notesapp.c` | the app against a fake system UI, over a store in the test's folder: the list, pin, delete, reading, typing, saves at each pause and on Done, Discard, the Editor's texts written down and sent up |
| `tests/unit/test_notestore.c` | the store: names from the first line, " 2" when taken, renamed with the line, front matter kept, pinning, the order and the limits, a save's leftover, the jobs on a worker |
| `tests/unit/test_ui_notes.c` | the screens, drawn: `tests/screens/notes-*.png` |
| `tests/unit/test_ui_editor.c` | the Editor template: typing, the text in chunks, read-only pages (`tests/screens/app-editor*.png`) |
