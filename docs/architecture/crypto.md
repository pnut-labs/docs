# Cryptography and key files

`pnut/crypto.h` gives any native program AES, Ed25519, X25519, hashes and
random bytes. `pnut/keyfile.h` keeps a program's keys in one file, sealed.
No program on master uses them yet.

| Part | Code |
|---|---|
| The cryptography's calls, with every rule | [`src/lib/include/pnut/crypto.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/crypto.h), [`src/lib/crypto.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/crypto.c) |
| The key file's | [`src/lib/include/pnut/keyfile.h`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/include/pnut/keyfile.h), [`src/lib/keyfile.c`](https://github.com/pnut-labs/pnut-os/blob/master/src/lib/keyfile.c) |
| Their tests | [`tests/unit/test_crypto.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_crypto.c), [`tests/unit/test_keyfile.c`](https://github.com/pnut-labs/pnut-os/blob/master/tests/unit/test_keyfile.c) |

The design is
[RFC 0023](https://github.com/pnut-labs/design/blob/master/rfcs/0023-service-library.md)
(Crypto, Sealed key files) and
[RFC 0025](https://github.com/pnut-labs/design/blob/master/rfcs/0025-settings.md)
(Many keys, one secret).

## The calls

| For | Call | From |
|---|---|---|
| random bytes: a key, a seed, a nonce | `pnut_random()` | `/dev/urandom` |
| a message encrypted, with a tag that tells any change of it | `pnut_aes_ccm_seal()`, `pnut_aes_ccm_open()` | Mbed TLS |
| a protocol that asks for bare AES | `pnut_aes_ecb_encrypt()`, `pnut_aes_ecb_decrypt()`, `pnut_aes_ctr()` | Mbed TLS |
| hashes, and a code under a key | `pnut_sha256()`, `pnut_sha512()`, `pnut_hmac_sha256()` | libsodium |
| signatures | `pnut_ed25519_keypair()`, `pnut_ed25519_public()`, `pnut_ed25519_sign()`, `pnut_ed25519_verify()` | libsodium |
| a secret shared with a peer | `pnut_x25519_public()`, `pnut_x25519_shared()`, `pnut_ed25519_shared()` | libsodium |
| comparing a code from outside; wiping a key | `pnut_equal()`, `pnut_wipe()` | libsodium |

- **AES keys** are 16 or 32 bytes.
- **A call that can fail** returns zero or a negated errno value: `-EINVAL`
  for a size or a key it cannot take, `-EBADMSG` for data or a signature
  that is not what its sender made. After an error, use nothing of the
  output.
- **Nothing is kept between calls,** and any thread may call.
- **On a worker** ([The event loop](loop.md#jobs)): Ed25519 and X25519,
  which are slow (how slow is not measured), and AES-CCM, which takes
  memory (below).
- **Never log** a key, a secret or what was decrypted, at any level
  ([Logging](logging.md)).

A message for a peer whose Ed25519 public key you have. The output is the
nonce, the message encrypted, and its tag:

```c
#include <pnut/crypto.h>

#define NONCE  13
#define TAG    8

/* out has room for NONCE + len + TAG bytes.  In a job on a worker with a
 * stack of 6144 bytes: the trap below.
 */

static int seal_for(FAR const uint8_t *secret, FAR const uint8_t *peer,
                    FAR const void *msg, size_t len, FAR uint8_t *out)
{
  uint8_t shared[PNUT_X25519_KEY];
  uint8_t key[PNUT_SHA256_BYTES];
  int ret;

  ret = pnut_ed25519_shared(secret, peer, shared);
  if (ret == 0)
    {
      pnut_sha256(shared, sizeof(shared), key);
      ret = pnut_random(out, NONCE);
    }

  if (ret == 0)
    {
      ret = pnut_aes_ccm_seal(key, sizeof(key), out, NONCE, NULL, 0,
                              msg, len, TAG, out + NONCE);
    }

  pnut_wipe(shared, sizeof(shared));
  pnut_wipe(key, sizeof(key));
  return ret;
}
```

A program that writes to the same peer often keeps the shared secret for it,
and does not work it out for each message.

!!! warning "Trap: two secret keys of 64 bytes"
    An Ed25519 secret key here is the *expanded* one: the SHA-512 of the
    seed, its first half made a scalar. MeshCore keeps an identity so.
    libsodium's own secret key is 64 bytes too, but is the seed and the
    public key. Given that one, the calls answer `-EINVAL` 31 times in 32,
    and take the 32nd as another key.

!!! warning "Trap: checking a signature needs 3.5 KB of stack"
    A worker's stack is 4096 bytes by default. `pnut_ed25519_verify()`
    takes 3.5 KB of it and `pnut_ed25519_shared()` 2.9 KB (worked out from
    the compiler's figures, not measured on the phone): give the worker
    6144 (`stacksize`,
    [Sized when it is made](loop.md#sized-when-it-is-made)). The other
    calls take 1.6 KB at most.

!!! warning "Trap: AES-CCM takes memory for a moment"
    Mbed TLS's CCM takes a few hundred bytes from the heap for the call and
    gives them back; the other calls take none. A handler takes no memory
    (RFC 0023), so call it as your program starts or in a job on a worker,
    and not in a [background job](loop.md#background-jobs).

!!! info "Why random bytes do not come from libsodium"
    libsodium keeps `/dev/urandom` open in a static variable. In the flat
    build all programs share that variable, but an open file belongs to one
    program: in another, the same number is some other file, or none. So
    call `pnut_random()`, and neither `randombytes_buf()` nor
    `sodium_init()` in a program of your own.

!!! info "What the phone's random bytes come from"
    `/dev/urandom` is the chip's generator. Espressif vouches for it while
    Wi-Fi or Bluetooth is on. With both off, an oscillator of the chip alone
    feeds it: the ADC's noise source, which Espressif has for that case, is
    turned off by MCUboot before it starts the firmware. RFC 0023 has more
    mixed in; that is not built yet. In the simulator the generator is
    NuttX's software one, and keys made there are no secret.

## Keys in a sealed file

Settings keeps a program's secrets, but only 24 for the whole phone, and no
lists ([Topics and settings](topics-settings.md#settings)). A program with
more keys puts them in a file of its own, sealed with XChaCha20-Poly1305
under one secret, and only that secret goes to Settings.

### The secret

Declare it in your settings message: 64 characters and their NUL.

```proto
message LocksSettings {
  option (pnut.settings) = "locks";

  string key_secret = 1 [(nanopb).max_size = 65,
                         (pnut.setting) = { secret: true,
                                            keep_on_reset: true }];
}
```

With `keep_on_reset`, a reset of your settings to their defaults leaves the
secret as it is. Without it the reset removes the secret, and every key in
the file is lost with it.

The owner (`locks`) must be a service on your program's line in
`etc/pnut/programs`
([The programs' table](../subsystems/service-states.md#the-programs-table)):
Settings takes its settings from no other program, and gives the secret to
no other.

### At start

Take the memory, ask Settings for the secret, then read the file on a
worker:

```c
struct locks_s
{
  struct pnut_module_s module;      /* First: its handlers cast it back */
  struct pnut_locks_settings_s settings;    /* Made from the .proto */
  struct pnut_keyfile_s keys;
  FAR struct pnut_timer_s *later;   /* To keep the list again, or NULL */
  int ret;                          /* What the worker's call returned */
  bool saving;
  bool again;                       /* Changed while a save ran */
};

static void read_run(FAR void *arg)                /* On the worker */
{
  FAR struct locks_s *d = arg;

  mkdir("/var/lib/locks", 0700);    /* The folder is yours to make */
  d->ret = pnut_keyfile_read(&d->keys);
}

/* On the loop: d->ret, and the table below */

static void read_done(FAR struct pnut_loop_s *loop, FAR void *arg);

static void on_secret(FAR struct pnut_settings_cache_s *cache, int status,
                      uint32_t code, FAR const char *value, FAR void *arg)
{
  FAR struct locks_s *d = arg;
  int ret;

  if (status != PNUT_STATUS_OK)     /* Ask again later */
    {
      pnut_log(&d->module, PNUT_LOG_WARNING, "No secret yet: %d", status);
      return;
    }

  ret = pnut_keyfile_secret(&d->keys, value);      /* "" the first time */
  if (ret == 0)
    {
      ret = pnut_job_submit(d->module.loop, read_run, read_done, d);
    }

  if (ret < 0)
    {
      pnut_log(&d->module, PNUT_LOG_ERROR, "The keys not read: %d", ret);
    }
}

static void on_settings(FAR struct pnut_settings_cache_s *cache, int index,
                        FAR void *arg)
{
  FAR struct locks_s *d = arg;
  int ret;

  if (index == PNUT_SETTINGS_CACHE_ALL)            /* First read */
    {
      ret = pnut_locks_settings_get_key_secret(&d->settings, on_secret, d);
      if (ret < 0)                  /* Ask again later */
        {
          pnut_log(&d->module, PNUT_LOG_WARNING, "Secret not asked: %d",
                   ret);
        }
    }
}

static int locks_start(FAR struct pnut_module_s *module,
                       FAR struct pnut_loop_s *loop)
{
  FAR struct locks_s *d = (FAR struct locks_s *)module;
  int ret;

  ret = pnut_keyfile_init(&d->keys, "/var/lib/locks/keys",
                          "org.example.locks keys", 16);
  if (ret < 0)
    {
      return ret;
    }

  return pnut_locks_settings_open(module, on_settings, d, &d->settings);
}
```

The example is a service's. An app's folder is `/var/lib/apps/<id>/data/`
([Storage layout](storage.md)).

The job has the program's own list here, not a copy: so the loop leaves
`d->keys` alone until `read_done()`, which looks at what
`pnut_keyfile_read()` returned:

| It returned | Means | Do |
|---|---|---|
| 0 | the keys are in `keys[0]` to `keys[count - 1]` | use them |
| `-ENOENT` | there is no file | the first start: make the secret (below) |
| `-ENOKEY` | there is a file, but no secret | the keys are lost: tell the owner |
| `-EBADMSG` | the file is damaged, cut short, foreign, or sealed under another secret or for another purpose | the same |
| `-ENOTSUP` | a newer pnut-os wrote it, or it is damaged at its version | leave it, and tell the owner |
| `-EFBIG` | it holds more keys than you have room for | give `pnut_keyfile_init()` a larger `max` |
| another | it could not be read | try again later |

**The first start** has neither a file nor a secret. Make one with
`pnut_keyfile_newsecret()`, have Settings keep it
(`pnut_locks_settings_set_key_secret()`), and once Settings has answered OK,
hand it to `pnut_keyfile_secret()`. Then wipe your copy (`pnut_wipe()`).
With a secret but no file, the first save never came: keep that secret, and
give it to Settings once more before the first save.

!!! info "Why Settings' answer comes late here"
    A power cut must not leave a file whose secret is lost. So a secret with
    `keep_on_reset` is answered once it is on flash, a second later or more.
    An error means that it is not there: seal nothing with it. No answer: set
    the same secret again
    ([A secret that seals a file](../subsystems/settings.md#a-secret-that-seals-a-file)).

### Keeping a change

Change the list, seal it on the loop, save it on a worker, one save at a
time:

```c
static void save_run(FAR void *arg)                /* On the worker */
{
  FAR struct locks_s *d = arg;

  d->ret = pnut_keyfile_save(&d->keys);
}

static void save_done(FAR struct pnut_loop_s *loop, FAR void *arg);
static void keep(FAR struct locks_s *d);

static void keep_again(FAR struct pnut_loop_s *loop,
                       FAR struct pnut_timer_s *timer, FAR void *arg)
{
  FAR struct locks_s *d = arg;

  d->later = NULL;
  keep(d);
}

/* Not kept: tried again in 10 s.  A list that cannot be sealed as long as
 * its file is not open (the table above) is tried in vain: tell the owner.
 */

static void keep_later(FAR struct locks_s *d, int ret)
{
  pnut_log(&d->module, PNUT_LOG_WARNING, "The keys not kept: %d", ret);
  if (d->later == NULL &&
      pnut_timer_start(d->module.loop, 10000, 0, keep_again, d,
                       &d->later) < 0)
    {
      d->later = NULL;
    }
}

static void keep(FAR struct locks_s *d)
{
  int ret;

  if (d->saving)
    {
      d->again = true;
      return;
    }

  ret = pnut_keyfile_seal(&d->keys);
  if (ret == 0)
    {
      ret = pnut_job_submit(d->module.loop, save_run, save_done, d);
    }

  d->saving = ret >= 0;
  if (ret < 0)
    {
      keep_later(d, ret);
    }
}

static void save_done(FAR struct pnut_loop_s *loop, FAR void *arg)
{
  FAR struct locks_s *d = arg;

  d->saving = false;
  if (d->again)
    {
      d->again = false;
      keep(d);
    }
  else if (d->ret < 0)
    {
      keep_later(d, d->ret);
    }
}

static int add_key(FAR struct locks_s *d, FAR const char *name,
                   FAR const uint8_t *key, size_t len)
{
  int ret = pnut_keyfile_set(&d->keys, name, key, len);

  if (ret == 0)
    {
      keep(d);
    }

  return ret;
}
```

- **While a save runs, sealing fails with `-EBUSY`,** and what is being
  written stays whole. The list itself may change meanwhile: note it, and
  seal and save again when the save has ended, as above.
- **A file that does not open is never written over.** Sealing fails with
  `-EPERM` until you call `pnut_keyfile_forget()`. Call it only when the
  owner has agreed to lose the keys. It also forgets what was sealed before:
  a save not yet begun fails with `-EINVAL` until you have sealed the new
  list.
- **The list is yours to read, not to write:** change it with
  `pnut_keyfile_set()` and `pnut_keyfile_remove()`, look a key up with
  `pnut_keyfile_find()`.
- **A key** has a name of up to 31 bytes, and is 1 to 64 bytes long. A list
  takes about 200 bytes of heap for each key it has room for.
- **Each file has a purpose of its own** (the text given to
  `pnut_keyfile_init()`). Two files of one program, under one secret and one
  purpose, open in each other's place.
- **An older copy of a file opens too,** if someone who can write the flash
  puts it back. Nothing in the file tells its age.
- **A new secret for an old file** goes to `pnut_keyfile_secret()` only once
  Settings has answered that it keeps it, and not while a read runs: the
  next seal is under it.
- **When the program stops,** `pnut_keyfile_deinit()` wipes the keys and the
  secret from memory. Call it once no save and no read runs: after
  `pnut_loop_destroy()`.
- **Keep the file under `/var/lib`,** in your program's folder
  ([Storage layout](storage.md)): a factory reset erases that partition
  ([RFC 0010](https://github.com/pnut-labs/design/blob/master/rfcs/0010-file-layout.md)),
  Settings' secrets with it.

!!! warning "The seal is weak for now"
    Settings' own key lies in the flash beside its secrets until the
    Security service holds it
    ([RFC 0014](https://github.com/pnut-labs/design/blob/master/rfcs/0014-security.md),
    [RFC 0031](https://github.com/pnut-labs/design/blob/master/rfcs/0031-wifi.md)).
    Whoever reads the flash can open the file, as they can read a Wi-Fi
    password.

## What it costs

On the T-Deck Max, over what Settings' secrets already bring, measured by
linking the calls alone with the phone's compiler:

| A program that uses | Flash |
|---|---|
| nothing of it | 0 |
| AES in ECB and CTR | 12.3 KB, 8.5 KB of it AES's tables |
| AES in all three modes | 21.9 KB |
| SHA-256 and HMAC | 3.7 KB |
| Ed25519: keys, signing, checking | 30.0 KB |
| X25519 | 0.2 KB |
| a shared secret from Ed25519 keys | 5.9 KB |
| a sealed key file | 2.9 KB |
| ECB, SHA-256, HMAC, Ed25519 and its shared secret, as MeshCore needs | 50.0 KB |
| all of it | 62.8 KB |

Two programs that use the same calls share them. It takes no internal RAM,
but for 20 bytes with AES-CCM.

The library is `CONFIG_PNUT_LIB_CRYPTO`, on in `sim` and `tdeck-max`. A new
target needs `CONFIG_LIBSODIUM`, `CONFIG_CRYPTO_MBEDTLS` and
`CONFIG_MBEDTLS_AES_ROM_TABLES`: without the last, AES builds its tables,
8.5 KB, in internal RAM.
