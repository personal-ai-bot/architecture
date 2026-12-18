# Documentation Patterns: Personal AI Assistant Architecture Repo

Working notes from a full read of `docs/` (2026-12-17). This is the input for the future skill(s).
It is not published: it sits outside `docs/`.

---

## 1. Repository layout pattern

```
docs/
  index.md                          # Landing page: app name, tagline, links to sections
  requirement/<year>/<name>.md      # Product requirements (PRD), year-bucketed
  high-level-design/readme.md # HLA + docs/*.png|svg diagrams
  component-level-design/
    readme.md                       # Index of services (manual list)
    service-readme.md               # TEMPLATE for a service factsheet
    general-guidelines/readme.md    # Cross-service NFRs, security and API defaults
    <service-name>-service/
      readme.md                     # The factsheet
      docs/                         # Diagram sources + exports
        <flow>.mmd   -> <flow>.svg  # Mermaid sequence diagrams
        er-diagram.txt -> er-diagram.svg  # dbdiagram.io DBML
  guidelines/                       # api-, event-, background-job-, coding-guidelines.md
  adr/<year>/<service>.md           # Early per-service API inventories (see §8)
mkdocs.yml                          # Material theme, explicit nav (strict build)
```

Rules that apply everywhere:
- Folder names are kebab-case. Each section's landing page is `readme.md`, and `navigation.indexes` turns it into the section page.
- Diagrams live in a sibling `docs/` folder. Commit the source (`.mmd` / `.txt`) and the exported `.svg` (or `.png` for the HLA) side by side.
- Every new page needs a manual entry in `mkdocs.yml` `nav:` and in the parent `readme.md` index.
- Year-bucketing (`2026/`) is used for requirements and ADRs.

---

## 2. Markdown style pattern

- H1 = document title (`# <Name> Service`). One H1 per file.
- Long docs get a **Table of Contents** right after the H1, written as a nested bullet list of `[Title](#slug)` links (GitHub-style slugs, matching the mkdocs `toc.slugify` config).
- Major H2 sections are separated by `---`.
- **Tables are the main way information is presented.** Key/value tables use a bold attribute column: `| **Attribute** | Value |`.
- Tables are column-aligned (padded pipes), the way IntelliJ formats them.
- Enumerated tables use an `ID` / `SI No` column with zero-padded numbers (`01`, `02`, …).
- Payload examples go in fenced ```` ```json ```` blocks, introduced by bold labels:
  `**Request Payload**:`, `**Response Payload**:`, `**Kafka Success Payload**:`, `**Kafka Failure Payload**:`.
  The literal `None` / `NA` is used when there is no payload.
- Placeholders are written as `<angle-brackets>` (`<user id>`, `<env>`, `<CorrelationId>`). In templates, `<>` means "fill in the name".
- Enum values are UPPER_SNAKE (`PENDING_VERIFICATION`). JSON fields are camelCase.
- Free-form notes appear as `**Note:**`, `**Design notes:**`, or an `Important Considerations` heading.

---

## 3. Service factsheet pattern (`component-level-design/<svc>/readme.md`)

The template is `component-level-design/service-readme.md`. Section order is fixed:

1. **Introduction**: 1–3 bullets or sentences describing the service's purpose.
2. **Requirements**
   - Functional: `| ID | Description |` (local IDs `01…`)
   - Non-Functional: `| ID | Category | Description |`. Only service-specific NFRs go here; shared ones live in `general-guidelines`.
3. **Responsibility and boundary definition**: either a matrix `| Responsibility | <This Service> | <External system> |` with Yes / No / Partially values (Identity vs IAM), or bullet lists of responsibilities plus a boundary (Notification).
4. **Technology and architecture decisions**
   - Technology Decisions: `| SI No | Decision Area | Decision Taken |`. Baseline rows are Java/Spring Boot, AWS RDS, Redis, AWS Secrets Manager, AWS Parameter Store, Kafka. Service-specific rows are added on top (Cognito, SES).
   - Architecture Decisions: Microservices, REST (sync+async).
   - `<Service> Decisions`: service-specific decisions (e.g. "Use Transactional Outbox Pattern").
5. **Detailed Design**
   - **Database Design**
     - *Chosen Database*: a fixed 11-row requirement table (ACID, CAP, Structured, Read/Write heavy, HA, Multi-AZ, Read Replicas, Backups, PITR, Encryption, Multi-region DR), followed by 3–4 bullets justifying the choice and naming the engine ("Amazon RDS for PostgreSQL").
     - *Entity Relationship Diagram*: `![...](./docs/er-diagram.svg)`
     - *Database Schema*: one block per table, headed `##### **N. TABLE_NAME**` and containing:
       - Columns: `| Column | Data Type | Size | Constraint | Description |`
       - `**Constraints**`: `| Constraint Name | Constraint Type | Definition |`
       - `**Additional Indexes**`: `| Index Name | Definition | Purpose |`
       - optional `**Design notes:**`
   - **API Specifications**: see §4. The Health Check API always comes first.
   - **Topic Specifications**: see §5.
   - **Scheduled Jobs**: see §6.
   - **Sequence Diagrams**: see §7.
