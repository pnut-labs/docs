# Network and Wi-Fi

The network program runs Wi-Fi and Network. Native programs fetch from
the internet with libpnut: with its
[fetch helper](../architecture/fetch.md), or with the
[HTTP client](#http-client) under it, on threads of their own.

## Wi-Fi and Network

**Wi-Fi** ([RFC 0031](https://github.com/pnut-labs/design/blob/master/rfcs/0031-wifi.md)): the radio up and down with
`wifi.enabled`; a scan; a join and an address by DHCP; the link's state on
the `wifi` topic. Up to 16 known networks, last used first, kept in Wi-Fi's
settings with their passphrases as secrets, joined on their own while
Wi-Fi is on (the one joined last if in reach, else the strongest; one
whose joins fail tried less and less often, up to every 8 minutes).

**Network** ([RFC 0015](https://github.com/pnut-labs/design/blob/master/rfcs/0015-network.md)): the link in use — Wi-Fi
when joined with an address and a router, else mobile data — on the
`network` topic, with whether it costs money; NuttX's default route and
name server follow it; adb's port is reachable from Wi-Fi only.

Interfaces: [Wi-Fi](../interfaces/wifi.md),
[Network](../interfaces/network.md). Code: `src/network/`.

!!! info "2.4 GHz only"
    The ESP32-S3's Wi-Fi is 2.4 GHz: a phone's hotspot must offer it.

!!! warning "Trap: passphrases"
    A passphrase is only ever in the request and the sealed secret: never
    in a file, a commit, a log or a test script. A test joins a network
    already known, or the owner types it at the shell.

## HTTP client

`pnut/http.h` is a client of plain HTTP in libpnut:
[`src/lib/http.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/http.c),
its calls described in
[`src/lib/include/pnut/http.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/http.h).
It is a library that a native program links, not a service: it has no
interface, and it is not the HTTP that RFC 0015 has Network carry for
apps.

To download a reply or a file, use the
[fetch helper](../architecture/fetch.md) on top of it, which runs it on a
worker, with a deadline and a size. Use the client itself for a stream, a
local address, or several requests in one job.

- **One GET at a time, blocking.** Each call blocks for its timeouts at
  most, so it runs on a worker thread or a thread of its own, never on an
  event loop ([The event loop](../architecture/loop.md)).
- **http:// only.** An https:// URL is refused with `-EPROTONOSUPPORT`:
  the device has no TLS yet.
- **The answer:** the status line of HTTP/1.0, HTTP/1.1 or SHOUTcast's
  `ICY 200 OK`. The headers kept are `Content-Type`, `Content-Length`,
  `Transfer-Encoding`, `Location`, `icy-br` and `icy-name`.
- **The body** is read as it comes (`pnut_http_read()`): by its length,
  chunked, or until the server closes. A body cut short is `-EIO`; one
  with neither a length nor chunks cannot be told from a whole one.
  Answers with a status below 200, 204 or 304 have no body.
- **What it sends:** `GET`, the path with bytes no URL may hold (a space,
  a control character, anything past ASCII) escaped and the fragment left
  off; `Host`; the `User-Agent` and the
  [headers](#the-callers-hosts-and-headers) its caller gives;
  `Accept: */*`; `Connection: close`. Nothing else about the device or its
  owner.
- **It logs nothing.** Its caller has the URLs, and logs them at debug if
  it wants them.

A URL is `http://host[:port][/path]`: a name, an IPv4 address, or an IPv6
address in brackets; port 80 unless given. A URL with a user in it
(`user@host`) is refused.

The caller allocates the client (`struct pnut_http_s`, about 3.5 KB: on the
heap), and keeps it from `pnut_http_init()` to `pnut_http_deinit()`.
After `pnut_http_get()` the client holds the last answer: its status,
type, length, ICY name and bitrate, the URL answered after redirects, and
how many redirects led there.

### Words in a URL

`pnut_http_escape()` writes words for a URL's query: every byte but letters,
digits and `-._~` as `%XX`, those of letters past ASCII too.

```c
  n = snprintf(url, sizeof(url), "http://api.example.com/v1/search?name=");
  ret = pnut_http_escape(url + n, sizeof(url) - n, "bread & butter");
```

gives `...?name=bread%20%26%20butter`. It returns the bytes written, or
`-ENAMETOOLONG` when they do not fit. Three bytes for each of the words' and
one more always do.

!!! warning "Trap: the client does not escape these"
    `pnut_http_get()` escapes only what no URL may hold. A `&`, `+`, `%` or
    `#` typed by the owner means something in a URL: `&` starts another
    parameter, and all from `#` on is left off. Escape the words, never the
    whole URL.

### Public addresses only

The client connects only to public addresses: ones a server on the
internet can have. Each address the name lookup gives is checked before
a socket is made for it, and the address checked is the one connected to,
so a second lookup cannot give another. A host with no address left is
refused with `-EACCES`, and nothing is sent to it.

A caller that sets `local` (a field, set after `pnut_http_init()`) may
give a URL at a local address too.

| Family | Not public |
|---|---|
| IPv4 | `0/8`, `10/8`, `100.64/10` (an operator's NAT, refused on mobile data too), `127/8`, `169.254/16`, `172.16/12`, `192.0.0/24`, `192.168/16`, `198.18/15`, `224/4`, `240/4` (the broadcast with it) |
| IPv6, carrying IPv4 | judged as the IPv4 address it carries: mapped (`::ffff:0:0/96`), translated (`::ffff:0:0:0/96`) and NAT64's (`64:ff9b::/96`) in their last 4 bytes; 6to4 (`2002::/16`) in bytes 2 to 5 |
| IPv6, other | public only in `2000::/3` (global unicast), and there not Teredo (`2001::/32`) nor documentation (`2001:db8::/32`) |

Any other address family is not public. The test is
`pnut_http_public()`, which any caller may use too. The T-Deck Max's
configuration has no IPv6
(`CONFIG_NET_IPv6`, off by default in NuttX): the IPv6 rules are there
for when it has.

!!! info "Why public only"
    A radio station's URL comes from a directory that anyone can add to.
    That URL, or a redirect from it, could name the owner's router or the
    phone itself, and the phone would send it a request from inside the
    owner's network. A URL the owner types may be local; one from the
    network may not.

### The caller's hosts and headers

Both are fields, set after `pnut_http_init()`; what they point to stays the
caller's.

- **`hosts`, `nhosts`:** the only hosts it may reach, the URL's and each
  redirect's. Any other is refused with `-EPERM`, before its name is
  looked up. `NULL` is every host. The test is
  `pnut_http_host_allowed()`: a domain covers itself and the names under
  it, whatever the case; `any` covers every host; an address covers only
  itself, written the same.
- **`headers`:** lines added to the request, each ended by CR LF, sent as
  they are: the caller checks them. They go only to the host and port of
  the URL the caller gave. A redirect to another host or port is followed
  without them, and so is every one after it, one back to the first
  included.

### Redirects

- Up to 3 (`PNUT_HTTP_REDIRECTS`) are followed, of the statuses 301, 302,
  303, 307 and 308; one more is `-ELOOP`.
- The `Location` may be absolute (`http://`), start with `//`, start from
  the root (`/`), or be relative to the path's directory. One to https://
  is `-EPROTONOSUPPORT`; one too long, `-ENAMETOOLONG`.
- Each redirect is a new connection, its host's addresses checked as the
  URL's were.
- **A redirect leads to a local address only from a local server.**
  `local` allows a local address for the caller's own URL. After that, a
  local address is allowed only when the server that sent the redirect
  was itself at a local address.

| From | To | The redirect is |
|---|---|---|
| a local server | a local address | followed (with `local` set) |
| a public server | a public address | followed |
| a public server | a local address | refused, `-EACCES`, with no connection made |
| a public server reached by a local one's redirect | a local address | refused, `-EACCES` |

### Limits

| What | At most |
|---|---|
| A URL, with its NUL | 768 bytes (`PNUT_HTTP_URL_MAX`) |
| The request as it is sent, its headers and escapes with it | under 1 KB: longer is `-ENAMETOOLONG`, before the network is used |
| A host's name, with its NUL | 128 bytes |
| The status line and the headers, together | 16 KB (`PNUT_HTTP_HEADERS`): more is `-EPROTO` |
| `Content-Type`, `icy-name` | 64 bytes with the NUL, cut at a whole UTF-8 character, control characters made spaces |
| `icy-br` | 0 to 100000 kbps; any other value is taken as none (0) |
| A chunk's size line | 1 KB |
| The lines after the last chunk, together | 16 KB, read and dropped: more is `-EPROTO` |
| Bytes read ahead | 1 KB |

### Timeouts and cancel

The caller gives two timeouts to `pnut_http_init()`:

- `connect_ms`, for each of the host's addresses in turn;
- `read_ms`, for each wait for the server to take or give a byte.

`pnut_http_deadline()` sets an end to it all, so many milliseconds from
now: every wait then ends by it, whatever the two timeouts say, and one
that would start after it is `-ETIMEDOUT`. It holds until another is set;
0 is none.

The name lookup has none of these: `getaddrinfo()` gives up after NuttX's
own timeouts, and no cancel interrupts it. The deadline is checked once it
returns.

`pnut_http_cancel()` may be called from any thread between
`pnut_http_init()` and `pnut_http_deinit()`. A wait for a connection or a
byte returns `-ECANCELED` at once, and so does every later call on that
client, until `pnut_http_deinit()`.

!!! warning "Trap: closing a socket wakes no one"
    On NuttX, closing a socket that another thread is waiting on does not
    wake that thread: files are counted, and stay open while a call uses
    them. So the client has an eventfd, which `pnut_http_cancel()` writes
    and every wait polls together with the socket.

### Errors

`pnut_http_get()` returns 0 with an answer, whatever its status;
otherwise:

| Error | When |
|---|---|
| `-EPROTONOSUPPORT` | the URL, or a redirect, is https:// |
| `-EINVAL` | not an http:// URL |
| `-ENAMETOOLONG` | a URL, its host or the request too long |
| `-ENXIO` | the host's name has no address |
| `-EACCES` | the host has no address the client may connect to: none public, and `local` not set or the host a public server's redirect. Nothing was sent |
| `-EPERM` | the URL's host, or a redirect's, is not one of `hosts`. It was not looked up |
| `-ETIMEDOUT` | no connection, or no byte, in time, or the deadline passed |
| `-ECANCELED` | `pnut_http_cancel()` was called |
| `-EPROTO` | the answer is not HTTP, or its headers are too long |
| `-EIO` | the connection ended before the headers did |
| `-ELOOP` | more than 3 redirects |

Or the socket's own error, such as `-ECONNREFUSED` or `-ENETUNREACH`.

### Who uses it

- **The fetch helper**, for any program:
  [Fetching over HTTP](../architecture/fetch.md). The
  [Weather](../apps/weather.md) app fetches through it.
- **The [Radio](../apps/radio.md) app's library**,
  [`src/apps/netradio`](https://github.com/pnut-labs/pnut-os/tree/master/src/apps/netradio)
  (`CONFIG_PNUT_APP_NETRADIO`, on for the T-Deck Max). Its client of the
  Radio Browser directory, `netradio_dir.c`, keeps the default, public
  addresses only: even the names of the directory's servers come from the
  network. It asks one server from the
  directory's own list (`NETRADIO_LOOKUP`), or a fixed one
  (`NETRADIO_FALLBACK`) when the list cannot be had. It sends the
  User-Agent `pnut-radio/0.1` and nothing about the owner, and waits 10 s
  to connect and 15 s for each byte. A list holds 50 stations at most:
  the most voted, or those whose name has the words searched for, asked
  for MP3 over http:// (`codec=MP3`, `is_https=false`, `bitrateMax=128`,
  `hidebroken=true`). The answer is read as it comes, never held whole.
- **`radiobench`**, the shell's command for the Radio app's network and
  decoder ([The shell](../getting-started/shell.md#radiobench)).
  A station from the directory is played at public addresses only; a URL
  typed after `play` may be local too. The stream waits 10 s to connect
  and 10 s for each byte.

### Tests

- `tests/unit/test_http.c`, against servers of the test's own on
  127.0.0.1 (`fake_server.c`, with `local` set): a length, chunked bodies,
  redirects absolute and relative, too many, one to https, 404, ICY, not
  HTTP, headers too long, URLs, a refused connection, timeouts, cancel
  while reading and while waiting for the headers, a deadline; the
  caller's hosts, and its headers over redirects; local addresses
  refused, the redirect rule, each address of a name checked in turn, and
  the public test over each range's edges.
- `tests/unit/test_fetch.c`: the fetch helper on a real loop, against the
  same server.
- `tests/unit/test_netradio_dir.c`: the directory's answers, made up,
  read whole, in pieces and cut short; its requests, to a server of the
  test's own on 127.0.0.1 with `local` set; and, with the client as
  made, that server refused.
