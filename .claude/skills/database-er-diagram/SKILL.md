---
name: database-er-diagram
description: Turn raw text about data (a feature description, column lists, notes like "a user has many conversations, each message has feedback", a pasted DDL or spreadsheet) into a database design for architecture docs in any Markdown / MkDocs repo. The main output is a Mermaid erDiagram .mmd file, plus optionally the matching schema, constraint and index tables for a component page, following a database guideline (bundled, or the project's own when it has one). It analyzes the text first, lists the entities, relationships and gaps it found, and asks clarifying questions before writing anything. Use this whenever the user wants an ER diagram, entity relationship diagram, data model, database schema, table design, "db mmd", or wants to add or change tables for a component, even if they never say "Mermaid" or "erDiagram".
---

# Database ER Diagram

Raw descriptions of data hide the decisions that matter. They don't say whether "a user's conversations" is one-to-many or many-to-many, whether deleting a parent deletes the children, or which status values exist. A diagram that silently guesses these gets turned into DDL, and the guesses become production bugs. So first surface the decisions, then settle them with the user, and only then draw.

Work in four phases. **Don't skip phase 2.**

`<skill-dir>` below means the directory this SKILL.md lives in.

## Sources of truth (read first)

| File | Why |
|---|---|
| The project's database guideline, if it has one (look for `*database*guideline*`) | **The rules** that reviewers in that repo apply. Wins over the bundled copy |
| `<skill-dir>/assets/database-guidelines.md` | Bundled rules, used when the project has none: naming, mandatory columns, types, constraints, indexes, sensitive data, recurring tables, views |
| `<skill-dir>/assets/database-section-template.md` | Layout of a component page's Database Design section (Chosen Database, ER diagram, schema tables, Views) |
| The component's page, if the design belongs to one | Its existing tables, APIs and flows, and the naming style already in use |
| Other component pages in the project | The local style (plural or singular names, which recurring tables exist), and tables owned elsewhere (e.g. `USERS`) that must not be redefined |

If a guideline and this skill disagree, the guideline wins. Read it fresh each time, because it changes. Before phase 1, note where the project keeps component pages and diagrams (grep for `erDiagram` and `.mmd`), so you can propose the right output path.

## Phase 1: Analyze (read, don't write yet)

Extract the following from the raw text:

| Extract | Look for |
|---|---|
| Entities | Nouns that have their own lifecycle or identity (user, conversation, message, plan). Attributes are nouns that only describe something else |
| Attributes | Each column, with a proposed type from the guideline's type table |
| Relationships | "has", "belongs to", "many", "each", "can have several". Settle the cardinality on both sides and whether each side is optional |
| Ownership and delete rule | Whether a child dies with its parent (`ON DELETE CASCADE`), or the parent can't be deleted while children exist |
| Status and enum columns | Every value mentioned. A status column needs the full list for its CHECK constraint |
| Uniqueness | Natural keys ("one feedback per user per message", "email is unique") |
| Query paths | What the APIs and jobs look up (by user, by status, by expiry). Each becomes an index |
| Sensitive data | OTPs, tokens, credentials, payloads. These become hashes, encrypted `BYTEA` columns or secret references |
| Recurring patterns | The component publishes events (`OUTBOX_EVENTS`), consumes them (`EVENT`), or runs multi-step workflows (`*_REQUESTS` / `*_TASKS`) |
| Guideline conflicts | Reserved words (`USER`, `LIMIT`, `ORDER`), missing `ID` / `CREATED_AT` / `UPDATED_AT`, plaintext secrets, mixed singular and plural names |

## Phase 2: Ask (one batch, then wait)

Send the user one message containing:

1. **What I understood:** a compact entity list (`ENTITY: key columns`) and the relationships in words ("USERS 1 — 0..* CONVERSATION: a user has zero or more conversations"). This lets the user catch a wrong cardinality before it is drawn.
2. **Questions**, only for things that change the design. Each question has a recommended default, so the user can answer "defaults". Typical ones:
   - Cardinality or optionality: "Can a message have more than one feedback? Default: one per user per message, `UK(MESSAGE_ID, USER_ID)`."
   - Delete rule: "When a conversation is deleted, are its messages deleted? Default: yes, `ON DELETE CASCADE`."
   - Enum values: "Which statuses can an execution have? Default: `PENDING, PROCESSING, COMPLETED, FAILED, CANCELLED`."
   - Many-to-many: "Can a plan include many features, and a feature belong to many plans? Default: yes, with a `PLAN_FEATURE` junction table."
   - Naming: "Table names plural (`USERS`) or singular (`USER_PROFILE`)? Default: follow the existing component page."
   - Events: "Does this component publish events? Default: yes, add `OUTBOX_EVENTS`."
   - Output: "Write the `.mmd` file only, or also update the component page (inline ER diagram plus schema tables)? Default: an `er-diagram.mmd` next to the component's other diagrams (or beside its page if it has none), plus the inline diagram and schema tables if the page exists."
3. **Guideline conflicts** found in the raw text, each with the fix you propose.

Then **stop and wait.** If the user already said "don't ask" or "assume defaults", proceed with the defaults and list each one in the report and under the page's Open Questions.

## Phase 3: Write

### The `.mmd` file

The raw diagram only, with no ```` ``` ```` fence, so it can be pasted into the Mermaid live editor or embedded with a snippet:

```
erDiagram
    USERS ||--o{ CONVERSATION : "owns"
    CONVERSATION ||--o{ MESSAGE : "contains"
    MESSAGE ||--o{ FEEDBACK : "receives"

    USERS {
        UUID ID PK
        VARCHAR EMAIL UK "max 254"
        VARCHAR ACCOUNT_STATUS "ACTIVE, PENDING_VERIFICATION, DEACTIVATED"
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
    CONVERSATION {
        UUID ID PK
        UUID USER_ID FK
        VARCHAR TITLE "max 200"
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
```

Rules, with the reasons:

- **Names follow the guideline:** `UPPER_SNAKE` tables and columns, no reserved words, and `<ENTITY>_ID` for foreign keys. The diagram is the source the DDL is copied from, so a bad name here ends up in production.
- **Every entity has** `UUID ID PK`, `TIMESTAMPTZ CREATED_AT` and `TIMESTAMPTZ UPDATED_AT`.
- **Types are bare words** (`VARCHAR`, `DECIMAL`). Put sizes and enum values in the quoted comment (`"max 254"`, `"ACTIVE, DEACTIVATED"`), because Mermaid doesn't reliably parse `VARCHAR(254)`.
- **Key markers:** `PK`, `FK`, `UK`, combined as `PK, FK` when needed.
- **Relationships** use crow's-foot cardinality and a quoted verb label read from left to right:

  | Mermaid | Meaning |
  |---|---|
  | `||--||` | exactly one to exactly one |
  | `||--o|` | one to zero or one |
  | `||--o{` | one to zero or more |
  | `||--|{` | one to one or more |
  | `}o--o{` | many to many (draw a junction table instead) |

- **Every FK column has a relationship line**, and every relationship has an FK column on the many side. A dangling FK means a missing line, or a column that isn't really an FK.
- Relationship lines go first, then the entity blocks in dependency order (parents before children). Standalone tables (`OUTBOX_EVENTS`, `EVENT`) go last.

### The component page (when the user wants it)

Follow the project's own component template if it has one, else `<skill-dir>/assets/database-section-template.md`:

- **Chosen Database:** the 11-row table plus the reasoning bullets.
- **Entity Relationship Diagram:** the same diagram inline, in a ```` ```mermaid ```` fence.
- **Database Schema:** one `##### **N. TABLE**` block per table, each with:
  - its Columns, Constraints and Additional Indexes tables
  - optional design notes
- **Views:** the closing **Views** block. Every status column gets a matching `CHK_… IN (…)`, every FK gets a constraint row with its `ON DELETE` rule, and every extra index names the API or job that needs it.

Edit only the database section, and the Open Questions section for any assumed defaults.

## Phase 4: Verify, then report

```bash
python3 <skill-dir>/scripts/lint_erd.py <er-diagram.mmd | page.md>
python3 <skill-dir>/scripts/format_md_tables.py <page.md>   # when a page was edited
python3 <skill-dir>/scripts/tables_to_dbml.py <page.md> -o <component folder>/docs/er-diagram.txt   # DBML for the ER section's "DBML (er-diagram.txt)" tab
mkdocs build --strict -d /tmp/site-check                    # when a page was edited and the project uses MkDocs (use its venv if any)
```

The linter catches what breaks the diagram or the guideline:

- relationships to undefined entities
- entities without `ID PK`
- FK columns with no relationship
- reserved-word names
- names that aren't `UPPER_SNAKE`
- missing `CREATED_AT` / `UPDATED_AT`
- types outside the guideline's list

Fix every error. Fix or explain each warning in your report.

Report in a few lines:

- the files written
- the number of entities and relationships
- every default you assumed
- open questions
- any guideline deviation you kept on purpose, and why
