# The event loop

Every program has one loop, made in its main thread
([RFC 0023](https://github.com/pnut-labs/design/blob/master/rfcs/0023-service-library.md),
`src/lib/include/pnut/loop.h`). Every call of libpnut takes it: the
library keeps no state of its own, since all programs share one address
space. Handlers — a descriptor ready, a timer due, an answer, a topic's
message — run on the loop's thread, one at a time.

## Sized when it is made

Everything a loop needs is taken when it is made, never later:

| Setting | Default | Is |
|---|---|---|
| `fds` | 16 (`CONFIG_PNUT_LIB_FDS`) | descriptors watched at once: each service, client, topic reader, device |
| `timers` | 16 | timers at once; each open client takes one |
| `jobs` | 8 | [jobs](#jobs) queued or running at once |
| `workers`, `stacksize` | 1, 4096 bytes | the threads that run them, and each one's stack |
| `budget` | 10 ms | a handler running longer is logged |
| `finish` | 2000 ms | the most the modules may take to stop |

A program that needs more says so; the system UI, which draws, has a
budget of 250 ms.

!!! warning "Trap: out of descriptors or timers"
    A loop's limits are hard: one more client or topic than its `fds`
    fails to open. Count what a program watches when adding to it.

## The budget

A handler that runs longer than the loop's budget is logged:
`A descriptor handler ran 460 ms; its budget is 250 ms`. Everything else
on that program waits meanwhile — the system UI's keys, a service's other
callers. Slow work goes to a [job](#jobs) on a worker thread, and its result
comes back to the loop.

!!! warning "Trap: file reads per draw"
    Reading a small file from the flash is not free: the system UI once
    read an app's manifest for every line it drew and ran 700 ms. Keep
    what is read often.

## Jobs

A job is a function that runs on one of the loop's **worker threads**, away
from the loop
([`pnut/worker.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/worker.h)).
Where work goes depends on what takes its time:

| The work | Goes in |
|---|---|
| ends within the budget | the handler |
| waits: a file read or written, a folder listed, a network call | a job: `pnut_job_submit()` |
| is a download over HTTP | a job that the [fetch helper](fetch.md) queues for you |
| computes for long: a game's search for a move | a [background job](#background-jobs): `pnut_job_submit_background()` |

Both take the same arguments: `run(arg)` runs on the worker, then
`done(loop, arg)` on the loop. `done` may be `NULL`. For both:

- **`arg` is the job's own:** a copy of its input, and room for its
  result; never a module's state. Until `done`, the loop leaves it alone.
- **`run` calls none of libpnut's functions,** except those whose header
  gives them to a worker, as the HTTP client's (`pnut/http.h`), the JSON
  reader's (`pnut/json.h`) and the safe file writes (`pnut/file.h`). It ends
  in bounded time: no read without a timeout.
- **Jobs run in the order they were queued.** With one worker, the
  default, each waits for those before it.
- **A job holds one of the loop's `jobs` until its `done`,** which may
  queue the next one in its place. With none free, the answer is
  `-EBUSY`; in a loop with no workers, `-ENOSYS`.
- **A program that stops** waits for the jobs that run, one a worker
  (`pnut_loop_destroy()`), and drops those queued. No `done` is called
  any more, not theirs either. Free what a job uses only after that. For a
  job whose `done` frees its memory, use `pnut_job_submit_drop()`: where
  `done` is not called, `pnut_loop_destroy()` calls its `drop` instead, to
  free the memory and nothing more.

## Background jobs

A background job runs below every program's priority (50, where the
programs and their workers have 100:
[Priorities](programs.md#priorities)), so keys and the screen never wait
for it. In everything else it is a job as above, in the same queue.

!!! info "Why not an ordinary job"
    Threads of one priority take turns, on the T-Deck Max of up to 200 ms
    (`CONFIG_RR_INTERVAL`). A job that computes at the programs' priority
    makes a key wait for the end of its turn, again and again.

A whole program that counts primes in the background, and stops when it is
told to:

```c
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>

#include <pnut/loop.h>
#include <pnut/module.h>
#include <pnut/worker.h>

/* All the job sees: between its submit and its done, the loop touches
 * nothing here but the flag
 */

struct primes_work_s
{
  atomic_bool cancel;             /* Set by the loop, read by the job */
  uint32_t limit;                 /* In */
  uint32_t found;                 /* Out */
};

struct primes_s
{
  struct pnut_module_s module;    /* First: its handlers cast it back */
  struct primes_work_s work;
};

static void primes_run(FAR void *arg)             /* On the worker */
{
  FAR struct primes_work_s *w = arg;
  uint32_t n;
  uint32_t i;

  for (n = 2; n < w->limit && !atomic_load(&w->cancel); n++)
    {
      for (i = 2; i <= n / i && n % i != 0; i++)
        {
        }

      w->found += i > n / i;      /* No divisor: a prime */
    }
}

static void primes_done(FAR struct pnut_loop_s *loop, FAR void *arg)
{
  FAR struct primes_work_s *w = arg;              /* On the loop */

  if (!atomic_load(&w->cancel))
    {
      printf("%u primes below %u\n", (unsigned)w->found,
             (unsigned)w->limit);
    }

  pnut_loop_stop(loop, 0);
}

static int primes_start(FAR struct pnut_module_s *module,
                        FAR struct pnut_loop_s *loop)
{
  FAR struct primes_s *p = (FAR struct primes_s *)module;

  p->work.limit = 100000;
  pnut_module_ready(module);
  return pnut_job_submit_background(loop, primes_run, primes_done,
                                    &p->work);
}

static void primes_stop(FAR struct pnut_module_s *module,
                        FAR struct pnut_loop_s *loop)
{
  FAR struct primes_s *p = (FAR struct primes_s *)module;

  atomic_store(&p->work.cancel, true);            /* A SIGTERM came */
}

int main(int argc, FAR char *argv[])
{
  FAR struct primes_s *p = calloc(1, sizeof(*p));
  FAR struct pnut_loop_s *loop;
  int ret;

  if (p == NULL)
    {
      return EXIT_FAILURE;
    }

  p->module.name  = "primes";
  p->module.start = primes_start;
  p->module.stop  = primes_stop;

  ret = pnut_loop_create(NULL, &loop);
  if (ret == 0)
    {
      pnut_module_add(loop, &p->module);
      ret = pnut_loop_run(loop);
      pnut_loop_destroy(loop);    /* Waits for the job */
    }

  free(p);                        /* So only now */
  return ret < 0 ? EXIT_FAILURE : EXIT_SUCCESS;
}
```

```text
pnut: Ready
9592 primes below 100000
```

With a limit of `UINT32_MAX` it would run for long; a SIGTERM still ends it
at once, since `primes_stop()` sets the flag.

[Chess](../apps/chess.md#the-phones-move) is an app that does so: the phone's
move is a background job, on the one worker that also writes the games. Its
page has [an example](../apps/chess.md#one-worker-in-order) of the two in
order.

### The rules

- **The cancel flag is an `atomic_bool`** (C11), the app's own: the loop sets
  it while the worker reads it, so a plain or `volatile` one is not enough.
  The job reads it every few milliseconds of its work.
- **The job only computes,** in memory the loop gave it. It calls neither
  `malloc()` nor `free()`, takes no lock that the loop takes (`printf()`'s
  and the log's among them), and reads or writes files in short pieces, if
  at all.
- **No deadline.** The job runs only while every program waits. NuttX
  never raises a thread that has waited long, so one program that is always
  busy keeps the job from running at all.
- **The jobs after it wait until it ends,** an app's saves among them. Stop
  it for the save and start it again; or split it, each part's `done`
  queueing the next, so that a save queued meanwhile runs between two
  parts; or give the loop a second worker (`config.workers = 2`), which
  costs another stack.
- **Clear the flag only after `done`.** Cleared for a new job while the old
  one still runs, the old one may never see that it was told.
- **It costs battery:** the phone does not sleep while the job runs.

!!! info "Why it takes no lock"
    NuttX does not raise the holder of a lock here
    (`CONFIG_PRIORITY_INHERITANCE` is off). What the job holds stays held
    for as long as any program has work, and whoever needs it waits. The
    heap has one lock, and every program shares it.

### Telling it to stop

Set the flag, then call `pnut_job_hurry()`. It raises the loop's background
jobs, the one running and those queued, to the programs' priority until
they end, so that the job comes to its next look at the flag even when the
programs are busy. It does not wait for them, and a job submitted later
runs in the background again.

The flag comes first: a job hurried and not told computes beside the
programs. All the loop's background jobs are hurried, so tell them all.

| What ends it | The app | libpnut |
|---|---|---|
| the work is no longer wanted | sets the flag, calls `pnut_job_hurry()` | |
| the system UI's **Stop**: 3 s to save and leave ([Stopping](../system-ui/apps.md#stopping)) | the same, then queues its last save, and leaves once that has run | does not see it |
| a SIGTERM, or the app's own `pnut_loop_stop()` | sets the flag in its module's `stop` handler, and in a `finish` handler too (below) | hurries the jobs after each, then waits for the one that runs, however long it takes |

An app takes Stop in that order:

```c
/* The system UI's Stop (PNUT_UI_EVENT_STOP_TAG) */

static void app_stopped(FAR struct app_s *d)
{
  FAR struct pnut_loop_s *loop = d->module.loop;

  atomic_store(&d->work.cancel, true);  /* 1. The job is told, */
  pnut_job_hurry(loop);                 /* 2. and looks soon */

  d->save.app  = d;                     /* 3. The last save, on a copy */
  d->save.game = d->game;
  if (pnut_job_submit(loop, save_run, save_done, &d->save) < 0)
    {
      app_leave(d);
    }
}

static void save_done(FAR struct pnut_loop_s *loop, FAR void *arg)
{
  FAR struct save_s *s = arg;

  app_leave(s->app);                    /* 4. Its answer stops the loop */
}
```

- **`finish` as well as `stop`,** when any module of the program saves in
  its `finish` handler: the loop runs on until that save has run, and the
  `stop` handlers come only then. A job told there alone keeps the save
  waiting until the finish time (`finish`, above) is up.
- **Room for both:** the job keeps its place until its `done`, so the loop's
  `jobs` is 2 at least, or the save is refused (`-EBUSY`).
- **`done` still comes** for a job that was told, while the loop runs: look
  at the flag before you use the result.

!!! warning "Trap: a job that is not told"
    On Stop, the last save waits behind the job. After 3 s the app is
    stopped from outside, and the save is dropped with the queue. The
    program itself stays until its job ends or it is killed.

### Testing it

- **The computing alone.** Keep `run` in a file of its own, not static, and
  call it from the test, with no loop: a small input for the result; then
  the flag set first and an input that would take minutes, to see that it
  returns.
- **Stop.** In the app's logic test
  ([Testing](../testing/index.md#unit-tests-and-fakes)), send Stop while such
  a long job runs. Check that the save is there, and that it took well under
  3 s.
- **libpnut's own test** is
  [`test_background.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_background.c):
  on the computer it keeps the threads' priorities itself; in the simulator
  (`make sim test`) they are NuttX's.

!!! warning "Trap: the computer has no priorities"
    In the unit tests a background job runs as any other job, and
    `pnut_job_hurry()` raises nothing: an app that forgets it still passes.
    So check the count too: with `pnut_internal.h` included,
    `loop->hurries` is 1 once the app has taken the Stop, before the loop is
    destroyed (2 if one of its modules saved in `finish`).

A warning in the log, `A background job's priority was not set`, with an
error's number, means that the job ran beside the programs, or that its
worker stayed below them.