6. **Important Considerations** (optional, cross-cutting)
7. **Dependencies**
   - Application Services: `| Attribute | Description |` (other internal services), or `NA`
   - Infrastructure Service: same shape (Secret Service, Configuration Service, SQL Database, Email Service, IAM…)

### DB naming conventions (from schema tables + old `Coding-Guidelines.md`)
- Tables, columns, constraints and indexes are UPPERCASE.
- Every table has `ID UUID PK`, `CREATED_AT`, and `UPDATED_AT`. Status columns get a `CHECK (… IN (…))` constraint.
- Constraint names: `PK_<TABLE>`, `UK_<TABLE>_<COL>`, `FK_<TABLE>_<REF>`, `CHK_<TABLE>_<COL>` (Identity) / `CK_` (Notification), `IDX_<TABLE>_<COL>`.
- Recurring tables: `OUTBOX_EVENTS` (transactional outbox), an inbound `EVENT` table for idempotent consumers, and `*_REQUESTS` / `*_TASKS` for long-running workflows.
- Sensitive values are stored hashed (`OTP_HASH`) or encrypted (`VALUE BYTEA (Encrypted)`).

---

## 4. API specification pattern

Each API is headed `#### <Verb Noun> API` and contains an attribute table, followed by the request and response payloads.

| Attribute (canonical set, union of guideline + factsheets) |
|---|
| Protocol · Method · Endpoint · Timeout · Authentication · Authorization · Caching · Audit · Synchronous/Asynchronous · Number of request per second · Idempotency · Pagination · Internal/External · Read/Write Heavy · Success Http Status Code |

- Endpoint shape: `/<service-differentiator>/api/v<N>/<resource>` (e.g. `/identity/api/v1/registrations`). Internal endpoints are prefixed `/internal/`.
- Health check: `GET /internal/<svc>/api/v1/health` → `{"status":"UP"}`.
- Multiple response variants are listed as bullets (`- Response — OTP challenge initiated (200 OK)`), each followed by its JSON.
- A `**Note**:` explains delegation, e.g. when refresh is handled by the gateway or IAM.
- Cross-cutting defaults (headers, error format, status codes, camelCase, HTTPS) are defined once in `guidelines/api-guidelines.md` and not repeated per API.

---

## 5. Topic / event specification pattern

Each topic is headed `#### <Name> Topic` and contains this attribute table:
`Topic Name · Consumer Name · DLQ Name · Idempotency · Audit · Read/Write Heavy · Batch Supported · Key`

- Naming:
  `paia.<event-category>.<env>.topic` (+ Owner row), `paia.<consumers>.<event-category>.<env>.consumer`, `paia.<consumers>.<event-category>.<env>.dlq` (updated 2026-12-18)
- Key: a stable business id with its reason given inline ("User Id (So that user emails are sent in sequence)").
- Envelope (`guidelines/event-guidelines.md` §3): `headers.X-Correlation-ID`, `key`,
  `value{eventId, eventType, eventSchemeVersion, source, timestamp, expiryTimestamp, data, error[]}`.
- Two payloads are always shown: **Success** and **Failure**. The failure response's eventType is the original with `_RESPONSE` appended.
- Reliability patterns used: Transactional Outbox (producer), an EVENT table with a unique EVENT_ID (consumer idempotency), DLQ, and a retry job.

---

## 6. Scheduled job pattern

- ID: `<SVC-ABBR>-BG-<NN> <Title>` (e.g. `NS-BG-01`, `IDS-BG-03`). Abbreviations seen: IDS, NS, CMS, SMS.
- Attribute table (from `background-job-guidelines.md`, plus `Description` in factsheets):
  `Job Name · Purpose · Description · Interval / Schedule · Timezone · Leader election required · Execution Mode · Distributed Lock Required · Execution Timeout · Retry Policy · Failure Handling · Idempotency · Batch Size · Concurrency · Monitoring and Alerting · Audit`
- Typical jobs per service: expired-data cleanup, outbox retry, failed-event retry, and cleanup of incomplete workflows.
- Defaults: UTC, Daily or 1 minute, leader election + lock for single-instance jobs, "Log and Skip" on failure.

---

## 7. Sequence diagram pattern

- Each flow is headed `#### <Flow Name>` (or `#### <Flow Name> Flow`), followed by the image `![<Flow Name>](docs/<flow>.svg)`.
- Then comes a **numbered step narrative**, one line per arrow, actor-first ("Identity Service validates…").
- Larger flows are split into sub-flows `##### 1. …`, `##### 2. …`, and branches are nested `###### 4.1 Valid OTP` / `4.2 Invalid OTP`. Inline branches are written as `- **On success:**` / `- **On failure:**`.
- Flows end with `Important Considerations` and/or `**Note:**`.
- Mermaid source conventions: `sequenceDiagram` + `autonumber`, `actor User`, `participant X as Long Name`. Alternatives are drawn with `alt / else / end`, and replies use `-->>`.
- ER source: dbdiagram.io DBML (`Table X { COL type [pk, not null, unique] }` with `indexes {}`), with a `// N. Name` comment above each table.

