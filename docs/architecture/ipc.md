# IPC: services, clients, streams

A service is a module's interface, served on a local stream socket at
`<rundir>/<name>` (`/var/run/<name>`); a client connects to it by name
([RFC 0005](https://github.com/pnut-labs/design/blob/master/rfcs/0005-communication.md),
[RFC 0023](https://github.com/pnut-labs/design/blob/master/rfcs/0023-service-library.md)).
Their code is generated from the interface's `.proto`
([Generated code](generated.md)); the [Interfaces](../interfaces/index.md)
pages list every call.

## Messages

A message is a 16-byte header (little-endian: the protocol's version, the
kind, the interface's number, the method's number and version, the
status, a sequence number an answer repeats, the body's length, the app
on the runtime's connections, a stream's credit) and a nanopb body;
**4 KB at most**, header included. An answer carries a status:

| Status | Means |
|---|---|
| `OK` | done |
| `BUSY` | a queue is full: try later |
| `DENIED` | the caller may not |
| `NOTFOUND` | no such interface, method or thing |
| `INVALID` | does not parse, or asks the impossible |
| `UNAVAILABLE` | not ready, or the hardware is absent; also a lost connection |
| `TIMEOUT` | no answer in time (5 s by default) |
| `INTERNAL` | the service failed |
| `ENDED` | a stream is over |

A failed answer may carry a detail, `pnut.Error`: the interface's own error
code, a text for the log, and `wait_s`, in how many seconds asking again may
succeed (0: the service does not know). A service gives the first two with
the generated `_fail()`, and the wait too with `_fail_wait()`.

## Permissions

`option (pnut.permission) = "radio.lora"` on a method names the permission its
caller needs. It shows on the interface's page, but the library does not check
it. The service does: it asks Service states' Who, with the caller's pid and
the permission's name, and refuses a caller without it
([Service states](../subsystems/service-states.md#the-methods)). Radio,
Contacts, Messages and the mesh layer do so, and Motion for `motion.shake`;
its `motion.activity` is named and not checked yet. A program has the
permissions that `etc/pnut/programs` gives it
([The programs' table](../subsystems/service-states.md#the-programs-table)).

A permission that ends in `.*` is a family: `messages.send.*` is
`messages.send.sms`, and one for each other transport. The service puts the
name together.

A service need not write a permission a second time: the generated header has
it as `PNUT_<INTERFACE>_<METHOD>_PERMISSION`
([Generated code](generated.md#naming)).

## Calls in flight

A client has **8 calls in flight** at most (`CONFIG_PNUT_LIB_INFLIGHT`):
one more fails at once (`-EBUSY`). A service takes a connection's request
only when its send buffer has room for the answer beside the room kept
for the answers it owes; one more than 8 waiting is answered busy.

!!! warning "Trap: many calls at once"
    A loop that sends a call per item of a list runs out after 8. Send as
    there is room and go on as answers come back.

!!! warning "Trap: a call without an answer keeps its place"
    A call that timed out still counts among the 8 that a service takes on a
    connection, and a stream whose opening timed out among the client's own 8,
    until the late answer comes or the connection ends. Past them every call
    is refused as busy, with no `pnut.Error`. Where a service has gone silent,
    close the connection and make another.

!!! warning "Trap: every call needs its answer handler"
    A call made with no handler is refused (`-EINVAL`), even when its
    answer does not matter.

## Connections

A client reconnects by itself when the connection is lost, waiting
100 ms at first and up to 5 s, and tells its state handler each time.
A service accepts 2 connections from one program at most (known by its
pid), so one program cannot take every connection; one more is closed as
soon as it is accepted, and its client tries again later. A service may
allow more with `pnut_service_percaller()`, set before it accepts a
connection. Settings allows 4 (`PNUT_SETTINGS_PERCALLER`): the system UI
holds three at once while a settings screen is open (its log levels' link,
the [call screen](../system-ui/calls.md)'s watch of the call volume and
the screen's own watch), and one more lets a client reconnect before
Settings has seen its old connection close.

A service is told that a caller's connection went only through a stream.
A module that gives a caller something for as long as its connection
lasts, without a stream, asks `pnut_endpoint_open()` from time to time
with the endpoint the request came from: Audio does so for a call's
[Route](../subsystems/audio.md#calls-route).

## Streams and credit

A call may answer with a **stream** of items (Wi-Fi's scan, an app's
events, Radio's packets). The client gives **credit**, items it can take;
the service sends no more than that, and the stream ends with `ENDED` or
another status.

A client may give a stream up before the service has answered: by a cancel,
or because the opening timed out. libpnut then waits for the late answer and
ends the stream at the service too. Until that answer comes, the stream
takes one of the client's calls in flight. A service with one caller at a
time, as Radio is, refuses a new stream meanwhile, the same program's too: ask
again after the error's `wait_s`.

## Events

A service may send an event on a connection without a call; it needs room
beside every answer owed.
