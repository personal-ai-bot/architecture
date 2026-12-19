# Factsheet Conventions

These are the house rules behind the bundled template and guidelines. They cover what the template shows only implicitly. If the project's existing factsheets consistently do something differently, follow the project and mention it. Examples name services from the sample project in `assets/examples/`; substitute your own.

## Contents
1. Markdown style
2. Requirements and boundary
3. Decisions
4. Database design
5. API specifications
6. Topic specifications
7. Scheduled jobs
8. Sequence diagrams
9. Self-check

---

## 1. Markdown style

- Major H2 sections are separated by `---`. No hand-written Table of Contents: Material renders one on the right from the headings. In-page links use GitHub-style lowercase slugs.
- **Reader-facing naming**: our deployables are *components* (`# Identity Component`, "the component"); external or infrastructure dependencies are *providers* (`IAM Provider`, `Email Provider`, `Secret Provider`). Machine names keep `-service`: folder names, URLs, JSON `source` values. Diagrams keep "Service" too: Mermaid participants and `.mmd` files say `Identity Service`, `IAM Service`; the narrative under the diagram says component/provider. Keep `Microservice architecture` (style name) and product names (`Amazon Simple Email Service`).
- Key/value tables use a bold attribute column (`| **Method** | POST |`). Enumerated tables use zero-padded IDs (`01`, `02`).
- Placeholders are `<angle-brackets>`. Enum values are `UPPER_SNAKE`. JSON fields are `camelCase`.
- Payloads are content tabs: `=== "Request"` / `=== "Response"` for APIs, `=== "Kafka Success"` / `=== "Kafka Failure"` for topics. Tab body (text or fenced JSON) is indented 4 spaces. Write `None` when there is no body.
- Free-form commentary goes in a `!!! note` admonition (body indented 4 spaces), or an `Important Considerations` heading for section-level invariants. Use `!!! warning` only for things that break correctness or security if ignored. If the site isn't Material for MkDocs, use the project's equivalent (plain `> **Note:**` blockquotes, bold labels instead of tabs).

## 2. Requirements and boundary

- **Functional requirements**: one capability per row, phrased as a short verb phrase ("Register using email and password"). Derive them from the PRD `FR-NN` bullets, but keep only what this service owns.
- **NFRs**: list only service-specific ones (e.g. "Passwords must be hashed and salted"). Availability, latency, RTO/RPO and similar already live in General Guidelines.
- **Responsibility matrix**: use it when an external system shares the domain (Identity vs IAM, Subscription vs payment provider, Knowledge vs vector DB / model provider). Cell values are `Yes`, `No`, `Partially (<who does the rest>)`, or a short phrase. When there is no counterpart, use the bullet style from the Notification factsheet: `### <Service> responsibilities` followed by `### Boundary definition`.

## 3. Decisions

- **Technology**: keep the template's baseline rows (the bundled template has Java/Spring Boot, AWS RDS, Redis, AWS Secrets Manager, AWS Parameter Store, Kafka; replace them with the project's stack if its other factsheets differ) and append service-specific rows (AWS Cognito, AWS SES, S3, a vector DB…). Remove Redis or Kafka only if the service really doesn't use them.
- **Architecture**: keep the two baseline rows.
- **`<Service> Decisions`**: patterns chosen and why. Recurring ones are "Transactional Outbox Pattern for <event> publish", idempotent consumer via an `EVENT` table, async processing via `202 ACCEPTED` plus a result event, and soft delete with a cleanup job.

## 4. Database design

