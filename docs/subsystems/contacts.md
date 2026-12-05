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
| The shell | `contacts` ([`src/commands/contacts.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/commands/contacts.c)) |

## Who may

Service states' Who names each caller (see [Service states](service-states.md)).

| Caller | May |
|---|---|
| The system UI, the Phone and Contacts app (`org.pnut.phone`), the developer's shell | everything |
| Messages (`org.pnut.messages`) | read: List, Get, Match, MatchPart, Calls |
| Any other program | nothing: *Denied* (`DENIED`) |

A caller Service states cannot tell now is told *Unavailable*. Four
callers may wait for Who at once; a fifth is told *Busy*.

## What a contact holds

- **Names:** first, last and Show as (vCard's NICKNAME, what lists show),
  64 bytes each.
- **Numbers:** up to 8, each kept as typed (32 characters), with its kind
  (mobile, home, work, other), and which one is the default, the one
  called.
- **Email addresses:** up to 4, 128 bytes each, with a kind.
- **LoRa nodes:** up to 4, each its mesh (MeshCore or Meshtastic) and its
  id there.
- **Favourite:** first in the list.
- **Contacts' own fields:** the id, a vCard UID (a random UUID, made with
  the contact) and a revision (the last change, in ms since 1970 by the
  device's clock, each one later than the last).

A contact must hold something, a digit in each of its numbers, and its
default number among them; else Put is refused (`INVALID`). Contacts keeps
**1000** at most; past them Put is refused (`FULL`).

The name a list shows is Show as; else the first and last names; else the
default number, the first email address or the first node.

## The methods

| Method | Does |
|---|---|
| List | contacts, 16 a page: favourites first, then by name, then by id |
| Get | one contact, whole |
| Put | a new contact (id 0), answered with its id and revision; or one replaced, refused (`CHANGED`) unless the revision it carries is still the one kept. Answered once it is on flash. |
| Delete | a contact; its calls stay in the history |
| Match | a number to a contact: the first by name of those that hold it, and `more` when others hold it too |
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
`STORE` (the store or the flash failed), `DENIED`, `INVALID`. Eight jobs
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

## Where it keeps them

In `CONFIG_PNUT_CONTACTS_DIR`: `/var/lib/contacts` on the T-Deck Max,
`/tmp/contacts` by default (lost at a restart).

- **A file for each contact**, `NN/xxxxxxxx`: the folder is the id's last
  5 bits (`00` to `31`), the name the id in 8 hex digits. It holds the
  contact as `ContactsContact`, written whole beside the old one
  (`.new`) and renamed over it.
- **An index for each folder**, `NN/index`: a head (the format, 1, and
  the country code its keys were made for), then each contact's id, name,
  names, default number, keys and favourite mark. Each record is framed
  by its length (2 bytes) and a CRC-32.
- **The next id**, in `next`, written before a new contact's file: an id
  is never given again.
- **The calls**, in `calls/`: a file for each month, `YYYYMM` by when the
  call began (UTC), its records appended, a call or a call forgotten,
  framed the same; and their own `calls/next`.

A change reads its folder's index and removes it, writes the contact's
file and renames it, then writes the index again; a change that fails
puts the index back as it was. At start, on a worker, each folder's
index is read; one missing (a change cut short), damaged, made for
another country code, or with a key no number gives, is made again from
the folder's files. `.new` files a change left are removed; a file that
cannot be read is left and counted, and the count is logged as a
warning. A month's last record cut short is passed over and the file cut
back.

Memory holds every contact's index entry and every call kept, 56 bytes
each: about 280 KB at 5000 calls. List, Match and Calls answer from it.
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

Contacts, the feed and the missed-call poster log ids, counts and
results, never a name or a number, at any level.

## The shell

`contacts` lists, shows, adds, deletes and matches contacts, and shows
or forgets calls: see [The shell](../getting-started/shell.md#contacts).

A command typed in the developer's shell may do what the system UI may.
On the phone, use made-up contacts in a test image, never the owner's.

## Testing

- `tests/unit/test_contacts_store.c`: keys, names and checks, the list
  and its cursor, Match and `more`, MatchPart and its pages, the 1000,
  an index with a key no number gives (`test_cstore_bad_key`), indexes
  made again (`test_cstore_rebuild`).
- `tests/unit/test_contacts_calls.c`: the history's pages, one number's
  and the hidden ones, the 90 days, the 5000, Forget, a record cut short
  (`test_ccalls_torn`).
- `tests/unit/test_contacts.c`: the service through its interface, across
  a restart; who may, with a fake Service states (`test_contacts_who`).
- `tests/unit/test_contacts_feed.c`: the mapping of a call to the
  history, the number asked late or never told, Telephony started again.
- `tests/unit/test_contacts_notify.c`: the notification's fields, the
  four that wait, and Contacts wired to it as the data program wires it.

The numbers and names in the tests are made up.