---

## 8. "ADR" folder pattern (legacy)

`adr/2026/*.md` files are **not** ADRs (there is no context, decision, or consequences). They are early per-service API inventories:
- `# <X> Management Service` → `## API Guidelines` (header tables repeated) → `## API Design` → `### <ABBR>-API-NN <Title>` with the attribute table only. `## Background JOB` → `### <ABBR>-BG-NN`.
- IDs: `UMS, NMS, KMS, CMS, FMS, SMS, AOS, AiAMS` + `-API-00` (health) …
- They are superseded by factsheets for Identity (UMS) and Notification (NMS). The remaining services (Knowledge, Conversation, File, Subscription, AI Orchestration, AI Assistant) exist **only** here, and are not in nav.

---

## 9. Requirements (PRD) pattern

- Opens with an H1, a TOC, and `## 1. Product Overview` with a key/value table, description, and objectives.
- `# 2. Functional Requirements` → `## FR-NN: <Area>` → bullets written as "Users should be able to…" / "The platform should…", with optional `###` sub-areas.
- `# 3. NFR` table: `| ID (NFR-NN) | Category | Requirement |`.
- `# 4. Security`, `# 5. MVP scope` (MVP / Post-MVP), `# 6. Pending decisions` table `| PD-NN | Area | Decision Required | Status |`.
- `# 7. Design principles`, `# 8. Status lifecycle` (Proposed / Accepted / Needs Clarification / Deferred / Rejected) and ID prefixes (PR, FR, NFR, SEC, INT, PD).

---

## 10. Guideline doc pattern (`guidelines/*.md`)

- `# <Topic> Guidelines` → numbered `## N. <Area>` sections → imperative bullets using "must" / "should" / "avoid".
- Includes **attribute templates** (tables of "Attribute | allowed values") that factsheets copy. This makes the guidelines the source of truth for the factsheet tables.

---

## 11. Inconsistencies found (fix candidates)

| # | Where | Issue |
|---|-------|-------|
| 1 | HLA, general-guidelines, api-guidelines, event-guidelines, factsheet topics | **Four different error formats**: `error[]` array vs flat object with `error{}`, `technical_error` with or without `component`, `error` vs `errors`, `correlationId` present or absent |
| 2 | Headers | `X-Correlation-Id` (API) vs `X-Correlation-ID` (events) |
| 3 | event-guidelines | `eventSchemeVersion` is probably meant to be `eventSchemaVersion`. It is also missing from the template's success payload and from Notification's success payload |
| 4 | Topic naming | Guideline: events are past tense. Actual topic: `send-email-notification` (a command) |
| 5 | API table | The guideline has Protocol + Timeout. The template has neither and lacks Success Http Status Code. Factsheets add "Number of request per second", which is not in the guideline |
| 6 | Identity Registration API | `201 ACCEPTED`, but the sequence narrative says `202 Accepted` |
| 7 | Template `service-readme.md` | Leaks Identity specifics: responsibility header "Identity Service / IAM", `IDS-BG-01 Expired OTP cleanup`, `USER_PARTIALLY_REGISTERED`, "user and device data" |
| 8 | Identity jobs | `IDS-BG-04` is used twice |
| 9 | DB schema | Size `16 bytes` vs `-`; `TIMESTAMP` vs `TIMESTAMPTZ`; `CHK_` vs `CK_` prefix |
| 10 | Notification | Design note references a `TEMPLATE_VERSION` column that doesn't exist; DB text says "for identity service Database" (copy-paste) |
| 11 | Health endpoint | `/internal/<svc>/api/v1/health` (factsheets) vs `/<svc>/api/v1/health` (ADRs) |
| 12 | NFR latency | PRD NFR-02: P95 300 ms. general-guidelines: P95 500 ms |
| 13 | Service names | HLA "Asset / Assistant / Orchestration / Usage / Memory / Audit Service" vs ADR "File / AI Assistant Mgmt / AI Orchestration Mgmt" vs factsheet "Identity" (ADR: "User Management"). HLA's "Assistant Service" description reads like a workspace/org service |
| 14 | ADR files | `conversation-management-service.md` and `service-template.md` have the wrong H1; `POS-API-01` in AOS; `UMS-API-01` in KMS template |
| 15 | Duplicates / strays | `docs/Coding-Guidelines.md` (Lombok rules not merged into `guidelines/coding-guidelines.md`); empty `adr/readme.md`; `requirement/readme.md` removed from nav but still linked from `index.md`; `example.md` at root |
| 16 | Traceability | Factsheet FR IDs (`01`) don't link back to PRD `FR-NN`, although PRD §8 asks for traceability |
| 17 | Typos | "Manege", "SI No" (→ "Sl No"/"S.No"), "Constrains", "Http" |
| 18 | general-guidelines | API Guidelines section duplicates (and diverges from) `guidelines/api-guidelines.md` |
