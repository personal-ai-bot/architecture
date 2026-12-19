# Usage Component


## Introduction

- The Usage Component tracks AI consumption, enforces subscription-based quotas, estimates AI provider costs, and provides usage information to users and authorized administrators.
- It is the authority for **usage accounting and quota enforcement**. The Subscription Component remains the authority for **subscription plans and limits**; the Usage Component keeps a local projection of those limits so it can enforce quotas without a synchronous Subscription call on every model request.
- Quota is enforced through an atomic reservation before model execution, then reconciled against actual provider usage after execution. `WORKSPACE_ID` is tracked for reporting, but quota is shared at user level across all of a user's workspaces (individual-subscription model).

---

## Requirements

Source: [Usage, Quota and Cost Management](../../requirements/functional/subscription-usage-and-notifications.md#usage-quota-and-cost-management).

### Functional Requirements

| ID | Description                                                                                                                 |
|----|-----------------------------------------------------------------------------------------------------------------------------|
| 01 | Track usage by user, provider and AI model                                                                                  |
| 02 | Track input tokens, output tokens and model request counts                                                                  |
| 03 | Calculate estimated AI provider costs using versioned provider/model pricing                                                |
| 04 | Enforce subscription-based quotas before model execution by reserving quota                                                 |
| 05 | Maintain a local projection of plan limits and of each user's applicable plan                                               |
| 06 | Notify users when usage approaches or reaches configured thresholds                                                         |
| 07 | Prevent usage beyond applicable quotas, including through concurrent requests                                               |
| 08 | Provide users with their usage summary, applicable limits, remaining quota and period boundaries, overall and per workspace |
| 09 | Provide usage reports to authorized administrators                                                                          |
| 10 | Support configurable behavior when quotas are exhausted (`BLOCK`, `WARN`, `SOFT_LIMIT`, `FALLBACK`)                         |

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). Component-specific NFRs:

