---
name: service-factsheet
description: Write or extend a microservice factsheet (component-level design page) in a Markdown / MkDocs architecture-docs repo. Covers requirements, the responsibility/boundary matrix, technology decisions, database design (chosen DB, ER diagram, schema tables with constraints and indexes), API specs, Kafka topic specs, scheduled jobs, sequence diagrams and dependencies, all following a fixed template and API / event / job / database guidelines (bundled, or the project's own when it has them). Use this whenever the user wants to document, design, or "write the factsheet / service readme / detailed design / component design" for a service. Also use it to add or update a single API, topic, table, job or flow in an existing factsheet, to restructure a free-form draft ("# X Service -- Fact Sheet", numbered sections) into the template, or to convert a legacy API list or rough notes into a factsheet, even if the user never says "factsheet". It discovers the project, analyzes the inputs and asks clarifying questions before writing.
---

# Service Factsheet

A factsheet is the detailed design of one service. All factsheets in a project share a fixed structure so they can be read and compared side by side. Your job is to produce one that follows the template and guidelines, is internally coherent, and is honest about what is still undecided.

`<skill-dir>` below means the directory this SKILL.md lives in. Run the bundled scripts from there.

## What this skill brings

| Bundled file | Use |
|---|---|
| `assets/factsheet-template.md` | **The template.** Section order, headings, table shapes, placeholder payloads |
| `assets/guidelines/api-guidelines.md` | API attribute table, headers, error format, status codes |
| `assets/guidelines/event-guidelines.md` | Topic naming (`<project>.…`), event envelope, outbox / idempotency / DLQ, Event Ownership (§13), Partition Configuration (§15) |
| `assets/guidelines/background-job-guidelines.md` | Job attribute table and rules |
| `assets/guidelines/database-guidelines.md` | Table naming, mandatory columns, types, constraints, indexes, recurring tables, views |
| `assets/guidelines/general-guidelines.md` | Shared NFRs every component inherits. Don't repeat them in a factsheet |
| `assets/examples/identity-component.md` | Rich worked example (8 tables, 13 APIs, 5 jobs, 5 flows) from a sample project |
| `assets/examples/notification-component.md` | Compact example: event consumer, outbox, retry job |
| `references/conventions.md` | House rules the template shows only implicitly. Read it every time |

The examples come from another project. Copy their **shape**, never their names, IDs, topics or business rules.

## Step 0: Discover the project (before anything else)

The skill must work in any repo, so learn this one first, and keep what you learn as the **project profile**:

| Profile field | How to find it |
|---|---|
| Docs root | `docs_dir` in `mkdocs.yml`, else `docs/`, else the folder holding the existing `.md` design pages |
| Project name | `site_name` in `mkdocs.yml`, else the README H1, else ask |
| Short name (`<project>`) | A prefix already used in topic names in existing pages (grep `\.topic`). Else the lowercase initials of the project name (*Personal AI Assistant* → `paia`). Never leave `<project>` literal |
| Factsheet location | Where existing factsheets live (grep for `## Detailed Design` or `### API Specifications`); else propose `<docs>/component-level-design/<name>-service/readme.md` |
| Project template | A file in the docs that looks like the template (placeholders `<Component Name>`, `<Job Title>`) |
| Project guidelines | Files named `*api*guideline*`, `*event*guideline*`, `*job*guideline*`, `*database*guideline*`, and a shared/general NFR page |
| Requirements | PRD / requirement pages: `FR-`, `NFR-` IDs, decisions (retention, region, scale) |
| High-level design | The page listing components and external systems |
| Existing factsheets | Their contracts (topics, APIs called), job titles, table naming style |
| Site wiring | `mkdocs.yml` `nav:` (explicit or not), a factsheet index page, how to build (`mkdocs`, `venv/bin/mkdocs`, `python -m mkdocs`) |

**Precedence:** the project's own template and guidelines win over the bundled ones, because they are what reviewers in that repo hold you to. Use bundled files only for what the project lacks, and say which ones you used. If a project guideline and the bundled one differ, follow the project and mention it.

## Workflow

### 1. Gather inputs before asking anything

Most answers are already written down. Read, in this order:

1. The requirements: the FRs this service owns, the NFR table, and product decisions (retention, region, scale).
2. The high-level design: the component's responsibility and its external systems.
3. Any legacy API inventory or draft for the service. Treat it as raw input, not a format to copy.
4. Notes the user points to.
5. Other factsheets, for the contracts this service shares with them (topics consumed and produced, APIs called).

### 2. Analyze, then ask in one batch, then wait

Send the user one message containing:

1. **Project profile:** the fields from Step 0 you found and the ones you defaulted (especially the short name and the file path), so a wrong guess is caught now.
2. **What I found:** the sources used, the FRs this service owns, and (for a restructure) a `source section → template section` mapping table.
3. **Gaps and questions**, each with a recommended default. Typical gaps: the external system on the boundary matrix; the DB engine if not relational; events produced and consumed; data retention; which operations are async; status codes and timeouts not stated; column types when only names are given.
4. **Conflicts** with the requirements, the high-level design or other factsheets.

Then stop and wait. If the user said "don't ask" or "assume defaults", proceed with the defaults and list every one under `## Open Questions` at the end of the factsheet. Anything you *derived* rather than read (types from column names, payloads from columns) is listed there too, so a reviewer can tell source from inference.

### 3. Write the factsheet

- One H1: `# <Name> Component`. Copy the template's section order exactly. No hand-written Table of Contents. If a subsection truly doesn't apply (no topics), keep the heading with `NA` so readers know it was considered.
- **Project identity.** Wherever a guideline writes `<project>` (topic, consumer group and DLQ names), substitute the profile's short name. Prose uses the full project name; machine names use the short name.
- **Tables come from the guidelines, not memory.** Before writing a table, open the guideline that defines it and copy its rows in the same order with the same labels:

    | Factsheet table | Defined in |
    |---|---|
    | API attributes | api guideline, API attribute table |
    | Topic attributes | event guideline §2 naming + the template's topic table |
    | Event Ownership | event guideline §13 |
    | Partition Configuration | event guideline §15 |
    | Job attributes | background-job guideline, job attribute table |
    | Columns, Constraints, Indexes, Views | database guideline |

    If the template and a guideline disagree, the guideline wins; say so in your report. `scripts/check_tables.py` (step 7) catches drift.
- **Fill every cell with the best value you can justify**, stopping at the first that applies:
    1. The user's input or another project doc: use it as written.
    2. A guideline default: Timeout `60 seconds`, Replication Factor `3`, Min ISR `2`, `acks=all`, UTC timestamps, at-least-once delivery.
    3. A rule-derived value: the guidelines and `references/conventions.md` decide Authentication, Authorization, Idempotency, Pagination, Audit, Read/Write Heavy, Success status code, sync vs async.
    4. A reasoned estimate from the NFRs (e.g. "1,000 concurrent chat sessions" → RPS per endpoint), written as `<value> (estimate)` with the reasoning in a note.
    5. Only if none apply: leave the cell blank and add it to `## Open Questions`.

    Use `NA` only when the attribute doesn't apply (Pagination on a POST), never for "unknown".
- **Links:** point guideline links at the project's own guideline pages with correct relative paths. If the project has none, drop the link and keep the text (don't link into this skill's folder).
- Diagrams are **inline Mermaid** (`sequenceDiagram`, `erDiagram`). Drawing rules are in `references/conventions.md` §4 (ER) and §8 (sequence).

### 4. Restructuring a user's draft (restructure mode)

Re-home the content, don't rewrite it:

- Save a copy first (`cp <draft> /tmp/<name>-draft.md`).
- Every fact ends up somewhere in the template, re-formatted into its tables with the wording kept. Their "Open Decisions" become `## Open Questions`.
- Prove nothing was dropped. Lines moved into tables show as "missing", so read each one and confirm its fact landed elsewhere:
  ```bash
  python3 <skill-dir>/scripts/check_split_coverage.py /tmp/<name>-draft.md <factsheet.md>
  ```

### 5. Updating an existing factsheet (single section mode)

Edit only that section plus what it forces: the ER diagram if a table was added, Dependencies if a new service is called, job titles (unique; no job IDs). Match the file's surrounding style.

### 6. Wire it into the site

- Add a bullet to the factsheet index page, if the project has one.
- If `mkdocs.yml` has an explicit `nav:`, add the page where the other factsheets are listed, in the same naming style and order. A page that isn't listed never appears in the menu.
- Don't edit the high-level design or legacy files. Report disagreements instead.

### 7. Verify

```bash
python3 <skill-dir>/scripts/format_md_tables.py <factsheet.md>
python3 <skill-dir>/scripts/lint_sequence.py <factsheet.md>
python3 <skill-dir>/scripts/lint_erd.py <factsheet.md>
python3 <skill-dir>/scripts/tables_to_dbml.py <factsheet.md> -o <component folder>/docs/er-diagram.txt   # DBML tab source; rerun after any table change
python3 <skill-dir>/scripts/check_tables.py [--guides <project-guidelines-dir>] <factsheet.md>
mkdocs build --strict -d /tmp/site-check   # if the project uses MkDocs; use its venv if it has one
```

Pass `--guides` when the project has its own guidelines, so the check uses them. Then walk the self-check in `references/conventions.md` §9 and fix failures before reporting.

### 8. Report

Short: the file path, counts (tables, APIs, topics, jobs, flows), the project profile values you defaulted, the bundled files used in place of missing project ones, the defaults you assumed, open questions, and conflicts noticed.
