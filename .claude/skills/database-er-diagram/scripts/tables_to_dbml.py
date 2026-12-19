#!/usr/bin/env python3
"""Generate DBML (dbdiagram.io) from a factsheet's Database Schema tables.

Usage:
    tables_to_dbml.py <factsheet.md> [-o <er-diagram.txt>]
    tables_to_dbml.py --selftest

Reads each table section (`##### **N. TABLE**` or `#### **N. TABLE Table**`):
the column table (Column | Data Type | Size | Constraint | Description), the
**Constraints** table (PRIMARY KEY, UNIQUE, FOREIGN KEY) and the
**Additional Indexes** table. Writes one DBML `Table` per section plus `Ref`
lines, so the DBML is always derived from the schema tables, never hand-kept.
"""
import re
import sys

HEAD = re.compile(r"^#{4,5} \*\*\d+\.\s+([A-Z][A-Z0-9_]*)(?: Table)?\*\*\s*$")
TYPES = {"UUID": "uuid", "VARCHAR": "varchar", "TEXT": "text", "INTEGER": "integer",
         "BIGINT": "bigint", "BOOLEAN": "boolean", "TIMESTAMPTZ": "timestamptz",
         "DECIMAL": "decimal", "JSONB": "jsonb", "BYTEA": "bytea", "INET": "inet"}


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def rows_after(lines, i):
    """Rows of the markdown table that starts at or after line i (skips header/divider)."""
    while i < len(lines) and not lines[i].lstrip().startswith("|"):
        i += 1
    out = []
    j = i + 2
    while j < len(lines) and lines[j].lstrip().startswith("|"):
        out.append(cells(lines[j]))
        j += 1
    return out, j


def q(text):
    return text.replace("\\", "\\\\").replace("'", "\\'").replace("`", "")


def col_type(dtype, size):
    m = re.match(r"([A-Z]+)(?:\(([\d,]+)\))?", dtype.upper())
    base, inner = m.group(1), m.group(2)
    t = TYPES.get(base, base.lower())
    arg = inner or (size if size not in ("-", "") else None)
    return f"{t}({arg})" if arg and base in ("VARCHAR", "DECIMAL") else t


def parse(md):
    lines = md.split("\n")
    tables, refs = [], []
    for i, line in enumerate(lines):
        m = HEAD.match(line)
        if not m:
            continue
        name = m.group(1)
        cols, j = rows_after(lines, i + 1)
        if not cols or len(cols[0]) < 4:
            continue
        end = next((k for k in range(j, len(lines)) if HEAD.match(lines[k]) or lines[k].startswith(("### ", "#### Entity", "---"))), len(lines))
        section = lines[j:end]
        cons, idx = [], []
        for k, l in enumerate(section):
            if l.strip() == "**Constraints**":
                cons = rows_after(section, k + 1)[0]
            elif l.strip() == "**Additional Indexes**":
                idx = rows_after(section, k + 1)[0]
        tables.append((name, cols, cons, idx))
        for c in cons:
            d = " ".join(c[2:3]).strip("`")
            fk = re.search(r"FOREIGN KEY \((\w+)\) REFERENCES (\w+)\s*\((\w+)\)", d)
            if fk:
                refs.append((name, fk.group(1), fk.group(2), fk.group(3)))
    return tables, refs


