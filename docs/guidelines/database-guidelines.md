# Database Table Guidelines

Rules for designing and documenting database tables in the **Database Design** section of every component page.
The rules come from the existing component pages. Each section links to a table that already follows it.

!!! tip "Where this applies"
    Relational tables (Amazon RDS for PostgreSQL) owned by one component. A component never reads or writes another
    component's tables. It uses that component's API or events instead.

---

## Choosing the database

Every component page starts its Database Design with a **Chosen Database** table (the 11 attributes in the
[template](../component-level-design/service-readme.md#chosen-database)). After the table, add 3–4 bullets:

- why relational (or not), and which characteristic matters most (ACID for the outbox, unique keys for idempotency)
- the workload: read heavy or write heavy
- the engine sentence: *"We can go with Amazon RDS for PostgreSQL for the &lt;Name&gt; Component database."*

A component that owns no data keeps the headings and writes `NA`, saying where its data lives instead.

**Reference:** [Identity: Chosen Database](../component-level-design/identity-service/readme.md#chosen-database) ·
[Orchestration: no owned database](../component-level-design/orchestration-service/readme.md#database-design)

---

## Naming

| Object      | Rule                                                     | Example                                     |
|-------------|----------------------------------------------------------|---------------------------------------------|
| Table       | `UPPER_SNAKE`, plural noun or an established name        | `USERS`, `OUTBOX_EVENTS`, `EVENT`           |
| Column      | `UPPER_SNAKE`; foreign keys are `<REFERENCED_ENTITY>_ID` | `USER_ID`, `PLAN_ID`                        |
| Primary key | `PK_<TABLE>`                                             | `PK_USERS`                                  |
| Foreign key | `FK_<TABLE>_<REFERENCED>`                                | `FK_OTP_USER`                               |
| Unique      | `UK_<TABLE>_<COLUMNS>`                                   | `UK_ACCOUNT_DELETION_TASKS_REQUEST_SERVICE` |
| Check       | `CHK_<TABLE>_<COLUMN>`                                   | `CHK_OTP_STATUS`                            |
| Index       | `IDX_<TABLE>_<COLUMNS or PURPOSE>`                       | `IDX_OUTBOX_EVENTS_PENDING`                 |
| View        | `V_<NAME>`                                               | `V_USER_CURRENT_SUBSCRIPTION`               |

- Don't use SQL reserved words as table or column names (`USER`, `ORDER`, `LIMIT`, `GROUP`). This is why the user table is `USERS`.
- Junction tables join the two names: `PLAN_FEATURE`, `PLAN_LIMIT`.

**Reference:** [Identity: USERS](../component-level-design/identity-service/readme.md#1-users) ·
[Subscription: PLAN_FEATURE](../component-level-design/subscription-management-service/readme.md#4-plan_feature)

---

## Mandatory columns

Every table has these three columns:

| Column     | Data Type   | Size | Constraint   | Description               |
|------------|-------------|------|--------------|---------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Unique identifier         |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp    |

- IDs are UUIDs, never sequences exposed to clients. Newer pages use time-ordered UUIDv7 (Assistant, Conversation, Orchestration).
- Timestamps are always time-zone aware (`TIMESTAMPTZ`) and stored in UTC.
- Lifecycle timestamps are named `<EVENT>_AT`: `VERIFIED_AT`, `PUBLISHED_AT`, `COMPLETED_AT`.

---

## Data types

| Type           | Use for                                                | Size column       |
|----------------|--------------------------------------------------------|-------------------|
| `UUID`         | IDs and foreign keys                                   | `-`               |
| `VARCHAR(n)`   | Bounded text: email (254), names, status values        | `n` (max chars)   |
| `TEXT`         | Unbounded text: descriptions, sanitized error messages | `-`               |
| `INTEGER`      | Counters, attempt and retry counts                     | `-`               |
| `DECIMAL(p,s)` | Money amounts (`DECIMAL(12,2)`)                        | `p,s` (e.g. 12,2) |
| `BOOLEAN`      | Flags such as `ENABLED`                                | `-`               |
| `TIMESTAMPTZ`  | Every date and time                                    | `-`               |
| `JSONB`        | Structured payloads (outbox `PAYLOAD`)                 | `-`               |
| `BYTEA`        | Encrypted blobs                                        | `-`               |
| `INET`         | IP addresses                                           | `-`               |

The schema section opens with the note: *`Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a
fixed-size or unbounded type.*

---

## Constraints

Each table has a **Constraints** table listing every constraint by name, with its definition in backticks.

| Constraint Name       | Constraint Type | Definition                                                            |
|-----------------------|-----------------|-----------------------------------------------------------------------|
| PK_OTP                | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                    |
| FK_OTP_USER           | FOREIGN KEY     | `FOREIGN KEY (USER_ID) REFERENCES USERS(ID) ON DELETE CASCADE`        |
| CHK_OTP_STATUS        | CHECK           | `CHECK (STATUS IN ('PENDING', 'VERIFIED', 'EXPIRED', 'INVALIDATED'))` |
| CHK_OTP_ATTEMPT_COUNT | CHECK           | `CHECK (ATTEMPT_COUNT >= 0)`                                          |

- **Status and enum columns:** list the allowed values in the column description *and* add a matching `CHK_… IN (…)`.
  The two lists must be identical.
- **Counters:** `DEFAULT 0` plus `CHK_… >= 0`.
- **State-dependent columns:** tie them to the status with a check, for example
  `CHECK ((STATUS = 'VERIFIED' AND VERIFIED_AT IS NOT NULL) OR (STATUS <> 'VERIFIED'))`.
- **Money:** `CHK_… >= 0` on amounts.
- **JSON payloads:** `CHECK (jsonb_typeof(PAYLOAD) = 'object')`.
- **Foreign keys** state their delete rule. `ON DELETE CASCADE` is used only for child rows owned by the parent (profile, devices, OTPs).

**Reference:** [Identity: OTP](../component-level-design/identity-service/readme.md#3-otp) ·
[Subscription: PAYMENT](../component-level-design/subscription-management-service/readme.md#7-payment)

---

## Indexes

Each table has an **Additional Indexes** table. Primary and unique keys are already indexed, so list only the extra ones.

| Index Name                       | Definition                                                        | Purpose                                 |
|----------------------------------|-------------------------------------------------------------------|-----------------------------------------|
| IDX_OUTBOX_EVENTS_PENDING        | `INDEX (CREATED_AT) WHERE STATUS = 'PENDING'`                     | Outbox publisher picks pending events   |
| IDX_USER_SUBSCRIPTION_EXPIRATION | `INDEX (EXPIRATION_DATE) WHERE STATUS IN ('ACTIVE', 'CANCELLED')` | Expiry job finds subscriptions to close |

- Add one index per real query path: foreign key lookups, status polling, expiry cleanup.
- Pollers and jobs use **partial indexes** (`WHERE STATUS = …`), so the index stays small as completed rows pile up.
- Each index names the API or job that needs it in **Purpose**. An index without a consumer is removed.

**Reference:** [Identity: OUTBOX_EVENTS](../component-level-design/identity-service/readme.md#6-outbox_events) ·
[Subscription: USER_SUBSCRIPTION](../component-level-design/subscription-management-service/readme.md#6-user_subscription)

---

## Sensitive data

- Secrets that only need comparing are stored as hashes: `OTP_HASH VARCHAR(255)`.
- Payloads that must be read back are stored encrypted in `BYTEA` (for example, the Notification event `VALUE`).
- External credentials are never stored. Keep a reference to the Secret Provider entry instead (`SECRET_REFERENCE`).
- Error columns hold sanitized text only, with no stack traces or personal data. The design notes say so.

**Reference:** [Identity: OTP](../component-level-design/identity-service/readme.md#3-otp) ·
[Assistant: MCPS](../component-level-design/assistant-service/readme.md#1-mcps) ·
[Notification: EVENT](../component-level-design/notification-service/readme.md#1-event-table)

---

## Recurring tables

Reuse these shapes instead of inventing new ones.

=== "OUTBOX_EVENTS"

    For any component that publishes events (Transactional Outbox Pattern). The event row is written in the same transaction as the business change.

    `ID, EVENT_TYPE, PAYLOAD JSONB, STATUS (PENDING, SKIPPED, PUBLISHED, FAILED), RETRY_COUNT, PUBLISHED_AT, CREATED_AT, UPDATED_AT`
    plus a partial index on `CREATED_AT WHERE STATUS = 'PENDING'`.

    **Reference:** [Identity](../component-level-design/identity-service/readme.md#6-outbox_events) ·
    [Subscription](../component-level-design/subscription-management-service/readme.md#8-outbox_events) ·
    [Conversation](../component-level-design/conversation-service/readme.md#6-outbox_events)

=== "EVENT (inbox)"

    For any component that consumes events and must process each one once (idempotent consumer).

    `EVENT_ID` (unique), event type, correlation id, source, encrypted `VALUE`, expiry, attempt count, `STATUS`, sanitized error.

    **Reference:** [Notification: EVENT](../component-level-design/notification-service/readme.md#1-event-table)

=== "REQUESTS / TASKS"

    For long-running, multi-step workflows that span components: one `<X>_REQUESTS` row per request, and one
    `<X>_TASKS` row per participating component, with a unique key on `(REQUEST_ID, SERVICE_NAME)`.

    **Reference:** [Identity: ACCOUNT_DELETION_REQUESTS](../component-level-design/identity-service/readme.md#7-account_deletion_requests) ·
    [ACCOUNT_DELETION_TASKS](../component-level-design/identity-service/readme.md#8-account_deletion_tasks)

---

## Views

End the schema section with a **Views** block: `View required: **Yes**` or `**No**`, plus a one-line reason.

- Say **Yes** only when a business rule or multi-table join is reused by several APIs or jobs. Then give a
  `View Name | Purpose` table and a `CREATE VIEW V_<NAME> AS …` SQL block.
- Otherwise say **No**, and explain why plain table queries are enough.

**Reference:** [Subscription: V_USER_CURRENT_SUBSCRIPTION (Yes)](../component-level-design/subscription-management-service/readme.md#views) ·
[Identity (No)](../component-level-design/identity-service/readme.md#views)

---

## Entity relationship diagram

- New component pages use an inline Mermaid `erDiagram` that contains every table in the schema section, with PK/FK columns and relationships.
- Business columns are optional when they would clutter the diagram.
- Older pages keep their dbdiagram.io SVG export. See [dbdiagram.io](../tools/dbdiagram.md).

**Reference:** [Conversation: ER diagram](../component-level-design/conversation-service/readme.md#entity-relationship-diagram)

---

## Documenting a table

Each table uses this block, in this order. Copy it from the [template](../component-level-design/service-readme.md#database-schema).

````markdown
##### **1. <TABLE_NAME>**

| Column     | Data Type   | Size | Constraint   | Description               |
|------------|-------------|------|--------------|---------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Unique identifier         |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp    |

**Constraints**

| Constraint Name | Constraint Type | Definition         |
|-----------------|-----------------|--------------------|
| PK_<TABLE_NAME> | PRIMARY KEY     | `PRIMARY KEY (ID)` |

**Additional Indexes**

| Index Name | Definition | Purpose |
|------------|------------|---------|

**Design notes:** <optional: retention, sensitive data, why a column is nullable>
````

---

## Checklist

- [ ] Every table has `ID`, `CREATED_AT` and `UPDATED_AT`.
- [ ] Names are `UPPER_SNAKE` and avoid reserved words. Constraints and indexes use the prefixes above.
- [ ] Every status column has a matching `CHK_… IN (…)` constraint, with the same values as its description.
- [ ] Every foreign key states its `ON DELETE` rule.
- [ ] Every extra index names the API or job that needs it.
- [ ] No plain-text secrets. Payloads that must be read back are encrypted.
- [ ] The ER diagram contains every table in the schema section.
- [ ] The Views block says Yes or No, with a reason.

---

## Known deviations in existing pages

!!! warning "To be aligned"
    These were found while writing this guideline. They are left as-is until each page is next edited.

    | Page                                 | Deviation                                                                               | Rule                        |
    |--------------------------------------|-----------------------------------------------------------------------------------------|-----------------------------|
    | Subscription                         | Table named `LIMIT`, an SQL reserved word that needs quoting in PostgreSQL              | [Naming](#naming)           |
    | Subscription, Conversation, Identity | Mix of singular (`PLAN`, `MESSAGE`, `OTP`) and plural (`USERS`, `MCPS`) table names     | [Naming](#naming)           |
    | Identity                             | `FK_ACCOUNT_DELETION_TASKS_REQUEST` references `account_deletion_requests` in lowercase | [Naming](#naming)           |
    | Notification                         | Constraint definitions are not in backticks                                             | [Constraints](#constraints) |
