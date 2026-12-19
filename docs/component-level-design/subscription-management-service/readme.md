# Subscription Component

## Introduction

- The Subscription Component manages subscription plans and individual user subscriptions. It maintains plan information, manages the subscription lifecycle, integrates with payment providers and handles subscription upgrades, downgrades, renewals and cancellations.
- The component works with the Entitlement Component to determine the features and limits applicable to a user's subscription.

---

## Requirements

### Functional Requirements

| ID | Description                                                                                                         |
|----|---------------------------------------------------------------------------------------------------------------------|
| 01 | Support product-defined subscription plans such as Free, Go, Plus and Pro                                           |
| 02 | Manage subscription plans, including pricing, currency and validity period                                          |
| 03 | Support individual user subscriptions                                                                               |
| 04 | Provide a default Free plan for every registered user                                                               |
| 05 | Support subscription purchases through an integrated payment provider                                               |
| 06 | Track subscription payment status                                                                                   |
| 07 | Automatically update subscription status when it expires                                                            |
| 08 | Notify users about payment failures, subscription cancellations and expirations                                     |
| 09 | Provide users with their current subscription information                                                           |
| 10 | Integrate with the Entitlement Component to make the applicable plan entitlements available                         |
| 11 | Manage the catalog of features and usage limits that plans are composed of                                          |
| 12 | Publish each plan's quota policy and usage limits (`PLAN_LIMITS_CHANGED`) so the Usage Component can enforce quotas |

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). Component-specific NFRs:

| ID | Category     | Description                                                                                                      |
|----|--------------|------------------------------------------------------------------------------------------------------------------|
| 01 | Consistency  | Subscription and payment operations must be reliable and consistent                                              |
| 02 | Idempotency  | Payment notifications and webhook processing must be idempotent                                                  |
| 03 | Concurrency  | Concurrent subscription requests must not create conflicting active subscriptions                                |
| 04 | Security     | Subscription information must be accessible only to authorized users                                             |
| 05 | Auditability | Subscription lifecycle operations must be auditable                                                              |
| 06 | Reliability  | Support retries and recovery for transient payment-provider failures                                             |
| 07 | Availability | Support high availability and database recovery                                                                  |
| 08 | Security     | Do not store sensitive payment information unless required. Payment credentials remain with the payment provider |

---

## Responsibility and boundary definition

### Subscription Component responsibilities

- Manage subscription plans.
- Maintain plan pricing and validity information.
- Manage individual user subscriptions.
- Assign the default Free plan when no paid subscription applies.
- Initiate and track subscription payments.
- Process payment success and failure notifications.
- Handle subscription upgrades and downgrades.
- Handle subscription renewal and cancellation.
- Identify expired subscriptions.
- Publish subscription lifecycle events.
- Notify users through the Notification Component.
- Coordinate with the Entitlement Component when a user's applicable plan changes.

### Boundary definition

Out of scope for the Subscription Component:

- Authentication and user identity management.
- Defining or enforcing feature access.
- Tracking actual feature usage.
- Calculating usage consumption.
- Managing model access rules.
- Sending emails directly.
- Storing payment credentials or card information.

| Component              | Responsibility                                        |
|------------------------|-------------------------------------------------------|
| Identity Component     | User registration and identity lifecycle              |
| Subscription Component | Plans, subscriptions, pricing and payment lifecycle   |
| Entitlement Component  | Feature access, model access and usage limits         |
| Usage Component        | Usage tracking, quota consumption and usage reporting |
| Notification Component | Email and other notification delivery                 |
| Payment Provider       | Payment processing and transaction confirmation       |

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area            | Decision Taken              |
|--------------------------|-----------------------------|
| Backend framework        | Java, Spring Boot 3.x       |
| Database                 | AWS RDS (PostgreSQL)        |
| Cache                    | Redis (if required)         |
| Secret Management        | AWS Secrets Manager         |
| Configuration Management | AWS Parameter Store         |
| Messaging Provider       | Kafka                       |
| Database Access          | Spring Data JPA / Hibernate |
| Payment Integration      | External payment provider   |
| Deployment               | Containerized application   |

### Architecture Decisions

| Decision Area              | Decision Taken                                                                                                                                                                                                                                                                    |
|----------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture     | Microservices                                                                                                                                                                                                                                                                     |
| API communication          | REST APIs (Synchronous and Asynchronous)                                                                                                                                                                                                                                          |
| Asynchronous communication | Event-Driven Architecture over Kafka. Publishes subscription lifecycle events to `paia.subscription-lifecycle.<env>.topic`, plan limits to `paia.plan-limits.<env>.topic` and email requests to `paia.send-email-notification.<env>.topic`, both through the Transactional Outbox |
| Event delivery             | At-least-once with the Transactional Outbox; payment-provider callbacks are processed idempotently before any event is published                                                                                                                                                  |

### Subscription Component Decisions

| Decision Area          | Decision Taken                                                                                                                                                                                                                                                                                                                        |
|------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Subscription plans     | Support product-defined plans such as Free, Go, Plus and Pro                                                                                                                                                                                                                                                                          |
| Default plan           | Free is the default plan for every registered user                                                                                                                                                                                                                                                                                    |
| Free subscription      | Free is treated as a fallback plan without creating a separate user subscription record                                                                                                                                                                                                                                               |
| Subscription ownership | Subscriptions are associated with individual users                                                                                                                                                                                                                                                                                    |
| Active subscription    | A user has only one applicable paid subscription at a time                                                                                                                                                                                                                                                                            |
| Cancellation           | Cancellation stops future renewal. Access continues until the expiration date                                                                                                                                                                                                                                                         |
| Downgrade              | Downgrade takes effect immediately                                                                                                                                                                                                                                                                                                    |
| Expiration             | An expired paid subscription falls back to the Free plan, if the account remains eligible                                                                                                                                                                                                                                             |
| Payment failure        | Failed payments are tracked and the user is notified to retry payment                                                                                                                                                                                                                                                                 |
| Payment verification   | Payment status is updated based on verified payment-provider notifications, not browser redirects                                                                                                                                                                                                                                     |
| Entitlements           | Applicable entitlements are determined by the Entitlement Component                                                                                                                                                                                                                                                                   |
| Usage                  | Usage tracking and reporting belong to the Usage Component                                                                                                                                                                                                                                                                            |
| Event publishing       | Use the Transactional Outbox Pattern for subscription lifecycle and notification events                                                                                                                                                                                                                                               |
| Features and limits    | Features and usage limits are reusable catalog entries linked to plans (many-to-many). They are disabled, never physically deleted                                                                                                                                                                                                    |
| Quota policy           | Each plan carries an exhaustion policy (BLOCK, WARN, SOFT_LIMIT, FALLBACK) and warning thresholds. Usage limits may be scoped to a provider and model (`INPUT_TOKENS`, `OUTPUT_TOKENS`, `MODEL_REQUESTS`). Any change publishes the plan's full limits snapshot with an incremented `LIMITS_VERSION`; the Usage Component enforces it |

