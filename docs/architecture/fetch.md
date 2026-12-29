# Fetching over HTTP

`pnut/fetch.h`, the fetch helper, downloads one URL for an app or a
service: into memory or into a file, by a deadline, up to a size, from
the hosts the app names. It works on one of the loop's workers and
answers on the loop, once. A file already there is replaced only by a
whole download, which the app may check first.

It speaks plain HTTP only, and an `https://` URL is refused: apps have no
TLS. So everyone on the way can read and change what is sent and what
comes back.

| Part | Code |
|---|---|
| The interface, with every rule | [`src/lib/include/pnut/fetch.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/fetch.h) |
| The helper | [`src/lib/fetch.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/fetch.c) |
| The HTTP client under it | [`pnut/http.h`](../subsystems/network.md#http-client) |
| The file written beside the old one, for any program's own files | [`src/lib/include/pnut/file.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/file.h) |
| An app that fetches with it | [Weather](../apps/weather.md): [`weather_fetch.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_fetch.c) |

The design is [RFC 0023](https://github.com/pnut-labs/design/blob/master/rfcs/0023-service-library.md),
the service library.

## When to use it

| You want | Use |
|---|---|
| A short reply, whole | a fetch into memory |
| A few values out of a long reply | a fetch in pieces, read by the [JSON reader](json.md) as it comes |
| A file kept for later | a fetch into a file, its pieces checked on the way |
| A stream with no end, or a server on the local network | the [HTTP client](../subsystems/network.md#http-client), on a thread of your own |
| Several requests in one job, each chosen by the last one's reply | the HTTP client, in a job: [Radio's directory](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_dir.c) asks for the servers, then one of them for its stations |
| To send a body (POST), or https | neither has it |

## The smallest one

A whole program: it fetches a short reply into memory, prints it and
ends.

```c
#include <stdio.h>
#include <stdlib.h>

#include <pnut/fetch.h>
#include <pnut/loop.h>

static const char *const g_hosts[] =
{
  "example.com"                   /* As in the app's manifest */
};

/* On the loop, once */

static void tides_done(FAR struct pnut_loop_s *loop,
                       FAR const struct pnut_fetch_answer_s *answer,
                       FAR void *arg)
{
  if (answer->ret < 0)
    {
      fprintf(stderr, "No tides: %d, status %d\n", answer->ret,
              answer->status);
    }
  else
    {
      printf("%s\n", (FAR const char *)answer->body);
    }

  pnut_loop_stop(loop, answer->ret);
}

int main(int argc, FAR char *argv[])
{
  struct pnut_fetch_request_s req =
  {
    .method      = PNUT_FETCH_GET,
    .url         = "http://api.example.com/v1/tides?days=1",
    .agent       = "tides/1.0",
    .hosts       = g_hosts,
    .nhosts      = 1,
    .allowed     = true,          /* In an app: the owner's answer, below */
    .deadline_ms = 8000,
    .max_size    = 2048
  };

  struct pnut_loop_config_s config;
  FAR struct pnut_loop_s *loop;
  int ret;

  pnut_loop_defaults(&config);
  config.name      = "org.example.tides";
  config.workers   = 1;
  config.stacksize = PNUT_FETCH_STACK;

  ret = pnut_loop_create(&config, &loop);
  if (ret < 0)
    {
      return EXIT_FAILURE;
    }

  ret = pnut_fetch_start(loop, &req, tides_done, NULL, NULL);
  if (ret == OK)
    {
      ret = pnut_loop_run(loop);
    }

  pnut_loop_destroy(loop);
  return ret < 0 ? EXIT_FAILURE : EXIT_SUCCESS;
}
```

- **The request is copied:** nothing in it need outlive
  `pnut_fetch_start()`.
- **The deadline and the size have no defaults.** The deadline is the
  whole fetch's: the time in the queue, the name's lookup, the redirects
  and the file's flush are all in it.
- **The answer** is there for the callback's time only. Copy what you
  keep. A body in memory has a NUL after it.
- **It tries once.** Trying again is the app's to decide.
- **What the owner typed** goes into the URL through
  [`pnut_http_escape()`](../subsystems/network.md#words-in-a-url).

!!! warning "Trap: a worker's default stack is too small"
    A worker has 4096 bytes unless the program asks for more, and a fetch
    needs `PNUT_FETCH_STACK`, 8192. On a loop with less,
    `pnut_fetch_start()` returns `-EINVAL`.

### The hosts

The URL's host, and each redirect's, must be one of `hosts`, or the fetch
fails with `-EPERM` before the name is looked up. A domain covers the
names under it: `example.com` covers `api.example.com`, not
`badexample.com`. `any` covers every host. No hosts, no fetch.

Whatever the hosts, only public addresses are connected to, never a
server on the owner's network
([why](../subsystems/network.md#public-addresses-only)).

An app names the same hosts in its manifest, with its reasons
([Permissions](../apps/permissions.md#the-manifest)):

```toml
[internet]
reasons = ["fetching the tide times"]
hosts = ["example.com"]
```

Each host is a domain in lower case, of two labels at least; or the list
is `["any"]`, and nothing else in it. The build refuses any other host, and
a table without its reasons. Nothing compares the manifest's list with the
request's: keep them the same.

### The owner's yes

An app may use the internet only once the owner has allowed it, on the
system UI's own sheet. It asks before its first request
([Permissions](../apps/permissions.md#asking)), and gives the answer in
`allowed`: always `appperm_allowed()`'s, never a constant. Until it is
true, `pnut_fetch_start()` returns `-EACCES`, before it looks at the URL or
the hosts. A program that is no app has nobody to ask, and sets it itself.

### Where the body goes

| `path` | `piece` | The body |
|---|---|---|
| `NULL` | `NULL` | into memory, given to the callback as `answer->body` |
| `NULL` | a handler | to the handler in pieces, and not kept |
| a file | `NULL` | into the file, whatever it holds |
| a file | a handler | each piece to the handler, then into the file |

## Into a file, checked first

This part of an app keeps a file of tide heights, such as
`{"heights": [3.4, 0.62]}`, and reads it with the [JSON reader](json.md)
as it comes. It replaces the file only with a reply it could read.
`g_hosts` is the one above, and `TIDES_MAX` is 8.

```c
struct tides_s
{
  FAR const char *path;           /* The file kept */
  bool allowed;                   /* appperm_allowed(), set before each
                                   * refresh */
  FAR struct pnut_fetch_s *fetch; /* Under way, or NULL */
  int32_t cm[TIDES_MAX];          /* The last good answer's */
  int count;

  struct pnut_json_s json;        /* The worker's until the answer */
  int32_t read[TIDES_MAX];
  int nread;
};
```

The reader's callback takes the values, and the piece handler feeds the
reader. The handler is called for each piece, of up to 512 bytes, and
once more with none when the body has ended whole:

```c
static int tides_json(FAR void *arg, FAR const struct pnut_json_s *json,
                      enum pnut_json_event_e event)
{
  FAR struct tides_s *t = arg;

  if (event != PNUT_JSON_VALUE || !pnut_json_match(json, "heights/#"))
    {
      return OK;
    }

  if (t->nread == TIDES_MAX ||
      pnut_json_fixed(json, 2, &t->read[t->nread]) < 0)
    {
      return -EPROTO;
    }

  t->nread++;
  return OK;
}

void tides_begin(FAR struct tides_s *t)
{
  t->nread = 0;
  pnut_json_init(&t->json, tides_json, t);
}

/* On the worker: each piece, then once more with none at the end */

int tides_piece(FAR const uint8_t *data, size_t len, FAR void *arg)
{
  FAR struct tides_s *t = arg;
  int ret;

  if (len > 0)
    {
      ret = pnut_json_feed(&t->json, (FAR const char *)data, len);
      return ret < 0 ? ret : OK;
    }

  ret = pnut_json_finish(&t->json);
  return ret == OK && t->nread == 0 ? -EPROTO : ret;
}
```

The fetch, its answer, and the end of the app:

```c
/* On the loop: OK only once the file has been replaced */

static void tides_done(FAR struct pnut_loop_s *loop,
                       FAR const struct pnut_fetch_answer_s *answer,
                       FAR void *arg)
{
  FAR struct tides_s *t = arg;

  t->fetch = NULL;                /* Gone once this returns */
  if (answer->ret == OK)
    {
      memcpy(t->cm, t->read, sizeof(t->cm));
      t->count = t->nread;
    }
}

int tides_refresh(FAR struct tides_s *t, FAR struct pnut_loop_s *loop)
{
  struct pnut_fetch_request_s req =
  {
    .method      = PNUT_FETCH_GET,
    .url         = "http://api.example.com/v1/tides?days=1",
    .agent       = "tides/1.0",
    .hosts       = g_hosts,
    .nhosts      = 1,
    .allowed     = t->allowed,
    .deadline_ms = 8000,
    .max_size    = 16384,
    .path        = t->path,
    .piece       = tides_piece
  };

  if (t->fetch != NULL)
    {
      return -EBUSY;              /* It has the reader */
    }

  tides_begin(t);
  return pnut_fetch_start(loop, &req, tides_done, t, &t->fetch);
}

void tides_stop(FAR struct tides_s *t)
{
  if (t->fetch != NULL)
    {
      pnut_fetch_cancel(t->fetch);
      t->fetch = NULL;
    }
}
```

The path is one under the app's own folder, `/var/lib/apps/<id>/data/`
([Storage layout](storage.md)). The body goes into `<path>.new` beside
the old file, the folders above it made as needed; it is flushed, then
renamed over the old one. A fetch that fails removes it, and the old file
stays as it was.

NuttX's `rename()` removes the old file first. A power cut just then leaves
the new one at `<path>.new` alone. So an app that finds no file at the path
at its start looks there, checks what it finds as it checks a reply (the
first write of all, cut short, leaves half a file there), and renames it
([Traps](../traps.md)).

What an app shows of a file kept so, its age and what is wrong with it, is on
[Weather's page](../apps/weather.md#the-last-answer-and-its-age). Weather
keeps a record of its own of 1 KB in place of the reply: its fetch is in
pieces, and a second job writes the file.

### The piece handler's rules

- **It runs on the worker.** It touches only memory that nothing else
  does until the answer (`json`, `read` and `nread` above), and calls
  none of the loop's or the helper's functions.
- **It returns at once.** The loop waits for a call under way when it
  cancels the fetch or answers at the deadline.
- **Zero goes on;** a negated errno value ends the fetch and is its
  answer. A piece refused is not written.
- **A piece may be one byte long,** the first one too.
- **Refuse early what cannot be yours,** and at the last call what is not
  all there.
- **Its last call is not success.** The flush may still fail, or end past
  the deadline. Only the callback's zero says the file is new.

!!! info "Why the app checks, not the helper"
    A Wi-Fi network that wants a login answers any plain HTTP request
    with its own page and status 200. A reply without a length that was
    cut short looks whole. Only the app knows what its content is.

## What counts as a failure

`answer->ret` is zero only for a 2xx status with its whole body. The
helper itself refuses:

- **an empty body**, a 204's among them;
- **a body cut short**: fewer bytes than its `Content-Length`, or chunks
  without the last one;
- **a body over `max_size`**: by its length before any of it is read, or
  when one byte more comes;
- **any status other than 2xx.** Its body is neither kept nor written,
  and `answer->status` has the number.

It cannot tell one case: a body with neither a length nor chunks ends
where the server closes, and one cut there is answered as whole. The
piece handler's last call is where to catch it.

### Errors

From `pnut_fetch_start()`; the callback is then never called:

| Error | When |
|---|---|
| `-EACCES` | `allowed` is not set: the owner was not asked yet, or said no |
| `-EINVAL` | the request is not valid, below; or the worker's stack is too small |
| `-EPROTONOSUPPORT` | the URL is https:// |
| `-ENAMETOOLONG` | the URL or its host, or the path, too long |
| `-EPERM` | the URL's host is not one of `hosts` |
| `-EBUSY` | the loop's jobs or timers are all taken |
| `-ENOSYS` | the loop has no worker |
| `-ENOMEM` | no memory for the fetch |
| `eventfd()`'s | such as `-EMFILE`: too many files open |

A request is not valid with no URL or one that is not http://, a method
other than GET, no deadline or no size, a `path` that ends in `/`, a
[header](#headers) that is refused, or `hosts`, an `agent` or `headers`
over the [limits](#limits).

To the callback, in `answer->ret`:

| Error | When |
|---|---|
| `-ETIMEDOUT` | the deadline passed |
| `-EBADMSG` | a status other than 2xx: see `answer->status` |
| `-ENODATA` | a 2xx status with an empty body |
| `-EIO` | the body cut short, or the connection ended before the headers did |
| `-EFBIG` | the body is over `max_size` |
| `-EPERM` | a redirect to a host not in `hosts`; nothing was sent there |
| `-EPROTONOSUPPORT` | a redirect to https:// |
| `-EINVAL` | a redirect to a URL that is not http:// |
| `-ENXIO` | the name's lookup gave no address |
| `-EACCES` | the host, or a redirect's, has no public address |
| `-ELOOP` | more than 3 redirects |
| `-EPROTO` | the reply is not HTTP, its headers are over 16 KB, or its chunks are wrong |
| `-ENAMETOOLONG` | the request is over 1 KB ([Limits](#limits)), or a redirect's URL too long |
| `-ENOMEM` | no memory for the body |
| the socket's, the file's | `-ECONNREFUSED`, `-ENETUNREACH`, `-ENOSPC` and others |
| the piece handler's | what it returned |

## The deadline and a cancel

At the deadline the callback is called at once with `-ETIMEDOUT`; the
helper does not wait for the worker, but for a call of the piece handler
under way. The worker stops at its next step:
it connects to nothing more, reads no more and replaces no file.

`pnut_fetch_cancel()` does the same, and the callback is not called. Two
rules go with it:

- **The fetch is yours until its callback returns or you cancel it,**
  never after: set your pointer to `NULL` in both places, as above.
- **A cancel as the body ends may come too late** to keep the old file.

Cancel in the module's `stop` handler. `pnut_loop_destroy()` waits for the
worker, and until it returns the piece handler of a fetch not cancelled
may still be called: what `arg` points to must still be there.

!!! warning "Trap: a name's lookup cannot be stopped"
    The fetch is answered on time, but a lookup under way goes on until
    NuttX gives up: by its defaults after three tries, of 5, 10 and 20 s
    (not measured on the phone). Until then it holds the worker. With one
    worker, the program's other jobs wait behind it, its file writes and
    its next fetches among them.

## Headers

`headers` adds lines to the request, each `"Name: value"`, an API's key
say. They go only to the URL's own host and port. A redirect to another,
one of `hosts` too, is followed without them, and so is every one after
it: a key is not another server's to read. `User-Agent` goes to all.

Those that the client sets, or that change how the body comes, are
refused: `Host`, `User-Agent` (use `agent`), `Connection`,
`Content-Length`, `Transfer-Encoding`, `TE`, `Accept-Encoding` and
`Upgrade`.

**A key is no secret here:** over plain HTTP, everyone on the way can read
it. Send only one that may be lost.

The URL can carry a position or a search's words. The helper logs
nothing; an app that logs its URLs does so at debug only
([Logging](logging.md)).

## Limits

| What | At most |
|---|---|
| The URL | 767 bytes |
| `hosts` | 8, of 63 bytes each, as in a manifest |
| `agent` | 63 bytes |
| `headers`, with a CR LF after each | 255 bytes in all |
| The request as it is sent: the path, with each space and each byte outside ASCII escaped to three, the host, the agent and the headers | under 1 KB; longer is the callback's `-ENAMETOOLONG` |
| `path` | 123 bytes; its name, with `.new`, NuttX's `CONFIG_NAME_MAX` (64 on the T-Deck Max) |
| Redirects | 3 |

What a fetch takes:

- **Heap:** about 4.6 KB until its worker is done with it. For a body
  into memory, its `Content-Length` more, or the whole of `max_size` when
  the server gives no length; for a file or pieces, 512 bytes.
- **One of the loop's jobs** until its worker is done, past the deadline
  too, and **one of its timers** until it is answered. A callback that
  starts another fetch after `-ETIMEDOUT` needs one more of each: the
  first fetch still has its own
  ([The event loop](loop.md#sized-when-it-is-made)).

Two fetches into one file would both write the same `<path>.new`. A loop
with one worker runs them one after the other; with more workers, keep to
one at a time.

## Testing code that uses it

**The piece handler alone** needs no network and no loop. Feed it one byte
at a time, then the end:

```c
static int feed(FAR struct tides_s *t, FAR const char *text)
{
  int ret;

  for (tides_begin(t); *text != '\0'; text++)
    {
      ret = tides_piece((FAR const uint8_t *)text, 1, t);
      if (ret < 0)
        {
          return ret;             /* Refused at a piece */
        }
    }

  return tides_piece(NULL, 0, t);
}

static void test_tides_piece(void **state)
{
  struct tides_s t;

  memset(&t, 0, sizeof(t));
  assert_int_equal(feed(&t, "{\"heights\": [3.4, -0.62]}"), OK);
  assert_int_equal(t.nread, 2);
  assert_int_equal(t.read[1], -62);

  assert_int_equal(feed(&t, "{\"heights\": [3.4"), -EPROTO);
  assert_int_equal(feed(&t, "{\"error\": \"Try later\"}"), -EPROTO);
  assert_int_equal(feed(&t, "<html>Sign in</html>"), -EPROTO);
}
```

**The whole fetch** runs against `fake_server.c`, the tests' HTTP server
on 127.0.0.1 ([Testing](../testing/index.md#unit-tests-and-fakes)). The
helper connects to public addresses only and has no switch for it, so
the test takes over the lookup and the connection with the linker's
`--wrap`: every name gets a public address, and connecting to that
reaches the server.

??? example "The lookup, the connection and a test of the fetch"

    In `tests/unit/Makefile`:

    ```make
    $(BUILD)/test_tides: fake_server.c fake_server.h
    $(BUILD)/test_tides: TEST_SRCS := fake_server.c
    $(BUILD)/test_tides: TEST_CFLAGS := \
      -Wl,--wrap=connect,--wrap=getaddrinfo,--wrap=freeaddrinfo
    ```

    In `tests/unit/test_tides.c`, after the prototypes of these functions
    and of `__real_connect()`:

    ```c
    static struct addrinfo g_info;
    static struct sockaddr_in g_addr;

    /* Every name is 203.0.113.7, a public address that no server has */

    int __wrap_getaddrinfo(FAR const char *host, FAR const char *service,
                           FAR const struct addrinfo *hints,
                           FAR struct addrinfo **res)
    {
      g_addr.sin_family      = AF_INET;
      g_addr.sin_port        = htons(fake_server()->port);
      g_addr.sin_addr.s_addr = inet_addr("203.0.113.7");
      g_info.ai_family       = AF_INET;
      g_info.ai_addr         = (FAR struct sockaddr *)&g_addr;
      g_info.ai_addrlen      = sizeof(g_addr);
      *res = &g_info;
      return 0;
    }

    void __wrap_freeaddrinfo(FAR struct addrinfo *res)
    {
    }

    /* ... and connecting to it reaches the test's server.  Local sockets, the
     * fake system UI's say, are left alone.
     */

    int __wrap_connect(int fd, FAR const struct sockaddr *addr, socklen_t len)
    {
      struct sockaddr_in in;

      if (addr->sa_family != AF_INET)
        {
          return __real_connect(fd, addr, len);
        }

      memcpy(&in, addr, sizeof(in));
      in.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
      return __real_connect(fd, (FAR struct sockaddr *)&in, sizeof(in));
    }

    static void on_end(FAR struct pnut_loop_s *loop,
                       FAR struct pnut_timer_s *timer, FAR void *arg)
    {
      pnut_loop_stop(loop, 0);
    }

    static void refresh(FAR struct tides_s *t)
    {
      struct pnut_loop_config_s config;
      FAR struct pnut_timer_s *timer;
      FAR struct pnut_loop_s *loop;

      pnut_loop_defaults(&config);
      config.workers   = 1;
      config.stacksize = PNUT_FETCH_STACK;
      assert_int_equal(pnut_loop_create(&config, &loop), 0);
      assert_int_equal(tides_refresh(t, loop), 0);
      assert_int_equal(pnut_timer_start(loop, 500, 0, on_end, NULL, &timer),
                       0);
      assert_int_equal(pnut_loop_run(loop), 0);
      tides_stop(t);
      pnut_loop_destroy(loop);
    }

    static void test_tides_refresh(void **state)
    {
      static const char good[] = "{\"heights\": [3.4, -0.62]}";
      char path[] = "/tmp/tides-XXXXXX";
      FAR struct fake_server_s *s;
      struct tides_s t;
      char got[64];
      int fd;

      fd = mkstemp(path);
      assert_true(fd >= 0);
      close(fd);
      memset(&t, 0, sizeof(t));
      t.path    = path;
      t.allowed = true;             /* As the owner would */

      /* A whole answer, then a network's login page */

      s = fake_server_new(2);
      fake_server_reply(s, 0, "HTTP/1.1 200 OK\r\n"
                        "Content-Length: %zu\r\n\r\n%s", sizeof(good) - 1, good);
      fake_server_reply(s, 1, "HTTP/1.1 200 OK\r\n"
                        "Content-Length: 20\r\n\r\n<html>Sign in</html>");
      fake_server_go(s);
      refresh(&t);
      refresh(&t);
      fake_server_end(s);

      assert_non_null(strstr(s->request[0], "GET /v1/tides?days=1 HTTP/1.1"));
      assert_non_null(strstr(s->request[1], "GET "));
      assert_int_equal(t.count, 2);   /* The first answer's, still */

      fd = open(path, O_RDONLY);
      memset(got, 0, sizeof(got));
      assert_int_equal(read(fd, got, sizeof(got) - 1), sizeof(good) - 1);
      assert_string_equal(got, good);
      close(fd);
      unlink(path);
    }
    ```

    Take `.piece` out of the request, and the test fails: the login page
    replaces the file.

The helper's own test,
[`tests/unit/test_fetch.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_fetch.c),
shows the harder cases the same way: a redirect, a lookup that hangs, a
body cut short, the deadline and a cancel while the body comes.
