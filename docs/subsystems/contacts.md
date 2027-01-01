# Contacts

Contacts, in the data program, keeps the owner's address book and the
call history
([RFC 0038](https://github.com/pnut-labs/design/blob/master/rfcs/0038-contacts.md)).
What is built is the RFC's first step: the part the Phone and Contacts
app and Messages need. The interface: [Contacts](../interfaces/contacts.md).

| Part | Code |
|---|---|
| The service, module `contacts` | [`src/data/contacts.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/data/contacts.c) |
| The contacts' files and indexes | [`src/data/contacts_store.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/data/contacts_store.c) |
| The call history's files | [`src/data/contacts_calls.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/data/contacts_calls.c) |
| The history fed from Telephony, module `calls-feed` | [`src/data/contacts_feed.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/data/contacts_feed.c) |
| The missed-call notification, module `phone-notify` | [`src/data/contacts_notify.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/data/contacts_notify.c) |
| A LoRa node's id, for any program | [`pnut/node.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/node.h) |
| The shell | `contacts` ([`src/commands/contacts.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/contacts.c)) |

## Who may

Each method names a permission. Contacts names no program: it asks Service
states' Who whether its caller has it, by `etc/pnut/programs`
([The programs' table](service-states.md#the-programs-table)).

| Permission | Methods | Programs that have it |
|---|---|---|
| `contacts.read` | List, Get, Match, MatchPart | the system UI, Phone and Contacts (`org.pnut.phone`), Messages (`org.pnut.messages`), [the mesh layer](mesh.md) (`mesh`) |
| `contacts.calls` | Calls | the system UI, Phone and Contacts, Messages |
| `contacts.write` | Put, Delete, ForgetCall | the system UI, Phone and Contacts |

A command typed in the developer's shell has all three. A mesh's provider has
none. A caller without the permission is told *Denied* (`DENIED`), and the
error's text names it.

A caller Service states cannot tell now is told *Unavailable*. Four
callers may wait for Who at once; a fifth is told *Busy*.

## What a contact holds

- **Names:** first, last and Show as (vCard's NICKNAME, what lists show),
  64 bytes each.
- **Numbers:** up to 8, each kept as typed (32 characters), with its kind
  (mobile, home, work, other), and which one is the default, the one
  called.
- **Email addresses:** up to 4, 128 bytes each, with a kind.
- **LoRa nodes:** up to 4, each its mesh and its id there
  ([below](#lora-nodes)).
- **Favourite:** first in the list.
- **Contacts' own fields:** the id, a vCard UID (a random UUID, made with
  the contact) and a revision (the last change, in ms since 1970 by the
  device's clock, each one later than the last).

A contact must hold something, a digit in each of its numbers, its default
number among them, and a mesh and an id for each node; else Put is refused
(`INVALID`). Contacts keeps
**1000** at most; past them Put is refused (`FULL`).

The name a list shows is Show as; else the first and last names; else the
default number, the first email address or the first node's id, written short.

## The methods

| Method | Does |
|---|---|
| List | contacts, 16 a page: favourites first, then by name, then by id. With `nodes` set, only those with a LoRa node, and `count` is theirs. Each row says how many nodes it has |
| Get | one contact, whole |
| Put | a new contact (id 0), answered with its id and revision; or one replaced, refused (`CHANGED`) unless the revision it carries is still the one kept. Answered once it is on flash. |
| Delete | a contact; its calls stay in the history |
| Match | a number, or a LoRa node, to a contact: the first by name of those that hold it, and `more` when others hold it too. Both at once are refused (`INVALID`) |
| Calls | the call history, 8 a page, newest first: every call, one number's, or the hidden numbers' |
| ForgetCall | one call (Recent's X), or all of them |
| MatchPart | contacts whose numbers hold the digits typed so far, for Dial's rows |

Methods 4 (Edit) and 6 (Find) are kept for RFC 0038's later steps; they
are not built. MatchPart is number 10, which the RFC's table does not
have.

- **The list's order** folds the case of ASCII letters only: a name that
  starts with a letter outside ASCII comes after Z. RFC 0038 asks for the
  language's order (pnut-os
  [issue 169](https://github.com/pnut-labs/pnut-os/issues/169)).
- **A page's cursor** is the last row as it came: its id, favourite mark
  and name. A row deleted since does not lose the place.
- **A deleted contact's calls** show whatever contact holds the number
  now, or none.
- **Calls with a number** keeps that number's calls, matched as Match
  matches. A number with no digit, or a number with `hidden`, is refused
  (`INVALID`).

The errors: `NOT_FOUND`, `CHANGED`, `FULL` (only the 1000 contacts),
`STORE` (the store or the flash failed, or a contact's file is damaged),
`DENIED`, `INVALID` (the request itself). Eight jobs
wait for the store at most, two of them kept for Contacts' own (a call
that ended); a caller's past that is told *Busy*.

## Matching a number

A number matches by a **key**: its digits only, an international prefix
(`+` or `00`) followed by the home country's calling code dropped, then
the last 9 digits. A number of fewer than 9 digits (a short code) matches
only the same digits.

The home country's code is `CONFIG_PNUT_CONTACTS_COUNTRY`, its digits.
It is empty by default and on the T-Deck Max: numbers then match by their
last 9 digits alone, which is enough where numbers have 9 digits or more.
Taking it from the SIM or the network is pnut-os
[issue 120](https://github.com/pnut-labs/pnut-os/issues/120).

**MatchPart** takes what is typed in Dial the same way: the prefix and
the home country's code dropped. From 9 digits it answers as Match does;
with fewer, the digits match **anywhere** in a number's last 9 digits, so
one or two digits match most of the book, in the list's order. No digit,
or only a prefix and part of the home country's code, gives an empty
page. A row's number is the one that holds the digits, the default first;
another number is read from the contact's file on a worker, and left
empty when the file cannot be read. The page's `count` is how many
contacts hold the digits.

!!! warning "Trap: a key read back from an index"
    The matcher turns a short key back into its digits in a buffer of 9.
    A damaged index could carry a key no number gives, and overrun it. Keys
    are now checked as an index is read; one that no number can give makes
    the folder's index be made again from its files.

## LoRa nodes

A node is a mesh and an id:

- **`mesh`** is the id of the provider that speaks the mesh, such as
  `org.pnut.mesh.mc` for MeshCore. It is a string, up to 63 bytes, so a new
  mesh changes nothing here.
- **`id`** is the node's id there, up to 64 bytes. On MeshCore it is the
  node's public key: 64 hexadecimal digits. Put and Match take them in capitals
  or small letters; Get gives small ones. On any other mesh an id is any text,
  kept, compared and given back as it is.

A MeshCore id that is not a whole key is refused (`INVALID`), unless the
contact holds that id already: an older firmware kept any.

**Match compares the mesh and the whole id.** A part of a key is nobody's:
anybody can make a key that starts and ends as another's does.

!!! warning "Trap: a name proves nothing"
    Anybody can give their node a contact's name. So Match takes no name, and
    such a node is nobody's until the owner adds it to a contact.

**The contacts' nodes in the mesh layer.** The layer reads all of them at its
start, and again a second after the topic's `contacts` moved: List with
`nodes` set, then Get for each. So a text from a contact whose node was never
heard can be read, and such a node never makes room for a stranger's
([The nodes kept](mesh.md#the-nodes-kept)). It takes 350 for a mesh at most,
in List's order, favourites first. A contact whose file cannot be read is
tried five times, about half a minute, then left out. Until then none of what
was read is used: after that the nodes of all the others are.

A program that wants to say "Another node uses this name"
([RFC 0039](https://github.com/pnut-labs/design/blob/master/rfcs/0039-mesh.md);
nothing does yet) compares the names itself:

1. At its start, and when the topic's `contacts` moves: List with `nodes` set,
   every page. These are the owner's names for them.
2. Get for each: the ids of its nodes. The names those nodes send, the program
   knows from the packets it hears.
3. A node heard uses a contact's name if Match gives it to nobody, and its name
   is one of these.

**A Match that cannot tell fails.** Memory has only a checksum of each node.
Match finds with it the contacts that may hold the node, one as a rule, and
reads their files for the whole id. A file that cannot be read fails the Match
(`STORE`): "nobody" could be wrong. Do not take a failed Match for a stranger.

### A node's id: `pnut/node.h`

What an id looks like is libpnut's to know, for any program:

| Function | Does |
|---|---|
| `pnut_node_mesh()` | a mesh's name for the owner ("MeshCore"); NULL for one it does not know |
| `pnut_node_id()` | checks an id, and gives the form it is kept in |
| `pnut_node_typed()` | the id in what the owner typed: a key with spaces and new lines, or a MeshCore link (`meshcore://contact/add?...&public_key=...`). It also says how many digits there are so far, of how many |
| `pnut_node_spaced()` | an id whole, in fours, to compare with another phone's |
| `pnut_node_short()` | its start and its end, "C3D4 0123 … 89AB" |
| `pnut_node_brief()` | its first four digits, "C3D4", to stand after a name that a node sent |
| `pnut_node_has_key()` | whether the id is the node's public key, whole: what the owner can compare with the other phone's |
| `pnut_node_link()` | a link for somebody else's phone to add the node from. A name or kind that is not known is left out: pnut-os reads such a link, MeshCore's own app was not tried with one |
| `pnut_node_which()` | which mesh a text typed or pasted is of, and of how many it could be |

```c
#include <stdio.h>

#include <pnut/node.h>

/* The line under a field for a key: whether it holds a whole one yet */

static bool key_line(FAR const char *text, FAR char *line, size_t size)
{
  struct pnut_node_typed_s typed;
  char id[PNUT_NODE_ID_MAX];

  if (pnut_node_typed(PNUT_NODE_MESHCORE, text, id, sizeof(id), &typed) == 0)
    {
      pnut_node_short(PNUT_NODE_MESHCORE, id, line, size);
      return true;
    }

  snprintf(line, size, "%u of %u digits", typed.digits, typed.whole);
  return false;
}
```

- A link's name is not given: whoever sent the link wrote it.
- A short id tells nodes apart on a screen, and proves nothing; four digits
  prove less still. Show the whole one where the owner compares.
- **Whether two names are the same,** capitals and the spaces around them left
  out, `pnut_name_same()` of
  [`pnut/name.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/name.h) says: for a name that a
  stranger sent beside one of the owner's own. It compares letters, not their
  looks: a Cyrillic letter in a Latin name makes another name.
- Never log an id whole.

## Where it keeps them

In `CONFIG_PNUT_CONTACTS_DIR`: `/var/lib/contacts` on the T-Deck Max,
`/tmp/contacts` by default (lost at a restart).

- **A file for each contact**, `NN/xxxxxxxx`: the folder is the id's last
  5 bits (`00` to `31`), the name the id in 8 hex digits. It holds the
  contact as `ContactsContact`, written whole beside the old one
  (`.new`) and renamed over it.
- **An index for each folder**, `NN/index`: a head (the format, 2, and
  the country code its keys were made for), then each contact's id, name,
  names, default number, keys, favourite mark, and a CRC-32 of each node's
  mesh and id. Each record is framed by its length (2 bytes) and a CRC-32.
- **The next id**, in `next`, written before a new contact's file: an id
  is never given again.
- **The calls**, in `calls/`: a file for each month, `YYYYMM` by when the
  call began (UTC), its records appended, a call or a call forgotten,
  framed the same; and their own `calls/next`.

A change reads its folder's index and removes it, writes the contact's
file and renames it, then writes the index again; a change that fails
puts the index back as it was. At start, on a worker, each folder's
index is read; one missing (a change cut short), damaged, of another format,
made for another country code, or with a key no number gives, is made again from
the folder's files. `.new` files a change left are removed; a file that
cannot be read is left and counted, and the count is logged as a
warning. A month's last record cut short is passed over and the file cut
back.

Memory holds every contact's index entry, 156 bytes each, and every call
kept, 56 bytes each: about 280 KB at 5000 calls. List, a number's Match and
Calls answer from it.
Contacts is ready once its first read of the store has ended; requests
wait meanwhile. A store that cannot be read answers every request
`STORE`, and is read again after 30 s, the wait doubling up to 8 minutes;
a call that ends meanwhile is not kept (logged as an error).

!!! info "Why a file for each contact"
    littlefs rewrites a file whole on every change, which is what made
    SQLite slow here (RFC 0038, from Messages' measurements). A change
    rewrites one contact's file, a few hundred bytes, and its folder's
    index. The 32 folders keep each folder small: littlefs finds a file by
    walking its folder.

### Files from before December 2026

A node's mesh was a number in them, one of two.

- **They are read as they are.** A file changes only when its contact does.
- **The indexes had no nodes.** All 32 are made again at the first start after
  the update, from the contacts' files: that start takes longer.
- **Going back to an older firmware** makes the indexes again in its own
  format. It takes a node on any mesh for a MeshCore one, and a contact saved
  there loses its nodes' meshes: they are MeshCore's from then on. MeshCore
  nodes come through both ways.

## The call history

The module `calls-feed` reads Telephony's `call` topic (see
[Telephony](telephony.md)) and gives each call that ended to Contacts,
once, with its number from Telephony's CallInfo:

| The call | Kept as |
|---|---|
| answered, either way | `ANSWERED`, with how long it lasted, in seconds |
| dialled here, never answered (busy, no answer, failed, lost) | `UNANSWERED` |
| rang here, declined here | `DECLINED` |
| rang here, any other end | `MISSED` |

- **The number** is asked of CallInfo while the call is under way, and
  once more as it ends if it is still empty (the modem may tell it late).
  A failed ask is tried again once, a second later; then the call is kept
  without it. A withheld number is kept empty: a hidden number.
- **Telephony started again** counts its calls from 1 again: a call is
  told apart by its id and when it began.
- **A call that ended before the data program started** is not kept: the
  topic keeps its last call, which the program's last run kept. A call
  that ends while the data program is not running is not kept at all.
- **The contact** the number is when the call is kept is kept with it.
  Its name is never kept on flash: a page fills it from that contact now,
  or, with that one gone, from the contact the number is now.
- **90 days** by the device's clock, and only once Time has set the clock
  ([RFC 0028](https://github.com/pnut-labs/design/blob/master/rfcs/0028-time.md)):
  a clock not set drops nothing. Older calls are passed over in every
  page, and their whole months removed: at start, when Time sets the
  clock or steps it, and as a call is kept.
- **5000 calls** at most, as a guard: past them the oldest go, even
  within 90 days.

## The missed-call notification

A missed call is posted for the Phone and Contacts app, by the data
program, once the call is on flash (the owner's choice; RFC 0038). See
[Notifications](notifications.md).

| Field | Is |
|---|---|
| app, channel | `org.pnut.phone`, `missed` (Normal in its manifest) |
| group | `missed-` and the call's id: one notification for each call |
| title | the contact's name; else the number; else "Unknown caller" |
| lead | the name's initials (none for a number) |
| text | "Missed call" |
| time | when it rang |
| main action | `recent`, its data the call's id, 4 bytes, least significant first: Recent opens on that call |

It is not private and not taken back. While Notifications is not reached
the newest four wait, and are posted, the oldest first, once it is. Its
words are translated in the Phone app's catalogue, `org.pnut.phone`.
A post that fails is logged with its status and code.

## The topic

`contacts` carries two counts, `contacts` and `calls`: each moves when
its part changes, and starts again from 1 when Contacts does (once the
store is read). A reader reads again whenever one differs from the last
it saw. The topic names no one and no number: any native program can
read a topic ([RFC 0005](https://github.com/pnut-labs/design/blob/master/rfcs/0005-communication.md)).

## Logging

Contacts, the feed and the missed-call poster log contacts' ids, counts and
results, never a name, a number or a node's id, at any level.

## The shell

`contacts` lists, shows, adds, deletes and matches contacts, and shows
or forgets calls: see [The shell](../getting-started/shell.md#contacts).

A command typed in the developer's shell may do what the system UI may.
On the phone, use made-up contacts in a test image, never the owner's.

## Testing

- `tests/unit/test_contacts_store.c`: keys, names and checks, the list
  and its cursor, Match and `more`, MatchPart and its pages, the 1000,
  an index with a key no number gives (`test_cstore_bad_key`), indexes
  made again (`test_cstore_rebuild`); a node's Match, with a file that cannot
  be read and with more contacts than it reads (`test_cstore_nodes*`), and
  files with a mesh's number (`test_cstore_older`).
- `tests/unit/test_contacts_calls.c`: the history's pages, one number's
  and the hidden ones, the 90 days, the 5000, Forget, a record cut short
  (`test_ccalls_torn`).
- `tests/unit/test_contacts.c`: the service through its interface, across
  a restart; a damaged file (`test_contacts_damage`); who may, by the programs'
  table the system ships (`test_contacts_may`), and with a fake Service states
  (`test_contacts_who`); telling a node that uses a contact's name
  (`test_contacts_mesh`).
- `tests/unit/test_mesh_contacts.c`: the contacts' nodes as the mesh layer reads
  them, against the real Contacts, killed and started again.
- `tests/unit/test_node.c`: ids checked, typed, taken from a link, and written
  for the owner.
- `tests/unit/test_contacts_feed.c`: the mapping of a call to the
  history, the number asked late or never told, Telephony started again.
- `tests/unit/test_contacts_notify.c`: the notification's fields, the
  four that wait, and Contacts wired to it as the data program wires it.

The numbers and names in the tests are made up.