The database guideline (the project's, else `assets/guidelines/database-guidelines.md`) is the source of truth for table rules; the summary below is the factsheet-specific layout. If they disagree, the guideline wins.

**Chosen Database**: the 11-row table, followed by 3–4 bullets: why relational (or not), which characteristics matter (ACID for the outbox, unique constraints for idempotency), the workload, and the engine sentence "We can go with <engine, e.g. Amazon RDS for PostgreSQL> for the <Name> Service database."

**Per table**: a `##### **N. TABLE_NAME**` heading followed by Columns, `**Constraints**`, `**Additional Indexes**`, and optionally `**Design notes:**`.

| Rule | Detail |
|------|--------|
| Case | Tables, columns, constraints and indexes are UPPERCASE. Table names are plural nouns or established names (`USERS`, `OUTBOX_EVENTS`, `EVENT`) |
| Mandatory columns | `ID UUID PK`, `CREATED_AT TIMESTAMPTZ NOT NULL`, `UPDATED_AT TIMESTAMPTZ NOT NULL` |
| Types | `UUID`, `VARCHAR`, `TEXT`, `INTEGER`, `BOOLEAN`, `TIMESTAMPTZ` (always tz-aware, UTC), `JSONB`, `BYTEA` (encrypted blobs), `INET` |
| Size column | Max chars for `VARCHAR`; `-` for fixed or unbounded types |
| Constraint names | `PK_<TABLE>`, `UK_<TABLE>_<COLS>`, `FK_<TABLE>_<REF>`, `CHK_<TABLE>_<COL>`; indexes are `IDX_<TABLE>_<COLS>` |
| Definitions | In backticks: `` `FOREIGN KEY (USER_ID) REFERENCES USERS(ID) ON DELETE CASCADE` `` |
| Status/enum columns | List the values in the column description and add a matching `CHK_… IN (…)` constraint. The two lists must be identical |
| Counters | `DEFAULT 0` plus `CHK_… >= 0` |
| Sensitive data | Store hashes (`OTP_HASH`) or encrypted `BYTEA`. Error columns hold sanitized text only, and the design notes say so |
| Indexes | One per real query path (FK lookups, status polling, expiry cleanup). Use partial indexes for pollers: `INDEX (CREATED_AT) WHERE STATUS = 'PENDING'` |

**Recurring tables** (reuse their shape from `assets/examples/`):
- `OUTBOX_EVENTS` (the service publishes events): `EVENT_TYPE, PAYLOAD JSONB, RETRY_COUNT, STATUS (PENDING, SKIPPED, PUBLISHED, FAILED), PUBLISHED_AT`.
- `EVENT` (the service consumes events and needs idempotency): `EVENT_ID UK`, topic, correlation id, encrypted value, expiry, attempt count, status.
- `<X>_REQUESTS` / `<X>_TASKS`: long-running, multi-step workflows such as account deletion.

**ER diagram**: an inline `erDiagram` block containing every table in the schema section, with its PK/FK columns and relationships. Business columns are optional when they would clutter the diagram. The section is two content tabs: `=== "Diagram"` (the `erDiagram`, or an existing image) and `=== "DBML (er-diagram.txt)"`, which embeds `<component folder>/docs/er-diagram.txt` with a `--8<--` snippet inside a ```` ```text ```` fence. Generate that file from the schema tables with `scripts/tables_to_dbml.py <factsheet.md> -o <component folder>/docs/er-diagram.txt` and regenerate it whenever a table changes; never edit it by hand.

**Views**: end the schema section with a `**Views**` block stating `View required: **Yes**` or `**No**` plus a one-line reason. Say Yes only when a business rule or multi-table join is reused by several APIs/jobs; then give a `View Name | Purpose` table and a `CREATE VIEW V_<NAME> AS ...` SQL block per view.

## 5. API specifications

- `#### <Verb/Noun> API` heading (e.g. `#### Create Knowledge Base API`). The Health Check API always comes first.
- Use every row of the API guideline's attribute table, in its order and with its labels (`check_tables.py` verifies this).
- Endpoint: `/<service>/api/v1/<plural-resource>[/{id}][/<action>]`. Internal-only endpoints are prefixed `/internal/`. Use REST resource nouns rather than verbs where possible (`/registrations`, not `/register`).
- Status code values: `200 OK`, `201 CREATED`, `202 ACCEPTED`, `204 NO_CONTENT`. **The code must match the narrative**: if the flow is async, it's 202.
- Pagination is `Yes` only for GET/QUERY list endpoints. Otherwise it's `NA`.
- Audit is `Yes` for state changes on user data, auth events, and anything payment-related.
- Idempotency for POST: say how it's achieved (e.g. natural unique key, `Idempotency-Key` header) in a `!!! note` when it isn't obvious.
- Payloads: realistic example values, camelCase. For multiple outcomes, write a bullet per variant (`- Response — OTP challenge initiated (200 OK)`) followed by its JSON. Don't redefine headers or the error format; the guidelines cover them.
- If the gateway or another service actually serves the endpoint, add a `!!! note` explaining that.

## 6. Topic specifications

- `#### <Event Name> Topic` heading. Write one topic section per topic the service **owns or consumes**.
- `<project>` in the event guideline is the project short name from the project profile (SKILL.md, Step 0): an existing prefix, else the lowercase initials of the project name. The examples below use `paia` (*Personal AI Assistant*).
- Names: `<project>.<event-category>.<env>.topic`, `<project>.<consumers>.<event-category>.<env>.consumer`, `<project>.<consumers>.<event-category>.<env>.dlq`, where `<consumers>` is the consuming service (e.g. `paia.notification.send-email-notification.<env>.consumer`). Always use the literal `<env>`, never `dev`.
- After the topic attribute table, add the **Event Ownership** table (event-guidelines §13) and the **Partition Configuration** table (§15) in the template's shape. Use the guideline defaults (RF 3, min ISR 2, `acks=all`, cleanup `delete`) unless the input says otherwise.
- Topic names carry no producer, so every topic table has an **Owner** row right after Topic Name. A shared inbox topic that several services publish to (e.g. `send-email-notification`) is owned by its consumer. Check other factsheets before naming a topic: the same category name means the same topic.
- Event names are past tense business facts (`subscription-activated`, `file-uploaded`), not commands.
- Key: a stable business id, with the reason in brackets: `User Id (So that user emails are sent in sequence)`.
- Payloads use the full envelope from event-guidelines: `X-Correlation-Id`, `eventId`, `eventType`, `source`, `timestamp`, `expiryTimestamp`, `data`. The failure/result event uses eventType `<EVENT_TYPE>_RESPONSE` with `data.status` and `errors[]`, in the shape shown in the template.
- Never put passwords, tokens or OTPs in `data` unless the event's whole purpose requires it (the OTP email). If you do, flag it in Design notes.
- Producer side: the outbox table, an outbox retry job, and an outbox cleanup job.
- Consumer side: the `EVENT` table, a failed-event retry job, and DLQ handling described in the flow.

## 7. Scheduled jobs

- Heading is the job title only (`#### Expired OTP cleanup`), with no job ID, and unique within the file. Refer to a job by linking its heading: "the [Expired OTP cleanup](#expired-otp-cleanup) job" (another page: `../<folder>/readme.md#<slug>`).
- Use all 16 attribute rows. `Description` holds the exact selection criteria (e.g. "STATUS = FAILED AND RETRY_ATTEMPT_COUNT < :maxRetryCount, batch of 100").
- Defaults: Timezone UTC; single-instance jobs use leader election + a distributed lock, Execution Mode `Single instance`, timeout `60 seconds`, failure handling `Log and Skip`, Idempotency `Yes`.
- Every retention rule in the requirements (e.g. "keep conversations 180 days") and every expiry column implies a cleanup job. Every outbox or failed-event table implies a retry job.

## 8. Sequence diagrams

- `#### <Flow Name> Flow` heading, then an inline ```` ```mermaid ```` `sequenceDiagram` block with `autonumber`, `actor User`, `participant X as Long Name`, `alt/else/end` for branches, and `-->>` for replies.
- Participant names: `Web Application`, `<Name> Service`, `PostgreSQL`, `Message Broker` / `Kafka`, plus external systems by role (`IAM Service`, `External Email Service (AWS SES)`).
- Follow it with a numbered narrative, one step per arrow, actor first ("Identity Component validates the registration details."). Show DB transactions as a nested list under one step.
- Branches are written as `- **On success:**` / `- **On failure:**`, or as `###### 4.1 Valid OTP` sub-headings for big flows.
- Cover at least: each write API's main flow, each async/event flow end to end (outbox → broker → consumer → result event), and the failure path.
- End with a `!!! note` or an `Important Considerations` block for invariants (idempotency, retry safety, data ownership).

## 9. Self-check (run before reporting)

- [ ] Section order matches the template, no hand-written ToC, payloads are in content tabs, and the site build passes.
- [ ] Every FR maps to at least one API, topic or job, and every API traces back to an FR.
- [ ] Every table appears in the ER diagram, and every FK has a constraint row.
- [ ] Enum values are identical in the column description, the CHECK constraint, and the narrative.
- [ ] Success status codes agree with the sequence narratives (sync vs async).
- [ ] Every produced event has an outbox; every consumed event has idempotency, a DLQ, and a retry path.
- [ ] Job titles are unique, carry no job ID, and every expiry or retention column has a cleanup job.
- [ ] Topic names follow `<short-name>.<event-category>.<env>.topic` with the project short name (never a bare `<project>`) and have an Owner row; each topic has Event Ownership and Partition Configuration tables; API and job tables pass `check_tables.py`; headers use `X-Correlation-Id`; no `dev`, `X-Correlation-ID` or `eventSchemaVersion` / `eventSchemeVersion`.
- [ ] No copy-paste leaks from another service (search for names from `assets/examples/`, e.g. "Identity", "OTP", "USER_PARTIALLY_REGISTERED", and from the factsheet you used as a model).
- [ ] The Dependencies sections list every service and infra component that appears in the flows.
- [ ] The table formatter has been run and the site build passes.
