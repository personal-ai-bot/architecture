#!/usr/bin/env python3
"""Lint Mermaid sequence diagrams (no dependencies).

Usage: lint_sequence.py FILE [FILE ...]   # .mmd = whole file; .md = every ```mermaid sequenceDiagram block
       lint_sequence.py --selftest
Exit 1 on errors (break rendering / mislead), 0 when only warnings.
"""
import re
import sys

ARROW = r"(-->>|->>|-->|->|--x|-x|--\)|-\))"
MSG = re.compile(r"^\s*([\w]+)\s*" + ARROW + r"\s*[+-]?\s*([\w]+)\s*:(.*)$")
DECL = re.compile(r"^\s*(participant|actor)\s+([\w]+)(?:\s+as\s+(.*))?")
ASYNC_TARGET = re.compile(r"kafka|broker|topic|queue|sqs|sns|event", re.I)
OPEN = {"alt", "opt", "loop", "par", "critical", "break", "rect"}
MID = {"else": {"alt"}, "and": {"par"}, "option": {"critical"}}


def lint(src, where):
    errors, warns, stack, declared, reqs, replies = [], [], [], set(), [], set()
    actors, asyncs = set(), set()
    lines = src.split("\n")
    if not any(l.strip() == "autonumber" for l in lines):
        warns.append(f"{where}: no `autonumber` (narrative numbers can't be matched to arrows)")
    for n, raw in enumerate(lines, 1):
        l = raw.strip()
        if not l or l.startswith("%%"):
            continue
        if ";" in l:
            errors.append(f"{where}:{n}: `;` ends a Mermaid statement, so the rest of the line breaks the diagram; use `,` or `and`")
        word = l.split()[0]
        d = DECL.match(l)
        if d:
            declared.add(d.group(2))
            if d.group(1) == "actor":
                actors.add(d.group(2))
            if ASYNC_TARGET.search(d.group(2) + " " + (d.group(3) or "")):
                asyncs.add(d.group(2))
            continue
        if word in OPEN:
            stack.append((word, n))
        elif word in MID:
            if not stack or stack[-1][0] not in MID[word]:
                errors.append(f"{where}:{n}: `{word}` outside {'/'.join(MID[word])}")
        elif l == "end":
            if not stack:
                errors.append(f"{where}:{n}: `end` without an open block")
            else:
                stack.pop()
        m = MSG.match(l)
        if m:
            a, arrow, b, label = m.groups()
            for p in (a, b):
                if p not in declared:
                    errors.append(f"{where}:{n}: participant `{p}` used but not declared")
                    declared.add(p)  # report once
            if re.search(r"(^|\s)end(\s|$)", label.strip().lower()):
                warns.append(f"{where}:{n}: label contains the word 'end'; safe in labels, but double-check it isn't meant as a block close")
            if arrow == "->>" and a != b:
                reqs.append((a, b, n))
            if arrow == "-->>":
                replies.add((a, b))
    for word, n in stack:
        errors.append(f"{where}:{n}: `{word}` block never closed with `end`")
    # actors don't wait for replies, and brokers are async: skip both. One summary line keeps the signal readable.
    missing = sorted({f"{a}->>{b}" for a, b, n in reqs
                      if (b, a) not in replies and a not in actors and a not in asyncs and b not in asyncs})
    if missing:
        warns.append(f"{where}: requests without any reply arrow: {', '.join(missing)} "
                     "(add `-->>` replies, or use `-)` for fire-and-forget)")
    return errors, warns


def blocks(path, text):
    if path.endswith(".mmd"):
        return [(path, text)] if "sequenceDiagram" in text else []
    out, cur, start = [], None, 0
    for n, l in enumerate(text.split("\n"), 1):
        s = l.strip()
        if cur is None and s.startswith("```mermaid"):
            cur, start = [], n
        elif cur is not None and s.startswith("```"):
            ind = len(l) - len(l.lstrip())  # dedent by the closing fence (tabs/admonitions indent blocks)
            body = "\n".join(x[ind:] for x in cur)
            if "sequenceDiagram" in body:
                out.append((f"{path}@{start}", body))
            cur = None
        elif cur is not None:
            cur.append(l)
    return out


def main(paths):
    total_err = 0
    for p in paths:
        for where, body in blocks(p, open(p, encoding="utf-8").read()):
            errs, warns = lint(body, where)
            for e in errs:
                print("ERROR ", e)
            for w in warns:
                print("WARN  ", w)
            total_err += len(errs)
            if not errs and not warns:
                print("OK    ", where)
    return 1 if total_err else 0


def selftest():
    good = "sequenceDiagram\n autonumber\n actor User\n participant A as Api\n User->>A: Go\n alt ok\n A-->>User: 200\n else bad\n A-->>User: 400\n end\n"
    e, w = lint(good, "good")
    assert not e and not w, (e, w)
    bad = "sequenceDiagram\n participant A\n A->>B: x\n else\n loop retry\n"
    e, w = lint(bad, "bad")
    assert any("`B` used but not declared" in x for x in e), e
    assert any("`else` outside" in x for x in e), e
    assert any("`loop` block never closed" in x for x in e), e
    assert any("autonumber" in x for x in w) and any("A->>B" in x for x in w), w
    e, w = lint("sequenceDiagram\n autonumber\n actor U\n participant K as Kafka\n participant A\n U->>A: x\n A->>K: publish\n", "async")
    assert not e and not w, (e, w)
    e, w = lint("sequenceDiagram\n autonumber\n actor U\n participant A\n U->>A: BEGIN; insert\n A-->>U: ok\n", "semi")
    assert any("`;` ends a Mermaid statement" in x for x in e), e
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif not sys.argv[1:]:
        print(__doc__)
        sys.exit(2)
    else:
        sys.exit(main(sys.argv[1:]))