def render(tables, refs):
    out = ["// Generated from the Database Schema tables of the component page.",
           "// Regenerate with tables_to_dbml.py; do not edit by hand.", ""]
    unique_cols = {}
    for n, (name, cols, cons, idx) in enumerate(tables, 1):
        pk_cols, uniques, indexes = [], [], []
        for c in cons:
            d = c[2].strip("`") if len(c) > 2 else ""
            m = re.search(r"PRIMARY KEY \(([^)]*)\)", d)
            if m:
                pk_cols = [x.strip() for x in m.group(1).split(",")]
            m = re.search(r"UNIQUE(?: NULLS NOT DISTINCT)? \(([^)]*)\)", d)
            if m:
                uniques.append([x.strip() for x in m.group(1).split(",")])
        for r in idx:
            if len(r) < 2:
                continue
            m = re.search(r"(UNIQUE )?INDEX \(([^)]*)\)(.*)", r[1].strip("`"))
            if m:
                indexes.append((r[0], [x.strip() for x in m.group(2).split(",")], bool(m.group(1)), m.group(3).strip()))
        single_unique = {u[0] for u in uniques if len(u) == 1}
        unique_cols[name] = single_unique
        out.append(f"// {n}. {name}")
        out.append(f"Table {name} {{")
        for c in cols:
            col, dtype, size, constraint = c[0], c[1], c[2], c[3]
            desc = c[4] if len(c) > 4 else ""
            s = []
            if len(pk_cols) == 1 and col == pk_cols[0]:
                s.append("primary key")
            elif "NOT NULL" in constraint.upper() or re.search(r"\bPK\b", constraint):
                s.append("not null")
            if col in single_unique or re.search(r"\bUK\b", constraint):
                if "primary key" not in s:
                    s.append("unique")
            dm = re.search(r"DEFAULT\s+('(?:[^']*)'|[^,]+)", constraint, re.I)
            if dm:
                v = dm.group(1).strip()
                s.append(f"default: {v.lower() if v.upper() in ('TRUE', 'FALSE') else v}")
            if desc:
                s.append(f"note: '{q(desc)}'")
            out.append(f"  {col} {col_type(dtype, size)}" + (f" [{', '.join(s)}]" if s else ""))
        block = []
        if len(pk_cols) > 1:
            block.append(f"    ({', '.join(pk_cols)}) [pk]")
        for u in uniques:
            if len(u) > 1:
                block.append(f"    ({', '.join(u)}) [unique]")
        for iname, icols, iuniq, rest in indexes:
            st = [f"name: '{iname}'"] + (["unique"] if iuniq else []) + ([f"note: '{q(rest)}'"] if rest else [])
            block.append(f"    ({', '.join(icols)}) [{', '.join(st)}]")
        if block:
            out += ["", "  indexes {"] + block + ["  }"]
        out += ["}", ""]
    if refs:
        out.append("// Relationships")
        for table, col, rtable, rcol in refs:
            op = "-" if col in unique_cols.get(table, set()) else "<"
            out.append(f"Ref: {rtable}.{rcol} {op} {table}.{col}")
    return "\n".join(out).rstrip() + "\n"


SAMPLE = """##### **1. PARENTS**

| Column | Data Type | Size | Constraint | Description |
|---|---|---|---|---|
| ID | UUID | - | PK, NOT NULL | Id |
| FLAG | BOOLEAN | - | NOT NULL, DEFAULT FALSE | It's a flag |

**Constraints**

| Constraint Name | Constraint Type | Definition |
|---|---|---|
| PK_PARENTS | PRIMARY KEY | `PRIMARY KEY (ID)` |

##### **2. CHILDREN**

| Column | Data Type | Size | Constraint | Description |
|---|---|---|---|---|
| ID | UUID | - | PK, NOT NULL | Id |
| PARENT_ID | UUID | - | FK, UK, NOT NULL | Parent |
| NAME | VARCHAR | 100 | NULL | Name |

**Constraints**

| Constraint Name | Constraint Type | Definition |
|---|---|---|
| PK_CHILDREN | PRIMARY KEY | `PRIMARY KEY (ID)` |
| FK_CHILDREN_PARENTS | FOREIGN KEY | `FOREIGN KEY (PARENT_ID) REFERENCES PARENTS(ID)` |
| UK_CHILDREN_PARENT_ID | UNIQUE | `UNIQUE (PARENT_ID)` |

**Additional Indexes**

| Index Name | Definition | Purpose |
|---|---|---|
| IDX_CHILDREN_NAME | `INDEX (NAME) WHERE NAME IS NOT NULL` | Lookup |
"""


def selftest():
    out = render(*parse(SAMPLE))
    assert "Table PARENTS {" in out and "Table CHILDREN {" in out, out
    assert "FLAG boolean [not null, default: false, note: 'It\\'s a flag']" in out, out
    assert "NAME varchar(100) [note: 'Name']" in out, out
    assert "PARENT_ID uuid [not null, unique, note: 'Parent']" in out, out
    assert "Ref: PARENTS.ID - CHILDREN.PARENT_ID" in out, out
    assert "(NAME) [name: 'IDX_CHILDREN_NAME', note: 'WHERE NAME IS NOT NULL']" in out, out
    print("selftest ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        selftest()
        sys.exit(0)
    if not args:
        sys.exit(__doc__)
    text = open(args[0], encoding="utf-8").read()
    tables, refs = parse(text)
    if not tables:
        sys.exit(f"no schema tables found in {args[0]}")
    dbml = render(tables, refs)
    if "-o" in args:
        open(args[args.index("-o") + 1], "w", encoding="utf-8").write(dbml)
        print(f"wrote {args[args.index('-o') + 1]} ({len(tables)} tables, {len(refs)} refs)")
    else:
        sys.stdout.write(dbml)