| ID | Category      | Description                                                                                                                                    |
|----|---------------|------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Concurrency   | Quota validation and reservation are one atomic operation; concurrent requests must not oversubscribe a quota                                  |
| 02 | Latency       | Reserve Quota is on the chat critical path: p95 within 50 ms (estimate, so it fits inside the 3-second first-token target)                     |
| 03 | Reliability   | Fail closed: if quota availability cannot be safely determined, the request is denied rather than allowed unmetered                            |
| 04 | Idempotency   | Consumed events are deduplicated by event ID; reservations are idempotent by execution ID                                                      |
| 05 | Ordering      | Stale plan or subscription events must never overwrite newer limits; the component does not rely on global Kafka ordering                      |
| 06 | Privacy       | Prompts, completions, API keys and provider credentials are never stored in usage records                                                      |
| 07 | Security      | User identity comes from validated access-token claims or the authenticated service context, never from a request body                         |
| 08 | Isolation     | Users see only their own usage. `WORKSPACE_ID` is an attribution dimension, not proof of ownership                                             |
| 09 | Auditability  | Administrative usage reports are audited and bounded (pagination, date-range and query limits, rate limits)                                    |
| 10 | Observability | All interactions propagate `X-Correlation-Id` and the execution ID, and the metrics in [Monitoring](#monitoring-and-observability) are emitted |

---

## Responsibility and boundary definition

| Responsibility                                      | Usage Component                         | Neighbouring component                            |
|-----------------------------------------------------|-----------------------------------------|---------------------------------------------------|
| Workspace creation, ownership and configuration     | No                                      | Assistant Component                               |
| Conversation and message persistence                | No                                      | Conversation Component                            |
| Model execution and streaming                       | No                                      | Orchestration Component                           |
| Subscription lifecycle, plans and plan limits       | No (keeps a read-only local projection) | Subscription Component                            |
| Model access entitlement (may the user use model X) | No                                      | Subscription Component (checked by Orchestration) |
| Usage tracking and quota enforcement                | Yes                                     | No                                                |
| Estimated provider cost                             | Yes                                     | No                                                |
| Usage threshold notifications                       | Partially (decides when and publishes)  | Notification Component (delivery)                 |
| Email and other notification delivery               | No                                      | Notification Component                            |

!!! note
    - `USER_ID`, `WORKSPACE_ID`, `PROVIDER` and `MODEL` are identifiers/dimensions used for usage accounting. The Usage Component does not maintain workspace details; `WORKSPACE_ID` is stored for usage attribution and reporting only.
    - Quotas are enforced at user level, not independently per workspace. A user's quota is shared across all their workspaces.

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area            | Decision Taken                                                                                                             |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------|
| Backend framework        | Java, Spring Boot                                                                                                          |
| Database                 | AWS RDS (PostgreSQL): limits projection, quota counters, reservations, usage records and event-processing state            |
| Cache                    | Redis (optional): caches frequently read limit projections. Never the sole source of truth for a quota decision            |
| Secret Management        | AWS Secrets Manager                                                                                                        |
| Configuration Management | AWS Parameter Store                                                                                                        |
| Messaging Provider       | Kafka: reliable asynchronous delivery of usage, plan-limit and subscription events                                         |
| Analytics database       | Not used yet. Usage history stays in PostgreSQL; ClickHouse is introduced when analytical volume or query load warrants it |

### Architecture Decisions

| Decision Area              | Decision Taken                                                                                                                                                                                                                                                                                                                                                                   |
|----------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture     | Microservices                                                                                                                                                                                                                                                                                                                                                                    |
| API communication          | REST APIs for users and administrators; gRPC for the internal Reserve Quota call from Orchestration Component                                                                                                                                                                                                                                                                    |
| Asynchronous communication | Event-Driven Architecture over Kafka. Consumes `paia.user-query-execution-result.<env>.topic` (Orchestration), `paia.plan-limits.<env>.topic` and `paia.subscription-lifecycle.<env>.topic` (Subscription) idempotently (`PROCESSED_EVENTS` table) with a DLQ and retry. Publishes email requests to `paia.send-email-notification.<env>.topic` through the Transactional Outbox |
| Event delivery             | At-least-once (outbox + idempotent consumer)                                                                                                                                                                                                                                                                                                                                     |

### Usage Component Decisions

| Decision Area           | Decision Taken                                                                                                                                                                                                                                     |
|-------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Subscription model      | Individual subscriptions                                                                                                                                                                                                                           |
| Quota ownership         | User-level shared quota across all workspaces                                                                                                                                                                                                      |
| Workspace usage         | Tracked for attribution and reporting, not for quota enforcement                                                                                                                                                                                   |
| Provider/model usage    | Tracked separately; limits may be provider/model-specific                                                                                                                                                                                          |
| Limit source of truth   | Subscription Component. The Usage Component keeps a local projection and never hardcodes plan limits (including the Free plan)                                                                                                                     |
| Limit distribution      | Per plan: `PLAN_LIMITS_CHANGED` on `paia.plan-limits.<env>.topic`. Per user: the existing subscription lifecycle events say which plan applies. A user with no current paid subscription uses the default (Free) plan                              |
| Limit precedence        | Exact model limit, then provider-wide limit, then global user-level limit. Overlapping ambiguous rules are rejected by a unique constraint                                                                                                         |
| Quota check             | Synchronous, atomic reservation before model execution (gRPC from Orchestration Component). Checking only after execution is too late, because provider cost may already have been incurred                                                        |
| Available quota         | `Configured Limit - Actual Usage - Outstanding Reservations`                                                                                                                                                                                       |
| Actual usage            | Consumed from the Orchestration Component's execution-result events and reconciled against the reservation. The user-facing stream never waits for usage accounting                                                                                |
| Quota period            | Monthly, aligned with the subscription billing period (initial recommendation, unless product decides on calendar months)                                                                                                                          |
| Cost                    | Estimated with the versioned pricing effective at execution time; the pricing version and cost are stored on the usage record so historical reports don't change when pricing is updated                                                           |
| Quota exhaustion        | Configurable per plan: `BLOCK`, `WARN`, `SOFT_LIMIT`, `FALLBACK` (see [Quota exhaustion policies](#quota-exhaustion-policies)). The user's selected model is never changed silently                                                                |
| Failure policy          | Fail closed for hard quota enforcement. Any fail-open exception must be an explicit product decision with bounded exposure                                                                                                                         |
| Stale reservations      | Never released blindly because a timeout elapsed. Normally resolved by the execution's result event; otherwise, after a grace period, the reserved amounts are counted as used (the [Stale reservation recovery](#stale-reservation-recovery) job) |
| Threshold notifications | Recorded per user, quota scope, dimension, period and threshold so each is sent once; published through the outbox to the shared email topic                                                                                                       |
| Clock handling          | UTC timestamps and explicit quota-period boundaries                                                                                                                                                                                                |
| Workspace configuration | Not stored or managed by the Usage Component                                                                                                                                                                                                       |

#### Quota exhaustion policies

| Policy     | Behavior                                                                                         |
|------------|--------------------------------------------------------------------------------------------------|
| BLOCK      | Reject execution when the applicable quota is exhausted                                          |
| WARN       | Notify the user at the configured thresholds; does not override a hard limit                     |
| SOFT_LIMIT | Permit a defined overage, only if explicitly configured                                          |
| FALLBACK   | Select an allowed alternative model, only if explicitly permitted and communicated to the client |

Default warning thresholds are 80%, 90% and 100% of a limit; they are configured per plan in the Subscription Component.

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

- The component has two workloads: **operational quota management** (low-latency transactions that decide whether a user may make another model request) and **usage analytics** (high-volume ingestion and historical queries). They should not compete for the same database resources once volume grows.
- Quota enforcement needs ACID transactions and row-level locking, so check-and-reserve is atomic and the counter, notification record and outbox event commit together. Unique constraints give idempotency (execution ID, event ID).
- PostgreSQL is the transactional source of truth for quota enforcement and, for now, also holds the detailed usage history (`USAGE_RECORDS`). Keep its operational tables focused on current-period counters and in-flight state.
- We can go with Amazon RDS for PostgreSQL for the Usage Component database. ClickHouse is the planned analytical store when scale justifies it (see [Analytics store (later)](#analytics-store-later)).

#### Entity Relationship Diagram

=== "Diagram"

    ```mermaid
    erDiagram
        PLANS ||--o{ PLAN_LIMITS : "defines"
        PLANS ||--o{ USER_PLANS : "applies to"
        OUTBOX_EVENTS ||--o| USAGE_NOTIFICATIONS : "is published for"
        PLANS {
            UUID ID PK "Subscription PLAN.ID"
            VARCHAR PLAN_CODE
            INTEGER LIMITS_VERSION
            BOOLEAN IS_DEFAULT
            VARCHAR QUOTA_PERIOD
            VARCHAR EXHAUSTION_POLICY
            JSONB WARNING_THRESHOLDS
            BOOLEAN ENABLED
            TIMESTAMPTZ SOURCE_EVENT_TIMESTAMP
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        PLAN_LIMITS {
            UUID ID PK
            UUID PLAN_ID FK
            VARCHAR PROVIDER "NULL = all providers"
            VARCHAR MODEL "NULL = all models"
            INTEGER INPUT_TOKEN_LIMIT
            INTEGER OUTPUT_TOKEN_LIMIT
            INTEGER REQUEST_COUNT_LIMIT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        USER_PLANS {
            UUID ID PK
            UUID USER_ID UK "Identity-owned, no FK"
            UUID PLAN_ID FK
            UUID SUBSCRIPTION_ID "Subscription-owned, no FK"
            TIMESTAMPTZ EFFECTIVE_FROM
            TIMESTAMPTZ EFFECTIVE_UNTIL
            TIMESTAMPTZ SOURCE_EVENT_TIMESTAMP
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        USAGE_COUNTERS {
            UUID ID PK
            UUID USER_ID "Identity-owned, no FK"
            VARCHAR PROVIDER "NULL = all providers"
            VARCHAR MODEL "NULL = all models"
            TIMESTAMPTZ PERIOD_START
            TIMESTAMPTZ PERIOD_END
            INTEGER INPUT_TOKENS_USED
            INTEGER OUTPUT_TOKENS_USED
            INTEGER REQUESTS_USED
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        USAGE_RESERVATIONS {
            UUID ID PK
            UUID EXECUTION_ID UK "Conversation-owned, no FK"
            UUID USER_ID "Identity-owned, no FK"
            UUID WORKSPACE_ID "Assistant-owned, no FK"
            VARCHAR PROVIDER
            VARCHAR MODEL
            TIMESTAMPTZ PERIOD_START
            INTEGER RESERVED_INPUT_TOKENS
            INTEGER RESERVED_OUTPUT_TOKENS
            INTEGER RESERVED_REQUESTS
            INTEGER ACTUAL_INPUT_TOKENS
            INTEGER ACTUAL_OUTPUT_TOKENS
            INTEGER ACTUAL_REQUESTS
            BOOLEAN FALLBACK_APPLIED
            VARCHAR STATUS
            TIMESTAMPTZ EXPIRES_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        USAGE_RECORDS {
            UUID ID PK
            VARCHAR EVENT_ID UK
            UUID EXECUTION_ID UK "Conversation-owned, no FK"
            UUID USER_ID "Identity-owned, no FK"
            UUID WORKSPACE_ID "Assistant-owned, no FK"
            VARCHAR PROVIDER
            VARCHAR MODEL
            VARCHAR EXECUTION_STATUS
            INTEGER INPUT_TOKENS
            INTEGER OUTPUT_TOKENS
            INTEGER REQUEST_COUNT
            DECIMAL ESTIMATED_COST
            VARCHAR CURRENCY
            VARCHAR PRICING_VERSION
            TIMESTAMPTZ OCCURRED_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        MODEL_PRICES {
            UUID ID PK
            VARCHAR PROVIDER
            VARCHAR MODEL
            DECIMAL INPUT_PRICE_PER_MILLION
            DECIMAL OUTPUT_PRICE_PER_MILLION
            VARCHAR CURRENCY
            VARCHAR PRICING_VERSION
            TIMESTAMPTZ EFFECTIVE_FROM
            TIMESTAMPTZ EFFECTIVE_UNTIL
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        USAGE_NOTIFICATIONS {
            UUID ID PK
            UUID USER_ID "Identity-owned, no FK"
            VARCHAR PROVIDER "NULL = all providers"
            VARCHAR MODEL "NULL = all models"
            VARCHAR DIMENSION
            TIMESTAMPTZ PERIOD_START
            INTEGER THRESHOLD_PERCENT
            UUID OUTBOX_EVENT_ID FK
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        PROCESSED_EVENTS {
            UUID ID PK
            VARCHAR EVENT_ID UK
            VARCHAR EVENT_TYPE
            VARCHAR SOURCE
            VARCHAR TOPIC_NAME
            TIMESTAMPTZ PROCESSED_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        OUTBOX_EVENTS {
            UUID ID PK
            VARCHAR EVENT_TYPE
            JSONB PAYLOAD
            INTEGER RETRY_COUNT
            VARCHAR STATUS
            TIMESTAMPTZ PUBLISHED_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
    ```

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: [`docs/er-diagram.txt`](docs/er-diagram.txt).

    ```text
    --8<-- "docs/component-level-design/usage-service/docs/er-diagram.txt"
    ```

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, JSONB, TEXT). For `DECIMAL` it is `precision,scale`.

##### **1. PLANS**

Local projection of the Subscription Component's plans: the quota policy of each plan. Built from `PLAN_LIMITS_CHANGED` events.

| Column                 | Data Type   | Size | Constraint              | Description                                                         |
|------------------------|-------------|------|-------------------------|---------------------------------------------------------------------|
| ID                     | UUID        | -    | PK, NOT NULL            | Subscription Component's `PLAN.ID` (not generated here)             |
| PLAN_CODE              | VARCHAR     | 50   | NOT NULL                | Stable plan code, e.g. FREE, GO, PLUS, PRO                          |
| LIMITS_VERSION         | INTEGER     | -    | NOT NULL                | Version of the plan's limits snapshot, as published                 |
| IS_DEFAULT             | BOOLEAN     | -    | NOT NULL, DEFAULT FALSE | Plan applied to users with no current paid subscription (Free)      |
| QUOTA_PERIOD           | VARCHAR     | 20   | NOT NULL                | DAILY, MONTHLY                                                      |
| EXHAUSTION_POLICY      | VARCHAR     | 20   | NOT NULL                | BLOCK, WARN, SOFT_LIMIT, FALLBACK                                   |
| WARNING_THRESHOLDS     | JSONB       | -    | NOT NULL                | Ascending percentages, e.g. `[80, 90, 100]`                         |
| ENABLED                | BOOLEAN     | -    | NOT NULL                | Mirrors the plan's enabled flag in the Subscription Component       |
| SOURCE_EVENT_TIMESTAMP | TIMESTAMPTZ | -    | NOT NULL                | `timestamp` of the event that produced this row (stale-event guard) |
| CREATED_AT             | TIMESTAMPTZ | -    | NOT NULL                | Record creation timestamp                                           |
| UPDATED_AT             | TIMESTAMPTZ | -    | NOT NULL                | Last updated timestamp                                              |

**Constraints**

| Constraint Name              | Constraint Type | Definition                                                                 |
|------------------------------|-----------------|----------------------------------------------------------------------------|
| PK_PLANS                     | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                         |
| CHK_PLANS_QUOTA_PERIOD       | CHECK           | `CHECK (QUOTA_PERIOD IN ('DAILY', 'MONTHLY'))`                             |
| CHK_PLANS_EXHAUSTION_POLICY  | CHECK           | `CHECK (EXHAUSTION_POLICY IN ('BLOCK', 'WARN', 'SOFT_LIMIT', 'FALLBACK'))` |
| CHK_PLANS_WARNING_THRESHOLDS | CHECK           | `CHECK (jsonb_typeof(WARNING_THRESHOLDS) = 'array')`                       |
| CHK_PLANS_LIMITS_VERSION     | CHECK           | `CHECK (LIMITS_VERSION >= 1)`                                              |

**Additional Indexes**

| Index Name          | Definition                                          | Purpose                  |
|---------------------|-----------------------------------------------------|--------------------------|
| UK_PLANS_IS_DEFAULT | `UNIQUE INDEX (IS_DEFAULT) WHERE IS_DEFAULT = TRUE` | At most one default plan |

**Design notes:**

- An incoming event is applied only if its `timestamp` is newer than `SOURCE_EVENT_TIMESTAMP`, and its `limitsVersion` is not lower than `LIMITS_VERSION`. Older events are recorded in `PROCESSED_EVENTS` and ignored.
- The Free plan is defined and owned by the Subscription Component like other plans. There is no hardcoded Free-plan interpretation here: until the default plan's projection has been received, reservations for users without a paid subscription fail closed.

##### **2. PLAN_LIMITS**

The limits of each plan, per provider/model scope. Replaced as a whole on every applied `PLAN_LIMITS_CHANGED` event.

| Column              | Data Type   | Size | Constraint   | Description                                        |
|---------------------|-------------|------|--------------|----------------------------------------------------|
| ID                  | UUID        | -    | PK, NOT NULL | UUIDv7                                             |
| PLAN_ID             | UUID        | -    | FK, NOT NULL | Plan reference (PLANS.ID)                          |
| PROVIDER            | VARCHAR     | 100  | NULL         | AI provider; NULL = all providers (global limit)   |
| MODEL               | VARCHAR     | 100  | NULL         | AI model; NULL = all models of the provider        |
| INPUT_TOKEN_LIMIT   | INTEGER     | -    | NULL         | Input-token limit per period; NULL = not limited   |
| OUTPUT_TOKEN_LIMIT  | INTEGER     | -    | NULL         | Output-token limit per period; NULL = not limited  |
| REQUEST_COUNT_LIMIT | INTEGER     | -    | NULL         | Model-request limit per period; NULL = not limited |
| CREATED_AT          | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                          |
| UPDATED_AT          | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                             |

**Constraints**

| Constraint Name                     | Constraint Type | Definition                                                        |
|-------------------------------------|-----------------|-------------------------------------------------------------------|
| PK_PLAN_LIMITS                      | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                |
| FK_PLAN_LIMITS_PLANS                | FOREIGN KEY     | `FOREIGN KEY (PLAN_ID) REFERENCES PLANS(ID) ON DELETE CASCADE`    |
| UK_PLAN_LIMITS_PLAN_PROVIDER_MODEL  | UNIQUE          | `UNIQUE NULLS NOT DISTINCT (PLAN_ID, PROVIDER, MODEL)`            |
| CHK_PLAN_LIMITS_SCOPE               | CHECK           | `CHECK (MODEL IS NULL OR PROVIDER IS NOT NULL)`                   |
| CHK_PLAN_LIMITS_INPUT_TOKEN_LIMIT   | CHECK           | `CHECK (INPUT_TOKEN_LIMIT IS NULL OR INPUT_TOKEN_LIMIT >= 0)`     |
| CHK_PLAN_LIMITS_OUTPUT_TOKEN_LIMIT  | CHECK           | `CHECK (OUTPUT_TOKEN_LIMIT IS NULL OR OUTPUT_TOKEN_LIMIT >= 0)`   |
| CHK_PLAN_LIMITS_REQUEST_COUNT_LIMIT | CHECK           | `CHECK (REQUEST_COUNT_LIMIT IS NULL OR REQUEST_COUNT_LIMIT >= 0)` |

**Additional Indexes**

None. `UK_PLAN_LIMITS_PLAN_PROVIDER_MODEL` serves the lookup by plan.

**Design notes:**

- Three scopes, in precedence order: exact model (`PROVIDER` and `MODEL` set), provider-wide (`MODEL` NULL), global user-level (both NULL). The unique constraint prevents two rules for the same scope.
- A reservation must satisfy every limit whose scope covers the requested provider/model, not just the most specific one: a model limit does not lift a global limit.

##### **3. USER_PLANS**

Which plan currently applies to each user. Built from subscription lifecycle events. A user with no row, or whose row has expired, uses the default plan.

| Column                 | Data Type   | Size | Constraint   | Description                                                           |
|------------------------|-------------|------|--------------|-----------------------------------------------------------------------|
| ID                     | UUID        | -    | PK, NOT NULL | UUIDv7                                                                |
| USER_ID                | UUID        | -    | UK, NOT NULL | User identifier (Identity-owned, no FK)                               |
| PLAN_ID                | UUID        | -    | FK, NOT NULL | Applicable plan (PLANS.ID)                                            |
| SUBSCRIPTION_ID        | UUID        | -    | NULL         | Subscription identifier (Subscription-owned, no FK)                   |
| EFFECTIVE_FROM         | TIMESTAMPTZ | -    | NOT NULL     | Start of applicability; also anchors the billing-aligned quota period |
| EFFECTIVE_UNTIL        | TIMESTAMPTZ | -    | NULL         | End of applicability (subscription expiration date)                   |
| SOURCE_EVENT_TIMESTAMP | TIMESTAMPTZ | -    | NOT NULL     | `timestamp` of the event that produced this row (stale-event guard)   |
| CREATED_AT             | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                                             |
| UPDATED_AT             | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                                                |

**Constraints**

| Constraint Name          | Constraint Type | Definition                                                            |
|--------------------------|-----------------|-----------------------------------------------------------------------|
| PK_USER_PLANS            | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                    |
| UK_USER_PLANS_USER_ID    | UNIQUE          | `UNIQUE (USER_ID)`                                                    |
| FK_USER_PLANS_PLANS      | FOREIGN KEY     | `FOREIGN KEY (PLAN_ID) REFERENCES PLANS(ID)`                          |
| CHK_USER_PLANS_EFFECTIVE | CHECK           | `CHECK (EFFECTIVE_UNTIL IS NULL OR EFFECTIVE_UNTIL > EFFECTIVE_FROM)` |

**Additional Indexes**

| Index Name             | Definition        | Purpose                                       |
|------------------------|-------------------|-----------------------------------------------|
| IDX_USER_PLANS_PLAN_ID | `INDEX (PLAN_ID)` | FK lookup; find users on a plan for reporting |

**Design notes:**

- `SUBSCRIPTION_ACTIVATED` and `SUBSCRIPTION_PLAN_CHANGED` upsert the row; `SUBSCRIPTION_EXPIRED` deletes it (the user falls back to the default plan). `SUBSCRIPTION_CANCELLED` changes nothing, because access continues until the expiration date.
- The stale-event guard uses the event `timestamp`, not a plan version, because plan versions are per plan and are not ordered across a user's plan changes.
- If a lifecycle event references a plan whose projection hasn't arrived yet, the event is retried (and eventually sent to the DLQ) rather than stored without its plan.

##### **4. USAGE_COUNTERS**

Operational aggregate of actual usage per user, scope and quota period. The authoritative input to quota decisions.

| Column             | Data Type   | Size | Constraint          | Description                              |
|--------------------|-------------|------|---------------------|------------------------------------------|
| ID                 | UUID        | -    | PK, NOT NULL        | UUIDv7                                   |
| USER_ID            | UUID        | -    | NOT NULL            | User identifier (Identity-owned, no FK)  |
| PROVIDER           | VARCHAR     | 100  | NULL                | Provider; NULL = all providers           |
| MODEL              | VARCHAR     | 100  | NULL                | Model; NULL = all models of the provider |
| PERIOD_START       | TIMESTAMPTZ | -    | NOT NULL            | Usage period start                       |
| PERIOD_END         | TIMESTAMPTZ | -    | NOT NULL            | Usage period end (exclusive)             |
| INPUT_TOKENS_USED  | INTEGER     | -    | NOT NULL, DEFAULT 0 | Total input tokens                       |
| OUTPUT_TOKENS_USED | INTEGER     | -    | NOT NULL, DEFAULT 0 | Total output tokens                      |
| REQUESTS_USED      | INTEGER     | -    | NOT NULL, DEFAULT 0 | Total model requests                     |
| CREATED_AT         | TIMESTAMPTZ | -    | NOT NULL            | Record creation timestamp                |
| UPDATED_AT         | TIMESTAMPTZ | -    | NOT NULL            | Last updated timestamp                   |

**Constraints**

| Constraint Name                  | Constraint Type | Definition                                                           |
|----------------------------------|-----------------|----------------------------------------------------------------------|
| PK_USAGE_COUNTERS                | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                   |
| UK_USAGE_COUNTERS_SCOPE_PERIOD   | UNIQUE          | `UNIQUE NULLS NOT DISTINCT (USER_ID, PROVIDER, MODEL, PERIOD_START)` |
| CHK_USAGE_COUNTERS_SCOPE         | CHECK           | `CHECK (MODEL IS NULL OR PROVIDER IS NOT NULL)`                      |
| CHK_USAGE_COUNTERS_PERIOD        | CHECK           | `CHECK (PERIOD_END > PERIOD_START)`                                  |
| CHK_USAGE_COUNTERS_INPUT_TOKENS  | CHECK           | `CHECK (INPUT_TOKENS_USED >= 0)`                                     |
| CHK_USAGE_COUNTERS_OUTPUT_TOKENS | CHECK           | `CHECK (OUTPUT_TOKENS_USED >= 0)`                                    |
| CHK_USAGE_COUNTERS_REQUESTS      | CHECK           | `CHECK (REQUESTS_USED >= 0)`                                         |

**Additional Indexes**

| Index Name                    | Definition           | Purpose                             |
|-------------------------------|----------------------|-------------------------------------|
| IDX_USAGE_COUNTERS_PERIOD_END | `INDEX (PERIOD_END)` | Retention cleanup of closed periods |

**Design notes:**

- Each consumed usage event updates three counter rows: exact model, provider-wide and global. That way a user-wide aggregate limit never depends on summing model-specific rows.
- `WORKSPACE_ID` is deliberately not part of the counter: quota is shared at user level. Workspace attribution stays in `USAGE_RECORDS` and `USAGE_RESERVATIONS`.
- `INTEGER` caps a counter at about 2.1 billion tokens per user per period, which is far above any plan limit. Move to `BIGINT` if a plan ever approaches that.

##### **5. USAGE_RESERVATIONS**

Quota reserved for ongoing executions.

| Column                 | Data Type   | Size | Constraint              | Description                                               |
|------------------------|-------------|------|-------------------------|-----------------------------------------------------------|
| ID                     | UUID        | -    | PK, NOT NULL            | UUIDv7; returned as `reservationId`                       |
| EXECUTION_ID           | UUID        | -    | UK, NOT NULL            | Execution identifier (Conversation `EXECUTION.ID`, no FK) |
| USER_ID                | UUID        | -    | NOT NULL                | User identifier (Identity-owned, no FK)                   |
| WORKSPACE_ID           | UUID        | -    | NOT NULL                | Workspace attribution (Assistant-owned, no FK)            |
| PROVIDER               | VARCHAR     | 100  | NOT NULL                | Provider                                                  |
| MODEL                  | VARCHAR     | 100  | NOT NULL                | Model reserved (the fallback model if one was applied)    |
| PERIOD_START           | TIMESTAMPTZ | -    | NOT NULL                | Quota period start                                        |
| RESERVED_INPUT_TOKENS  | INTEGER     | -    | NOT NULL                | Reserved input tokens                                     |
| RESERVED_OUTPUT_TOKENS | INTEGER     | -    | NOT NULL                | Reserved output tokens                                    |
| RESERVED_REQUESTS      | INTEGER     | -    | NOT NULL, DEFAULT 1     | Reserved request count                                    |
| ACTUAL_INPUT_TOKENS    | INTEGER     | -    | NULL                    | Actual input tokens (set on reconciliation)               |
| ACTUAL_OUTPUT_TOKENS   | INTEGER     | -    | NULL                    | Actual output tokens (set on reconciliation)              |
| ACTUAL_REQUESTS        | INTEGER     | -    | NULL                    | Actual request count (set on reconciliation)              |
| FALLBACK_APPLIED       | BOOLEAN     | -    | NOT NULL, DEFAULT FALSE | Whether the `FALLBACK` policy selected a different model  |
| STATUS                 | VARCHAR     | 20   | NOT NULL                | RESERVED, RECONCILED, RELEASED, EXPIRED, FAILED           |
| EXPIRES_AT             | TIMESTAMPTZ | -    | NOT NULL                | Time after which the reservation is treated as stale      |
| CREATED_AT             | TIMESTAMPTZ | -    | NOT NULL                | Record creation timestamp                                 |
| UPDATED_AT             | TIMESTAMPTZ | -    | NOT NULL                | Last updated timestamp                                    |

**Constraints**

| Constraint Name                    | Constraint Type | Definition                                                                                                                       |
|------------------------------------|-----------------|----------------------------------------------------------------------------------------------------------------------------------|
| PK_USAGE_RESERVATIONS              | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                                                               |
| UK_USAGE_RESERVATIONS_EXECUTION_ID | UNIQUE          | `UNIQUE (EXECUTION_ID)`                                                                                                          |
| CHK_USAGE_RESERVATIONS_STATUS      | CHECK           | `CHECK (STATUS IN ('RESERVED', 'RECONCILED', 'RELEASED', 'EXPIRED', 'FAILED'))`                                                  |
| CHK_USAGE_RESERVATIONS_RESERVED    | CHECK           | `CHECK (RESERVED_INPUT_TOKENS >= 0 AND RESERVED_OUTPUT_TOKENS >= 0 AND RESERVED_REQUESTS >= 0)`                                  |
| CHK_USAGE_RESERVATIONS_ACTUAL      | CHECK           | `CHECK (COALESCE(ACTUAL_INPUT_TOKENS, 0) >= 0 AND COALESCE(ACTUAL_OUTPUT_TOKENS, 0) >= 0 AND COALESCE(ACTUAL_REQUESTS, 0) >= 0)` |

**Additional Indexes**

| Index Name                            | Definition                                                | Purpose                                                   |
|---------------------------------------|-----------------------------------------------------------|-----------------------------------------------------------|
| IDX_USAGE_RESERVATIONS_OUTSTANDING    | `INDEX (USER_ID, PERIOD_START) WHERE STATUS = 'RESERVED'` | Sum outstanding reservations during check-and-reserve     |
| IDX_USAGE_RESERVATIONS_STATUS_EXPIRES | `INDEX (STATUS, EXPIRES_AT)`                              | [Stale reservation recovery](#stale-reservation-recovery) |

**Design notes:**

- Statuses: `RESERVED` (in flight), `RECONCILED` (actual usage applied to the counters), `RELEASED` (nothing billable, quota returned), `EXPIRED` (never reconciled; reserved amounts counted as used by the [Stale reservation recovery](#stale-reservation-recovery) job), `FAILED` (the reservation could not be reconciled; needs investigation).
- Only `RESERVED` rows count as outstanding. On reconciliation the actual usage moves into `USAGE_COUNTERS` in the same transaction, so quota is never counted twice or dropped.

##### **6. USAGE_RECORDS**

Append-only records of actual model consumption, one per execution. The detailed usage history used by the summary and report APIs.

| Column           | Data Type   | Size  | Constraint          | Description                                       |
|------------------|-------------|-------|---------------------|---------------------------------------------------|
| ID               | UUID        | -     | PK, NOT NULL        | UUIDv7                                            |
| EVENT_ID         | VARCHAR     | 100   | UK, NOT NULL        | ID of the execution-result event that produced it |
| EXECUTION_ID     | UUID        | -     | UK, NOT NULL        | Conversation execution identifier (no FK)         |
| USER_ID          | UUID        | -     | NOT NULL            | User identifier (Identity-owned, no FK)           |
| WORKSPACE_ID     | UUID        | -     | NOT NULL            | Workspace attribution (Assistant-owned, no FK)    |
| PROVIDER         | VARCHAR     | 100   | NOT NULL            | AI provider                                       |
| MODEL            | VARCHAR     | 100   | NOT NULL            | Model identifier                                  |
| EXECUTION_STATUS | VARCHAR     | 20    | NOT NULL            | COMPLETED, FAILED, CANCELLED                      |
| INPUT_TOKENS     | INTEGER     | -     | NOT NULL, DEFAULT 0 | Actual input tokens                               |
| OUTPUT_TOKENS    | INTEGER     | -     | NOT NULL, DEFAULT 0 | Actual output tokens                              |
| REQUEST_COUNT    | INTEGER     | -     | NOT NULL, DEFAULT 0 | Number of billable model requests                 |
| ESTIMATED_COST   | DECIMAL     | 20,10 | NOT NULL            | Calculated provider cost                          |
| CURRENCY         | VARCHAR     | 3     | NOT NULL            | ISO currency code of the cost                     |
| PRICING_VERSION  | VARCHAR     | 50    | NOT NULL            | `MODEL_PRICES.PRICING_VERSION` used               |
| OCCURRED_AT      | TIMESTAMPTZ | -     | NOT NULL            | Execution completion timestamp                    |
| CREATED_AT       | TIMESTAMPTZ | -     | NOT NULL            | Record creation timestamp                         |
| UPDATED_AT       | TIMESTAMPTZ | -     | NOT NULL            | Last updated timestamp                            |

**Constraints**

| Constraint Name                    | Constraint Type | Definition                                                         |
|------------------------------------|-----------------|--------------------------------------------------------------------|
| PK_USAGE_RECORDS                   | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                 |
| UK_USAGE_RECORDS_EVENT_ID          | UNIQUE          | `UNIQUE (EVENT_ID)`                                                |
| UK_USAGE_RECORDS_EXECUTION_ID      | UNIQUE          | `UNIQUE (EXECUTION_ID)`                                            |
| CHK_USAGE_RECORDS_EXECUTION_STATUS | CHECK           | `CHECK (EXECUTION_STATUS IN ('COMPLETED', 'FAILED', 'CANCELLED'))` |
| CHK_USAGE_RECORDS_INPUT_TOKENS     | CHECK           | `CHECK (INPUT_TOKENS >= 0)`                                        |
| CHK_USAGE_RECORDS_OUTPUT_TOKENS    | CHECK           | `CHECK (OUTPUT_TOKENS >= 0)`                                       |
| CHK_USAGE_RECORDS_REQUEST_COUNT    | CHECK           | `CHECK (REQUEST_COUNT >= 0)`                                       |
| CHK_USAGE_RECORDS_ESTIMATED_COST   | CHECK           | `CHECK (ESTIMATED_COST >= 0)`                                      |

**Additional Indexes**

| Index Name                                | Definition                                   | Purpose                                      |
|-------------------------------------------|----------------------------------------------|----------------------------------------------|
| IDX_USAGE_RECORDS_USER_ID_OCCURRED_AT     | `INDEX (USER_ID, OCCURRED_AT)`               | User usage summary                           |
| IDX_USAGE_RECORDS_USER_WORKSPACE_OCCURRED | `INDEX (USER_ID, WORKSPACE_ID, OCCURRED_AT)` | Workspace usage                              |
| IDX_USAGE_RECORDS_OCCURRED_AT             | `INDEX (OCCURRED_AT)`                        | Administrative reports and retention cleanup |

**Design notes:**

- Prompts, completions, credentials and other conversation content are never stored here.
- The table is named `USAGE_RECORDS` (the draft offered `USER_USAGE` / `USAGE_EVENTS`) so it is not confused with `PROCESSED_EVENTS` or `OUTBOX_EVENTS`.
- When ClickHouse is introduced, this table's rows are what flows into it.

##### **7. MODEL_PRICES**

Versioned provider/model pricing catalogue, so historical cost calculations stay consistent when provider pricing changes.

| Column                   | Data Type   | Size  | Constraint   | Description                     |
|--------------------------|-------------|-------|--------------|---------------------------------|
| ID                       | UUID        | -     | PK, NOT NULL | UUIDv7                          |
| PROVIDER                 | VARCHAR     | 100   | NOT NULL     | AI provider                     |
| MODEL                    | VARCHAR     | 100   | NOT NULL     | Model identifier                |
| INPUT_PRICE_PER_MILLION  | DECIMAL     | 20,10 | NOT NULL     | Price per million input tokens  |
| OUTPUT_PRICE_PER_MILLION | DECIMAL     | 20,10 | NOT NULL     | Price per million output tokens |
| CURRENCY                 | VARCHAR     | 3     | NOT NULL     | ISO currency code               |
| PRICING_VERSION          | VARCHAR     | 50    | NOT NULL     | Pricing version label           |
| EFFECTIVE_FROM           | TIMESTAMPTZ | -     | NOT NULL     | Pricing start                   |
| EFFECTIVE_UNTIL          | TIMESTAMPTZ | -     | NULL         | Pricing end; NULL = current     |
| CREATED_AT               | TIMESTAMPTZ | -     | NOT NULL     | Record creation timestamp       |
| UPDATED_AT               | TIMESTAMPTZ | -     | NOT NULL     | Last updated timestamp          |

**Constraints**

| Constraint Name                        | Constraint Type | Definition                                                                                                                    |
|----------------------------------------|-----------------|-------------------------------------------------------------------------------------------------------------------------------|
| PK_MODEL_PRICES                        | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                                                            |
| UK_MODEL_PRICES_PROVIDER_MODEL_VERSION | UNIQUE          | `UNIQUE (PROVIDER, MODEL, PRICING_VERSION)`                                                                                   |
| EXC_MODEL_PRICES_NO_OVERLAP            | EXCLUDE         | `EXCLUDE USING gist (PROVIDER WITH =, MODEL WITH =, tstzrange(EFFECTIVE_FROM, EFFECTIVE_UNTIL) WITH &&)` (needs `btree_gist`) |
| CHK_MODEL_PRICES_EFFECTIVE             | CHECK           | `CHECK (EFFECTIVE_UNTIL IS NULL OR EFFECTIVE_UNTIL > EFFECTIVE_FROM)`                                                         |
| CHK_MODEL_PRICES_PRICES                | CHECK           | `CHECK (INPUT_PRICE_PER_MILLION >= 0 AND OUTPUT_PRICE_PER_MILLION >= 0)`                                                      |

**Additional Indexes**

None. The exclusion constraint's GiST index serves the "price effective at time T" lookup.

**Design notes:**

- `Estimated Cost = (Input Tokens × Input Price Per Million / 1,000,000) + (Output Tokens × Output Price Per Million / 1,000,000)`, using the price effective at the execution's `OCCURRED_AT`.
- The result is an **estimated provider cost**, not necessarily the provider's final invoice amount. Provider billing may include cached input tokens, discounts, additional modalities, reasoning tokens, rounding and other provider-specific charges; extend the pricing model when these dimensions become relevant.
- Pricing is never hardcoded into event-consumer logic. Rows are loaded through database migrations for now (no pricing API; see [Open Questions](#open-questions)).
- An execution whose provider/model has no effective price is still recorded, with cost 0 and pricing version `UNPRICED`, and raises an alert, so usage is never lost because pricing is missing.

##### **8. USAGE_NOTIFICATIONS**

Threshold notifications already sent, so each threshold is notified once per user, scope, dimension and period.

| Column            | Data Type   | Size | Constraint   | Description                                       |
|-------------------|-------------|------|--------------|---------------------------------------------------|
| ID                | UUID        | -    | PK, NOT NULL | UUIDv7                                            |
| USER_ID           | UUID        | -    | NOT NULL     | User identifier (Identity-owned, no FK)           |
| PROVIDER          | VARCHAR     | 100  | NULL         | Limit scope provider; NULL = all providers        |
| MODEL             | VARCHAR     | 100  | NULL         | Limit scope model; NULL = all models              |
| DIMENSION         | VARCHAR     | 20   | NOT NULL     | INPUT_TOKENS, OUTPUT_TOKENS, REQUESTS             |
| PERIOD_START      | TIMESTAMPTZ | -    | NOT NULL     | Quota period start                                |
| THRESHOLD_PERCENT | INTEGER     | -    | NOT NULL     | Threshold crossed, e.g. 80, 90, 100               |
| OUTBOX_EVENT_ID   | UUID        | -    | FK, NOT NULL | Email request published for it (OUTBOX_EVENTS.ID) |
| CREATED_AT        | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                         |
| UPDATED_AT        | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                            |

**Constraints**

| Constraint Name                   | Constraint Type | Definition                                                                                         |
|-----------------------------------|-----------------|----------------------------------------------------------------------------------------------------|
| PK_USAGE_NOTIFICATIONS            | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                                 |
| UK_USAGE_NOTIFICATIONS_THRESHOLD  | UNIQUE          | `UNIQUE NULLS NOT DISTINCT (USER_ID, PROVIDER, MODEL, DIMENSION, PERIOD_START, THRESHOLD_PERCENT)` |
| FK_USAGE_NOTIFICATIONS_OUTBOX     | FOREIGN KEY     | `FOREIGN KEY (OUTBOX_EVENT_ID) REFERENCES OUTBOX_EVENTS(ID)`                                       |
| CHK_USAGE_NOTIFICATIONS_DIMENSION | CHECK           | `CHECK (DIMENSION IN ('INPUT_TOKENS', 'OUTPUT_TOKENS', 'REQUESTS'))`                               |
| CHK_USAGE_NOTIFICATIONS_THRESHOLD | CHECK           | `CHECK (THRESHOLD_PERCENT BETWEEN 1 AND 100)`                                                      |

**Additional Indexes**

| Index Name                              | Definition                | Purpose                             |
|-----------------------------------------|---------------------------|-------------------------------------|
| IDX_USAGE_NOTIFICATIONS_PERIOD_START    | `INDEX (PERIOD_START)`    | Retention cleanup of closed periods |
| IDX_USAGE_NOTIFICATIONS_OUTBOX_EVENT_ID | `INDEX (OUTBOX_EVENT_ID)` | FK lookup                           |

**Design notes:**

- The row, the counter update and the outbox event are committed in one transaction. The unique constraint turns a duplicate threshold crossing (redelivered event, concurrent consumers) into a no-op.
- The outbox row must be retained at least as long as the notification row references it; the [Outbox cleanup](#outbox-cleanup) job only removes outbox rows no longer referenced.

##### **9. PROCESSED_EVENTS**

Consumed Kafka events, for idempotent processing.

| Column       | Data Type   | Size | Constraint   | Description                             |
|--------------|-------------|------|--------------|-----------------------------------------|
| ID           | UUID        | -    | PK, NOT NULL | UUIDv7                                  |
| EVENT_ID     | VARCHAR     | 100  | UK, NOT NULL | Unique identifier of the consumed event |
| EVENT_TYPE   | VARCHAR     | 100  | NOT NULL     | Event type                              |
| SOURCE       | VARCHAR     | 100  | NOT NULL     | Producer component                      |
| TOPIC_NAME   | VARCHAR     | 200  | NOT NULL     | Topic the event was consumed from       |
| PROCESSED_AT | TIMESTAMPTZ | -    | NOT NULL     | Processing timestamp                    |
| CREATED_AT   | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp               |
| UPDATED_AT   | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                  |

**Constraints**

| Constraint Name              | Constraint Type | Definition          |
|------------------------------|-----------------|---------------------|
| PK_PROCESSED_EVENTS          | PRIMARY KEY     | `PRIMARY KEY (ID)`  |
| UK_PROCESSED_EVENTS_EVENT_ID | UNIQUE          | `UNIQUE (EVENT_ID)` |

**Additional Indexes**

| Index Name                        | Definition             | Purpose           |
|-----------------------------------|------------------------|-------------------|
| IDX_PROCESSED_EVENTS_PROCESSED_AT | `INDEX (PROCESSED_AT)` | Retention cleanup |

**Design notes:**

- The `PROCESSED_EVENTS` row is inserted in the same transaction as the event's effects. A redelivered event hits the unique constraint and is acknowledged without being applied again.
- Unlike the Notification Component's `EVENT` table, payloads are not stored: failed events stay in the DLQ, and Kafka consumer retries handle transient failures.

##### **10. OUTBOX_EVENTS**

Stores events to be published to Kafka (Transactional Outbox Pattern): email requests for usage notifications.

| Column       | Data Type   | Size | Constraint          | Description                         |
|--------------|-------------|------|---------------------|-------------------------------------|
| ID           | UUID        | -    | PK, NOT NULL        | Unique event identifier             |
| EVENT_TYPE   | VARCHAR     | 100  | NOT NULL            | Event type                          |
| PAYLOAD      | JSONB       | -    | NOT NULL            | Event payload                       |
| RETRY_COUNT  | INTEGER     | -    | NOT NULL, DEFAULT 0 | Number of publishing attempts       |
| STATUS       | VARCHAR     | 20   | NOT NULL            | PENDING, SKIPPED, PUBLISHED, FAILED |
| PUBLISHED_AT | TIMESTAMPTZ | -    | NULL                | Successful publishing timestamp     |
| CREATED_AT   | TIMESTAMPTZ | -    | NOT NULL            | Record creation timestamp           |
| UPDATED_AT   | TIMESTAMPTZ | -    | NOT NULL            | Last updated timestamp              |

**Constraints**

| Constraint Name               | Constraint Type | Definition                                                        |
|-------------------------------|-----------------|-------------------------------------------------------------------|
| PK_OUTBOX_EVENTS              | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                |
| CHK_OUTBOX_EVENTS_STATUS      | CHECK           | `CHECK (STATUS IN ('PENDING', 'SKIPPED', 'PUBLISHED', 'FAILED'))` |
| CHK_OUTBOX_EVENTS_RETRY_COUNT | CHECK           | `CHECK (RETRY_COUNT >= 0)`                                        |
| CHK_OUTBOX_EVENTS_PAYLOAD     | CHECK           | `CHECK (jsonb_typeof(PAYLOAD) = 'object')`                        |

**Additional Indexes**

| Index Name                | Definition                                    | Purpose                                            |
|---------------------------|-----------------------------------------------|----------------------------------------------------|
| IDX_OUTBOX_EVENTS_PENDING | `INDEX (CREATED_AT) WHERE STATUS = 'PENDING'` | Efficiently retrieve pending events for publishing |
| IDX_OUTBOX_EVENTS_STATUS  | `INDEX (STATUS)`                              | Efficiently retrieve events based on status        |

**Views**

View required: **No**. The one shared rule, "which plan applies to this user", must also cover users with no `USER_PLANS` row (default plan), which a view keyed by user cannot produce. It lives in one repository query used by Reserve Quota and the usage summary.

#### Analytics store (later)

ClickHouse is the recommended store for high-volume analytical queries once PostgreSQL is no longer enough. Starting point, to be validated against actual query patterns and data volume:

```sql
CREATE TABLE usage_events
(
    event_id UUID,
    execution_id UUID,
    user_id UUID,
    workspace_id UUID,
    provider LowCardinality(String),
    model LowCardinality(String),
    input_tokens UInt64,
    output_tokens UInt64,
    request_count UInt32,
    estimated_cost Decimal(20, 10),
    currency LowCardinality(String),
    pricing_version String,
    occurred_at DateTime64(3, 'UTC'),
    ingested_at DateTime64(3, 'UTC')
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(occurred_at)
ORDER BY (user_id, occurred_at, workspace_id, provider, model);
```

- Partition detailed usage by month. Avoid partitioning by user or workspace, which creates excessive partitions, and avoid unbounded high-cardinality dimensions unless required.
- Choose sort keys from the most common reporting filters; pre-aggregate common reports and dashboards if query volume warrants it.
- Define retention and deletion policies.
- Design for duplicate event delivery: a plain MergeTree table does not enforce uniqueness. Use an explicit deduplication strategy, such as a staging layer, a suitable replacing table design, or query-time deduplication.
- Introducing it adds an Analytics Ingestion Reconciliation job (detect Kafka-to-ClickHouse ingestion gaps or lag) and a ClickHouse ingestion lag metric.

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                           |
|----------------------------------|---------------------------------|
| **Protocol**                     | REST                            |
| **Method**                       | GET                             |
| **Endpoint**                     | `/internal/usage/api/v1/health` |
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

#### Reserve Quota API

Reserves quota before model execution. Called by the Orchestration Component only.

| Attribute                        | Value                                                                  |
|----------------------------------|------------------------------------------------------------------------|
| **Protocol**                     | gRPC (internal, from Orchestration Component); resource contract below |
| **Method**                       | POST                                                                   |
| **Endpoint**                     | `/internal/usage/api/v1/reservations`                                  |
| **Timeout**                      | 2 seconds (estimate; on the chat critical path)                        |
| **Authentication**               | Yes (service identity, plus the end user's validated token context)    |
| **Authorization**                | Yes (caller must be the Orchestration Component)                       |
| **Caching**                      | No                                                                     |
| **Audit**                        | No (the reservation row is the record)                                 |
| **Synchronous/Asynchronous**     | Synchronous                                                            |
| **Idempotency**                  | Yes (by `executionId`)                                                 |
| **Pagination**                   | NA                                                                     |
| **Internal/External API**        | Internal                                                               |
| **Read/Write Heavy Operation**   | Write Heavy                                                            |
| **Number of request per second** | 100 (estimate)                                                         |
| **Success Http Status Code**     | 201 CREATED (reserved) / 200 OK (existing reservation returned)        |

=== "Request"

    ```json
    {
      "executionId": "019b3c1e-7a2f-7c41-9d2e-4f6a8b1c2d3e",
      "workspaceId": "019b3c1e-6b10-7a22-8e11-2a3b4c5d6e7f",
      "provider": "provider-a",
      "model": "model-x",
      "estimatedInputTokens": 12000,
      "maxOutputTokens": 2000
    }
    ```

=== "Response"

    - Response — reservation accepted (201 CREATED), or existing reservation for a retried `executionId` (200 OK)

    ```json
    {
      "reservationId": "019b3c1e-8c33-7d10-a1b2-c3d4e5f60718",
      "executionId": "019b3c1e-7a2f-7c41-9d2e-4f6a8b1c2d3e",
      "status": "RESERVED",
      "provider": "provider-a",
      "model": "model-x",
      "fallbackApplied": false,
      "periodStart": "2026-12-01T00:00:00Z",
      "periodEnd": "2027-01-01T00:00:00Z",
      "expiresAt": "2026-12-19T08:10:00Z"
    }
    ```

    - Response — quota exhausted (429 TOO_MANY_REQUESTS), error code `QUOTA_EXHAUSTED`, in the standard error format with the exhausted scope and dimension in the business error message
    - Response — quota cannot be safely determined, e.g. database or plan projection unavailable (503 SERVICE_UNAVAILABLE), error code `QUOTA_UNAVAILABLE`
    - Response — invalid request (422 UNPROCESSABLE_ENTITY)

!!! note
    - The user identity comes from the authenticated, trusted service context (the end user's validated token claims propagated by the Orchestration Component). A `userId` in the request body is never trusted, so the contract has none.
    - Reservation size: one model request; `estimatedInputTokens` estimated from the prepared prompt; output bounded by the request's effective `maxOutputTokens` and the model/platform maximum.
    - Check-and-reserve runs in one transaction: lock the user's counter rows for the period (`SELECT … FOR UPDATE`), sum outstanding `RESERVED` rows, compare against every applicable limit, insert the reservation. Example: a user with 1,000 output tokens remaining sends two concurrent requests that each reserve 800; without the lock both would pass and reserve 1,600.
    - A repeated request with the same `executionId` returns the existing reservation (200 OK) instead of reserving again.
    - With the `FALLBACK` policy, an exhausted model may be replaced by an allowed alternative; the response then carries the fallback `model` and `"fallbackApplied": true`, and the Orchestration Component must tell the client.
    - Reservations expire 10 minutes after creation (estimate: well above the longest expected execution). Expiry does not release them (see the [Stale reservation recovery](#stale-reservation-recovery) job).

#### Get User Usage Summary API

Returns the authenticated user's aggregate usage, applicable limits, remaining quota and period boundaries.

| Attribute                        | Value                                     |
|----------------------------------|-------------------------------------------|
| **Protocol**                     | REST                                      |
| **Method**                       | GET                                       |
| **Endpoint**                     | `/usage/api/v1/user/usage?period=MONTHLY` |
| **Timeout**                      | 60 seconds                                |
| **Authentication**               | Yes                                       |
| **Authorization**                | Yes (own usage only)                      |
| **Caching**                      | No                                        |
| **Audit**                        | No                                        |
| **Synchronous/Asynchronous**     | Synchronous                               |
| **Idempotency**                  | Yes                                       |
| **Pagination**                   | No                                        |
| **Internal/External API**        | External                                  |
| **Read/Write Heavy Operation**   | Read Heavy                                |
| **Number of request per second** | 10 (estimate)                             |
| **Success Http Status Code**     | 200 OK                                    |

=== "Request"

    None. `period` is the plan's quota period (`MONTHLY` or `DAILY`); the current period is returned.

=== "Response"

    ```json
    {
      "plan": "PLUS",
      "periodStart": "2026-12-01T00:00:00Z",
      "periodEnd": "2027-01-01T00:00:00Z",
      "exhaustionPolicy": "BLOCK",
      "usage": [
        {
          "provider": "provider-a",
          "model": "model-x",
          "inputTokens": { "used": 412000, "reserved": 12000, "limit": 1000000, "remaining": 576000 },
          "outputTokens": { "used": 98000, "reserved": 2000, "limit": 250000, "remaining": 150000 },
          "requests": { "used": 210, "reserved": 1, "limit": 500, "remaining": 289 }
        },
        {
          "provider": null,
          "model": null,
          "inputTokens": { "used": 530000, "reserved": 12000, "limit": null, "remaining": null },
          "outputTokens": { "used": 121000, "reserved": 2000, "limit": null, "remaining": null },
          "requests": { "used": 260, "reserved": 1, "limit": null, "remaining": null }
        }
      ]
    }
    ```

!!! note
    The user ID comes from the access token. Estimated provider cost is not returned to end users unless product policy permits it (see [Open Questions](#open-questions)). `limit: null` means the dimension is not limited at that scope.

#### Get Workspace Usage API

Returns usage attributed to one of the authenticated user's workspaces.

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | GET                                                           |
| **Endpoint**                     | `/usage/api/v1/workspaces/{workspaceId}/usage?period=MONTHLY` |
| **Timeout**                      | 60 seconds                                                    |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes (results filtered to the caller's own usage)              |
| **Caching**                      | No                                                            |
| **Audit**                        | No                                                            |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | No                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Read Heavy                                                    |
| **Number of request per second** | 10 (estimate)                                                 |
| **Success Http Status Code**     | 200 OK                                                        |

=== "Request"

    None

=== "Response"

    ```json
    {
      "workspaceId": "019b3c1e-6b10-7a22-8e11-2a3b4c5d6e7f",
      "periodStart": "2026-12-01T00:00:00Z",
      "periodEnd": "2027-01-01T00:00:00Z",
      "usage": [
        {
          "provider": "provider-a",
          "model": "model-x",
          "inputTokens": 212000,
          "outputTokens": 51000,
          "requests": 120
        }
      ]
    }
    ```

!!! note
    The query is always `USER_ID = <token user> AND WORKSPACE_ID = {workspaceId}`, so another user's workspace ID returns no usage rather than someone else's data. The Usage Component does not become the authority for workspace ownership and does not call the Assistant Component. Workspace usage has no limits: quota is per user.

#### Get Usage Report API

Administrative usage report over a date range, grouped by a chosen dimension.

| Attribute                        | Value                                                                         |
|----------------------------------|-------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                          |
| **Method**                       | GET                                                                           |
| **Endpoint**                     | `/usage/api/v1/admin/usage-reports?from=&to=&groupBy=PROVIDER&page=0&size=50` |
| **Timeout**                      | 60 seconds                                                                    |
| **Authentication**               | Yes                                                                           |
| **Authorization**                | Yes (administrator role)                                                      |
| **Caching**                      | No                                                                            |
| **Audit**                        | Yes                                                                           |
| **Synchronous/Asynchronous**     | Synchronous                                                                   |
| **Idempotency**                  | Yes                                                                           |
| **Pagination**                   | Yes                                                                           |
| **Internal/External API**        | External                                                                      |
| **Read/Write Heavy Operation**   | Read Heavy                                                                    |
| **Number of request per second** | 1                                                                             |
| **Success Http Status Code**     | 200 OK                                                                        |

=== "Request"

    None. Query parameters: `from` and `to` (UTC, required, at most 92 days apart), `groupBy` (`USER`, `WORKSPACE`, `PROVIDER`, `MODEL`, `DAY`), `page`, `size` (at most 100).

=== "Response"

    ```json
    {
      "from": "2026-12-01T00:00:00Z",
      "to": "2026-12-19T00:00:00Z",
      "groupBy": "PROVIDER",
      "items": [
        {
          "key": "provider-a",
          "inputTokens": 98000000,
          "outputTokens": 21000000,
          "requests": 64000,
          "estimatedCost": 412.5,
          "currency": "USD"
        }
      ],
      "page": 0,
      "size": 50,
      "totalElements": 3
    }
    ```

!!! note
    No unrestricted raw event queries are exposed. Date-range, page-size and rate limits apply, and each call is audited. Whether administrators may see individual-level usage (`groupBy=USER`) or only aggregates is still open (see [Open Questions](#open-questions)).

### Topic Specifications

!!! note "Topic prefix"
    `paia` is the project prefix (`<project>` in the [Event Guidelines](../../guidelines/event-guidelines.md#2-event-naming-conventions)):
    **P**ersonal **AI** **A**ssistant. Always use the literal `<env>` placeholder for the environment.

#### User Query Execution Result Topic

Consumed. Owned and published by the Orchestration Component; the event types, payload, Event Ownership and Partition Configuration are defined in its [User Query Execution Result Topic](../orchestration-service/readme.md#user-query-execution-result-topic). Consumer side:

| Attribute            | Value                                                                        |
|----------------------|------------------------------------------------------------------------------|
| **Topic Name**       | `paia.user-query-execution-result.<env>.topic`                               |
| **Owner**            | Orchestration Component                                                      |
| **Consumer Name**    | `paia.usage.user-query-execution-result.<env>.consumer`                      |
| **DLQ Name**         | `paia.usage.user-query-execution-result.<env>.dlq`                           |
| **Idempotency**      | Yes                                                                          |
| **Audit**            | No                                                                           |
| **Read/Write Heavy** | Write Heavy                                                                  |
| **Batch Supported**  | No                                                                           |
| **Key**              | User Id (So that a user's executions are applied to their counters in order) |

=== "Kafka Success"

    See the payload example in the Orchestration Component's [User Query Execution Result Topic](../orchestration-service/readme.md#user-query-execution-result-topic). Fields used: `executionId`, `userId`, `workspaceId`, `provider`, `model`, `status`, `inputTokens`, `outputTokens`, `requestCount`, `completedAt`.

=== "Kafka Failure"

    NA. Consumers do not publish a response event. An event that still fails after 3 retries with exponential backoff goes to the DLQ above and raises an alert.

!!! note
    - Events consumed: `USER_QUERY_EXECUTION_COMPLETED`, `USER_QUERY_EXECUTION_FAILED` and `USER_QUERY_EXECUTION_CANCELLED`. Failed and cancelled results carry whatever billable tokens the provider reported (0 if none).
    - Processing, in one transaction: insert `PROCESSED_EVENTS`; insert `USAGE_RECORDS` with the estimated cost; update the three `USAGE_COUNTERS` rows; mark the reservation `RECONCILED` (billable usage) or `RELEASED` (nothing billable); evaluate thresholds and insert `USAGE_NOTIFICATIONS` + `OUTBOX_EVENTS` rows for any newly crossed.
    - An event with no matching reservation (e.g. it was already `EXPIRED`) is still recorded and counted, because actual usage is never dropped.
    - The Orchestration Component publishes without an outbox, so an instance crash can lose a result. The [Stale reservation recovery](#stale-reservation-recovery) job therefore counts a reservation that is never reconciled as used, rather than releasing it.

#### Plan Limits Topic

Consumed. Defined by the [Subscription Component](../subscription-management-service/readme.md#plan-limits-topic); repeated here for the consumer side.

| Attribute            | Value                                                               |
|----------------------|---------------------------------------------------------------------|
| **Topic Name**       | `paia.plan-limits.<env>.topic`                                      |
| **Owner**            | Subscription Component                                              |
| **Consumer Name**    | `paia.usage.plan-limits.<env>.consumer`                             |
| **DLQ Name**         | `paia.usage.plan-limits.<env>.dlq`                                  |
| **Idempotency**      | Yes                                                                 |
| **Audit**            | Yes                                                                 |
| **Read/Write Heavy** | Read Heavy                                                          |
| **Batch Supported**  | No                                                                  |
| **Key**              | Plan Id (So that versions of the same plan are applied in sequence) |

**Event Ownership**

| Attribute                | Value                                                                                            |
|--------------------------|--------------------------------------------------------------------------------------------------|
| **Event Name**           | PLAN_LIMITS_CHANGED                                                                              |
| **Producer**             | Subscription Component                                                                           |
| **Consumers**            | Usage Component                                                                                  |
| **Trigger**              | A plan is created, updated or disabled, or a usage limit linked to a plan is updated or disabled |
| **Payload Schema**       | See the Kafka Success / Kafka Failure tabs below                                                 |
| **Delivery Requirement** | At-least-once (transactional outbox + idempotent consumer)                                       |
| **Ordering Requirement** | Yes, per key                                                                                     |
| **Retry Policy**         | 3 retries, exponential backoff, then DLQ                                                         |
| **Retention**            | 7 days                                                                                           |
| **Sensitivity**          | Internal                                                                                         |

**Partition Configuration**

| Attribute                    | Value                            |
|------------------------------|----------------------------------|
| **Number of Partitions**     | 3 (low volume; set by the owner) |
| **Replication Factor**       | 3                                |
| **Minimum In-Sync Replicas** | 2                                |
| **Producer Acknowledgment**  | acks=all                         |
| **Partition Key**            | Plan Id                          |
| **Retention Period**         | 7 days                           |
| **Cleanup Policy**           | delete                           |
| **Maximum Message Size**     | 1 MB                             |

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<plan id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "PLAN_LIMITS_CHANGED",
        "source": "subscription-service",
        "timestamp": "2026-12-19T08:00:00Z",
        "expiryTimestamp": null,
        "data": {
          "planId": "<plan id>",
          "plan": "PLUS",
          "limitsVersion": 3,
          "isDefault": false,
          "enabled": true,
          "quotaPeriod": "MONTHLY",
          "exhaustionPolicy": "BLOCK",
          "warningThresholds": [80, 90, 100],
          "limits": [
            {
              "provider": "provider-a",
              "model": "model-x",
              "inputTokenLimit": 1000000,
              "outputTokenLimit": 250000,
              "requestCountLimit": 500
            }
          ]
        }
      }
    }
    ```

=== "Kafka Failure"

    NA. Consumers do not publish a response event.

!!! note
    The event carries the plan's complete limits snapshot, not a delta, so applying the newest one is always enough. A new plan version affects every user on the plan immediately, with no per-user fan-out.

#### Subscription Lifecycle Topic

Consumed. Defined by the [Subscription Component](../subscription-management-service/readme.md#subscription-lifecycle-topic); repeated here for the consumer side.

| Attribute            | Value                                                                  |
|----------------------|------------------------------------------------------------------------|
| **Topic Name**       | `paia.subscription-lifecycle.<env>.topic`                              |
| **Owner**            | Subscription Component                                                 |
| **Consumer Name**    | `paia.usage.subscription-lifecycle.<env>.consumer`                     |
| **DLQ Name**         | `paia.usage.subscription-lifecycle.<env>.dlq`                          |
| **Idempotency**      | Yes                                                                    |
| **Audit**            | Yes                                                                    |
| **Read/Write Heavy** | Write Heavy                                                            |
| **Batch Supported**  | No                                                                     |
| **Key**              | User Id (So that lifecycle events of a user are processed in sequence) |

**Event Ownership**

| Attribute                | Value                                                                                                       |
|--------------------------|-------------------------------------------------------------------------------------------------------------|
| **Event Name**           | SUBSCRIPTION_ACTIVATED, SUBSCRIPTION_PLAN_CHANGED, SUBSCRIPTION_EXPIRED (others ignored)                    |
| **Producer**             | Subscription Component                                                                                      |
| **Consumers**            | Usage Component                                                                                             |
| **Trigger**              | Subscription lifecycle changes                                                                              |
| **Payload Schema**       | See the [Subscription Component](../subscription-management-service/readme.md#subscription-lifecycle-topic) |
| **Delivery Requirement** | At-least-once (transactional outbox + idempotent consumer)                                                  |
| **Ordering Requirement** | Yes, per key                                                                                                |
| **Retry Policy**         | 3 retries, exponential backoff, then DLQ                                                                    |
| **Retention**            | 7 days                                                                                                      |
| **Sensitivity**          | Internal                                                                                                    |

**Partition Configuration**

Set by the Subscription Component; see its topic specification.

=== "Kafka Success"

    Uses `data.userId`, `data.userSubscriptionId`, `data.planId`, `data.startDate` and `data.expirationDate` from the Subscription Component's payload.

=== "Kafka Failure"

    NA. Consumers do not publish a response event.

#### Email Notification Topic

Produced. Shared inbox topic owned by the [Notification Component](../notification-service/readme.md).

| Attribute            | Value                                                      |
|----------------------|------------------------------------------------------------|
| **Topic Name**       | `paia.send-email-notification.<env>.topic`                 |
| **Owner**            | Notification Component                                     |
| **Consumer Name**    | `paia.notification.send-email-notification.<env>.consumer` |
| **DLQ Name**         | `paia.notification.send-email-notification.<env>.dlq`      |
| **Idempotency**      | Yes                                                        |
| **Audit**            | No                                                         |
| **Read/Write Heavy** | Write Heavy                                                |
| **Batch Supported**  | No                                                         |
| **Key**              | User Id (So that user emails are sent in sequence)         |

**Event Ownership**

| Attribute                | Value                                                                                                            |
|--------------------------|------------------------------------------------------------------------------------------------------------------|
| **Event Name**           | USAGE_THRESHOLD_REACHED_NOTIFICATION, USAGE_QUOTA_EXHAUSTED_NOTIFICATION                                         |
| **Producer**             | Usage Component                                                                                                  |
| **Consumers**            | Notification Component                                                                                           |
| **Trigger**              | A usage counter crosses a configured threshold (100% = quota exhausted)                                          |
| **Payload Schema**       | See the Kafka Success / Kafka Failure tabs below                                                                 |
| **Delivery Requirement** | At-least-once (transactional outbox + idempotent consumer)                                                       |
| **Ordering Requirement** | Yes, per key                                                                                                     |
| **Retry Policy**         | Outbox retry (the [Outbox event publisher](#outbox-event-publisher) job); consumer retries owned by Notification |
| **Retention**            | 7 days                                                                                                           |
| **Sensitivity**          | Confidential                                                                                                     |

**Partition Configuration**

Set by the Notification Component; see its topic specification.

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<user id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "USAGE_THRESHOLD_REACHED_NOTIFICATION",
        "source": "usage-service",
        "timestamp": "2026-12-19T08:00:06Z",
        "expiryTimestamp": "2027-01-01T00:00:00Z",
        "data": {
          "template": {
            "code": "USAGE_THRESHOLD_REACHED",
            "version": "1"
          },
          "recipient": {
            "userId": "<user id>"
          },
          "payload": {
            "thresholdPercent": 80,
            "dimension": "OUTPUT_TOKENS",
            "provider": "provider-a",
            "model": "model-x",
            "periodEnd": "2027-01-01T00:00:00Z"
          }
        }
      }
    }
    ```

=== "Kafka Failure"

    NA. The Notification Component handles delivery failures.

!!! note
    `expiryTimestamp` is the period end: a warning about a period that has already closed is not sent. The two email templates must be registered in the Notification Component.

### Scheduled Jobs

#### Stale reservation recovery

| Attribute                     | Value                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
|-------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Stale reservation recovery                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **Purpose**                   | Find and resolve expired or incomplete reservations without blindly releasing quota                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Description**               | Fetch a batch of 100 `USAGE_RESERVATIONS` where STATUS = RESERVED AND EXPIRES_AT < now. Past `EXPIRES_AT` a reservation stays counted and is reported. Only when `EXPIRES_AT` is more than 24 hours past (grace: the execution's result event normally arrives first, and the [Stale execution reconciliation](../orchestration-service/readme.md#stale-execution-reconciliation) job publishes a failed result for orphaned executions) is it set to EXPIRED and its reserved amounts added to `USAGE_COUNTERS` as used. Results can be lost, because the Orchestration Component publishes without an outbox, so quota is never returned on a guess |
| **Interval / Schedule**       | Every 5 minutes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **Leader election required**  | Yes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Execution Mode**            | Single instance                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| **Distributed Lock Required** | Yes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Execution Timeout**         | 60 seconds                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **Retry Policy**              | NA (next run picks up the remainder)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| **Failure Handling**          | Log and Skip                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| **Idempotency**               | Yes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Batch Size**                | 100                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Concurrency**               | Sequential                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **Monitoring and Alerting**   | Outstanding reservation count, reservations past `EXPIRES_AT`, EXPIRED count; alert when any reservation is expired by policy                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| **Audit**                     | No                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |

#### Outbox event publisher

| Attribute                     | Value                                                                                                                              |
|-------------------------------|------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Outbox event publisher                                                                                                             |
| **Purpose**                   | Publish pending usage notification events and retry failed publications                                                            |
| **Description**               | Fetch a batch of 100 `OUTBOX_EVENTS` where STATUS = PENDING (or FAILED and RETRY_COUNT < :maxRetryCount) and publish them to Kafka |
| **Interval / Schedule**       | Every 1 minute                                                                                                                     |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                         |
| **Leader election required**  | Yes                                                                                                                                |
| **Execution Mode**            | Single instance (Kafka publish will distribute the load)                                                                           |
| **Distributed Lock Required** | Yes                                                                                                                                |
| **Execution Timeout**         | 60 seconds                                                                                                                         |
| **Retry Policy**              | Up to :maxRetryCount attempts across runs                                                                                          |
| **Failure Handling**          | Log and Skip                                                                                                                       |
| **Idempotency**               | Yes                                                                                                                                |
| **Batch Size**                | 100                                                                                                                                |
| **Concurrency**               | Sequential                                                                                                                         |
| **Monitoring and Alerting**   | Pending and FAILED outbox counts; alert on events that reach :maxRetryCount                                                        |
| **Audit**                     | No                                                                                                                                 |

#### Outbox cleanup

| Attribute                     | Value                                                                                                                                                             |
|-------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Outbox cleanup                                                                                                                                                    |
| **Purpose**                   | Remove published outbox events that are no longer needed                                                                                                          |
| **Description**               | Delete `OUTBOX_EVENTS` where STATUS IN (PUBLISHED, SKIPPED) AND PUBLISHED_AT < now - 7 days and no `USAGE_NOTIFICATIONS` row references them, in batches of 1,000 |
| **Interval / Schedule**       | Daily                                                                                                                                                             |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                        |
| **Leader election required**  | Yes                                                                                                                                                               |
| **Execution Mode**            | Single instance                                                                                                                                                   |
| **Distributed Lock Required** | Yes                                                                                                                                                               |
| **Execution Timeout**         | 60 seconds                                                                                                                                                        |
| **Retry Policy**              | NA (next run picks up the remainder)                                                                                                                              |
| **Failure Handling**          | Log and Skip                                                                                                                                                      |
| **Idempotency**               | Yes                                                                                                                                                               |
| **Batch Size**                | 1,000                                                                                                                                                             |
| **Concurrency**               | Sequential                                                                                                                                                        |
| **Monitoring and Alerting**   | Rows deleted, execution duration                                                                                                                                  |
| **Audit**                     | No                                                                                                                                                                |

#### Usage reconciliation

| Attribute                     | Value                                                                                                                                                                                                                             |
|-------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Usage reconciliation                                                                                                                                                                                                              |
| **Purpose**                   | Detect accounting inconsistencies between usage records, reservations and operational counters                                                                                                                                    |
| **Description**               | For the current period, compare the sum of `USAGE_RECORDS` per user and scope with `USAGE_COUNTERS`, and find reservations still RESERVED whose execution already has a usage record. Mismatches are reported, not auto-corrected |
| **Interval / Schedule**       | Hourly                                                                                                                                                                                                                            |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                                                                                        |
| **Leader election required**  | Yes                                                                                                                                                                                                                               |
| **Execution Mode**            | Single instance                                                                                                                                                                                                                   |
| **Distributed Lock Required** | Yes                                                                                                                                                                                                                               |
| **Execution Timeout**         | 5 minutes                                                                                                                                                                                                                         |
| **Retry Policy**              | NA                                                                                                                                                                                                                                |
| **Failure Handling**          | Manual intervention (alert)                                                                                                                                                                                                       |
| **Idempotency**               | Yes                                                                                                                                                                                                                               |
| **Batch Size**                | 1,000 users per page                                                                                                                                                                                                              |
| **Concurrency**               | Sequential                                                                                                                                                                                                                        |
| **Monitoring and Alerting**   | Reconciliation failures count; alert on any mismatch                                                                                                                                                                              |
| **Audit**                     | No                                                                                                                                                                                                                                |

#### Plan projection reconciliation

| Attribute                     | Value                                                                                                                                                                                                                                                                                             |
|-------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Plan projection reconciliation                                                                                                                                                                                                                                                                    |
| **Purpose**                   | Detect missing or stale plan-limit projections                                                                                                                                                                                                                                                    |
| **Description**               | Read all plans from the Subscription Component's List Plans API and compare each plan's limits version with `PLANS.LIMITS_VERSION`; fetch Read Plan Details for any plan that is missing or behind and apply it as if it were a `PLAN_LIMITS_CHANGED` event. Also alert if no default plan exists |
| **Interval / Schedule**       | Every 6 hours                                                                                                                                                                                                                                                                                     |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                                                                                                                                                        |
| **Leader election required**  | Yes                                                                                                                                                                                                                                                                                               |
| **Execution Mode**            | Single instance                                                                                                                                                                                                                                                                                   |
| **Distributed Lock Required** | Yes                                                                                                                                                                                                                                                                                               |
| **Execution Timeout**         | 60 seconds                                                                                                                                                                                                                                                                                        |
| **Retry Policy**              | 3 retries with exponential backoff on Subscription API errors                                                                                                                                                                                                                                     |
| **Failure Handling**          | Log and Skip                                                                                                                                                                                                                                                                                      |
| **Idempotency**               | Yes                                                                                                                                                                                                                                                                                               |
| **Batch Size**                | All plans (small catalog)                                                                                                                                                                                                                                                                         |
| **Concurrency**               | Sequential                                                                                                                                                                                                                                                                                        |
| **Monitoring and Alerting**   | Plans corrected per run; alert on a missing default plan or any correction                                                                                                                                                                                                                        |
| **Audit**                     | No                                                                                                                                                                                                                                                                                                |

#### Usage data retention

| Attribute                     | Value                                                                                                                                                                                                                                                                                                                                  |
|-------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Usage data retention                                                                                                                                                                                                                                                                                                                   |
| **Purpose**                   | Remove or archive operational records according to the retention policy                                                                                                                                                                                                                                                                |
| **Description**               | Delete, in batches of 1,000: `USAGE_RECORDS` with OCCURRED_AT older than :usageRetention; `USAGE_COUNTERS` and `USAGE_NOTIFICATIONS` for periods ended more than :counterRetention ago; `USAGE_RESERVATIONS` not RESERVED and older than 30 days; `PROCESSED_EVENTS` with PROCESSED_AT older than 14 days (twice the broker retention) |
| **Interval / Schedule**       | Daily                                                                                                                                                                                                                                                                                                                                  |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                                                                                                                                                                                             |
| **Leader election required**  | Yes                                                                                                                                                                                                                                                                                                                                    |
| **Execution Mode**            | Single instance                                                                                                                                                                                                                                                                                                                        |
| **Distributed Lock Required** | Yes                                                                                                                                                                                                                                                                                                                                    |
| **Execution Timeout**         | 5 minutes                                                                                                                                                                                                                                                                                                                              |
| **Retry Policy**              | NA (next run picks up the remainder)                                                                                                                                                                                                                                                                                                   |
| **Failure Handling**          | Log and Skip                                                                                                                                                                                                                                                                                                                           |
| **Idempotency**               | Yes                                                                                                                                                                                                                                                                                                                                    |
| **Batch Size**                | 1,000                                                                                                                                                                                                                                                                                                                                  |
| **Concurrency**               | Sequential                                                                                                                                                                                                                                                                                                                             |
| **Monitoring and Alerting**   | Rows deleted per table, execution duration                                                                                                                                                                                                                                                                                             |
| **Audit**                     | Yes                                                                                                                                                                                                                                                                                                                                    |

!!! note
    The draft's "Threshold Notification Recovery" job is the [Outbox event publisher](#outbox-event-publisher) job (outbox retry); Notification Component retries delivery. "Analytics Ingestion Reconciliation" is added with ClickHouse. `:usageRetention` and `:counterRetention` are open (see [Open Questions](#open-questions)).

### Sequence Diagrams

#### Reserve Quota Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Orch as Orchestration Service
    participant Usage as Usage Service
    participant DB as PostgreSQL
    participant Gateway as AI Model Gateway / Provider

    User->>Client: Submit prompt
    Client->>Orch: POST /orchestration/api/v1/conversations/{conversationId}/messages
    Orch->>Orch: Validate token, resolve workspace, model and maxOutputTokens, generate executionId
    Orch->>Usage: Reserve quota (executionId, workspaceId, provider, model, estimates) (gRPC)
    Usage->>DB: Find existing reservation for executionId
    alt Reservation already exists
        DB-->>Usage: Existing reservation
        Usage-->>Orch: 200 OK (existing reservation)
    else New reservation
        Usage->>DB: BEGIN, then resolve user's plan and applicable limits
        Usage->>DB: Lock counter rows for the period, sum outstanding reservations
        alt Quota available (or policy allows)
            Usage->>DB: Insert USAGE_RESERVATIONS (RESERVED), then COMMIT
            Usage-->>Orch: 201 CREATED (reservation)
        else Quota exhausted (BLOCK)
            Usage->>DB: ROLLBACK
            Usage-->>Orch: 429 QUOTA_EXHAUSTED
        else Database or projection unavailable
            Usage-->>Orch: 503 QUOTA_UNAVAILABLE (fail closed)
        end
    end
    alt Reserved
        Orch->>Gateway: Invoke model
        Gateway-->>Orch: Streamed response
        Orch-->>Client: SSE events
    else Denied
        Orch-->>Client: 429 / 503 error response (provider not called)
    end
```

1. The client submits a message to the Orchestration Component.
2. The Orchestration Component validates the request, resolves the conversation's workspace, the provider/model and the maximum output-token allowance, and generates the execution ID.
3. The Orchestration Component calls the Usage Component to reserve quota. The user ID comes from the trusted service context.
4. The Usage Component looks up an existing reservation for the execution ID.
    - **Existing:** it is returned unchanged (200 OK); nothing is reserved twice.
5. Otherwise, in one transaction, the Usage Component:
    1. Resolves the user's plan (`USER_PLANS`, else the default plan) and every limit whose scope covers the provider/model.
    2. Locks the user's counter rows for the period and sums the outstanding `RESERVED` reservations.
    3. Computes `Available Quota = Configured Limit - Actual Usage - Outstanding Reservations` for each limit and dimension.
    4. Inserts the reservation and commits (201 CREATED).
- **On quota exhausted:** with `BLOCK` the Usage Component returns 429 `QUOTA_EXHAUSTED`; `SOFT_LIMIT` allows the configured overage; `FALLBACK` reserves an allowed alternative model and returns it with `fallbackApplied: true`.
- **On failure:** if quota availability cannot be determined, the Usage Component returns 503 and the Orchestration Component rejects the request without calling the provider.

#### Reconcile Actual Usage Flow

```mermaid
sequenceDiagram
    autonumber
    participant Orch as Orchestration Service
    participant Conv as Conversation Service
    participant Kafka as Message Broker
    participant Usage as Usage Service
    participant DB as PostgreSQL
    participant Notif as Notification Service

    Orch->>Conv: Persist final execution with actual provider usage (gRPC)
    Conv->>Conv: Commit execution in one local transaction
    Conv-->>Orch: Acknowledged
    Orch->>Kafka: Publish USER_QUERY_EXECUTION_COMPLETED / FAILED / CANCELLED
    Kafka->>Usage: Consume event (paia.usage.user-query-execution-result.<env>.consumer)
    Usage->>DB: BEGIN, then insert PROCESSED_EVENTS (eventId)
    alt Duplicate event
        DB-->>Usage: Unique violation
        Usage->>DB: ROLLBACK, then acknowledge
    else New event
        Usage->>DB: Look up effective MODEL_PRICES, insert USAGE_RECORDS with estimated cost
        Usage->>DB: Update exact, provider and global USAGE_COUNTERS
        Usage->>DB: Mark reservation RECONCILED or RELEASED
        Usage->>DB: For newly crossed thresholds: insert USAGE_NOTIFICATIONS and OUTBOX_EVENTS
        Usage->>DB: COMMIT
    end
    Usage->>Kafka: Outbox publisher publishes email request
    Kafka->>Notif: Consume email request and send it
```

1. The Orchestration Component receives the actual provider usage. The provider response is the preferred source of token counts.
2. It persists the completed execution and usage details through the Conversation Component.
3. Once the Conversation Component acknowledges, the Orchestration Component publishes the result to the [User Query Execution Result Topic](../orchestration-service/readme.md#user-query-execution-result-topic).
4. The Usage Component consumes the event idempotently: the `PROCESSED_EVENTS` insert is the first step of its transaction.
    - **Duplicate:** the unique constraint rejects it; the event is acknowledged with no effect.
5. In the same transaction, the Usage Component:
    1. Calculates the estimated provider cost and records the usage.
    2. Updates the operational counters.
    3. Reconciles the reservation against the actual input/output tokens and request count: `RECONCILED` if anything is billable, otherwise `RELEASED`.
    4. Evaluates notification thresholds and queues an email request for each newly crossed one.
6. The outbox publisher sends the email request, and the Notification Component delivers it.
- **On failure:** a failed or cancelled execution is reconciled according to its actual billable usage, if any, or its reservation is released. An event that keeps failing goes to the DLQ and raises an alert; the [Usage reconciliation](#usage-reconciliation) job detects any resulting mismatch.

#### Plan Limits Projection Flow

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Administrator
    participant Subs as Subscription Service
    participant Kafka as Message Broker
    participant Usage as Usage Service
    participant DB as PostgreSQL

    Admin->>Subs: Create or update a plan or a usage limit
    Subs->>Subs: Commit change, increment LIMITS_VERSION, outbox PLAN_LIMITS_CHANGED
    Subs->>Kafka: Publish PLAN_LIMITS_CHANGED (key planId)
    Kafka->>Usage: Consume (paia.usage.plan-limits.<env>.consumer)
    Usage->>DB: BEGIN, then insert PROCESSED_EVENTS
    alt Event newer than stored projection
        Usage->>DB: Upsert PLANS, then replace PLAN_LIMITS, then COMMIT
        DB-->>Usage: Committed
    else Stale event
        Usage->>DB: COMMIT (ignored)
    end
    Subs->>Kafka: Publish SUBSCRIPTION_ACTIVATED / PLAN_CHANGED / EXPIRED (key userId)
    Kafka->>Usage: Consume (paia.usage.subscription-lifecycle.<env>.consumer)
    Usage->>DB: BEGIN, then insert PROCESSED_EVENTS
    alt Activated or plan changed (newer)
        Usage->>DB: Upsert USER_PLANS, then COMMIT
    else Expired
        Usage->>DB: Delete USER_PLANS (user falls back to the default plan), then COMMIT
    end
```

1. An administrator changes a plan or a usage limit in the Subscription Component.
2. The Subscription Component commits the change, increments the plan's limits version and writes a `PLAN_LIMITS_CHANGED` outbox event carrying the full limits snapshot.
3. The event is published, keyed by plan ID.
4. The Usage Component consumes it idempotently and applies it only if it is newer than the stored projection, so stale events cannot replace newer limits.
5. When a user's subscription is activated, changed or expires, the Subscription Component publishes a lifecycle event, keyed by user ID.
6. The Usage Component updates `USER_PLANS`: activation and plan change upsert it; expiry deletes it, so the default (Free) plan applies.
- **On failure:** an event that references a plan not yet projected is retried, then sent to the DLQ; the [Plan projection reconciliation](#plan-projection-reconciliation) job repairs missing or stale projections from the Subscription Component's APIs.

!!! note "Important Considerations"
    - Every consumed event is deduplicated by event ID; every reservation call is idempotent by execution ID.
    - Quota decisions read PostgreSQL only. Redis, if used, caches the plan projection for read paths and is never the sole source of truth.
    - The authenticated user ID is derived from the validated access token or trusted service context, never from a request body.

### Monitoring and Observability

| Metric                        | Purpose                                    |
|-------------------------------|--------------------------------------------|
| Quota reservation latency     | Track enforcement performance              |
| Quota denials                 | Understand quota exhaustion                |
| Outstanding reservations      | Identify stuck executions                  |
| Reservation expiry count      | Detect incomplete execution reconciliation |
| Usage event consumer lag      | Monitor Kafka processing                   |
| Duplicate event count         | Identify redelivery/idempotency activity   |
| Reconciliation failures       | Identify accounting inconsistencies        |
| Unpriced executions           | Detect missing `MODEL_PRICES` rows         |
| Estimated provider cost       | Track AI consumption cost                  |
| Usage by user/workspace/model | Support product and operational reporting  |

All interactions propagate `X-Correlation-Id` and use the execution ID for tracing.

---

## Dependencies

### Application Components

| Attribute               | Description                                                                                                                                                                                                 |
|-------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Orchestration Component | Caller of Reserve Quota (gRPC) before every model execution; owner and producer of `paia.user-query-execution-result.<env>.topic`, which carries actual usage                                               |
| Subscription Component  | Source of truth for plans and limits: `PLAN_LIMITS_CHANGED` and subscription lifecycle events; List Plans / Read Plan Details for the [Plan projection reconciliation](#plan-projection-reconciliation) job |
| Notification Component  | Delivers usage threshold emails from `paia.send-email-notification.<env>.topic`                                                                                                                             |
| Identity Component      | Issues the access tokens from which the user ID is derived                                                                                                                                                  |
| Audit Component         | Receives an `AUDIT_ACTIVITY_RECORDED` event on [`paia.audit-details.<env>.topic`](../audit-service/readme.md#audit-details-topic) for every API, job and topic marked Audit = Yes                           |

### Infrastructure Providers

| Attribute              | Description                                                                                   |
|------------------------|-----------------------------------------------------------------------------------------------|
| Secret Provider        | For central secret management                                                                 |
| Configuration Provider | For central configuration management (reservation expiry, retention periods, retry counts)    |
| SQL Database           | For storing limits projection, counters, reservations, usage records, pricing and event state |
| Message Broker         | Kafka. Consumes execution, plan-limit and subscription events; publishes email requests       |
| Distributed Cache      | Optional Redis cache of plan projections; not authoritative                                   |

---

## Open Questions

| ID | Question                                                                                                                                                                                                                            |
|----|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Whether quota periods are calendar-month or subscription-billing-period based (billing-aligned assumed)                                                                                                                             |
| 02 | Whether all plans use provider/model-specific limits, or also have user-wide aggregate limits across models (both supported by the schema)                                                                                          |
| 03 | Whether `WARN`, `SOFT_LIMIT` and `FALLBACK` can be combined with a hard cap, and their precedence; the `SOFT_LIMIT` overage amount and the `FALLBACK` model list are not yet modelled                                               |
| 04 | Policy for provider usage that is unknown after a timeout, disconnect or lost result event (assumed in the [Stale reservation recovery](#stale-reservation-recovery) job: after a 24-hour grace the reserved amounts count as used) |
| 05 | Retention periods for detailed usage records (`:usageRetention`) and operational records (`:counterRetention`)                                                                                                                      |
| 06 | Whether administrators can view individual-level usage (`groupBy=USER`) or only aggregated reports                                                                                                                                  |
| 07 | Whether estimated cost may be shown to end users                                                                                                                                                                                    |
| 08 | How `MODEL_PRICES` is maintained: database migrations assumed; an administrative pricing API if prices change often                                                                                                                 |
| 09 | Usage metrics beyond tokens and model requests named in the requirements (media generation, storage, tool execution) are not yet tracked                                                                                            |
| 10 | Definition of a billable request (assumed `requestCount = 1` per execution; tool-calling loops may make several provider calls)                                                                                                     |
| 11 | Estimates to confirm: Reserve Quota p95 50 ms and 2-second timeout, 100 requests per second, 10-minute reservation expiry, partition counts                                                                                         |
| 12 | Whether `limit = 0` means "blocked" or "not offered" for a model, and how that interacts with model access checked by the Subscription Component                                                                                    |

Derived rather than read from the draft: all column types and sizes, the `PLANS` / `PLAN_LIMITS` / `USER_PLANS` projection (replacing the draft's single per-user `EFFECTIVE_USER_LIMITS` table, because Free users have no subscription record and plan edits would need a per-user fan-out), `USAGE_NOTIFICATIONS`, `OUTBOX_EVENTS`, the admin report contract, and the job intervals.
