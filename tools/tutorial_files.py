#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The tutorial's whole files, between their page and a pnut-os tree.

    python tools/tutorial_files.py get <out dir> [page]
    python tools/tutorial_files.py put <pnut-os tree> [page]

The page is docs/apps/tutorial/whole.md, the tutorial's "The files,
whole", unless another is named.  "get" writes each file the page gives
whole to <out dir>/<its path>: copied into a pnut-os checkout, with the
changes the tutorial's Part 4 and Part 5 make to the system's own files,
they are the tutorial's app, for make test and make tdeck-max.  "put"
writes those files into the page from a tree where they passed,
replacing everything after the marker comment.
"""

import os
import re
import sys

PAGE = "docs/apps/tutorial/whole.md"

FILES = [
    ("src/apps/tally/Kconfig", "kconfig"),
    ("src/apps/tally/Makefile", "makefile"),
    ("src/apps/tally/Make.defs", "makefile"),
    ("src/apps/tally/manifest.toml", "toml"),
    ("src/apps/tally/main.c", "c"),
    ("src/apps/tally/tallyapp.h", "c"),
    ("src/apps/tally/tallyapp.c", "c"),
    ("tests/unit/test_tallyapp.c", "c"),
    ("tests/unit/test_ui_tally.c", "c"),
    ("po/org.example.tally/pl.po", "po"),
    ("po/org.example.tally/fr.po", "po"),
]

MARK = "<!-- whole files: written by tools/tutorial_files.py from the files that passed -->"

BLOCK = re.compile(r'^\?\?\? example "`([^`]+)`"\n\n    ```[a-z]*\n(.*?)\n    ```$',
                   re.M | re.S)


def put(tree, page=PAGE):
    text = open(page, encoding="utf-8").read()
    out = [text[:text.index(MARK) + len(MARK)], ""]
    for path, lang in FILES:
        body = open(os.path.join(tree, path), encoding="utf-8").read()
        if "```" in body:
            sys.exit("%s: holds ```, which would end its block" % path)
        out.append('??? example "`%s`"' % path)
        out.append("")
        out.append("    ```" + lang)
        for line in body.rstrip("\n").split("\n"):
            out.append(("    " + line) if line else "")
        out.append("    ```")
        out.append("")
    open(page, "w", encoding="utf-8").write("\n".join(out))
    print(len(FILES), "files written into", page)


def get(outdir, page=PAGE):
    text = open(page, encoding="utf-8").read()
    blocks = [(m.group(1), m.group(2))
              for m in BLOCK.finditer(text, text.index(MARK))]

    # Only the files FILES names, in its order: a path from the page is
    # never trusted to stay under <out dir>
    found = [path for path, _ in blocks]
    expected = [path for path, _ in FILES]
    if found != expected:
        sys.exit("the page gives %s, not %s" % (found, expected))
    for path, body in blocks:
        lines = body.split("\n")
        if any(line and not line.startswith("    ") for line in lines):
            sys.exit("%s: a line not indented in its block" % path)
    for path, body in blocks:
        dst = os.path.join(outdir, path)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8") as f:
            f.write("\n".join(line[4:] for line in body.split("\n")) + "\n")
    print(len(blocks), "files written under", outdir)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or sys.argv[1] not in ("get", "put"):
        sys.exit(__doc__.split("\n\n")[1])
    {"get": get, "put": put}[sys.argv[1]](*sys.argv[2:])
