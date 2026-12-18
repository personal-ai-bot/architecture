#!/usr/bin/env python3
"""Prove a split/merge/restructure lost no content: every non-blank line of the ORIGINAL appears in the NEW files.

Lines are whitespace-normalised (re-padded tables still match) and headings are compared by text only (level and leading section numbers like "3.1" are ignored), and
`---` rules / blank lines are skipped, so re-levelled or renumbered headings still count as preserved.

Usage: check_split_coverage.py ORIGINAL NEW_FILE [NEW_FILE ...]
       ORIGINAL may be a git blob, e.g. HEAD:docs/requirements.md
Exit 1 if anything from the original is missing.
"""
import collections
import re
import subprocess
import sys

def norm(l):
    l = re.sub(r"^\s*#+ (\d+(\.\d+)*\.? )?", "", l).strip()      # heading level / section numbers
    l = re.sub(r"\s*\|\s*", "|", l)                                # table column padding
    return re.sub(r"\|-+(?=\|)", "|-", re.sub(r"\s+", " ", l))     # separator widths, inner spaces
skip = lambda l: not l.strip() or l.strip() == "---"


def read(src):
    if ":" in src and not src.startswith("/"):
        r = subprocess.run(["git", "show", src], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"git show {src} failed: {r.stderr.strip()} (try an older revision, e.g. HEAD~1:<path>)")
        return r.stdout
    return open(src, encoding="utf-8").read()


def coverage(orig_text, new_texts):
    orig = collections.Counter(norm(l) for l in orig_text.split("\n") if not skip(l))
    new = collections.Counter(norm(l) for t in new_texts for l in t.split("\n") if not skip(l))
    return orig - new, new - orig


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        m, e = coverage("# 1. A\n\nx\n---\n## 1.1 B\ny", ["# A\nx", "### B\ny\nadded"])
        assert not m and dict(e) == {"added": 1}, (m, e)
        print("selftest ok"); sys.exit()
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    missing, extra = coverage(read(sys.argv[1]), [read(p) for p in sys.argv[2:]])
    for line, n in missing.items():
        print(f"MISSING x{n}: {line[:120]}")
    for line, n in extra.items():
        print(f"ADDED   x{n}: {line[:120]}")
    print(f"{sum(missing.values())} missing, {sum(extra.values())} added")
    sys.exit(1 if missing else 0)
