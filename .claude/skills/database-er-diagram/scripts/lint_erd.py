#!/usr/bin/env python3
"""Lint Mermaid erDiagrams against the database guideline (assets/database-guidelines.md) (no dependencies).

Usage: lint_erd.py FILE [FILE ...]   # .mmd = whole file; .md = every ```mermaid erDiagram block
       lint_erd.py --selftest
Exit 1 on errors, 0 when only warnings.
"""
import re
import sys

REL = re.compile(r'^\s*([A-Za-z_][\w-]*)\s+([|}o][|o]--[|o][|{o]|[|}o][|o]\.\.[|o][|{o])\s+([A-Za-z_][\w-]*)\s*:\s*(.+)$')
ENT_OPEN = re.compile(r'^\s*([A-Za-z_][\w-]*)\s*\{\s*$')
ATTR = re.compile(r'^\s*([A-Za-z_][\w\[\]()-]*)\s+([A-Za-z_][\w]*)((?:\s+(?:PK|FK|UK)\s*,?)*)\s*("[^"]*")?\s*$')
UPPER = re.compile(r'^[A-Z][A-Z0-9_]*$')
TYPES = {"UUID", "VARCHAR", "TEXT", "INTEGER", "BIGINT", "DECIMAL", "NUMERIC", "BOOLEAN",
         "TIMESTAMPTZ", "DATE", "JSONB", "BYTEA", "INET"}
# PostgreSQL reserved keywords (can't be bare table/column names)
RESERVED = set("""ALL ANALYSE ANALYZE AND ANY ARRAY AS ASC ASYMMETRIC BOTH CASE CAST CHECK COLLATE COLUMN
CONSTRAINT CREATE CURRENT_CATALOG CURRENT_DATE CURRENT_ROLE CURRENT_TIME CURRENT_TIMESTAMP CURRENT_USER
DEFAULT DEFERRABLE DESC DISTINCT DO ELSE END EXCEPT FALSE FETCH FOR FOREIGN FROM GRANT GROUP HAVING IN
INITIALLY INTERSECT INTO LATERAL LEADING LIMIT LOCALTIME LOCALTIMESTAMP NOT NULL OFFSET ON ONLY OR ORDER
PLACING PRIMARY REFERENCES RETURNING SELECT SESSION_USER SOME SYMMETRIC TABLE THEN TO TRAILING TRUE UNION
UNIQUE USER USING VARIADIC WHEN WHERE WINDOW WITH""".split())
STANDALONE = {"OUTBOX_EVENTS", "EVENT"}  # recurring tables that legitimately have no relationships