!!! note

    Upgrade payment and proration rules are still to be finalized (see [Open Questions](#open-questions)).

---

## Detailed Design

### Database Design

#### Chosen Database

| Attribute                             | Requirement                   |
|---------------------------------------|-------------------------------|
| **ACID**                              | Yes                           |
| **CAP**                               | Consistency over Availability |
| **Structured / Unstructured**         | Structured                    |
| **Read Heavy / Write Heavy**          | Read and Write                |
| **High Availability**                 | Yes                           |
| **Multi-AZ support**                  | Required                      |
| **Read Replicas**                     | Optional, based on read load  |
| **Automated backups**                 | Required                      |
| **Point in time recovery**            | Required                      |
| **Encryption at rest and in transit** | Required                      |
| **Multi-region disaster recovery**    | Required                      |

- A relational database is recommended because subscription and payment operations require transactional consistency and structured relationships.
- ACID transactions and unique constraints are needed to prevent conflicting subscriptions, to process payment notifications idempotently and to support the Transactional Outbox Pattern.
- We can go with Amazon RDS for PostgreSQL for the Subscription Component database.

#### Entity Relationship Diagram

=== "Diagram"

    ![Entity Relationship Diagram](./docs/er-diagram.svg)

    !!! note
        The diagram image predates the quota columns: `PLAN.EXHAUSTION_POLICY`, `PLAN.WARNING_THRESHOLDS`, `PLAN.LIMITS_VERSION`, `LIMIT.PROVIDER` and `LIMIT.MODEL`. The DBML tab is current: paste it into dbdiagram.io to regenerate the image.

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: [`docs/er-diagram.txt`](docs/er-diagram.txt).

    ```text
    --8<-- "docs/component-level-design/subscription-management-service/docs/er-diagram.txt"
    ```

#### Database Schema

##### **1. PLAN**

Stores available subscription plans.

| Column               | Data Type   | Size | Constraint                        | Description                                                                                 |
|----------------------|-------------|------|-----------------------------------|---------------------------------------------------------------------------------------------|
| ID                   | UUID        | -    | PK, NOT NULL                      | Unique plan identifier                                                                      |
| NAME                 | VARCHAR     | 100  | NOT NULL                          | Display name                                                                                |
| PLAN                 | VARCHAR     | 50   | UK, NOT NULL                      | Stable plan code, e.g. FREE, GO, PLUS, PRO                                                  |
| AMOUNT               | DECIMAL     | 12,2 | NOT NULL                          | Plan price                                                                                  |
| CURRENCY             | VARCHAR     | 3    | NOT NULL                          | ISO currency code                                                                           |
| VALIDITY_PERIOD_DAYS | INTEGER     | -    | NOT NULL                          | Plan validity period in days                                                                |
| EXHAUSTION_POLICY    | VARCHAR     | 20   | NOT NULL, DEFAULT 'BLOCK'         | Behavior when a quota is exhausted: BLOCK, WARN, SOFT_LIMIT, FALLBACK                       |
| WARNING_THRESHOLDS   | JSONB       | -    | NOT NULL, DEFAULT '[80, 90, 100]' | Ascending usage percentages at which users are notified                                     |
| LIMITS_VERSION       | INTEGER     | -    | NOT NULL, DEFAULT 1               | Incremented whenever the plan's policy or limits change; published in `PLAN_LIMITS_CHANGED` |
| ENABLED              | BOOLEAN     | -    | NOT NULL                          | Indicates whether the plan is available                                                     |
| CREATED_AT           | TIMESTAMPTZ | -    | NOT NULL                          | Record creation timestamp                                                                   |
| UPDATED_AT           | TIMESTAMPTZ | -    | NOT NULL                          | Last updated timestamp                                                                      |

**Constraints**

| Constraint Name             | Constraint Type | Definition                                                                 |
|-----------------------------|-----------------|----------------------------------------------------------------------------|
| PK_PLAN                     | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                         |
| UK_PLAN_PLAN                | UNIQUE          | `UNIQUE (PLAN)`                                                            |
| CHK_PLAN_AMOUNT             | CHECK           | `CHECK (AMOUNT >= 0)`                                                      |
| CHK_PLAN_EXHAUSTION_POLICY  | CHECK           | `CHECK (EXHAUSTION_POLICY IN ('BLOCK', 'WARN', 'SOFT_LIMIT', 'FALLBACK'))` |
| CHK_PLAN_WARNING_THRESHOLDS | CHECK           | `CHECK (jsonb_typeof(WARNING_THRESHOLDS) = 'array')`                       |
| CHK_PLAN_LIMITS_VERSION     | CHECK           | `CHECK (LIMITS_VERSION >= 1)`                                              |

**Additional Indexes**

| Index Name       | Definition        | Purpose                    |
|------------------|-------------------|----------------------------|
| IDX_PLAN_ENABLED | `INDEX (ENABLED)` | Retrieve the enabled plans |

##### **2. FEATURE**

Stores the catalog of features that can be assigned to subscription plans.

| Column     | Data Type   | Size | Constraint   | Description                                |
|------------|-------------|------|--------------|--------------------------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Unique feature identifier                  |
| NAME       | VARCHAR     | 1024 | NOT NULL     | Feature name                               |
| VALUE      | VARCHAR     | 4096 | NOT NULL     | Feature value                              |
| ENABLED    | BOOLEAN     | -    | NOT NULL     | Indicates whether the feature is available |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                  |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                     |

**Constraints**

| Constraint Name       | Constraint Type | Definition             |
|-----------------------|-----------------|------------------------|
| PK_FEATURE            | PRIMARY KEY     | `PRIMARY KEY (ID)`     |
| UK_FEATURE_NAME_VALUE | UNIQUE          | `UNIQUE (NAME, VALUE)` |

**Additional Indexes**

| Index Name          | Definition        | Purpose                       |
|---------------------|-------------------|-------------------------------|
| IDX_FEATURE_ENABLED | `INDEX (ENABLED)` | Retrieve the enabled features |

##### **3. LIMIT**

Stores the catalog of usage limits that can be assigned to subscription plans.

| Column     | Data Type   | Size | Constraint   | Description                                                                            |
|------------|-------------|------|--------------|----------------------------------------------------------------------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Unique limit identifier                                                                |
| NAME       | VARCHAR     | 100  | NOT NULL     | Limit identifier                                                                       |
| VALUE      | VARCHAR     | 100  | NOT NULL     | Allowed limit value                                                                    |
| UNIT       | VARCHAR     | 30   | NOT NULL     | Measurement unit, e.g. COUNT, GB, TOKENS                                               |
| PERIOD     | VARCHAR     | 30   | NOT NULL     | Limit period, e.g. MONTHLY, LIFETIME, TOTAL                                            |
| PROVIDER   | VARCHAR     | 100  | NULL         | AI provider the limit applies to; NULL = all providers (token and request limits only) |
| MODEL      | VARCHAR     | 100  | NULL         | AI model the limit applies to; NULL = all models of the provider                       |
| ENABLED    | BOOLEAN     | -    | NOT NULL     | Indicates whether the limit is available                                               |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                                                              |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                                                                 |

**Constraints**

| Constraint Name | Constraint Type | Definition                                                               |
|-----------------|-----------------|--------------------------------------------------------------------------|
| PK_LIMIT        | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                       |
| UK_LIMIT_VALUE  | UNIQUE          | `UNIQUE NULLS NOT DISTINCT (NAME, VALUE, UNIT, PERIOD, PROVIDER, MODEL)` |
| CHK_LIMIT_SCOPE | CHECK           | `CHECK (MODEL IS NULL OR PROVIDER IS NOT NULL)`                          |

**Additional Indexes**

| Index Name        | Definition        | Purpose                     |
|-------------------|-------------------|-----------------------------|
| IDX_LIMIT_ENABLED | `INDEX (ENABLED)` | Retrieve the enabled limits |

**Design notes:**

- Example limits:

| NAME           | VALUE   | UNIT   | PERIOD   |
|----------------|---------|--------|----------|
| MAX_MESSAGES   | 1000    | COUNT  | MONTHLY  |
| MAX_WORKSPACES | 5       | COUNT  | LIFETIME |
| STORAGE        | 10      | GB     | TOTAL    |
| INPUT_TOKENS   | 1000000 | TOKENS | MONTHLY  |
| OUTPUT_TOKENS  | 250000  | TOKENS | MONTHLY  |
| MODEL_REQUESTS | 500     | COUNT  | MONTHLY  |

- `INPUT_TOKENS`, `OUTPUT_TOKENS` and `MODEL_REQUESTS` limits are quota limits enforced by the Usage Component. They may set `PROVIDER` and `MODEL`; NULL means all providers or all models (provider-wide and global limits). Other limit names never set them.

##### **4. PLAN_FEATURE**

Links subscription plans to the features they include.

| Column     | Data Type   | Size | Constraint | Description               |
|------------|-------------|------|------------|---------------------------|
| PLAN_ID    | UUID        | -    | PK, FK     | Reference to PLAN.ID      |
| FEATURE_ID | UUID        | -    | PK, FK     | Reference to FEATURE.ID   |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL   | Record creation timestamp |

**Constraints**

| Constraint Name         | Constraint Type | Definition                                                    |
|-------------------------|-----------------|---------------------------------------------------------------|
| PK_PLAN_FEATURE         | PRIMARY KEY     | `PRIMARY KEY (PLAN_ID, FEATURE_ID)`                           |
| FK_PLAN_FEATURE_PLAN    | FOREIGN KEY     | `FOREIGN KEY (PLAN_ID) REFERENCES PLAN(ID) ON DELETE CASCADE` |
| FK_PLAN_FEATURE_FEATURE | FOREIGN KEY     | `FOREIGN KEY (FEATURE_ID) REFERENCES FEATURE(ID)`             |

**Additional Indexes**

| Index Name                  | Definition           | Purpose                               |
|-----------------------------|----------------------|---------------------------------------|
| IDX_PLAN_FEATURE_FEATURE_ID | `INDEX (FEATURE_ID)` | Find the plans that include a feature |

##### **5. PLAN_LIMIT**

Links subscription plans to the usage limits they include.

| Column     | Data Type   | Size | Constraint | Description               |
|------------|-------------|------|------------|---------------------------|
| PLAN_ID    | UUID        | -    | PK, FK     | Reference to PLAN.ID      |
| LIMIT_ID   | UUID        | -    | PK, FK     | Reference to LIMIT.ID     |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL   | Record creation timestamp |

**Constraints**

| Constraint Name     | Constraint Type | Definition                                                    |
|---------------------|-----------------|---------------------------------------------------------------|
| PK_PLAN_LIMIT       | PRIMARY KEY     | `PRIMARY KEY (PLAN_ID, LIMIT_ID)`                             |
| FK_PLAN_LIMIT_PLAN  | FOREIGN KEY     | `FOREIGN KEY (PLAN_ID) REFERENCES PLAN(ID) ON DELETE CASCADE` |
| FK_PLAN_LIMIT_LIMIT | FOREIGN KEY     | `FOREIGN KEY (LIMIT_ID) REFERENCES LIMIT(ID)`                 |

**Additional Indexes**

| Index Name              | Definition         | Purpose                             |
|-------------------------|--------------------|-------------------------------------|
| IDX_PLAN_LIMIT_LIMIT_ID | `INDEX (LIMIT_ID)` | Find the plans that include a limit |

**Design notes:**

- A plan must not be linked to two limits with the same `NAME`, `PROVIDER` and `MODEL` (e.g. two `MAX_MESSAGES` values, or two global `OUTPUT_TOKENS` limits). All of a plan's quota limits must share one `PERIOD` (`DAILY` or `MONTHLY`), published as the plan's `quotaPeriod`. The Create/Update Plan APIs validate both, because a simple constraint cannot enforce them across tables.

##### **6. USER_SUBSCRIPTION**

Stores user subscription information.

| Column          | Data Type   | Size | Constraint   | Description                                         |
|-----------------|-------------|------|--------------|-----------------------------------------------------|
| ID              | UUID        | -    | PK, NOT NULL | Unique user subscription identifier                 |
| USER_ID         | UUID        | -    | NOT NULL     | Reference to the user (owned by Identity Component) |
| PLAN_ID         | UUID        | -    | FK, NOT NULL | Reference to PLAN.ID                                |
| START_DATE      | TIMESTAMPTZ | -    | NULL         | Subscription start date                             |
| EXPIRATION_DATE | TIMESTAMPTZ | -    | NULL         | Subscription expiration date                        |
| AUTO_RENEW      | BOOLEAN     | -    | NOT NULL     | Indicates whether automatic renewal is enabled      |
| STATUS          | VARCHAR     | 30   | NOT NULL     | CREATED, ACTIVE, PAYMENT_FAILED, CANCELLED, EXPIRED |
| CANCELLED_AT    | TIMESTAMPTZ | -    | NULL         | Cancellation request timestamp                      |
| CREATED_AT      | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                           |
| UPDATED_AT      | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                              |

**Constraints**

| Constraint Name              | Constraint Type | Definition                                                                          |
|------------------------------|-----------------|-------------------------------------------------------------------------------------|
| PK_USER_SUBSCRIPTION         | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                  |
| FK_USER_SUBSCRIPTION_PLAN    | FOREIGN KEY     | `FOREIGN KEY (PLAN_ID) REFERENCES PLAN(ID)`                                         |
| CHK_USER_SUBSCRIPTION_STATUS | CHECK           | `CHECK (STATUS IN ('CREATED', 'ACTIVE', 'PAYMENT_FAILED', 'CANCELLED', 'EXPIRED'))` |

**Additional Indexes**

| Index Name                       | Definition                                                        | Purpose                                           |
|----------------------------------|-------------------------------------------------------------------|---------------------------------------------------|
| IDX_USER_SUBSCRIPTION_USER_ID    | `INDEX (USER_ID)`                                                 | Retrieve the subscriptions of a user              |
| IDX_USER_SUBSCRIPTION_EXPIRATION | `INDEX (EXPIRATION_DATE) WHERE STATUS IN ('ACTIVE', 'CANCELLED')` | Efficiently find subscriptions due for expiration |

**Design notes:**

- An `ACTIVE` flag is not required because it can be derived from status and validity.
- Cancellation does not immediately terminate access. `EXPIRATION_DATE` remains unchanged after cancellation.
- A Free plan does not require a USER_SUBSCRIPTION record in the initial design.
- Historical subscription records are retained.

##### **7. PAYMENT**

Stores payment transactions associated with user subscriptions.

| Column                          | Data Type   | Size | Constraint   | Description                        |
|---------------------------------|-------------|------|--------------|------------------------------------|
| ID                              | UUID        | -    | PK, NOT NULL | Unique payment identifier          |
| USER_SUBSCRIPTION_ID            | UUID        | -    | FK, NOT NULL | Reference to USER_SUBSCRIPTION.ID  |
| AMOUNT                          | DECIMAL     | 12,2 | NOT NULL     | Payment amount                     |
| CURRENCY                        | VARCHAR     | 3    | NOT NULL     | ISO currency code                  |
| STATUS                          | VARCHAR     | 30   | NOT NULL     | PENDING, SUCCESS, FAILED, REFUNDED |
| PAYMENT_PROVIDER                | VARCHAR     | 100  | NOT NULL     | Payment provider name              |
| PAYMENT_PROVIDER_TRANSACTION_ID | VARCHAR     | 255  | NULL, UK     | External transaction identifier    |
| CREATED_AT                      | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp          |
| UPDATED_AT                      | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp             |

**Constraints**

| Constraint Name              | Constraint Type | Definition                                                            |
|------------------------------|-----------------|-----------------------------------------------------------------------|
| PK_PAYMENT                   | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                    |
| FK_PAYMENT_USER_SUBSCRIPTION | FOREIGN KEY     | `FOREIGN KEY (USER_SUBSCRIPTION_ID) REFERENCES USER_SUBSCRIPTION(ID)` |
| UK_PAYMENT_PROVIDER_TXN_ID   | UNIQUE          | `UNIQUE (PAYMENT_PROVIDER_TRANSACTION_ID)`                            |
| CHK_PAYMENT_STATUS           | CHECK           | `CHECK (STATUS IN ('PENDING', 'SUCCESS', 'FAILED', 'REFUNDED'))`      |
| CHK_PAYMENT_AMOUNT           | CHECK           | `CHECK (AMOUNT >= 0)`                                                 |

**Additional Indexes**

| Index Name                       | Definition                                   | Purpose                                    |
|----------------------------------|----------------------------------------------|--------------------------------------------|
| IDX_PAYMENT_USER_SUBSCRIPTION_ID | `INDEX (USER_SUBSCRIPTION_ID)`               | Retrieve the payments of a subscription    |
| IDX_PAYMENT_FAILED               | `INDEX (CREATED_AT) WHERE STATUS = 'FAILED'` | Efficiently find failed payments to notify |

**Design notes:**

- A subscription can have multiple payment attempts. Each payment attempt has its own record.
- `UK_PAYMENT_PROVIDER_TXN_ID` makes webhook processing idempotent. PostgreSQL allows multiple NULLs, so it only applies once the ID is populated.
- Do not store card numbers, CVVs or other payment credentials.

##### **8. OUTBOX_EVENTS**

Stores events to be published to Kafka (Transactional Outbox Pattern).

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
{ #views }

View required: **Yes**. The "current applicable subscription" rule (`ACTIVE` or `CANCELLED`, not yet expired, latest expiration wins) is used by the Read Current Subscription API and the Create/Change/Cancel Subscription validations. One view keeps that rule in one place.

| View Name                   | Purpose                                                                                           |
|-----------------------------|---------------------------------------------------------------------------------------------------|
| V_USER_CURRENT_SUBSCRIPTION | One row per user with their current applicable paid subscription and plan; no row means Free plan |

```sql
CREATE VIEW V_USER_CURRENT_SUBSCRIPTION AS
SELECT DISTINCT ON (US.USER_ID)
       US.ID              AS USER_SUBSCRIPTION_ID,
       US.USER_ID,
       US.PLAN_ID,
       P.NAME             AS PLAN_NAME,
       P.PLAN,
       US.STATUS,
       US.START_DATE,
       US.EXPIRATION_DATE,
       US.AUTO_RENEW
FROM USER_SUBSCRIPTION US
JOIN PLAN P ON P.ID = US.PLAN_ID
WHERE US.STATUS IN ('ACTIVE', 'CANCELLED')
  AND US.EXPIRATION_DATE > NOW()
ORDER BY US.USER_ID, US.EXPIRATION_DATE DESC;
```

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                                   |
|----------------------------------|-----------------------------------------|
| **Protocol**                     | REST                                    |
| **Method**                       | GET                                     |
| **Endpoint**                     | `/internal/subscriptions/api/v1/health` |
| **Timeout**                      | 60 seconds                              |
| **Authentication**               | No                                      |
| **Authorization**                | No                                      |
| **Caching**                      | No                                      |
| **Audit**                        | No                                      |
| **Synchronous/Asynchronous**     | Synchronous                             |
| **Number of request per second** | 1                                       |
| **Idempotency**                  | Yes                                     |
| **Pagination**                   | No                                      |
| **Internal/External**            | Internal                                |
| **Read/Write Heavy**             | NA                                      |
| **Success Http Status Code**     | 200 OK                                  |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```


#### List Plans API

Returns the list of enabled subscription plans.

| Attribute                        | Value                         |
|----------------------------------|-------------------------------|
| **Protocol**                     | REST                          |
| **Method**                       | GET                           |
| **Endpoint**                     | `/subscriptions/api/v1/plans` |
| **Timeout**                      | 60 seconds                    |
| **Authentication**               | Yes                           |
| **Authorization**                | No                            |
| **Caching**                      | Yes                           |
| **Audit**                        | No                            |
| **Synchronous/Asynchronous**     | Synchronous                   |
| **Number of request per second** |                               |
| **Idempotency**                  | Yes                           |
| **Pagination**                   | No                            |
| **Internal/External**            | External                      |
| **Read/Write Heavy**             | Read Heavy                    |
| **Success Http Status Code**     | 200 OK                        |

=== "Request"

    None

=== "Response"

    ```json
    {
      "plans": [
        {
          "id": "<plan_id>",
          "name": "<plan_name>",
          "plan": "<plan_code>",
          "amount": 0,
          "currency": "USD",
          "validityPeriodDays": 30,
          "exhaustionPolicy": "BLOCK",
          "warningThresholds": [80, 90, 100],
          "features": [
            {
              "id": "<feature_id>",
              "name": "<feature_name>",
              "value": "<feature_value>"
            }
          ],
          "usageLimits": [
            {
              "id": "<usage_limit_id>",
              "name": "<usage_limit_name>",
              "value": "<usage_limit_value>",
              "unit": "<usage_limit_unit>",
              "period": "<usage_limit_period>",
              "provider": null,
              "model": null
            }
          ]
        }
      ]
    }
    ```


#### Read Plan Details API

Returns details of a specific subscription plan, including its features and limits.

!!! note

    Plan responses include only enabled features and usage limits.

| Attribute                        | Value                                  |
|----------------------------------|----------------------------------------|
| **Protocol**                     | REST                                   |
| **Method**                       | GET                                    |
| **Endpoint**                     | `/subscriptions/api/v1/plans/{planId}` |
| **Timeout**                      | 60 seconds                             |
| **Authentication**               | Yes                                    |
| **Authorization**                | No                                     |
| **Caching**                      | Yes                                    |
| **Audit**                        | No                                     |
| **Synchronous/Asynchronous**     | Synchronous                            |
| **Number of request per second** |                                        |
| **Idempotency**                  | Yes                                    |
| **Pagination**                   | NA                                     |
| **Internal/External**            | External                               |
| **Read/Write Heavy**             | Read Heavy                             |
| **Success Http Status Code**     | 200 OK                                 |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "<plan_id>",
      "name": "<plan_name>",
      "plan": "<plan_code>",
      "amount": 0,
      "currency": "USD",
      "validityPeriodDays": 30,
      "exhaustionPolicy": "BLOCK",
      "warningThresholds": [80, 90, 100],
      "features": [
        {
          "id": "<feature_id>",
          "name": "<feature_name>",
          "value": "<feature_value>"
        }
      ],
      "usageLimits": [
        {
          "id": "<usage_limit_id>",
          "name": "<usage_limit_name>",
          "value": "<usage_limit_value>",
          "unit": "<usage_limit_unit>",
          "period": "<usage_limit_period>",
          "provider": null,
          "model": null
        }
      ]
    }
    ```


#### Create Plan API

Creates a new subscription plan. Administrative API.

| Attribute                        | Value                         |
|----------------------------------|-------------------------------|
| **Protocol**                     | REST                          |
| **Method**                       | POST                          |
| **Endpoint**                     | `/subscriptions/api/v1/plans` |
| **Timeout**                      | 60 seconds                    |
| **Authentication**               | Yes                           |
| **Authorization**                | Yes (Administrator)           |
| **Caching**                      | No                            |
| **Audit**                        | Yes                           |
| **Synchronous/Asynchronous**     | Synchronous                   |
| **Number of request per second** |                               |
| **Idempotency**                  | Yes (unique plan code)        |
| **Pagination**                   | NA                            |
| **Internal/External**            | External                      |
| **Read/Write Heavy**             | Write Heavy                   |
| **Success Http Status Code**     | 201 CREATED                   |

=== "Request"

    ```json
    {
      "name": "<plan_name>",
      "plan": "<plan_code>",
      "amount": 0,
      "currency": "USD",
      "validityPeriodDays": 30,
      "exhaustionPolicy": "BLOCK",
      "warningThresholds": [80, 90, 100],
      "featureIds": [
        "<feature_id>"
      ],
      "usageLimitIds": [
        "<usage_limit_id>"
      ]
    }
    ```

=== "Response"

    The created plan, in the same shape as the Read Plan Details API response (features and usage limits with their actual values).


!!! note

    Every `featureIds` and `usageLimitIds` entry must reference an existing, enabled feature or limit, and a plan may not contain two limits with the same name, provider and model; its quota limits must share one period. Otherwise the API returns `400 BAD_REQUEST`. A successful create, update or disable writes a `PLAN_LIMITS_CHANGED` outbox event in the same transaction (see [Plan Limits Topic](#plan-limits-topic)); updating or disabling a usage limit does the same for every plan linked to it.

#### Update Plan API

Updates an existing subscription plan. Administrative API.

| Attribute                        | Value                                  |
|----------------------------------|----------------------------------------|
| **Protocol**                     | REST                                   |
| **Method**                       | PUT                                    |
| **Endpoint**                     | `/subscriptions/api/v1/plans/{planId}` |
| **Timeout**                      | 60 seconds                             |
| **Authentication**               | Yes                                    |
| **Authorization**                | Yes (Administrator)                    |
| **Caching**                      | No                                     |
| **Audit**                        | Yes                                    |
| **Synchronous/Asynchronous**     | Synchronous                            |
| **Number of request per second** |                                        |
| **Idempotency**                  | Yes                                    |
| **Pagination**                   | NA                                     |
| **Internal/External**            | External                               |
| **Read/Write Heavy**             | Write Heavy                            |
| **Success Http Status Code**     | 200 OK                                 |

=== "Request"

    Same as the Create Plan API.

=== "Response"

    The updated plan, in the same shape as the Read Plan Details API response.


!!! note

    The `featureIds` and `usageLimitIds` lists replace the plan's current links. The same validation as the Create Plan API applies.

#### Disable Plan API

Disables a subscription plan. Administrative API.

| Attribute                        | Value                                  |
|----------------------------------|----------------------------------------|
| **Protocol**                     | REST                                   |
| **Method**                       | DELETE                                 |
| **Endpoint**                     | `/subscriptions/api/v1/plans/{planId}` |
| **Timeout**                      | 60 seconds                             |
| **Authentication**               | Yes                                    |
| **Authorization**                | Yes (Administrator)                    |
| **Caching**                      | No                                     |
| **Audit**                        | Yes                                    |
| **Synchronous/Asynchronous**     | Synchronous                            |
| **Number of request per second** |                                        |
| **Idempotency**                  | Yes                                    |
| **Pagination**                   | NA                                     |
| **Internal/External**            | External                               |
| **Read/Write Heavy**             | Write Heavy                            |
| **Success Http Status Code**     | 204 NO_CONTENT                         |

=== "Request"

    None

=== "Response"

    None


!!! note

    The plan is disabled (`ENABLED = false`), not physically deleted, because existing subscriptions may still reference it.

#### List Features API

Returns all features, including disabled ones. Administrative API.

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | GET                              |
| **Endpoint**                     | `/subscriptions/api/v1/features` |
| **Timeout**                      | 60 seconds                       |
| **Authentication**               | Yes                              |
| **Authorization**                | Yes (Administrator)              |
| **Caching**                      | Yes                              |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | Yes                              |
| **Pagination**                   | No                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Read Heavy                       |
| **Success Http Status Code**     | 200 OK                           |

=== "Request"

    None

=== "Response"

    ```json
    {
      "features": [
        {
          "id": "<feature_id>",
          "name": "<feature_name>",
          "value": "<feature_value>",
          "enabled": true
        }
      ]
    }
    ```


#### Read Feature Details API

Returns a specific feature. Administrative API.

| Attribute                        | Value                                        |
|----------------------------------|----------------------------------------------|
| **Protocol**                     | REST                                         |
| **Method**                       | GET                                          |
| **Endpoint**                     | `/subscriptions/api/v1/features/{featureId}` |
| **Timeout**                      | 60 seconds                                   |
| **Authentication**               | Yes                                          |
| **Authorization**                | Yes (Administrator)                          |
| **Caching**                      | Yes                                          |
| **Audit**                        | No                                           |
| **Synchronous/Asynchronous**     | Synchronous                                  |
| **Number of request per second** |                                              |
| **Idempotency**                  | Yes                                          |
| **Pagination**                   | NA                                           |
| **Internal/External**            | External                                     |
| **Read/Write Heavy**             | Read Heavy                                   |
| **Success Http Status Code**     | 200 OK                                       |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "<feature_id>",
      "name": "<feature_name>",
      "value": "<feature_value>",
      "enabled": true
    }
    ```


#### Create Feature API

Creates a new feature. Administrative API.

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | POST                             |
| **Endpoint**                     | `/subscriptions/api/v1/features` |
| **Timeout**                      | 60 seconds                       |
| **Authentication**               | Yes                              |
| **Authorization**                | Yes (Administrator)              |
| **Caching**                      | No                               |
| **Audit**                        | Yes                              |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | Yes (unique name and value)      |
| **Pagination**                   | NA                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |
| **Success Http Status Code**     | 201 CREATED                      |

=== "Request"

    ```json
    {
      "name": "<feature_name>",
      "value": "<feature_value>",
      "enabled": true
    }
    ```

=== "Response"

    ```json
    {
      "id": "<feature_id>",
      "name": "<feature_name>",
      "value": "<feature_value>",
      "enabled": true
    }
    ```


#### Update Feature API

Updates an existing feature. Administrative API.

| Attribute                        | Value                                        |
|----------------------------------|----------------------------------------------|
| **Protocol**                     | REST                                         |
| **Method**                       | PUT                                          |
| **Endpoint**                     | `/subscriptions/api/v1/features/{featureId}` |
| **Timeout**                      | 60 seconds                                   |
| **Authentication**               | Yes                                          |
| **Authorization**                | Yes (Administrator)                          |
| **Caching**                      | No                                           |
| **Audit**                        | Yes                                          |
| **Synchronous/Asynchronous**     | Synchronous                                  |
| **Number of request per second** |                                              |
| **Idempotency**                  | Yes                                          |
| **Pagination**                   | NA                                           |
| **Internal/External**            | External                                     |
| **Read/Write Heavy**             | Write Heavy                                  |
| **Success Http Status Code**     | 200 OK                                       |

=== "Request"

    Same as the Create Feature API.

=== "Response"

    The updated feature, in the same shape as the Read Feature Details API response.


!!! note

    The change applies to every plan that includes this feature.

#### Disable Feature API

Disables a feature. Administrative API.

| Attribute                        | Value                                        |
|----------------------------------|----------------------------------------------|
| **Protocol**                     | REST                                         |
| **Method**                       | DELETE                                       |
| **Endpoint**                     | `/subscriptions/api/v1/features/{featureId}` |
| **Timeout**                      | 60 seconds                                   |
| **Authentication**               | Yes                                          |
| **Authorization**                | Yes (Administrator)                          |
| **Caching**                      | No                                           |
| **Audit**                        | Yes                                          |
| **Synchronous/Asynchronous**     | Synchronous                                  |
| **Number of request per second** |                                              |
| **Idempotency**                  | Yes                                          |
| **Pagination**                   | NA                                           |
| **Internal/External**            | External                                     |
| **Read/Write Heavy**             | Write Heavy                                  |
| **Success Http Status Code**     | 204 NO_CONTENT                               |

=== "Request"

    None

=== "Response"

    None


!!! note

    The feature is disabled (`ENABLED = false`), not physically deleted, because plans and existing subscriptions may still reference it. Disabled features are no longer returned in plan responses and cannot be added to plans.

#### List Usage Limits API

Returns all usage limits, including disabled ones. Administrative API.

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | GET                                  |
| **Endpoint**                     | `/subscriptions/api/v1/usage-limits` |
| **Timeout**                      | 60 seconds                           |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes (Administrator)                  |
| **Caching**                      | Yes                                  |
| **Audit**                        | No                                   |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | No                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Read Heavy                           |
| **Success Http Status Code**     | 200 OK                               |

=== "Request"

    None

=== "Response"

    ```json
    {
      "usageLimits": [
        {
          "id": "<usage_limit_id>",
          "name": "<usage_limit_name>",
          "value": "<usage_limit_value>",
          "unit": "<usage_limit_unit>",
          "period": "<usage_limit_period>",
          "provider": null,
          "model": null,
          "enabled": true
        }
      ]
    }
    ```


#### Read Usage Limit Details API

Returns a specific usage limit. Administrative API.

| Attribute                        | Value                                               |
|----------------------------------|-----------------------------------------------------|
| **Protocol**                     | REST                                                |
| **Method**                       | GET                                                 |
| **Endpoint**                     | `/subscriptions/api/v1/usage-limits/{usageLimitId}` |
| **Timeout**                      | 60 seconds                                          |
| **Authentication**               | Yes                                                 |
| **Authorization**                | Yes (Administrator)                                 |
| **Caching**                      | Yes                                                 |
| **Audit**                        | No                                                  |
| **Synchronous/Asynchronous**     | Synchronous                                         |
| **Number of request per second** |                                                     |
| **Idempotency**                  | Yes                                                 |
| **Pagination**                   | NA                                                  |
| **Internal/External**            | External                                            |
| **Read/Write Heavy**             | Read Heavy                                          |
| **Success Http Status Code**     | 200 OK                                              |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "<usage_limit_id>",
      "name": "<usage_limit_name>",
      "value": "<usage_limit_value>",
      "unit": "<usage_limit_unit>",
      "period": "<usage_limit_period>",
      "provider": null,
      "model": null,
      "enabled": true
    }
    ```


#### Create Usage Limit API

Creates a new usage limit. Administrative API.

| Attribute                        | Value                                     |
|----------------------------------|-------------------------------------------|
| **Protocol**                     | REST                                      |
| **Method**                       | POST                                      |
| **Endpoint**                     | `/subscriptions/api/v1/usage-limits`      |
| **Timeout**                      | 60 seconds                                |
| **Authentication**               | Yes                                       |
| **Authorization**                | Yes (Administrator)                       |
| **Caching**                      | No                                        |
| **Audit**                        | Yes                                       |
| **Synchronous/Asynchronous**     | Synchronous                               |
| **Number of request per second** |                                           |
| **Idempotency**                  | Yes (unique name, value, unit and period) |
| **Pagination**                   | NA                                        |
| **Internal/External**            | External                                  |
| **Read/Write Heavy**             | Write Heavy                               |
| **Success Http Status Code**     | 201 CREATED                               |

=== "Request"

    ```json
    {
      "name": "<usage_limit_name>",
      "value": "<usage_limit_value>",
      "unit": "<usage_limit_unit>",
      "period": "<usage_limit_period>",
      "provider": null,
      "model": null,
      "enabled": true
    }
    ```

=== "Response"

    ```json
    {
      "id": "<usage_limit_id>",
      "name": "<usage_limit_name>",
      "value": "<usage_limit_value>",
      "unit": "<usage_limit_unit>",
      "period": "<usage_limit_period>",
      "provider": null,
      "model": null,
      "enabled": true
    }
    ```


#### Update Usage Limit API

Updates an existing usage limit. Administrative API.

| Attribute                        | Value                                               |
|----------------------------------|-----------------------------------------------------|
| **Protocol**                     | REST                                                |
| **Method**                       | PUT                                                 |
| **Endpoint**                     | `/subscriptions/api/v1/usage-limits/{usageLimitId}` |
| **Timeout**                      | 60 seconds                                          |
| **Authentication**               | Yes                                                 |
| **Authorization**                | Yes (Administrator)                                 |
| **Caching**                      | No                                                  |
| **Audit**                        | Yes                                                 |
| **Synchronous/Asynchronous**     | Synchronous                                         |
| **Number of request per second** |                                                     |
| **Idempotency**                  | Yes                                                 |
| **Pagination**                   | NA                                                  |
| **Internal/External**            | External                                            |
| **Read/Write Heavy**             | Write Heavy                                         |
| **Success Http Status Code**     | 200 OK                                              |

=== "Request"

    Same as the Create Usage Limit API.

=== "Response"

    The updated usage limit, in the same shape as the Read Usage Limit Details API response.


!!! note

    The change applies to every plan that includes this usage limit.

#### Disable Usage Limit API

Disables a usage limit. Administrative API.

| Attribute                        | Value                                               |
|----------------------------------|-----------------------------------------------------|
| **Protocol**                     | REST                                                |
| **Method**                       | DELETE                                              |
| **Endpoint**                     | `/subscriptions/api/v1/usage-limits/{usageLimitId}` |
| **Timeout**                      | 60 seconds                                          |
| **Authentication**               | Yes                                                 |
| **Authorization**                | Yes (Administrator)                                 |
| **Caching**                      | No                                                  |
| **Audit**                        | Yes                                                 |
| **Synchronous/Asynchronous**     | Synchronous                                         |
| **Number of request per second** |                                                     |
| **Idempotency**                  | Yes                                                 |
| **Pagination**                   | NA                                                  |
| **Internal/External**            | External                                            |
| **Read/Write Heavy**             | Write Heavy                                         |
| **Success Http Status Code**     | 204 NO_CONTENT                                      |

=== "Request"

    None

=== "Response"

    None


!!! note

    The usage limit is disabled (`ENABLED = false`), not physically deleted, because plans and existing subscriptions may still reference it. Disabled usage limits are no longer returned in plan responses and cannot be added to plans.

#### Read Current Subscription API

Returns the authenticated user's current applicable subscription. If the user has no applicable paid subscription, it returns the default Free plan.

| Attribute                        | Value                                     |
|----------------------------------|-------------------------------------------|
| **Protocol**                     | REST                                      |
| **Method**                       | GET                                       |
| **Endpoint**                     | `/subscriptions/api/v1/user/subscription` |
| **Timeout**                      | 60 seconds                                |
| **Authentication**               | Yes                                       |
| **Authorization**                | Yes (own subscription only)               |
| **Caching**                      | Yes                                       |
| **Audit**                        | No                                        |
| **Synchronous/Asynchronous**     | Synchronous                               |
| **Number of request per second** |                                           |
| **Idempotency**                  | Yes                                       |
| **Pagination**                   | NA                                        |
| **Internal/External**            | External                                  |
| **Read/Write Heavy**             | Read Heavy                                |
| **Success Http Status Code**     | 200 OK                                    |

=== "Request"

    None

=== "Response"

    ```json
    {
      "userSubscriptionId": "<user_subscription_id>",
      "plan": {
        "id": "<plan_id>",
        "name": "Plus",
        "plan": "PLUS"
      },
      "status": "ACTIVE",
      "startDate": "2026-12-01T00:00:00Z",
      "expirationDate": "2026-12-31T00:00:00Z",
      "autoRenew": true
    }
    ```


!!! note

    When the Free plan applies, `userSubscriptionId`, `startDate` and `expirationDate` are `null`.

#### Create Subscription API

Creates a subscription for the authenticated user and initiates payment.

| Attribute                        | Value                                                            |
|----------------------------------|------------------------------------------------------------------|
| **Protocol**                     | REST                                                             |
| **Method**                       | POST                                                             |
| **Endpoint**                     | `/subscriptions/api/v1/user/subscription`                        |
| **Timeout**                      | 60 seconds                                                       |
| **Authentication**               | Yes                                                              |
| **Authorization**                | No                                                               |
| **Caching**                      | No                                                               |
| **Audit**                        | Yes                                                              |
| **Synchronous/Asynchronous**     | Asynchronous (activation after payment confirmation)             |
| **Number of request per second** |                                                                  |
| **Idempotency**                  | Yes (no second purchase while an applicable subscription exists) |
| **Pagination**                   | NA                                                               |
| **Internal/External**            | External                                                         |
| **Read/Write Heavy**             | Write Heavy                                                      |
| **Success Http Status Code**     | 202 ACCEPTED                                                     |

=== "Request"

    ```json
    {
      "planId": "<plan_id>"
    }
    ```

=== "Response"

    ```json
    {
      "userSubscriptionId": "<user_subscription_id>",
      "status": "CREATED",
      "payment": {
        "paymentId": "<payment_id>",
        "status": "PENDING",
        "checkoutReference": "<payment-provider checkout reference>"
      }
    }
    ```


!!! note

    The client must not provide the payment amount or currency as authoritative values. These are always taken from the stored plan.

#### Change Subscription Plan API

Upgrades or downgrades the user's subscription.

| Attribute                        | Value                                                          |
|----------------------------------|----------------------------------------------------------------|
| **Protocol**                     | REST                                                           |
| **Method**                       | PUT                                                            |
| **Endpoint**                     | `/subscriptions/api/v1/user/subscription/{userSubscriptionId}` |
| **Timeout**                      | 60 seconds                                                     |
| **Authentication**               | Yes                                                            |
| **Authorization**                | Yes (own subscription only)                                    |
| **Caching**                      | No                                                             |
| **Audit**                        | Yes                                                            |
| **Synchronous/Asynchronous**     | Synchronous                                                    |
| **Number of request per second** |                                                                |
| **Idempotency**                  | Yes                                                            |
| **Pagination**                   | NA                                                             |
| **Internal/External**            | External                                                       |
| **Read/Write Heavy**             | Write Heavy                                                    |
| **Success Http Status Code**     | 200 OK                                                         |

=== "Request"

    ```json
    {
      "planId": "<new_plan_id>"
    }
    ```

=== "Response"

    The updated subscription, in the same shape as the Read Current Subscription API response.


!!! note

    Downgrade is applied immediately. Upgrade payment and proration rules are still to be finalized (see [Open Questions](#open-questions)).

#### Cancel Subscription API

Cancels the user's subscription. Access continues until the expiration date.

| Attribute                        | Value                                                             |
|----------------------------------|-------------------------------------------------------------------|
| **Protocol**                     | REST                                                              |
| **Method**                       | DELETE                                                            |
| **Endpoint**                     | `/subscriptions/api/v1/user/subscription/{userSubscriptionId}`    |
| **Timeout**                      | 60 seconds                                                        |
| **Authentication**               | Yes                                                               |
| **Authorization**                | Yes (own subscription only)                                       |
| **Caching**                      | No                                                                |
| **Audit**                        | Yes                                                               |
| **Synchronous/Asynchronous**     | Synchronous                                                       |
| **Number of request per second** |                                                                   |
| **Idempotency**                  | Yes (an already cancelled subscription returns the same response) |
| **Pagination**                   | NA                                                                |
| **Internal/External**            | External                                                          |
| **Read/Write Heavy**             | Write Heavy                                                       |
| **Success Http Status Code**     | 200 OK                                                            |

=== "Request"

    None

=== "Response"

    ```json
    {
      "userSubscriptionId": "<user_subscription_id>",
      "status": "CANCELLED",
      "autoRenew": false,
      "expirationDate": "2026-12-31T00:00:00Z"
    }
    ```


#### Payment Provider Webhook API

Receives verified payment status notifications from the payment provider.

| Attribute                        | Value                                             |
|----------------------------------|---------------------------------------------------|
| **Protocol**                     | REST                                              |
| **Method**                       | POST                                              |
| **Endpoint**                     | `/subscriptions/api/v1/payments/webhook`          |
| **Timeout**                      | 60 seconds                                        |
| **Authentication**               | Yes (payment-provider signature verification)     |
| **Authorization**                | No                                                |
| **Caching**                      | No                                                |
| **Audit**                        | Yes                                               |
| **Synchronous/Asynchronous**     | Synchronous                                       |
| **Number of request per second** |                                                   |
| **Idempotency**                  | Yes (`PAYMENT_PROVIDER_TRANSACTION_ID` is unique) |
| **Pagination**                   | NA                                                |
| **Internal/External**            | External                                          |
| **Read/Write Heavy**             | Write Heavy                                       |
| **Success Http Status Code**     | 200 OK                                            |

=== "Request"

    Defined by the payment provider.

=== "Response"

    None


!!! note

    Payment status is updated only from this verified notification, never from browser redirects. Webhooks with an invalid signature are rejected and logged as security failures.

!!! note

    Usage reporting (`GET /usage/api/v1/user/usage`) belongs to the Usage Component and is not exposed by the Subscription Component.

### Topic Specifications

#### Subscription Lifecycle Topic

| Attribute               | Value                                                                  |
|-------------------------|------------------------------------------------------------------------|
| **Topic Name**          | `paia.subscription-lifecycle.<env>.topic`                              |
| **Publisher Component** | Subscription Component                                                 |
| **Consumer Component**  | Usage Component                                                        |
| **Consumer Name**       | `paia.usage.subscription-lifecycle.<env>.consumer`                     |
| **DLQ Name**            | `paia.usage.subscription-lifecycle.<env>.dlq`                          |
| **Idempotency**         | Yes                                                                    |
| **Audit**               | Yes                                                                    |
| **Read/Write Heavy**    | Write Heavy                                                            |
| **Batch Supported**     | No                                                                     |
| **Key**                 | User Id (So that lifecycle events of a user are processed in sequence) |

Event types published on this topic:

| Event Type                     | Purpose                            |
|--------------------------------|------------------------------------|
| SUBSCRIPTION_CREATED           | Subscription creation              |
| SUBSCRIPTION_ACTIVATED         | Successful subscription activation |
| SUBSCRIPTION_ACTIVATION_FAILED | Failed subscription activation     |
| SUBSCRIPTION_PAYMENT_FAILED    | Payment failure                    |
| SUBSCRIPTION_CANCELLED         | Subscription cancellation          |
| SUBSCRIPTION_EXPIRED           | Subscription expiration            |
| SUBSCRIPTION_PLAN_CHANGED      | Upgrade or downgrade               |

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<user id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "SUBSCRIPTION_ACTIVATED",
        "source": "subscription-service",
        "timestamp": "2026-12-13T10:30:00Z",
        "expiryTimestamp": null,
        "data": {
          "userSubscriptionId": "<user_subscription_id>",
          "userId": "<user id>",
          "planId": "<plan_id>",
          "plan": "PLUS",
          "status": "ACTIVE",
          "startDate": "2026-12-01T00:00:00Z",
          "expirationDate": "2026-12-31T00:00:00Z"
        }
      }
    }
    ```

=== "Kafka Failure"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<user id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "SUBSCRIPTION_ACTIVATION_FAILED",
        "source": "entitlement-service",
        "timestamp": "2026-12-13T10:30:00Z",
        "expiryTimestamp": null,
        "data": {
          "status": "FAILED"
        },
        "errors": [
          {
            "code": "<error_code>",
            "service": "<service_name>",
            "correlationId": "<correlation_id>",
            "timestamp": "<timestamp>",
            "error": {
              "technical_error": [
                {
                  "message": "<technical error message>"
                }
              ],
              "business_error": [
                {
                  "component": "<component_name>",
                  "message": "<business error message>"
                }
              ]
            }
          }
        ]
      }
    }
    ```


#### Plan Limits Topic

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

| Attribute                    | Value                      |
|------------------------------|----------------------------|
| **Number of Partitions**     | 3 (low volume: plan edits) |
| **Replication Factor**       | 3                          |
| **Minimum In-Sync Replicas** | 2                          |
| **Producer Acknowledgment**  | acks=all                   |
| **Partition Key**            | Plan Id                    |
| **Retention Period**         | 7 days                     |
| **Cleanup Policy**           | delete                     |
| **Maximum Message Size**     | 1 MB                       |

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<plan_id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "PLAN_LIMITS_CHANGED",
        "source": "subscription-service",
        "timestamp": "2026-12-19T08:00:00Z",
        "expiryTimestamp": null,
        "data": {
          "planId": "<plan_id>",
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
    - The event carries the plan's complete quota snapshot, not a delta: the enabled `INPUT_TOKENS`, `OUTPUT_TOKENS` and `MODEL_REQUESTS` limits, grouped by provider/model scope. `isDefault` is true for the Free plan, which is how the Usage Component knows which plan applies to users without a paid subscription.
    - Free-plan limits are configured here like any other plan; the Usage Component never hardcodes them.

#### Email Notification Topic

| Attribute               | Value                                              |
|-------------------------|----------------------------------------------------|
| **Topic Name**          | `paia.send-email-notification.<env>.topic`         |
| **Publisher Component** | Subscription Component                             |
| **Consumer Component**  | Notification Component                             |
| **Consumer Name**       | NA                                                 |
| **DLQ Name**            | NA                                                 |
| **Idempotency**         | Yes                                                |
| **Audit**               | No                                                 |
| **Read/Write Heavy**    | Write Heavy                                        |
| **Batch Supported**     | No                                                 |
| **Key**                 | User Id (So that user emails are sent in sequence) |

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<user id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "SUBSCRIPTION_ACTIVATED_NOTIFICATION",
        "source": "subscription-service",
        "timestamp": "2026-12-13T10:30:00Z",
        "expiryTimestamp": null,
        "data": {
          "template": {
            "code": "<TemplateCode>",
            "version": "<TemplateVersion>"
          },
          "recipient": {
            "userId": "<user id>"
          },
          "payload": {
            "plan": "PLUS",
            "expirationDate": "2026-12-31T00:00:00Z"
          }
        }
      }
    }
    ```

=== "Kafka Failure"

    NA



### Scheduled Jobs

#### Subscription expiration

| Attribute                     | Value                                                                                                                                                      |
|-------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Subscription expiration                                                                                                                                    |
| **Purpose**                   | Identify and expire subscriptions past their expiration date                                                                                               |
| **Description**               | Fetch subscriptions where STATUS IN (ACTIVE, CANCELLED) AND EXPIRATION_DATE <= current timestamp; revalidate state, update to EXPIRED, write outbox events |
| **Interval / Schedule**       | Every 15 minutes                                                                                                                                           |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                 |
| **Leader election required**  | Yes                                                                                                                                                        |
| **Execution Mode**            | Single instance                                                                                                                                            |
| **Distributed Lock Required** | Yes                                                                                                                                                        |
| **Execution Timeout**         | 60 seconds                                                                                                                                                 |
| **Retry Policy**              | Picked up again in the next run                                                                                                                            |
| **Failure Handling**          | Log, retry and alert                                                                                                                                       |
| **Idempotency**               | Yes (already expired subscriptions are not processed again)                                                                                                |
| **Batch Size**                | Configurable                                                                                                                                               |
| **Concurrency**               | Sequential                                                                                                                                                 |
| **Monitoring and Alerting**   | Success/failure metrics, execution duration and alerts                                                                                                     |
| **Audit**                     | Yes                                                                                                                                                        |

#### Failed payment notification

| Attribute                     | Value                                                                                                   |
|-------------------------------|---------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Failed payment notification                                                                             |
| **Purpose**                   | Remind users about failed payments and reconcile missed notifications                                   |
| **Description**               | Fetch payments where STATUS = FAILED that have not been notified yet; write a notification outbox event |
| **Interval / Schedule**       | Configurable                                                                                            |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                              |
| **Leader election required**  | Yes                                                                                                     |
| **Execution Mode**            | Single instance                                                                                         |
| **Distributed Lock Required** | Yes                                                                                                     |
| **Execution Timeout**         | 60 seconds                                                                                              |
| **Retry Policy**              | Picked up again in the next run                                                                         |
| **Failure Handling**          | Log, retry and alert                                                                                    |
| **Idempotency**               | Yes (notification dispatch is tracked to avoid repeated notifications)                                  |
| **Batch Size**                | Configurable                                                                                            |
| **Concurrency**               | Sequential                                                                                              |
| **Monitoring and Alerting**   | Success/failure metrics, execution duration and alerts                                                  |
| **Audit**                     | No                                                                                                      |

!!! note

    Payment failure notifications are primarily event-driven (published when the webhook reports a failure). This job is used for reminders and reconciliation.

#### Outbox failed event retry

| Attribute                     | Value                                                                                          |
|-------------------------------|------------------------------------------------------------------------------------------------|
| **Job Name**                  | Outbox failed event retry                                                                      |
| **Purpose**                   | Retry publishing pending outbox events or events that failed during publishing                 |
| **Description**               | Fetch a batch of 100 OUTBOX_EVENTS where STATUS IN (PENDING, FAILED) and publish them to Kafka |
| **Interval / Schedule**       | 1 minute                                                                                       |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                     |
| **Leader election required**  | Yes                                                                                            |
| **Execution Mode**            | Single instance (Kafka publish will distribute the load)                                       |
| **Distributed Lock Required** | Yes                                                                                            |
| **Execution Timeout**         | 60 seconds                                                                                     |
| **Retry Policy**              | NA                                                                                             |
| **Failure Handling**          | Log and Skip                                                                                   |
| **Idempotency**               | Yes                                                                                            |
| **Batch Size**                | 100                                                                                            |
| **Concurrency**               | Yes                                                                                            |
| **Monitoring and Alerting**   | NA                                                                                             |
| **Audit**                     | No                                                                                             |

#### Old outbox cleanup

| Attribute                     | Value                                                                                         |
|-------------------------------|-----------------------------------------------------------------------------------------------|
| **Job Name**                  | Delete unwanted outbox entries                                                                |
| **Purpose**                   | Delete unwanted outbox entries from the system                                                |
| **Description**               | Delete OUTBOX_EVENTS where STATUS IN (PUBLISHED, SKIPPED) older than the configured retention |
| **Interval / Schedule**       | Daily                                                                                         |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                    |
| **Leader election required**  | Yes                                                                                           |
| **Execution Mode**            | Single instance                                                                               |
| **Distributed Lock Required** | Yes                                                                                           |
| **Execution Timeout**         | 60 seconds                                                                                    |
| **Retry Policy**              | NA                                                                                            |
| **Failure Handling**          | Log and Skip                                                                                  |
| **Idempotency**               | Yes                                                                                           |
| **Batch Size**                | NA                                                                                            |
| **Concurrency**               | NA                                                                                            |
| **Monitoring and Alerting**   | NA                                                                                            |
| **Audit**                     | No                                                                                            |

### Sequence Diagrams

#### New Subscription Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Subs as Subscription Service
    participant DB as PostgreSQL
    participant PP as Payment Provider
    participant Kafka as Message Broker

    User->>Client: Select plan
    Client->>Subs: POST /user/subscription {planId}
    Subs->>DB: Validate plan and check existing paid subscription
    Subs->>DB: Create USER_SUBSCRIPTION (CREATED) and PAYMENT (PENDING)
    Subs->>PP: Initiate payment
    PP-->>Subs: Checkout reference
    Subs-->>Client: 202 Accepted
    Client->>PP: User completes payment
    PP->>Subs: POST /payments/webhook (signed)
    Subs->>Subs: Verify signature
    alt Payment successful
        Subs->>DB: PAYMENT = SUCCESS, USER_SUBSCRIPTION = ACTIVE, outbox SUBSCRIPTION_ACTIVATED
    else Payment failed
        Subs->>DB: PAYMENT = FAILED, USER_SUBSCRIPTION = PAYMENT_FAILED, outbox SUBSCRIPTION_PAYMENT_FAILED + email
    end
    Subs-->>PP: 200 OK
    Subs->>Kafka: Outbox publisher publishes pending events
```

1. User selects a subscription plan.
2. Web Application sends a `POST /user/subscription` request to the Subscription Component.
3. Subscription Component validates that the plan exists and is enabled, and checks whether the user already has an applicable paid subscription.
4. Subscription Component creates a USER_SUBSCRIPTION record with `CREATED` status and a PAYMENT record with `PENDING` status.
5. Subscription Component initiates payment with the payment provider.
6. Subscription Component returns `202 Accepted` with the payment checkout reference.
7. The payment provider processes the transaction and sends a signed payment notification to the webhook.
8. Subscription Component verifies the notification and updates the PAYMENT record:
    - **On success:**
        - Update the subscription status to `ACTIVE`.
        - Set `START_DATE` and calculate `EXPIRATION_DATE` from the plan validity.
        - Write a `SUBSCRIPTION_ACTIVATED` outbox event.
    - **On failure:**
        - Update the payment status to `FAILED` and the subscription status to `PAYMENT_FAILED`.
        - Write a `SUBSCRIPTION_PAYMENT_FAILED` outbox event and an email notification event.
9. The outbox publisher publishes the events to Kafka. The Entitlement Component and Notification Component consume them.

#### Subscription Cancellation Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Subs as Subscription Service
    participant DB as PostgreSQL
    participant Kafka as Message Broker

    User->>Client: Cancel subscription
    Client->>Subs: DELETE /user/subscription/{userSubscriptionId}
    Subs->>DB: Validate ownership and eligibility
    Subs->>DB: AUTO_RENEW = false, STATUS = CANCELLED, CANCELLED_AT = now, outbox events
    Subs-->>Client: 200 OK
    Subs->>Kafka: Publish SUBSCRIPTION_CANCELLED and email notification
```

1. User requests cancellation.
2. Subscription Component validates that the subscription belongs to the authenticated user and is eligible for cancellation.
3. In one transaction, Subscription Component:
    - Sets `AUTO_RENEW` to false.
    - Sets `STATUS` to `CANCELLED` and `CANCELLED_AT` to the current timestamp.
    - Keeps `EXPIRATION_DATE` unchanged.
    - Writes the `SUBSCRIPTION_CANCELLED` and email notification outbox events.
4. Subscription Component returns `200 OK`.
5. The outbox publisher publishes the events. The user is notified, and access continues until expiration.


## Important Considerations

- **Invalid plan:** return an appropriate client error (`400 BAD_REQUEST` / `404 NOT_FOUND`).
- **Disabled plan:** reject new subscriptions.
- **Existing applicable subscription:** reject conflicting purchase requests, or direct the user to the plan-change flow.
- **Payment provider unavailable:** retain the pending payment state and retry safely.
- **Duplicate payment webhook:** process idempotently.
- **Invalid payment webhook:** reject it and log the security failure.
- **Subscription already cancelled:** return an idempotent response where appropriate.
- **Repeated expiration job:** do not process an already expired subscription again.

---

## Dependencies

### Application Components

| Attribute              | Description                                                                                                                                                                       |
|------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Identity Component     | Provides the authenticated user identity                                                                                                                                          |
| Usage Component        | Tracks and reports actual usage and enforces quotas; consumes plan-limit and subscription lifecycle events                                                                        |
| Notification Component | Sends subscription-related notifications                                                                                                                                          |
| Audit Component        | Receives an `AUDIT_ACTIVITY_RECORDED` event on [`paia.audit-details.<env>.topic`](../audit-service/readme.md#audit-details-topic) for every API, job and topic marked Audit = Yes |

### Infrastructure Providers

| Attribute              | Description                                                               |
|------------------------|---------------------------------------------------------------------------|
| Secret Provider        | For central secret management (payment provider credentials)              |
| Configuration Provider | For central configuration management                                      |
| SQL Database           | For storing plans, subscriptions, payments and outbox events              |
| Distributed Cache      | Optional caching of plan and subscription information                     |
| Message Broker         | For publishing subscription lifecycle, plan-limit and notification events |
| Payment Provider       | For processing subscription payments                                      |
| Log Aggregation        | For observability and operational monitoring                              |

---
