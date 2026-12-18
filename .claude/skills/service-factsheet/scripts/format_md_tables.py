#!/usr/bin/env python3
"""Re-pad markdown pipe tables so columns line up (IntelliJ-style). Skips fenced code.

Usage: python3 format_md_tables.py FILE [FILE ...]   (rewrites in place)
"""
import re
import sys

SEP = re.compile(r"^:?-+:?$")


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def fmt_table(rows):
    cells = [split_row(r) for r in rows]
    n = max(len(c) for c in cells)
    cells = [c + [""] * (n - len(c)) for c in cells]
    body = [c for i, c in enumerate(cells) if i != 1]
    widths = [max(1, *(len(c[i]) for c in body)) for i in range(n)]
    ind = rows[0][: len(rows[0]) - len(rows[0].lstrip())]  # keep indent: tables inside tabs/admonitions
    out = []
    for i, c in enumerate(cells):
        if i == 1:
            out.append(ind + "|" + "|".join("-" * (w + 2) for w in widths) + "|")
        else:
            out.append(ind + "| " + " | ".join(v.ljust(w) for v, w in zip(c, widths)) + " |")
    return out


def is_table(block):
    return len(block) >= 2 and all(SEP.match(c) for c in split_row(block[1]) if c)


def format_text(text):
    lines, out, block, fence = text.split("\n"), [], [], ""

    def flush():
        out.extend(fmt_table(block) if is_table(block) else block)
        block.clear()

    for line in lines:
        tick = re.match(r"\s*(`{3,})(.*)", line)
        if tick and (not fence or (tick.group(1).startswith(fence) and not tick.group(2).strip())):
            flush()  # fence closes only on a bare run at least as long as the opener (````md may hold ```json)
            fence = "" if fence else tick.group(1)
            out.append(line)
        elif not fence and line.lstrip().startswith("|"):
            block.append(line)
        else:
            flush()
            out.append(line)
    flush()
    return "\n".join(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        src = "| a | bb |\n|--|--|\n| ccc | d |\n```\n| x |\n```"
        exp = "| a   | bb |\n|-----|----|\n| ccc | d  |\n```\n| x |\n```"
        assert format_text(src) == exp, format_text(src)
        src = "=== \"T\"\n\n    | a | bb |\n    |--|--|\n````md\n```json\n```\n| x |\n````"
        exp = "=== \"T\"\n\n    | a | bb |\n    |---|----|\n````md\n```json\n```\n| x |\n````"
        assert format_text(src) == exp, format_text(src)
        print("ok")
        sys.exit()
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new = format_text(text)
        if new != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
            print(f"formatted {path}")