def lint(src, where, full=True):
    """full=True for .mmd sources; inline page diagrams may omit business/timestamp columns (guideline)."""
    errors, warns = [], []
    ents, rels, cur, cur_line = {}, [], None, 0
    for n, raw in enumerate(src.split("\n"), 1):
        l = raw.strip()
        if not l or l.startswith("%%") or l == "erDiagram":
            continue
        if cur is None:
            m = ENT_OPEN.match(l)
            if m:
                cur, cur_line = m.group(1), n
                if cur in ents:
                    errors.append(f"{where}:{n}: entity `{cur}` defined twice")
                ents[cur] = {"line": n, "cols": {}}
                continue
            r = REL.match(l)
            if r:
                rels.append((r.group(1), r.group(2), r.group(3), n))
                if not r.group(4).strip().startswith('"'):
                    warns.append(f"{where}:{n}: relationship label should be quoted, e.g. \"has\"")
                continue
            errors.append(f"{where}:{n}: unrecognised line: {l[:60]}")
        elif l == "}":
            cur = None
        else:
            a = ATTR.match(l)
            if not a:
                errors.append(f"{where}:{n}: bad attribute in `{cur}` (want `TYPE NAME [PK|FK|UK] \"comment\"`): {l[:60]}")
                continue
            typ, name, keys = a.group(1), a.group(2), {k for k in re.findall(r"PK|FK|UK", a.group(3) or "")}
            ents[cur]["cols"][name] = (typ, keys, n, a.group(4) or "")
            if "(" in typ:
                warns.append(f"{where}:{n}: `{typ}`: put the size in the comment (\"max 254\"), Mermaid may not parse parentheses")
            elif typ.upper() not in TYPES:
                warns.append(f"{where}:{n}: type `{typ}` not in the guideline's list ({', '.join(sorted(TYPES))})")
            if not UPPER.match(name):
                warns.append(f"{where}:{n}: column `{name}` is not UPPER_SNAKE")
            if name.upper() in RESERVED:
                errors.append(f"{where}:{n}: column `{name}` is a PostgreSQL reserved word")
    if cur is not None:
        errors.append(f"{where}:{cur_line}: entity `{cur}` block never closed with `}}`")
    related = set()
    for a, _, b, n in rels:
        related |= {a, b}
        for e in (a, b):
            if e not in ents:
                errors.append(f"{where}:{n}: relationship uses undefined entity `{e}`")
    for e, info in ents.items():
        n, cols = info["line"], info["cols"]
        if not UPPER.match(e):
            warns.append(f"{where}:{n}: entity `{e}` is not UPPER_SNAKE")
        if e.upper() in RESERVED:
            errors.append(f"{where}:{n}: entity `{e}` is a PostgreSQL reserved word (e.g. USER -> USERS)")
        if "ID" not in cols or "PK" not in cols["ID"][1]:
            errors.append(f"{where}:{n}: entity `{e}` has no `UUID ID PK`")
        for must in ("CREATED_AT", "UPDATED_AT") if full else ():
            if must not in cols:
                warns.append(f"{where}:{n}: entity `{e}` has no `{must}`")
        for c, (typ, keys, cn, comment) in cols.items():
            if "FK" in keys:
                target = c[:-3] if c.endswith("_ID") else None
                linked = any(e in (a, b) for a, _, b, _ in rels)
                if not linked:
                    warns.append(f"{where}:{cn}: FK `{e}.{c}` but `{e}` has no relationship line")
                elif target and not any(target == x or target.endswith("_" + x) or target == x.rstrip("S")
                                        or target.endswith("_" + x.rstrip("S")) for x in ents):
                    warns.append(f"{where}:{cn}: FK `{e}.{c}` doesn't match any entity name (expected ~`{target}`)")
            elif c.endswith("_ID") and c != "ID" and not keys and not comment:
                # cross-component ids (USER_ID owned by another component) are not FKs: say so in the comment to silence this
                warns.append(f"{where}:{cn}: `{e}.{c}` looks like a foreign key but isn't marked FK "
                             "(mark FK, or add a comment like \"owned by another component, no FK\")")
        if e not in related and e not in STANDALONE and len(ents) > 1:
            warns.append(f"{where}:{n}: entity `{e}` has no relationships")
    return errors, warns


def blocks(path, text):
    if path.endswith(".mmd"):
        return [(path, text)] if "erDiagram" in text else []
    out, cur, start = [], None, 0
    for n, l in enumerate(text.split("\n"), 1):
        s = l.strip()
        if cur is None and s.startswith("```mermaid"):
            cur, start = [], n
        elif cur is not None and s.startswith("```"):
            if any(x.strip() == "erDiagram" for x in cur):
                out.append((f"{path}@{start}", "\n".join(cur)))
            cur = None
        elif cur is not None:
            cur.append(l)
    return out


def main(paths):
    total = 0
    for p in paths:
        for where, body in blocks(p, open(p, encoding="utf-8").read()):
            errs, warns = lint(body, where, full=p.endswith(".mmd"))
            for e in errs:
                print("ERROR ", e)
            for w in warns:
                print("WARN  ", w)
            total += len(errs)
            if not errs and not warns:
                print("OK    ", where)
    return 1 if total else 0


def selftest():
    good = '''erDiagram
    USERS ||--o{ CONVERSATION : "owns"
    USERS {
        UUID ID PK
        VARCHAR EMAIL UK "max 254"
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
    CONVERSATION {
        UUID ID PK
        UUID USERS_ID FK
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
'''
    e, w = lint(good, "good")
    assert not e and not w, (e, w)
    bad = '''erDiagram
    USER ||--o{ ORDERS : has
    ORDERS ||--o{ GHOST : "x"
    USER {
        VARCHAR(20) NAME
        VARCHAR limit
    }
    ORDERS {
        UUID ID PK
        UUID PLAN_ID
'''
    e, w = lint(bad, "bad")
    assert any("undefined entity `GHOST`" in x for x in e), e
    assert any("`USER` is a PostgreSQL reserved word" in x for x in e), e
    assert any("`USER` has no `UUID ID PK`" in x for x in e), e
    assert any("`limit` is a PostgreSQL reserved word" in x for x in e), e
    assert any("never closed" in x for x in e), e
    assert any("should be quoted" in x for x in w), w
    assert any("parentheses" in x for x in w), w
    assert any("isn't marked FK" in x for x in w), w
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif not sys.argv[1:]:
        print(__doc__)
        sys.exit(2)
    else:
        sys.exit(main(sys.argv[1:]))
