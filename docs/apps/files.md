# Files

Files, `org.pnut.files`, is a program of its own, `pnut_filesapp`, which
the system UI starts when the owner opens its tile in Menu › Tools
([RFC 0037](https://github.com/pnut-labs/design/blob/master/rfcs/0037-apps-and-the-system-ui.md)).
It shows the SD card's folders and files, as Storage mounts the card at
`/media/sd0` ([Storage (cards)](../subsystems/storage-cards.md)): their
details, rename and delete, and text files read whole.

| Part | Code |
|---|---|
| The app: the card, a folder, Details, Rename, Delete, a text file | [`src/apps/files/filesapp.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/files/filesapp.c) |
| A folder listed: names read, sorted, a page's sizes and dates | [`filelist.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/files/filelist.c) |
| Changes to the card: rename, delete, a text file read | [`fileops.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/files/fileops.c) |
| The Editor's text, written down | [`src/apps/common/edtext.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/common/edtext.c) |
| The program, its manifest (List, Detail, Confirm, Empty, Busy, Form, Editor) | `main.c`, [`manifest.toml`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/files/manifest.toml) |

It uses the system UI alone, and reads the `storage` topic for the card's
state and Time's topic for this year. Every call that touches the card
runs on the loop's worker, one job at a time (its stack 6 KB,
`CONFIG_PNUT_APP_FILES_WORKER_STACKSIZE`): FAT on an SD card can be slow,
and an app answers within 200 ms.

## The card

The first screen has one row, **SD card**, as the storage topic tells it:
its size, "Can't read", or "Not in". E, Enter or a tap opens the card's
root.

| A folder shows | When |
|---|---|
| No SD card: "Put a card in and restart the phone. It looks for a card only as it starts." | no card was mounted |
| Can't read this card: "It isn't FAT, or it failed. Files never formats a card." | Storage found it unsupported or failed, or its root could not be read |
| Can't open this folder: "It may have been removed. Go back and try again." | a folder below the root is gone |
| Empty folder: "Copy files here from a computer." | nothing to show |

## A folder

Titled with its place, "SD card » …", its last folders alone when it is
deep. **Folders first, then files**, by name, letters' case aside. Each
row: the name, its day (the year too when it is not this year), and a
file's size in powers of 1000 (kB, MB, GB, TB), with the language's
decimal separator.

- Up to **1000** names are read and sorted, and a folder shows the first
  **200**. Sizes and dates are read for the page shown alone, 20 at a
  time.
- Names that begin with `.` are left out, as are names longer than 64
  bytes. A byte that is no character, or a control, shows as `?`.
- A listing slower than 0.7 s shows Busy, "Reading the card".

| Key | Does |
|---|---|
| E, Enter, a tap | open: a folder; a text file read; any other file, its Details |
| R, or Options › Rename | a Form with its name |
| I, or Options › Details | Kind, Size (a file's), Modified, Where; Rename and Delete in its Options |
| X, or Options › Delete | asks "Delete …?", or "Delete the folder … and everything in it?", then deletes it |
| Back | the folder above; from the root, the card |

**Rename** never replaces a name: one another file or folder has is
refused ("Name taken", "A file named … is already here."), and so is a
change of its letters' case alone. A name may be 1 to 64 bytes, none of
`/ \ : * ? " < > |` or a control, not starting with a dot or a space, not
ending with a dot or a space ("Can't use this name").

**Delete** of a folder takes everything in it, under Busy ("Deleting"),
whose Cancel stops it at the next name: what is deleted stays deleted. A
delete that fails says "Couldn't delete …", "Some of it may be left. Try
again in a moment.".

Rename and Delete are each for the name listed, in the folder it was
listed in. Choosing another name voids a question still open about the
one before (keys typed ahead): its Confirm deletes nothing, a name
committed in its Form renames nothing.

!!! info "Why a case change is refused"
    FAT finds `a.txt` and `A.txt` to be the same file, and NuttX's
    `rename()` removes the file it replaces before it renames: renaming
    one into the other would remove it first.

!!! info "Why a folder is deleted without recursion"
    The worker's stack is 6 KB. A folder's files go as it is read, then
    the first folder found in it is entered; a folder found empty goes,
    and its parent is read again. The path is extended and cut in place.

## A text file

A file ending in `.txt`, `.md`, `.csv` or `.log` (letters' case aside), up
to 32 KB, is read whole on the worker and shown in the Editor's read-only
mode, titled with its name, its line ends made `\n`; it has no primary
action. A larger one, or one that cannot be read so, shows its Details.

## The card's times

The days and Modified are shown as the card holds them: a FAT stamp is
the wall time of whoever wrote it, kept with no zone, and Files reads it
as it is, not moved into the phone's zone.

!!! warning "Trap: every file of 1 January 1970"
    Without `CONFIG_FS_FATTIME` NuttX's FAT reads every stamp as 0. The
    T-Deck Max's `fragment.config` turns it on. A stamp is then the
    card's wall time, as a computer writes it, read as if it were UTC;
    the phone's own writes stamp the time in UTC.

## Where its data lives

Files keeps nothing of its own: what it shows is the card's. Its place is
not kept either. Names and texts are never logged.

## Tests

| Test | Covers |
|---|---|
| `tests/unit/test_filesapp.c` | the app against a fake system UI, over a card in the test's folder and a storage topic of the test's: what it shows, renames and deletes |
| `tests/unit/test_filelist.c` | the listing: folders first, case aside, dot names out, up to 1000 names, a page's sizes and dates, the four states, sizes as rows show them |
| `tests/unit/test_fileops.c` | names that can be given, a rename that never replaces, a folder deleted whole, a delete stopped |
| `tests/unit/test_ui_files.c` | the screens, drawn: `tests/screens/files-*.png` |
