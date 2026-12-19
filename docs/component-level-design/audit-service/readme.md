# Audit Component


## Introduction

- The Audit Component provides centralized audit logging for the platform. Every platform component publishes audit events to one common Kafka topic; the Audit Component consumes them and keeps an immutable, append-only record of security-sensitive and important user activities.
- It lets authorized administrators search and view audit records for security investigations, operational monitoring and compliance.
- Producer components own the business decision of *what* is audited. The Audit Component owns ingestion, validation, immutable persistence, authorized retrieval and, in a later iteration, archival to object storage.

---

## Requirements

### Functional Requirements

| ID | Description                                                                                                                              |
|----|------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Consume audit events published by all platform components on the [Audit Details Topic](#audit-details-topic)                             |
| 02 | Validate the structure of every audit event; send invalid or unprocessable events to the DLQ                                             |
| 03 | Ignore duplicate deliveries of the same event (event ID based idempotency)                                                               |
| 04 | Register unknown action names automatically; producers never register actions manually                                                   |
| 05 | Store audit records append-only: no update or delete operations, through the API or in normal application workflows                      |
| 06 | Record user activities and security-sensitive operations with actor, action, resource, timestamp and outcome                             |
| 07 | Record integration configuration and tool execution activities (MCP configuration, agent, skill, tool and model executions)              |
| 08 | Provide authorized administrators with a search API over audit records (filters and cursor pagination)                                   |
| 09 | Enforce role-based access and access scope on every search; a user ID in the query is never proof of authorization                       |
| 10 | Record administrative access to the Audit Component itself                                                                               |
| 11 | Follow the applicable audit retention policy; archival of historical records to low-cost object storage is planned for a later iteration |


### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). List only component-specific NFRs here.

| ID | Category          | Description                                                                                                                                            |
|----|-------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Write throughput  | The component is write heavy: prioritize insert throughput and keep only the indexes the search API needs, because every extra index raises write cost |
| 02 | Immutability      | The application database role has only INSERT and SELECT; a separate administrative role owns the schema and partition management                      |
| 03 | Durability        | No audit event is lost during a database outage: the Kafka offset is committed only after the database transaction commits                             |
| 04 | Data minimization | Audit records hold only the metadata needed for audit and investigation; never passwords, OTPs, tokens, API keys, secrets, prompts or model responses  |
| 05 | Search abuse      | Search APIs apply rate limits, a maximum page size and a maximum date range                                                                            |
| 06 | Transport         | TLS for API and Kafka communication; database and object storage encrypted at rest                                                                     |
| 07 | Observability     | Logs carry correlation and event IDs but never audit payload contents                                                                                  |

---

## Responsibility and boundary definition

| Responsibility                                                        | Audit Component                         | Producer Components | Identity Component           |
|-----------------------------------------------------------------------|-----------------------------------------|---------------------|------------------------------|
| Decide which activities are audited and name the actions              | No                                      | Yes                 | Yes (for its own activities) |
| Publish audit events in the standard contract                         | No                                      | Yes                 | Yes (for its own activities) |
| Keep passwords, OTPs, tokens, secrets and prompts out of audit events | Partially (stores only contract fields) | Yes                 | Yes                          |
| Consume, validate and deduplicate audit events                        | Yes                                     | No                  | No                           |
| Register action names                                                 | Yes (automatic)                         | No                  | No                           |
| Immutable audit record storage                                        | Yes                                     | No                  | No                           |
| Authorized audit search and retrieval                                 | Yes                                     | No                  | No                           |
| Authenticate users and issue role claims                              | No                                      | No                  | Yes                          |
| Archival to object storage, restoration, historical analytics         | No (later iteration)                    | No                  | No                           |
| Define the audit retention policy                                     | No (follows the applicable policy)      | No                  | No                           |

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area            | Decision Taken                     |
|--------------------------|------------------------------------|
| Backend framework        | Java, Spring Boot                  |
| Database                 | AWS RDS for PostgreSQL             |
| Cache                    | Not used                           |
| Secret Management        | AWS Secrets Manager                |
| Configuration Management | AWS Parameter Store                |
| Messaging Provider       | Kafka                              |
| Object Storage           | AWS S3 (archival, later iteration) |
| Authentication           | Platform IAM (Identity Component)  |
| Authorization            | Role-based access control          |

### Architecture Decisions

| Decision Area              | Decision Taken                                                                                                                                                                     |
|----------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture     | Microservices                                                                                                                                                                      |
| API communication          | REST APIs (Synchronous)                                                                                                                                                            |
| Asynchronous communication | Event-Driven Architecture over Kafka: consumes `paia.audit-details.<env>.topic`; produces no topics, so no outbox. Consumes idempotently (`PROCESSED_EVENTS`) with a DLQ and retry |
| Event delivery             | At-least-once (producer outbox where the producer has one + idempotent consumer)                                                                                                   |

### Audit Component Decisions

| Decision Area       | Decision Taken                                                                                                                                                                                                                               |
|---------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Service ownership   | One centralized Audit Component for all platform components                                                                                                                                                                                  |
| Action ownership    | Producer components define action names and their business meaning; the Audit Component only validates and stores them                                                                                                                       |
| Topic ownership     | The Audit Component owns the schema of the shared `paia.audit-details.<env>.topic`, which every component publishes to (a shared inbox topic is owned by its consumer)                                                                       |
| Event format        | Standard event envelope; `eventType` is `AUDIT_ACTIVITY_RECORDED`, `timestamp` is the time the activity occurred, and `data.action` carries the action name                                                                                  |
| Action registration | Unknown action names are registered automatically with an atomic `INSERT … ON CONFLICT (NAME) DO NOTHING`, then read back; the unique `ACTION.NAME` prevents duplicates under concurrency                                                    |
| Persistence         | Append-only. No update or delete API and no update or delete queries in normal workflows. The application role has INSERT and SELECT only; no UPDATE, DELETE, table ownership or partition management privileges                             |
| Tamper protection   | A privileged database administrator can still change data. Independently protected backups, immutable archives and tamper-evident verification are later controls                                                                            |
| Idempotency         | `PROCESSED_EVENTS` keeps one row per event ID, inserted in the same transaction as the audit record. It gives global event ID uniqueness even though `AUDIT_DETAILS` is partitioned                                                          |
| Partitioning        | `AUDIT_DETAILS` is range-partitioned by `ACTION_TIME`, one partition per month, from the first release, plus a `DEFAULT` partition for out-of-range times. The [Partition maintenance](#partition-maintenance) job creates future partitions |
| Mandatory columns   | `AUDIT_DETAILS` and `PROCESSED_EVENTS` have `CREATED_AT` but no `UPDATED_AT`: their rows are never updated. This is a deliberate exception to the [database guideline](../../guidelines/database-guidelines.md#mandatory-columns)            |
| Stored fields       | Only the contract fields are stored. Unknown optional fields are tolerated but not persisted, so stray data in an event is never kept                                                                                                        |
| Pagination          | Cursor-based, ordered by `ACTION_TIME DESC, ID DESC`. Deep offset pagination becomes expensive as the table grows                                                                                                                            |
| Self audit          | Searches are audited. The Audit Component writes its own record directly to its database (`SOURCE = audit-service`), without a Kafka round trip                                                                                              |
| Historical storage  | PostgreSQL stays the active search store; object storage becomes the long-term archive in a later iteration (see [Archival (later)](#archival-later))                                                                                        |
| Retention           | Follows the applicable audit retention policy (not yet defined)                                                                                                                                                                              |

---

## Detailed Design

### Database Design

#### Chosen Database

| Attribute                             | Requirement                   |
|---------------------------------------|-------------------------------|
| **ACID**                              | Yes                           |
| **CAP**                               | Consistency over Availability |
| **Structured / Unstructured**         | Structured                    |
| **Read Heavy / Write Heavy**          | Write Heavy                   |
| **High Availability**                 | Yes                           |
| **Multi-AZ support**                  | Required                      |
| **Read Replicas**                     | Required                      |
| **Automated backups**                 | Required                      |
| **Point in time recovery**            | Required                      |
| **Encryption at rest and in transit** | Required                      |
| **Multi-region disaster recovery**    | Required                      |

- Audit ingestion is write heavy and must never lose or duplicate a record. A relational database gives reliable transactional inserts with ACID guarantees, time-based table partitioning, indexing for the search queries, and mature backup and recovery.
- We can go with Amazon RDS for PostgreSQL for the Audit Component database.

#### Entity Relationship Diagram

=== "Diagram"

    ```mermaid
    erDiagram
        ACTION ||--o{ AUDIT_DETAILS : "classifies"
        PROCESSED_EVENTS ||--|| AUDIT_DETAILS : "deduplicates (same EVENT_ID)"
        ACTION {
            UUID ID PK
            VARCHAR NAME UK
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        AUDIT_DETAILS {
            UUID ID PK
            TIMESTAMPTZ ACTION_TIME PK "partition key"
            UUID EVENT_ID "producer event id, no FK"
            UUID USER_ID "owned by Identity, no FK"
            VARCHAR ACTOR_TYPE
            UUID ACTION_ID FK
            VARCHAR RESOURCE_TYPE
            VARCHAR RESOURCE_ID "owned by producer, no FK"
            VARCHAR OUTCOME
            JSONB DEVICE
            VARCHAR CORRELATION_ID "tracing id, no FK"
            VARCHAR SOURCE
            TIMESTAMPTZ CREATED_AT
        }
        PROCESSED_EVENTS {
            UUID ID PK
            UUID EVENT_ID UK
            VARCHAR SOURCE
            TIMESTAMPTZ CREATED_AT
        }
    ```

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: [`docs/er-diagram.txt`](docs/er-diagram.txt).

    ```text
    --8<-- "docs/component-level-design/audit-service/docs/er-diagram.txt"
    ```

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, JSONB, TEXT).

##### **1. ACTION**

The unique action names received from producer components. The Audit Component does not own an action's business meaning or description; each producer decides which actions it publishes.

| Column     | Data Type   | Size | Constraint   | Description               |
|------------|-------------|------|--------------|---------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Action identifier         |
| NAME       | VARCHAR     | 100  | UK, NOT NULL | Action name               |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp    |

**Constraints**

| Constraint Name | Constraint Type | Definition                                |
|-----------------|-----------------|-------------------------------------------|
| PK_ACTION       | PRIMARY KEY     | `PRIMARY KEY (ID)`                        |
| UK_ACTION_NAME  | UNIQUE          | `UNIQUE (NAME)`                           |
| CHK_ACTION_NAME | CHECK           | `CHECK (NAME ~ '^[A-Z][A-Z0-9_]{2,99}$')` |

**Additional Indexes**

None. `UK_ACTION_NAME` serves the name lookup during registration.

Example action names: `USER_REGISTERED`, `USER_LOGIN`, `USER_LOGOUT`, `USER_DELETED`, `SUBSCRIPTION_CHANGED`, `WORKSPACE_CREATED`, `MCP_CONFIGURATION_UPDATED`, `AGENT_EXECUTED`, `SKILL_EXECUTED`, `TOOL_EXECUTED`, `MODEL_EXECUTED`, `ACCESS_DENIED`.

##### **2. AUDIT_DETAILS**

The audit records. Append-only and range-partitioned by `ACTION_TIME` (monthly partitions `AUDIT_DETAILS_YYYY_MM` plus `AUDIT_DETAILS_DEFAULT`).

| Column         | Data Type   | Size | Constraint   | Description                                                      |
|----------------|-------------|------|--------------|------------------------------------------------------------------|
| ID             | UUID        | -    | PK, NOT NULL | Audit record identifier (UUIDv7)                                 |
| EVENT_ID       | UUID        | -    | NOT NULL     | Producer event identifier; unique through `PROCESSED_EVENTS`     |
| USER_ID        | UUID        | -    | NULL         | Associated user (Identity-owned, no FK); null for system actions |
| ACTOR_TYPE     | VARCHAR     | 30   | NOT NULL     | USER, ADMIN, SERVICE, SYSTEM                                     |
| ACTION_ID      | UUID        | -    | FK, NOT NULL | Reference to `ACTION`                                            |
| RESOURCE_TYPE  | VARCHAR     | 100  | NULL         | Type of the affected resource                                    |
| RESOURCE_ID    | VARCHAR     | 255  | NULL         | Identifier of the affected resource                              |
| OUTCOME        | VARCHAR     | 30   | NOT NULL     | SUCCESS, FAILURE, DENIED                                         |
| ACTION_TIME    | TIMESTAMPTZ | -    | PK, NOT NULL | Time the activity occurred; partition key                        |
| DEVICE         | JSONB       | -    | NULL         | Device and request metadata (deviceId, ipAddress, userAgent)     |
| CORRELATION_ID | VARCHAR     | 100  | NULL         | Correlation identifier across components                         |
| SOURCE         | VARCHAR     | 100  | NOT NULL     | Producer component                                               |
| CREATED_AT     | TIMESTAMPTZ | -    | NOT NULL     | Time persisted by the Audit Component                            |

**Constraints**

| Constraint Name              | Constraint Type | Definition                                                     |
|------------------------------|-----------------|----------------------------------------------------------------|
| PK_AUDIT_DETAILS             | PRIMARY KEY     | `PRIMARY KEY (ID, ACTION_TIME)`                                |
| FK_AUDIT_DETAILS_ACTION      | FOREIGN KEY     | `FOREIGN KEY (ACTION_ID) REFERENCES ACTION(ID)`                |
| CHK_AUDIT_DETAILS_ACTOR_TYPE | CHECK           | `CHECK (ACTOR_TYPE IN ('USER', 'ADMIN', 'SERVICE', 'SYSTEM'))` |
| CHK_AUDIT_DETAILS_OUTCOME    | CHECK           | `CHECK (OUTCOME IN ('SUCCESS', 'FAILURE', 'DENIED'))`          |
| CHK_AUDIT_DETAILS_DEVICE     | CHECK           | `CHECK (DEVICE IS NULL OR jsonb_typeof(DEVICE) = 'object')`    |

**Additional Indexes**

| Index Name                    | Definition                                     | Purpose                                            |
|-------------------------------|------------------------------------------------|----------------------------------------------------|
| IDX_AUDIT_DETAILS_USER_TIME   | `INDEX (USER_ID, ACTION_TIME DESC, ID DESC)`   | Search a user's audit records                      |
| IDX_AUDIT_DETAILS_ACTION_TIME | `INDEX (ACTION_ID, ACTION_TIME DESC, ID DESC)` | Filter by action and time                          |
| IDX_AUDIT_DETAILS_TIME        | `INDEX USING BRIN (ACTION_TIME)`               | Time-range searches over large, ordered partitions |

!!! note "Partitioning"
    - A partitioned table's unique constraints must include the partition key, so the primary key is `(ID, ACTION_TIME)` and global `EVENT_ID` uniqueness is kept in `PROCESSED_EVENTS`.
    - Indexes are declared on the parent table and created on every partition.
    - Monthly partitions give faster time-range queries, easier archival, cheap removal of archived partitions (`DETACH` + `DROP` by the administrative role) and less maintenance.
    - Filters on `OUTCOME` and `RESOURCE_TYPE` run within the time range on these indexes; no extra index is added, to protect insert throughput.

##### **3. PROCESSED_EVENTS**

One row per processed event ID, so that duplicate Kafka deliveries never create duplicate audit records. Inserted in the same transaction as the `AUDIT_DETAILS` row; if the transaction fails, neither is committed.

| Column     | Data Type   | Size | Constraint   | Description                            |
|------------|-------------|------|--------------|----------------------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Record identifier                      |
| EVENT_ID   | UUID        | -    | UK, NOT NULL | Producer event identifier              |
| SOURCE     | VARCHAR     | 100  | NOT NULL     | Producer component                     |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Processing (record creation) timestamp |

**Constraints**

| Constraint Name              | Constraint Type | Definition          |
|------------------------------|-----------------|---------------------|
| PK_PROCESSED_EVENTS          | PRIMARY KEY     | `PRIMARY KEY (ID)`  |
| UK_PROCESSED_EVENTS_EVENT_ID | UNIQUE          | `UNIQUE (EVENT_ID)` |

**Additional Indexes**

None. `UK_PROCESSED_EVENTS_EVENT_ID` serves the duplicate check.

**Views**

View required: **No**. The search API reads `AUDIT_DETAILS` joined to `ACTION` for the action name; no business rule is shared by several APIs or jobs.

#### Database Roles

| Role                | Privileges                                                                 | Used by                                                                |
|---------------------|----------------------------------------------------------------------------|------------------------------------------------------------------------|
| Application role    | `INSERT`, `SELECT` on all three tables. No `UPDATE`, `DELETE` or ownership | Audit consumer and search API                                          |
| Administrative role | Schema ownership, partition create / detach / drop                         | Migrations and the [Partition maintenance](#partition-maintenance) job |

Normal application operations therefore cannot modify or delete existing audit records.

#### Archival (later)

Not part of the first release. Historical records move from PostgreSQL to low-cost object storage to reduce database storage cost; PostgreSQL remains the active search store.

1. Identify records eligible for archival according to the retention policy.
2. Export the eligible monthly partition to object storage in a structured format such as Parquet.
3. Generate an archive manifest.
4. Validate the archived record count and checksums.
5. After successful verification, detach and drop the partition.
6. Keep archive metadata for later retrieval.

```text
audit/
    year=2026/
        month=01/
            audit-records.parquet
            manifest.json
```

- **Protection:** encryption at rest, object versioning, retention protection such as S3 Object Lock, manifests and checksums, restricted access. Database records are never deleted before archive verification succeeds.
- **Frequency:** annual archival is the initial proposal; the final frequency depends on database size, event volume, search needs and the retention policy.
- **Historical retrieval:** records may later be restored or queried from object storage. Retrieval and historical analytics are out of the first release.

| Later job             | Purpose                                   | Priority |
|-----------------------|-------------------------------------------|----------|
| Audit archival        | Export eligible records to object storage | High     |
| Archive verification  | Validate record count and checksums       | High     |
| Database cleanup      | Remove verified archived partitions       | High     |
| Retention enforcement | Apply the approved retention policy       | High     |
| Archive retrieval     | Restore or query historical audit records | Medium   |

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                           |
|----------------------------------|---------------------------------|
| **Protocol**                     | REST                            |
| **Method**                       | GET                             |
| **Endpoint**                     | `/internal/audit/api/v1/health` |
| **Timeout**                      | 60 seconds                      |
| **Authentication**               | No                              |
| **Authorization**                | No                              |
| **Caching**                      | No                              |
| **Audit**                        | No                              |
| **Synchronous/Asynchronous**     | Synchronous                     |
| **Idempotency**                  | Yes                             |
| **Pagination**                   | No                              |
| **Internal/External API**        | Internal                        |
| **Read/Write Heavy Operation**   | NA                              |
| **Number of request per second** | 1                               |
| **Success Http Status Code**     | 200 OK                          |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```

#### Search Audit Records API

The only data API in the first release. There are no update or delete APIs.

| Attribute                        | Value                                                                                          |
|----------------------------------|------------------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                           |
| **Method**                       | GET                                                                                            |
| **Endpoint**                     | `/audit/api/v1/audit-details?userId=&action=&outcome=&resourceType=&from=&to=&size=20&cursor=` |
| **Timeout**                      | 60 seconds                                                                                     |
| **Authentication**               | Yes                                                                                            |
| **Authorization**                | Yes (Support Administrator or Security Administrator role, within access scope)                |
| **Caching**                      | No                                                                                             |
| **Audit**                        | Yes                                                                                            |
| **Synchronous/Asynchronous**     | Synchronous                                                                                    |
| **Idempotency**                  | Yes                                                                                            |
| **Pagination**                   | Yes (cursor)                                                                                   |
| **Internal/External API**        | External                                                                                       |
| **Read/Write Heavy Operation**   | Read Heavy                                                                                     |
| **Number of request per second** | 5 (estimate)                                                                                   |
| **Success Http Status Code**     | 200 OK                                                                                         |

=== "Request"

    None. Query parameters, all optional:

    | Parameter    | Description                                                       |
    |--------------|-------------------------------------------------------------------|
    | userId       | Filter by user                                                    |
    | action       | Filter by action name                                             |
    | outcome      | Filter by outcome (`SUCCESS`, `FAILURE`, `DENIED`)                |
    | resourceType | Filter by resource type                                           |
    | from         | Start timestamp (UTC, inclusive); defaults to 30 days before `to` |
    | to           | End timestamp (UTC, exclusive); defaults to now                   |
    | size         | Number of records; default 20, at most 100                        |
    | cursor       | Opaque cursor from the previous page's `nextCursor`               |

    Example: `GET /audit/api/v1/audit-details?userId=<userId>&action=USER_LOGIN&size=20`

=== "Response"

    ```json
    {
      "data": [
        {
          "id": "<uuid>",
          "userId": "<uuid>",
          "actorType": "USER",
          "action": "USER_LOGIN",
          "resourceType": "IDENTITY",
          "resourceId": "<resource-id>",
          "outcome": "SUCCESS",
          "actionTime": "2026-12-19T10:30:00Z",
          "correlationId": "<correlation-id>",
          "source": "identity-service"
        }
      ],
      "nextCursor": "<cursor>",
      "hasMore": true
    }
    ```

**Access scope**

| Role                   | Access                                                                                |
|------------------------|---------------------------------------------------------------------------------------|
| Regular User           | None in the first release (own records only, if self-service access is enabled later) |
| Support Administrator  | Records of one user at a time: `userId` is required                                   |
| Security Administrator | All audit records, with or without `userId`                                           |
| Service Identity       | Event ingestion over Kafka only; no search access                                     |

!!! note
    - Authorization is enforced by the Audit Component from the caller's role claims. A `userId` query parameter is a filter, never proof of authorization. A request outside the caller's scope returns `403`.
    - Results are ordered by `ACTION_TIME DESC, ID DESC`. The cursor encodes the last `(actionTime, id)` and the filters; a cursor reused with different filters returns `400`.
    - The date range is at most 366 days (estimate); a wider range returns `400`. Searches are rate limited per caller and return `429` when exceeded.
    - Each search is itself audited (`AUDIT_RECORDS_SEARCHED`, actor = the administrator, filters in `RESOURCE_ID`).

### Topic Specifications

#### Audit Details Topic

| Attribute            | Value                                                                                                                                   |
|----------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| **Topic Name**       | `paia.audit-details.<env>.topic`                                                                                                        |
| **Owner**            | Audit Component (shared inbox topic; every component publishes to it)                                                                   |
| **Consumer Name**    | `paia.audit.audit-details.<env>.consumer`                                                                                               |
| **DLQ Name**         | `paia.audit.audit-details.<env>.dlq`                                                                                                    |
| **Idempotency**      | Yes                                                                                                                                     |
| **Audit**            | No                                                                                                                                      |
| **Read/Write Heavy** | Write Heavy                                                                                                                             |
| **Batch Supported**  | No                                                                                                                                      |
| **Key**              | User Id when available, else the resource ID or actor identifier (spreads load; never a constant key, which creates partition hotspots) |

!!! note "Topic prefix"
    `paia` is the project prefix (`<project>` in the [Event Guidelines](../../guidelines/event-guidelines.md#2-event-naming-conventions)):
    **P**ersonal **AI** **A**ssistant. Always use the literal `<env>` placeholder for the environment.

**Event Ownership**

| Attribute                | Value                                                                                                    |
|--------------------------|----------------------------------------------------------------------------------------------------------|
| **Event Name**           | AUDIT_ACTIVITY_RECORDED                                                                                  |
| **Producer**             | Identity, Subscription, Assistant, Conversation, Orchestration, Usage, Notification and other components |
| **Consumers**            | Audit Component                                                                                          |
| **Trigger**              | An activity the producer has decided to audit (any API, job or event whose Audit attribute is Yes)       |
| **Payload Schema**       | See the Kafka Event tab below                                                                            |
| **Delivery Requirement** | At-least-once (producer transactional outbox where it has one + idempotent consumer)                     |
| **Ordering Requirement** | No (each record is independent; searches order by action time)                                           |
| **Retry Policy**         | Transient failures: retry with exponential backoff without committing the offset. Invalid events: DLQ    |
| **Retention**            | 7 days                                                                                                   |
| **Sensitivity**          | Confidential (user IDs, IP addresses, user agents)                                                       |

**Partition Configuration**

| Attribute                    | Value                                         |
|------------------------------|-----------------------------------------------|
| **Number of Partitions**     | 12 (estimate; every component publishes here) |
| **Replication Factor**       | 3                                             |
| **Minimum In-Sync Replicas** | 2                                             |
| **Producer Acknowledgment**  | acks=all                                      |
| **Partition Key**            | User Id, else resource ID or actor identifier |
| **Retention Period**         | 7 days                                        |
| **Cleanup Policy**           | delete                                        |
| **Maximum Message Size**     | 1 MB                                          |

=== "Kafka Event"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<user id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "AUDIT_ACTIVITY_RECORDED",
        "source": "identity-service",
        "timestamp": "2026-12-19T10:30:00Z",
        "expiryTimestamp": null,
        "data": {
          "userId": "<UUID>",
          "actorType": "USER",
          "action": "USER_LOGIN",
          "resourceType": "IDENTITY",
          "resourceId": "<resource-id>",
          "outcome": "SUCCESS",
          "device": {
            "deviceId": "<device-id>",
            "ipAddress": "<ip-address>",
            "userAgent": "<user-agent>"
          }
        }
      }
    }
    ```

=== "Event Fields"

    | Field                       | Mandatory | Description                                                        |
    |-----------------------------|-----------|--------------------------------------------------------------------|
    | `eventId`                   | Yes       | Unique event identifier generated by the producer; idempotency key |
    | `source`                    | Yes       | Producer component                                                 |
    | `timestamp`                 | Yes       | UTC time the activity occurred (stored as `ACTION_TIME`)           |
    | `X-Correlation-Id` (header) | No        | Correlation identifier across components                           |
    | `data.userId`               | No        | User associated with the activity; null for system activities      |
    | `data.actorType`            | Yes       | USER, ADMIN, SERVICE, SYSTEM                                       |
    | `data.action`               | Yes       | Action performed, `UPPER_SNAKE_CASE`, defined by the producer      |
    | `data.resourceType`         | No        | Type of the affected resource                                      |
    | `data.resourceId`           | No        | Identifier of the affected resource                                |
    | `data.outcome`              | Yes       | SUCCESS, FAILURE, DENIED                                           |
    | `data.device`               | No        | Device and request metadata                                        |

!!! warning "Sensitive data"
    Audit events must never contain passwords, OTP values, access or refresh tokens, API keys or integration secrets, complete prompts and model responses, sensitive tool inputs or outputs, or other unnecessary personal or confidential information. Only the metadata needed for audit and investigation is captured.

There is no response or failure event: producers publish and move on, and the Audit Component never replies.

### Scheduled Jobs

#### Partition maintenance

| Attribute                     | Value                                                                                                                                                                                                                                                                       |
|-------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | audit-partition-maintenance                                                                                                                                                                                                                                                 |
| **Purpose**                   | Keep monthly `AUDIT_DETAILS` partitions ready ahead of time                                                                                                                                                                                                                 |
| **Description**               | Create the partitions for the current month and the next `:partitionsAhead` (default 3) months if missing (`CREATE TABLE IF NOT EXISTS … PARTITION OF AUDIT_DETAILS FOR VALUES FROM … TO …`), using the administrative role. Alert if `AUDIT_DETAILS_DEFAULT` receives rows |
| **Interval / Schedule**       | Daily at 01:00                                                                                                                                                                                                                                                              |
| **Timezone**                  | UTC                                                                                                                                                                                                                                                                         |
| **Leader election required**  | Yes                                                                                                                                                                                                                                                                         |
| **Execution Mode**            | Single instance                                                                                                                                                                                                                                                             |
| **Distributed Lock Required** | Yes                                                                                                                                                                                                                                                                         |
| **Execution Timeout**         | 60 seconds                                                                                                                                                                                                                                                                  |
| **Retry Policy**              | 3 retries, 5 minutes apart                                                                                                                                                                                                                                                  |
| **Failure Handling**          | Log and alert (the next run retries; three months of lead time absorb failures)                                                                                                                                                                                             |
| **Idempotency**               | Yes                                                                                                                                                                                                                                                                         |
| **Batch Size**                | NA                                                                                                                                                                                                                                                                          |
| **Concurrency**               | Sequential                                                                                                                                                                                                                                                                  |
| **Monitoring and Alerting**   | Success/failure, months of partitions ahead (alert below 2), row count in the default partition                                                                                                                                                                             |
| **Audit**                     | Yes                                                                                                                                                                                                                                                                         |

Archival, archive verification, database cleanup, retention enforcement and archive retrieval are later jobs, listed under [Archival (later)](#archival-later).

### Sequence Diagrams

#### Ingest Audit Event Flow

```mermaid
sequenceDiagram
    autonumber
    participant Producer as Producer Service
    participant Kafka as Kafka
    participant Audit as Audit Service
    participant DB as PostgreSQL

    Producer->>Kafka: Publish AUDIT_ACTIVITY_RECORDED (key = userId)
    Kafka-->>Audit: Deliver event
    Audit->>Audit: Validate envelope and data fields
    alt Invalid event
        Audit->>Kafka: Publish to paia.audit.audit-details.<env>.dlq
        Audit->>Kafka: Commit offset
    else Valid event
        Audit->>DB: BEGIN, insert PROCESSED_EVENTS ON CONFLICT DO NOTHING
        alt Event ID already processed
            DB-->>Audit: 0 rows inserted
            Audit->>DB: COMMIT (nothing written)
            Audit->>Kafka: Commit offset
        else New event
            DB-->>Audit: 1 row inserted
            Audit->>DB: Insert ACTION ON CONFLICT (NAME) DO NOTHING, select ACTION.ID
            Audit->>DB: Insert AUDIT_DETAILS, then COMMIT
            DB-->>Audit: Committed
            Audit->>Kafka: Commit offset
        end
    end
```

1. A producer component publishes an `AUDIT_ACTIVITY_RECORDED` event when an activity it audits occurs.
2. Kafka delivers the event to the Audit Component consumer group.
3. Audit Component validates the envelope and the data fields (mandatory fields, `actorType` and `outcome` values, action name format).
    - **On invalid event:** it publishes the event to the DLQ and commits the offset. Invalid events are not retried.
4. Audit Component starts a transaction and inserts the event ID into `PROCESSED_EVENTS` with `ON CONFLICT DO NOTHING`.
    - **On duplicate:** no row is inserted. If another delivery of the same event is still in flight, the insert waits for it, so a duplicate is only acknowledged after the original transaction committed. The offset is committed and nothing else is written.
5. For a new event, in the same transaction:
    - Register the action with `INSERT … ON CONFLICT (NAME) DO NOTHING`, then read its ID.
    - Insert the audit record into `AUDIT_DETAILS` (only contract fields).
    - Commit.
6. Audit Component commits the Kafka offset only after the database commit.

!!! note "Important Considerations"
    - The action registration, the `PROCESSED_EVENTS` row and the `AUDIT_DETAILS` row are one transaction: if any step fails, everything rolls back.
    - **Database failure:** the offset is not committed. The consumer retries with exponential backoff and pauses the partition until persistence succeeds; events are never sent to the DLQ for a database outage.
    - Event replay from the DLQ is a manual operation after the producer fixes the event.

#### Search Audit Records Flow

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Administrator
    participant Client as Web Application
    participant Audit as Audit Service
    participant DB as PostgreSQL

    Admin->>Client: Search audit records
    Client->>Audit: GET /audit/api/v1/audit-details
    Audit->>Audit: Validate token, role, access scope, filters and cursor
    alt Not authorized or outside scope
        Audit->>DB: Insert AUDIT_RECORDS_SEARCHED (outcome DENIED)
        Audit-->>Client: 403 Forbidden
    else Authorized
        Audit->>DB: Select AUDIT_DETAILS join ACTION, ordered by ACTION_TIME DESC, ID DESC
        DB-->>Audit: Up to size + 1 rows
        Audit->>DB: Insert AUDIT_RECORDS_SEARCHED (outcome SUCCESS)
        Audit-->>Client: 200 OK (data, nextCursor, hasMore)
    end
    Client-->>Admin: Show audit records
```

1. An administrator searches audit records in the Web Application.
2. Web Application calls the Search Audit Records API.
3. Audit Component validates the access token, the role and access scope, the filters, the date range and the cursor.
    - **On failure:** it records a `DENIED` search audit record and returns `403` (or `400` for invalid filters, `429` when rate limited).
4. Audit Component reads up to `size + 1` records in `ACTION_TIME DESC, ID DESC` order from the partitions in the date range; the extra row sets `hasMore`.
5. Audit Component records the search itself (`AUDIT_RECORDS_SEARCHED`).
6. Audit Component returns the page with `nextCursor`, and the Web Application shows it.

### Monitoring and Observability

| Metric                      | Purpose                                 |
|-----------------------------|-----------------------------------------|
| Audit events received       | Incoming event volume                   |
| Audit events persisted      | Successfully stored records             |
| Audit event failures        | Failed event processing                 |
| Kafka consumer lag          | Processing delay                        |
| Duplicate events            | Duplicate delivery monitoring           |
| DLQ event count             | Unprocessable event monitoring          |
| Database insert latency     | Write performance                       |
| Database storage size       | Storage growth                          |
| Default partition row count | Partitions missing for some action time |
| API response latency        | Search performance                      |
| API authorization failures  | Unauthorized access attempts            |

Logs include correlation IDs and event IDs where possible, never audit payload contents.

---

## Dependencies

### Application Components

| Attribute                                                                                                 | Description                                                                                                       |
|-----------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------|
| Producer Components (Identity, Subscription, Assistant, Conversation, Orchestration, Usage, Notification) | Publish `AUDIT_ACTIVITY_RECORDED` events to `paia.audit-details.<env>.topic` for every audited API, job and event |
| Identity Component                                                                                        | Issues the access tokens and role claims the Search Audit Records API authorizes against                          |

### Infrastructure Providers

| Attribute              | Description                                                                                 |
|------------------------|---------------------------------------------------------------------------------------------|
| Secret Provider        | For central secret management (database credentials)                                        |
| Configuration Provider | For central configuration management (page size, date range, rate limits, partitions ahead) |
| SQL Database           | For storing actions, audit records and processed event IDs                                  |
| Message Broker         | Kafka. Consumes `paia.audit-details.<env>.topic`; publishes invalid events to its DLQ       |
| Object Storage         | AWS S3 for the audit archive (later iteration)                                              |

---

## Open Questions

| ID | Question                                                                                                                                                         |
|----|------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | The complete list of mandatory audit activities across platform components                                                                                       |
| 02 | Final sign-off of the common audit event contract (standard envelope with `AUDIT_ACTIVITY_RECORDED` assumed)                                                     |
| 03 | Kafka topic partition count and broker retention (12 partitions and 7 days assumed)                                                                              |
| 04 | Audit retention policy, and how long `PROCESSED_EVENTS` rows are kept (they must outlive the Kafka retention; kept with their records until archival assumed)    |
| 05 | Whether users can view their own audit records (disabled in the first release)                                                                                   |
| 06 | Administrator roles and access scopes: assumed Support Administrator = one user at a time, Security Administrator = all records; where role claims are defined   |
| 07 | Who is the actor when an administrator or service acts on another user's resource (only `USER_ID` + `ACTOR_TYPE` are stored; an `ACTOR_ID` column may be needed) |
| 08 | Expected event volume and database sizing                                                                                                                        |
| 09 | Archival, archive verification, partition cleanup after verification, historical retrieval and search                                                            |
| 10 | Tamper-evident storage and archive integrity controls                                                                                                            |
| 11 | Estimates to confirm: 5 search requests per second, at most 100 records per page, 366-day maximum range, 3 partitions created ahead                              |

Derived rather than read from the draft: `CREATED_AT` / `UPDATED_AT` on `ACTION`; `TIMESTAMP` changed to `TIMESTAMPTZ`; the `AUDIT_DETAILS` primary key `(ID, ACTION_TIME)` required by partitioning; `PROCESSED_EVENTS.PROCESSED_AT` named `CREATED_AT`; the event moved into the standard envelope, where `timestamp` replaces `actionTime` and the producer's separate `createdAt` is not carried; the `CHK_ACTION_NAME` format; the access scopes per role; and the self-audit action name `AUDIT_RECORDS_SEARCHED`.
