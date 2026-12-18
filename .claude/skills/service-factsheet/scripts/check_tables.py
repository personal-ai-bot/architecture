#!/usr/bin/env python3
"""Check factsheet attribute tables against the guidelines.

Reference rows are read live from the guideline files (the skill's bundled
assets/guidelines/ by default, or the project's own with --guides DIR), so the
guideline is always the source of truth. For every API, job, event-ownership and partition
table in a factsheet it reports: missing rows, extra rows, wrong order, blank
cells, and unresolved `<project>` placeholders.

Usage: check_tables.py [--guides DIR] FACTSHEET.md [...]   |   check_tables.py --selftest
Exit code 1 when any problem is found.
"""
import re
import sys
from pathlib import Path

GUIDES = Path(__file__).resolve().parent.parent / "assets" / "guidelines"


def norm(label):
    label = label.strip().strip("*").strip()
    label = re.sub(r"\s*\(.*?\)\s*$", "", label)  # "Min ISR (min.insync.replicas)"
    return label.lower()


def tables(text):
    """Yield (heading, [(label, value)]) for each pipe table outside fences."""
    heading, rows, fence = "", [], None
    for line in text.splitlines() + [""]:
        s = line.strip()
        m = re.match(r"(`{3,}|~{3,})", s)
        if m:
            fence = None if fence and s.startswith(fence) else (fence or m.group(1))
        if fence:
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not set("".join(cells)) <= set("-: "):
                rows.append((cells[0], cells[1] if len(cells) > 1 else ""))
            continue
        if rows:
            yield heading, rows[1:] if norm(rows[0][0]) == "attribute" else rows
            rows = []
        if s.startswith("#"):
            heading = s


def reference():
    def first(path, under=None):
        for h, rows in tables((GUIDES / path).read_text()):
            if under is None or h.startswith(under):
                return [norm(l) for l, _ in rows]
        raise SystemExit(f"reference table not found in {path} {under or ''}")

    return {
        "API": first("api-guidelines.md"),
        "Job": first("background-job-guidelines.md"),
        "Event Ownership": first("event-guidelines.md", "## 13."),
        "Partition Configuration": first("event-guidelines.md", "## 15."),
    }


def check(text, ref):
    kinds = {rows[0]: k for k, rows in ref.items()}
    problems = []
    for heading, rows in tables(text):
        labels = [norm(l) for l, _ in rows]
        kind = kinds.get(labels[0]) if labels else None
        if not kind:
            continue
        want, where = ref[kind], f"{heading or '(top)'} [{kind}]"
        missing = [w for w in want if w not in labels]
        extra = [l for l in labels if l not in want]
        if missing:
            problems.append(f"{where}: missing rows {missing}")
        if extra:
            problems.append(f"{where}: rows not in guideline {extra}")
        common = [l for l in labels if l in want]
        if common != [w for w in want if w in labels]:
            problems.append(f"{where}: row order differs from guideline")
        blank = [lab for (_, v), lab in zip(rows, labels) if not v.strip()]
        if blank:
            problems.append(f"{where}: blank cells {blank} (fill or add to Open Questions)")
    for n, line in enumerate(text.splitlines(), 1):
        if "<project>." in line:
            problems.append(f"line {n}: literal <project>; use the project short name")
    return problems


def selftest():
    ref = {"API": ["protocol", "method", "timeout"]}
    good = "#### A API\n| Attribute | Value |\n|--|--|\n| **Protocol** | REST |\n| **Method** | GET |\n| **Timeout** | 60 seconds |\n"
    assert check(good, ref) == [], check(good, ref)
    bad = "#### B API\n| **Protocol** | REST |\n| **Timeout** | |\n| **Method** | GET |\n| **Extra** | x |\n\n`<project>.x.topic`\n"
    out = " ".join(check(bad, ref))
    for word in ("order", "blank", "not in guideline", "<project>"):
        assert word in out, (word, out)
    fenced = "```\n| **Protocol** | |\n```\n"
    assert check(fenced, ref) == []
    real = reference()
    assert real["API"][0] == "protocol" and real["Job"][0] == "job name", real
    assert "minimum in-sync replicas" in real["Partition Configuration"], real
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit(0)
    if not sys.argv[1:]:
        sys.exit(__doc__)
    args = sys.argv[1:]
    if args[:1] == ["--guides"]:
        GUIDES, args = Path(args[1]), args[2:]
    ref, bad = reference(), 0
    for f in args:
        probs = check(Path(f).read_text(), ref)
        bad += len(probs)
        print(f"{f}: {'ok' if not probs else str(len(probs)) + ' problem(s)'}")
        for p in probs:
            print("  -", p)
    sys.exit(1 if bad else 0)
