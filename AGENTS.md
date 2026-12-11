# AGENTS.md

Notes for AI coding agents, and for anyone, working in this repository.
The rules for contributing are pnut-os's
[CONTRIBUTING.md](https://github.com/pnut-labs/pnut-os/blob/master/CONTRIBUTING.md);
they hold here too, and for what an agent writes.

## Start here

1. This file, then [`docs/writing.md`](docs/writing.md): the
   conventions, and what never goes on the site.
2. pnut-os's [AGENTS.md](https://github.com/pnut-labs/pnut-os/blob/master/AGENTS.md)
   and CONTRIBUTING.md: the rules for both repositories.
3. The page you change, then what it describes on pnut-os's `master`:
   the code, its tests, and its RFC in
   [pnut-labs/design](https://github.com/pnut-labs/design).
4. Build the site once before you change anything ([Building](#building)).

Ask the person you work for before you settle a choice the pages and
RFCs leave open, and before you flash a phone or run anything on one
(the tutorial's check needs none). Pages describe pnut-os's `master`,
and a pnut-os pull request merges before its pull request here
(`docs/writing.md`, Conventions).

## What this repository is

The source of <https://pnut-labs.github.io/docs/>, the developer
documentation of pnut-os, a phone OS on NuttX. It is built with
[Zensical](https://zensical.org) and published to GitHub Pages from
`master`.

| Path | Is |
|---|---|
| `docs/` | the pages, in Markdown, one folder per section |
| `zensical.toml` | the site's settings and its menu (`nav`) |
| `docs/llms.txt` | the site's index for language models (llmstxt.org), copied to the site as it is |
| `tools/proto_pages.py` | writes the Interfaces pages from pnut-os's `.proto` files |
| `tools/tutorial_files.py` | takes the tutorial's whole files out of its last page, or writes them in from a pnut-os tree |
| `requirements.txt` | the pinned tools: Zensical, protoc's Python, nanopb |
| `.github/workflows/docs.yml` | the build of every pull request, and the publishing |

## Building

Python 3.11 or later, and a checkout of pnut-os beside this one:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
git clone https://github.com/pnut-labs/pnut-os ../pnut-os    # once
.venv/bin/python tools/proto_pages.py ../pnut-os docs zensical.toml
.venv/bin/zensical build --clean --strict
git restore zensical.toml
```

`zensical serve` shows the site at <http://localhost:8000> while you
write. `proto_pages.py` writes `docs/interfaces/` and the Interfaces
entries of the menu into `zensical.toml`: `git restore zensical.toml`
takes those entries out again. If you changed `zensical.toml` yourself,
commit that change first, then build, then restore.

## Never edit by hand

- `docs/interfaces/` is generated and not kept in git. To change what an
  interface's page says, change the comment in its `.proto` file in
  pnut-os (`proto/pnut/`).
- In `zensical.toml`, keep the Overview entry alone between the
  `# interfaces: begin` and `# interfaces: end` markers: the pull
  request's check fails otherwise.
- `site/` is the build's output, not kept in git.

## How the pages are written

Read [`docs/writing.md`](docs/writing.md) before writing a page, and
follow it. In short:

- Plain words and short sentences; numbers with their units.
- One page per subsystem, part of the system UI, or topic. A page links
  to its RFC and to the code on GitHub rather than repeating them.
- The reason for something that looks odd goes in a **Why** box
  (`!!! info "Why"`); something that bit someone goes in a **Trap** box
  (`!!! warning "Trap"`).
- Pages describe pnut-os's `master`. A pnut-os pull request that changes
  behaviour comes with a pull request here, and the pnut-os one merges
  first.
- A new page goes into the menu in `zensical.toml` and into
  `docs/llms.txt`, with one line saying what it holds.

## The site is public

Never write, in a page, an example or pasted output:

- a phone number, an IMEI, an ICCID or a PIN;
- a real Wi-Fi network's name or passphrase;
- a real person's name, a message's text, a position;
- a key, a token, an email address, a private URL (an agent's session
  link among them);
- a path from your own computer (a home folder).

Examples use made-up data: app ids under `org.example`, made-up names.
Screens shown come from the tests' made-up content, never from a phone in
use. Log lines, shell sessions and modem answers come from the simulator
or the tests, or have those values replaced.

## The tutorial

`docs/apps/tutorial/` builds an app, Tally, in an index and five parts;
its last page, `whole.md`, gives the app's files whole after a marker
comment, and names the pnut-os commit they were built and tested on.
Tally lives here only, never in the pnut-os tree. Nothing checks the
pages when pnut-os changes. To check them again:

```sh
.venv/bin/python tools/tutorial_files.py get ../pnut-os
```

writes the whole files into the checkout; then make Part 4's and Part
5's changes to the system's own files (Into the system, Its strings, The
screens test), and run `make screens` and `make test` there, and `make
tdeck-max` where its toolchain is. Fix the pages where they fail, write
the files back with `tools/tutorial_files.py put ../pnut-os`, name the
new commit on the index (What you need) and on `whole.md`, and put the
checkout back as it was.

## The Fonts page

`docs/system-ui/fonts.md` is the tutorial for preparing a font and
adding it to pnut-os as a font pack; pnut-os's AGENTS.md (Fonts) holds
the rules and points to it. The page follows pnut-os's
`src/ui/theme/fonts/README.md`, `tools/mkfont.py`, `UI_FONTS` in its
top-level `Makefile`, `src/ui/theme.c` and `theme.h`, Settings › Font
(`src/ui/scr_font.c`), how names and an app's text are shown
(`src/ui/describe.c`), and the tests `test_ui_theme`, `test_ui_lang` and
`test_ui_describe`. A pnut-os pull request that changes them comes with
a pull request here that changes the page, and `docs/system-ui/theme.md`
where it says the same.

## Before a pull request

- `zensical build --clean --strict` passes with no warnings: it checks
  the links between pages.
- Each link into pnut-os
  (`https://github.com/pnut-labs/pnut-os/blob/master/<path>` or
  `.../tree/master/<path>`) names a path that exists on master:
  `git -C ../pnut-os cat-file -e origin/master:<path>`. The build does
  not check these, nor that an image a page shows is there.
- `git diff zensical.toml` shows no generated Interfaces entries.
- Every page of the menu is in `docs/llms.txt`, and every link there is
  a page of the menu.
- Nothing from the list above is in the diff.
- A contributor's commit made with an AI tool ends with
  `Assisted-by: <tool>:<model>` (pnut-os's CONTRIBUTING.md); the
  maintainers' own commits name the tool with `Co-Authored-By:`.
