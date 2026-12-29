# Reading JSON

`pnut/json.h` reads the JSON a web API sends, for any program. It is fed
the bytes as they come, in pieces of any size, and calls a function of
yours for each value, so a reply is never held whole: the reader is about
640 bytes, however long the reply. It uses no floating point and
allocates nothing.

| Part | Code |
|---|---|
| The interface, with every rule | [`src/lib/include/pnut/json.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/json.h) |
| The reader | [`src/lib/json.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/json.c) |
| Apps that use it | [`netradio_dir.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/netradio/netradio_dir.c), the [Radio](../apps/radio.md) app's directory of stations; [`weather_openmeteo.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/apps/weather/weather_openmeteo.c), [Weather](../apps/weather.md)'s forecasts |

Its bytes usually come from a download: the fetch helper hands a reply
over in pieces ([Fetching over HTTP](fetch.md)).

The design is [RFC 0023](https://github.com/pnut-labs/design/blob/master/rfcs/0023-service-library.md),
the service library.

## Using it

Take this reply:

```json
{"hourly": {"time": [1767571200, 1767574800], "temperature": [-1.5, 0.25]}}
```

Each value is named by its **path**, the keys and indexes that lead to it.
`pnut_json_match()` compares the path with a pattern: `*` stands for any
key, `#` for any index.

```c
struct hours_s
{
  int16_t tenths[48];
  int count;
};

static int on_json(FAR void *arg, FAR const struct pnut_json_s *json,
                   enum pnut_json_event_e event)
{
  FAR struct hours_s *h = arg;
  int32_t index;
  int32_t v;

  if (event != PNUT_JSON_VALUE ||
      !pnut_json_match(json, "hourly/temperature/#"))
    {
      return OK;
    }

  index = pnut_json_index(json, 2);
  if (index >= 48 || pnut_json_fixed(json, 1, &v) < 0 ||
      v < INT16_MIN || v > INT16_MAX)
    {
      return -EPROTO;
    }

  h->tenths[index] = v;
  h->count = index + 1;
  return OK;
}
```

Then, on the thread that receives the reply:

```c
pnut_json_init(&json, on_json, &hours);

/* For each piece that arrives */

ret = pnut_json_feed(&json, data, len);   /* < 0: stop */

/* After the last one */

ret = pnut_json_finish(&json);            /* OK: the whole reply was read */
```

- **Copy what you keep.** `json->value` and the path are written over by
  the next value.
- **Stop early** by returning a negated errno value from the callback:
  `pnut_json_feed()` returns it, then and on every later call.
- **Check the end.** `pnut_json_finish()` returns `-EPROTO` for a reply
  that was cut short. Values given before that were real, so do not keep
  them as a whole answer until it returns zero.
- **Numbers:** `pnut_json_fixed(json, 1, &v)` gives a number in tenths,
  rounded, `-1.5` as -15. Larger than an `int32_t`, it returns `-ERANGE`;
  the number's own text is in `json->value`.

## Limits

| What | Limit | Past it |
|---|---|---|
| A key | 31 bytes | cut at a whole character; it then matches only `*` |
| A value | 255 bytes | cut at a whole character, `json->cut` set |
| Levels in a path | 8 | an object or array on the 8th level is given with nothing in it, its END event marked `cut`; the rest of the reply is read |
| Nesting in all | 263 | `-E2BIG` |

What is passed over is still checked: malformed JSON stops the reader with
`-EPROTO` wherever it stands. Strings come as UTF-8 with their escapes
undone. Bytes that are not UTF-8, half a surrogate pair and `\u0000`
come as U+FFFD.

!!! info "Why it does not build a tree"
    A tree of a 40 KB reply takes several times that in small pieces of
    the heap, which every program shares. Most apps want a few dozen numbers
    out of it.

!!! warning "Trap: a login page is not an answer"
    A Wi-Fi network that wants a login can answer any plain HTTP request
    with its own page and status 200. The reader stops at its first
    byte with `-EPROTO`. Read the new reply to its end before you replace
    the last good one; for one kept in a file,
    [the fetch helper](fetch.md#into-a-file-checked-first) does so with a
    reader as its check.
