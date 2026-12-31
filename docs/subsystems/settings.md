# Settings

Settings, in the system program, keeps every program's settings by owner
and key, checks who calls, writes them to flash, and seals secrets
([RFC 0025](https://github.com/pnut-labs/design/blob/master/rfcs/0025-settings.md)). How programs declare and read them is
in [Topics and settings](../architecture/topics-settings.md).

- `settings list <owner>`, `get <owner> <key>`, `set <owner> <key>
  <value>`, `reset <owner> [<key>]` from the shell, which may do what the
  system UI may (RFC 0012).
- An owner's file is loaded on a worker, so a large owner does not hold
  the system program's loop.
- One program may hold 4 connections to Settings
  (`PNUT_SETTINGS_PERCALLER`), where other services allow 2: the system
  UI holds three while a settings screen is open
  ([Connections](../architecture/ipc.md#connections)).
- **A change is answered at once,** and is on flash a second or so later. **One
  kind is not:** a secret that seals a file (`keep_on_reset`) is answered only
  once it is on flash ([below](#a-secret-that-seals-a-file)).
- Settings takes 20 connections (`CONFIG_PNUT_SETTINGS_CONNS`), one for each
  program at least. One more is closed as it comes.

Interface: [Settings](../interfaces/settings.md). Code:
`src/system/settings.c`, `settings_store.c`.

## A secret that seals a file

A program with many keys keeps them in a file of its own, sealed under one
secret that Settings has
([Keys in a sealed file](../architecture/crypto.md#keys-in-a-sealed-file)). A
power cut between the two writes must not leave a file whose secret is gone.
So `SetSecret` of a secret with `keep_on_reset`:

| Answer | Means | Do |
|---|---|---|
| OK, after a second or more | it is on flash | now seal the file with it |
| *Internal*, "*owner*/*key*: not written" | it is not | seal nothing with it; set it again later |
| none in time (5 s by default), or the connection went | not known | set **the same** secret again: it is answered the same way, at once if it is on flash |

- **Another setting of the same owner** that is not written yet, or whose write
  failed, does not hold the answer back.
- **After an error** Settings still has the value in memory and tries the write
  again, but nobody is told of that.
- **`GetSecret` may give a secret that is not on flash yet.** A program that
  finds a secret but no file sets that secret again before its first save.

!!! warning "Trap: a setting set before its owner registered"
    A program registers its owner's schema as it starts; until then its
    keys do not exist, and a set is refused. Set defaults through the
    target's `defaults.toml` instead.
