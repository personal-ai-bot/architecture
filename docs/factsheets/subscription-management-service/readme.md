# Subscription Service

## Table of Contents

- [Introduction](#introduction)
- [Requirements](#requirements)
    - [Functional Requirements](#functional-requirements)
    - [Non-Functional Requirements](#non-functional-requirements)
- [Responsibility and boundary definition](#responsibility-and-boundary-definition)
- [Technology and architecture decisions](#technology-and-architecture-decisions)
- [Detailed Design](#detailed-design)
    - [Database Design](#database-design)
        - [Chosen Database](#chosen-database)
        - [Entity Relationship Diagram](#entity-relationship-diagram)
        - [Database Schema](#database-schema)
    - [API Specifications](#api-specifications)
    - [Topic Specifications](#topic-specifications)
    - [Scheduled Jobs](#scheduled-jobs)
    - [Sequence Diagrams](#sequence-diagrams)
- [Important Considerations](#important-considerations)
- [Dependencies](#dependencies)
    - [Application Services](#application-services)
    - [Infrastructure Service](#infrastructure-service)
- [Open Questions](#open-questions)

---

## Introduction

- The Subscription Service manages subscription plans and individual user subscriptions. It maintains plan information, manages the subscription lifecycle, integrates with payment providers and handles subscription upgrades, downgrades, renewals and cancellations.
- The service works with the Entitlement Service to determine the features and limits applicable to a user's subscription.

---

## Requirements

### Functional Requirements

| ID | Description                                                                               |
|----|-------------------------------------------------------------------------------------------|
| 01 | Support product-defined subscription plans such as Free, Go, Plus and Pro                 |
| 02 | Manage subscription plans, including pricing, currency and validity period                |
| 03 | Support individual user subscriptions                                                     |
| 04 | Provide a default Free plan for every registered user                                     |
| 05 | Support subscription purchases through an integrated payment provider                     |
| 06 | Track subscription payment status                                                         |
| 07 | Support subscription upgrades, downgrades, renewals and cancellations                     |
| 08 | Automatically update subscription status when it expires                                  |
| 09 | Notify users about payment failures, subscription cancellations and expirations           |
| 10 | Provide users with their current subscription information                                 |
| 11 | Integrate with the Entitlement Service to make the applicable plan entitlements available |
| 12 | Manage the catalog of features and usage limits that plans are composed of                |

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). Service-specific NFRs:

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

### Subscription Service responsibilities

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
- Notify users through the Notification Service.
- Coordinate with the Entitlement Service when a user's applicable plan changes.

### Boundary definition

Out of scope for the Subscription Service:

- Authentication and user identity management.
- Defining or enforcing feature access.
- Tracking actual feature usage.
- Calculating usage consumption.
- Managing model access rules.
- Sending emails directly.
- Storing payment credentials or card information.

| Service              | Responsibility                                        |
|----------------------|-------------------------------------------------------|
| Identity Service     | User registration and identity lifecycle              |
| Subscription Service | Plans, subscriptions, pricing and payment lifecycle   |
| Entitlement Service  | Feature access, model access and usage limits         |
| Usage Service        | Usage tracking, quota consumption and usage reporting |
| Notification Service | Email and other notification delivery                 |
| Payment Provider     | Payment processing and transaction confirmation       |

---

## Technology and architecture decisions

### Technology Decisions

| Sl No | Decision Area            | Decision Taken              |
|-------|--------------------------|-----------------------------|
| 01    | Backend framework        | Java, Spring Boot 3.x       |
| 02    | Database                 | AWS RDS (PostgreSQL)        |
| 03    | Cache                    | Redis (if required)         |
| 04    | Secret Management        | AWS Secrets Manager         |
| 05    | Configuration Management | AWS Parameter Store         |
| 06    | Messaging Service        | Kafka                       |
| 07    | Database Access          | Spring Data JPA / Hibernate |
| 08    | Payment Integration      | External payment provider   |
| 09    | Deployment               | Containerized application   |

### Architecture Decisions

| Sl No | Decision Area        | Decision Taken                           |
|-------|----------------------|------------------------------------------|
| 01    | Service architecture | Microservices                            |
| 02    | API communication    | REST APIs (Synchronous and Asynchronous) |

### Subscription Service Decisions

| Sl No | Decision Area          | Decision Taken                                                                                                                     |
|-------|------------------------|------------------------------------------------------------------------------------------------------------------------------------|
| 01    | Subscription plans     | Support product-defined plans such as Free, Go, Plus and Pro                                                                       |
| 02    | Default plan           | Free is the default plan for every registered user                                                                                 |
| 03    | Free subscription      | Free is treated as a fallback plan without creating a separate user subscription record                                            |
| 04    | Subscription ownership | Subscriptions are associated with individual users                                                                                 |
| 05    | Active subscription    | A user has only one applicable paid subscription at a time                                                                         |
| 06    | Cancellation           | Cancellation stops future renewal. Access continues until the expiration date                                                      |
| 07    | Downgrade              | Downgrade takes effect immediately                                                                                                 |
| 08    | Expiration             | An expired paid subscription falls back to the Free plan, if the account remains eligible                                          |
| 09    | Payment failure        | Failed payments are tracked and the user is notified to retry payment                                                              |
| 10    | Payment verification   | Payment status is updated based on verified payment-provider notifications, not browser redirects                                  |
| 11    | Entitlements           | Applicable entitlements are determined by the Entitlement Service                                                                  |
| 12    | Usage                  | Usage tracking and reporting belong to the Usage Service                                                                           |
| 13    | Event publishing       | Use the Transactional Outbox Pattern for subscription lifecycle and notification events                                            |
| 14    | Features and limits    | Features and usage limits are reusable catalog entries linked to plans (many-to-many). They are disabled, never physically deleted |

**Note:** Upgrade payment and proration rules are still to be finalized (see [Open Questions](#open-questions)).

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
- We can go with Amazon RDS for PostgreSQL for the Subscription Service database.

#### Entity Relationship Diagram

![Entity Relationship Diagram](./docs/er-diagram.svg)

- FEATURE and LIMIT are catalog tables. A PLAN is linked to many FEATURE records through PLAN_FEATURE, and to many LIMIT records through PLAN_LIMIT. The same feature or limit can be reused by multiple plans.
- One PLAN can be associated with multiple USER_SUBSCRIPTION records.
- One USER_SUBSCRIPTION can have multiple PAYMENT records (one per payment attempt).
- One user can have multiple historical USER_SUBSCRIPTION records. `USER_ID` is owned by the Identity Service, so it has no foreign key.

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)` and `precision,scale` for `DECIMAL`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, BOOLEAN, JSONB).

##### **1. PLAN**

Stores available subscription plans.

| Column               | Data Type   | Size | Constraint   | Description                                |
|----------------------|-------------|------|--------------|--------------------------------------------|
| ID                   | UUID        | -    | PK, NOT NULL | Unique plan identifier                     |
| NAME                 | VARCHAR     | 100  | NOT NULL     | Display name                               |
| PLAN                 | VARCHAR     | 50   | UK, NOT NULL | Stable plan code, e.g. FREE, GO, PLUS, PRO |
| AMOUNT               | DECIMAL     | 12,2 | NOT NULL     | Plan price                                 |
| CURRENCY             | VARCHAR     | 3    | NOT NULL     | ISO currency code                          |
| VALIDITY_PERIOD_DAYS | INTEGER     | -    | NOT NULL     | Plan validity period in days               |
| ENABLED              | BOOLEAN     | -    | NOT NULL     | Indicates whether the plan is available    |
| CREATED_AT           | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                  |
| UPDATED_AT           | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                     |

**Constraints**

| Constraint Name | Constraint Type | Definition            |
|-----------------|-----------------|-----------------------|
| PK_PLAN         | PRIMARY KEY     | `PRIMARY KEY (ID)`    |
| UK_PLAN_PLAN    | UNIQUE          | `UNIQUE (PLAN)`       |
| CHK_PLAN_AMOUNT | CHECK           | `CHECK (AMOUNT >= 0)` |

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
| VALUE      | VARCHAR     | 1024 | NOT NULL     | Feature value                              |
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

| Column     | Data Type   | Size | Constraint   | Description                                 |
|------------|-------------|------|--------------|---------------------------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Unique limit identifier                     |
| NAME       | VARCHAR     | 100  | NOT NULL     | Limit identifier                            |
| VALUE      | VARCHAR     | 100  | NOT NULL     | Allowed limit value                         |
| UNIT       | VARCHAR     | 30   | NOT NULL     | Measurement unit, e.g. COUNT, GB            |
| PERIOD     | VARCHAR     | 30   | NOT NULL     | Limit period, e.g. MONTHLY, LIFETIME, TOTAL |
| ENABLED    | BOOLEAN     | -    | NOT NULL     | Indicates whether the limit is available    |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                   |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                      |

**Constraints**

| Constraint Name | Constraint Type | Definition                           |
|-----------------|-----------------|--------------------------------------|
| PK_LIMIT        | PRIMARY KEY     | `PRIMARY KEY (ID)`                   |
| UK_LIMIT_VALUE  | UNIQUE          | `UNIQUE (NAME, VALUE, UNIT, PERIOD)` |

**Additional Indexes**

| Index Name        | Definition        | Purpose                     |
|-------------------|-------------------|-----------------------------|
| IDX_LIMIT_ENABLED | `INDEX (ENABLED)` | Retrieve the enabled limits |

**Design notes:**

- Example limits:

| NAME           | VALUE | UNIT  | PERIOD   |
|----------------|-------|-------|----------|
| MAX_MESSAGES   | 1000  | COUNT | MONTHLY  |
| MAX_WORKSPACES | 5     | COUNT | LIFETIME |
| STORAGE        | 10    | GB    | TOTAL    |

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

- A plan must not be linked to two limits with the same `NAME` (e.g. two `MAX_MESSAGES` values). The Create/Update Plan APIs validate this, because a simple constraint cannot enforce it across tables.

##### **6. USER_SUBSCRIPTION**

Stores user subscription information.

| Column          | Data Type   | Size | Constraint   | Description                                         |
|-----------------|-------------|------|--------------|-----------------------------------------------------|
| ID              | UUID        | -    | PK, NOT NULL | Unique user subscription identifier                 |
| USER_ID         | UUID        | -    | NOT NULL     | Reference to the user (owned by Identity Service)   |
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

**Request Payload**: None

**Response Payload**:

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

**Request Payload**: None

**Response Payload**:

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
          "period": "<usage_limit_period>"
        }
      ]
    }
  ]
}
```

#### Read Plan Details API

Returns details of a specific subscription plan, including its features and limits.

**Note**: Plan responses include only enabled features and usage limits.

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

**Request Payload**: None

**Response Payload**:

```json
{
  "id": "<plan_id>",
  "name": "<plan_name>",
  "plan": "<plan_code>",
  "amount": 0,
  "currency": "USD",
  "validityPeriodDays": 30,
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
      "period": "<usage_limit_period>"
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

**Request Payload**:

```json
{
  "name": "<plan_name>",
  "plan": "<plan_code>",
  "amount": 0,
  "currency": "USD",
  "validityPeriodDays": 30,
  "featureIds": [
    "<feature_id>"
  ],
  "usageLimitIds": [
    "<usage_limit_id>"
  ]
}
```

**Response Payload**: The created plan, in the same shape as the Read Plan Details API response (features and usage limits with their actual values).

**Note**: Every `featureIds` and `usageLimitIds` entry must reference an existing, enabled feature or limit, and a plan may not contain two limits with the same name. Otherwise the API returns `400 BAD_REQUEST`.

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

**Request Payload**: Same as the Create Plan API.

**Response Payload**: The updated plan, in the same shape as the Read Plan Details API response.

**Note**: The `featureIds` and `usageLimitIds` lists replace the plan's current links. The same validation as the Create Plan API applies.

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

**Request Payload**: None

**Response Payload**: None

**Note**: The plan is disabled (`ENABLED = false`), not physically deleted, because existing subscriptions may still reference it.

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

**Request Payload**: None

**Response Payload**:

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

**Request Payload**: None

**Response Payload**:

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

**Request Payload**:

```json
{
  "name": "<feature_name>",
  "value": "<feature_value>",
  "enabled": true
}
```

**Response Payload**:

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

**Request Payload**: Same as the Create Feature API.

**Response Payload**: The updated feature, in the same shape as the Read Feature Details API response.

**Note**: The change applies to every plan that includes this feature.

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

**Request Payload**: None

**Response Payload**: None

**Note**: The feature is disabled (`ENABLED = false`), not physically deleted, because plans and existing subscriptions may still reference it. Disabled features are no longer returned in plan responses and cannot be added to plans.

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

**Request Payload**: None

**Response Payload**:

```json
{
  "usageLimits": [
    {
      "id": "<usage_limit_id>",
      "name": "<usage_limit_name>",
      "value": "<usage_limit_value>",
      "unit": "<usage_limit_unit>",
      "period": "<usage_limit_period>",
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

**Request Payload**: None

**Response Payload**:

```json
{
  "id": "<usage_limit_id>",
  "name": "<usage_limit_name>",
  "value": "<usage_limit_value>",
  "unit": "<usage_limit_unit>",
  "period": "<usage_limit_period>",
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

**Request Payload**:

```json
{
  "name": "<usage_limit_name>",
  "value": "<usage_limit_value>",
  "unit": "<usage_limit_unit>",
  "period": "<usage_limit_period>",
  "enabled": true
}
```

**Response Payload**:

```json
{
  "id": "<usage_limit_id>",
  "name": "<usage_limit_name>",
  "value": "<usage_limit_value>",
  "unit": "<usage_limit_unit>",
  "period": "<usage_limit_period>",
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

**Request Payload**: Same as the Create Usage Limit API.

**Response Payload**: The updated usage limit, in the same shape as the Read Usage Limit Details API response.

**Note**: The change applies to every plan that includes this usage limit.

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

**Request Payload**: None

**Response Payload**: None

**Note**: The usage limit is disabled (`ENABLED = false`), not physically deleted, because plans and existing subscriptions may still reference it. Disabled usage limits are no longer returned in plan responses and cannot be added to plans.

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

**Request Payload**: None

**Response Payload**:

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

**Note**: When the Free plan applies, `userSubscriptionId`, `startDate` and `expirationDate` are `null`.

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

**Request Payload**:

```json
{
  "planId": "<plan_id>"
}
```

**Response Payload**:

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

**Note**: The client must not provide the payment amount or currency as authoritative values. These are always taken from the stored plan.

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

**Request Payload**:

```json
{
  "planId": "<new_plan_id>"
}
```

**Response Payload**: The updated subscription, in the same shape as the Read Current Subscription API response.

**Note**: Downgrade is applied immediately. Upgrade payment and proration rules are still to be finalized (see [Open Questions](#open-questions)).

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

**Request Payload**: None

**Response Payload**:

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

**Request Payload**: Defined by the payment provider.

**Response Payload**: None

**Note**: Payment status is updated only from this verified notification, never from browser redirects. Webhooks with an invalid signature are rejected and logged as security failures.

**Note**: Usage reporting (`GET /usage/api/v1/user/usage`) belongs to the Usage Service and is not exposed by the Subscription Service.

### Topic Specifications

#### Subscription Lifecycle Topic

| Attribute            | Value                                                                  |
|----------------------|------------------------------------------------------------------------|
| **Topic Name**       | `paia.subscription-lifecycle.<env>.topic`                              |
| **Owner**            | Subscription Service                                                   |
| **Consumer Name**    | `paia.entitlement.subscription-lifecycle.<env>.consumer`               |
| **DLQ Name**         | `paia.entitlement.subscription-lifecycle.<env>.dlq`                    |
| **Idempotency**      | Yes                                                                    |
| **Audit**            | Yes                                                                    |
| **Read/Write Heavy** | Write Heavy                                                            |
| **Batch Supported**  | No                                                                     |
| **Key**              | User Id (So that lifecycle events of a user are processed in sequence) |

Event types published on this topic:

| Event Type                  | Purpose                            |
|-----------------------------|------------------------------------|
| SUBSCRIPTION_CREATED        | Subscription creation              |
| SUBSCRIPTION_ACTIVATED      | Successful subscription activation |
| SUBSCRIPTION_PAYMENT_FAILED | Payment failure                    |
| SUBSCRIPTION_CANCELLED      | Subscription cancellation          |
| SUBSCRIPTION_EXPIRED        | Subscription expiration            |
| SUBSCRIPTION_PLAN_CHANGED   | Upgrade or downgrade               |

**Kafka Success Payload**:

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

**Kafka Failure Payload**:

```json
{
  "headers": {
    "X-Correlation-Id": "<CorrelationId>"
  },
  "key": "<user id>",
  "value": {
    "eventId": "<UUID>",
    "eventType": "SUBSCRIPTION_ACTIVATED_RESPONSE",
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

#### Email Notification Topic

| Attribute            | Value                                                      |
|----------------------|------------------------------------------------------------|
| **Topic Name**       | `paia.send-email-notification.<env>.topic`                 |
| **Owner**            | Notification Service                                       |
| **Consumer Name**    | `paia.notification.send-email-notification.<env>.consumer` |
| **DLQ Name**         | `paia.notification.send-email-notification.<env>.dlq`      |
| **Idempotency**      | Yes                                                        |
| **Audit**            | No                                                         |
| **Read/Write Heavy** | Write Heavy                                                |
| **Batch Supported**  | No                                                         |
| **Key**              | User Id (So that user emails are sent in sequence)         |

**Kafka Success Payload**:

```json
{
  "headers": {
    "X-Correlation-Id": "<CorrelationId>"
  },
  "key": "<user id>",
  "value": {
    "eventId": "<UUID>",
    "eventType": "SUBSCRIPTION_PAYMENT_FAILED",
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

**Kafka Failure Payload**: Same as the Notification Service result event (`<EVENT_TYPE>_RESPONSE` with `data.status = FAILED` and `errors[]`). See [Notification Service](../notification-service/readme.md#topic-specifications).

### Scheduled Jobs

#### SUB-BG-01 Subscription expiration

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

#### SUB-BG-02 Failed payment notification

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

**Note:** Payment failure notifications are primarily event-driven (published when the webhook reports a failure). This job is used for reminders and reconciliation.

#### SUB-BG-03 Outbox failed event retry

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

#### SUB-BG-04 Old outbox cleanup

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
2. Web Application sends a `POST /user/subscription` request to the Subscription Service.
3. Subscription Service validates that the plan exists and is enabled, and checks whether the user already has an applicable paid subscription.
4. Subscription Service creates a USER_SUBSCRIPTION record with `CREATED` status and a PAYMENT record with `PENDING` status.
5. Subscription Service initiates payment with the payment provider.
6. Subscription Service returns `202 Accepted` with the payment checkout reference.
7. The payment provider processes the transaction and sends a signed payment notification to the webhook.
8. Subscription Service verifies the notification and updates the PAYMENT record:
    - **On success:**
        - Update the subscription status to `ACTIVE`.
        - Set `START_DATE` and calculate `EXPIRATION_DATE` from the plan validity.
        - Write a `SUBSCRIPTION_ACTIVATED` outbox event.
    - **On failure:**
        - Update the payment status to `FAILED` and the subscription status to `PAYMENT_FAILED`.
        - Write a `SUBSCRIPTION_PAYMENT_FAILED` outbox event and an email notification event.
9. The outbox publisher publishes the events to Kafka. The Entitlement Service and Notification Service consume them.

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
2. Subscription Service validates that the subscription belongs to the authenticated user and is eligible for cancellation.
3. In one transaction, Subscription Service:
    - Sets `AUTO_RENEW` to false.
    - Sets `STATUS` to `CANCELLED` and `CANCELLED_AT` to the current timestamp.
    - Keeps `EXPIRATION_DATE` unchanged.
    - Writes the `SUBSCRIPTION_CANCELLED` and email notification outbox events.
4. Subscription Service returns `200 OK`.
5. The outbox publisher publishes the events. The user is notified, and access continues until expiration.

#### Subscription Expiration Flow

```mermaid
sequenceDiagram
    autonumber
    participant Job as SUB-BG-01 Expiration Job
    participant DB as PostgreSQL
    participant Kafka as Message Broker
    participant Ent as Entitlement Service

    Job->>DB: Fetch ACTIVE / CANCELLED subscriptions with EXPIRATION_DATE <= now
    loop Each subscription
        Job->>DB: Revalidate (not renewed), STATUS = EXPIRED, outbox events
    end
    Job->>Kafka: Publish SUBSCRIPTION_EXPIRED and email notification
    Kafka-->>Ent: SUBSCRIPTION_EXPIRED
    Ent->>Ent: Apply Free plan entitlements (if eligible)
```

1. The scheduled job identifies subscriptions whose expiration date has passed.
2. It validates that the subscription has not been renewed.
3. It updates the subscription status to `EXPIRED` and writes the outbox events.
4. The `SUBSCRIPTION_EXPIRED` event is published, and the user is notified.
5. The user receives Free plan entitlements if still eligible.

#### Subscription Downgrade Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Subs as Subscription Service
    participant DB as PostgreSQL
    participant Kafka as Message Broker

    User->>Client: Select lower-priced plan
    Client->>Subs: PUT /user/subscription/{userSubscriptionId} {planId}
    Subs->>DB: Validate requested plan and current subscription
    Subs->>DB: Apply new PLAN_ID, outbox SUBSCRIPTION_PLAN_CHANGED + email
    Subs-->>Client: 200 OK
    Subs->>Kafka: Publish SUBSCRIPTION_PLAN_CHANGED and email notification
```

1. User selects a lower-priced plan.
2. Subscription Service validates the requested plan and the user's current subscription.
3. Subscription Service applies the new plan immediately and writes a `SUBSCRIPTION_PLAN_CHANGED` event, so the Entitlement Service updates the applicable entitlements.
4. The user is notified.

**Note:** For the initial version, unused quota does not carry over on downgrade. The new plan's limits apply immediately. The policy for any payment adjustment or refund is defined separately.

#### Subscription Upgrade Flow

The upgrade workflow is supported by the platform, but payment proration and effective-date rules are still to be finalized (see [Open Questions](#open-questions)). The flow will be documented once the upgrade payment policy is decided.

---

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

### Application Services

| Attribute            | Description                                                                    |
|----------------------|--------------------------------------------------------------------------------|
| Identity Service     | Provides the authenticated user identity                                       |
| Entitlement Service  | Manages feature and plan entitlements (consumes subscription lifecycle events) |
| Usage Service        | Tracks and reports actual usage                                                |
| Notification Service | Sends subscription-related notifications                                       |

### Infrastructure Service

| Attribute             | Description                                                   |
|-----------------------|---------------------------------------------------------------|
| Secret Service        | For central secret management (payment provider credentials)  |
| Configuration Service | For central configuration management                          |
| SQL Database          | For storing plans, subscriptions, payments and outbox events  |
| Distributed Cache     | Optional caching of plan and subscription information         |
| Message Broker        | For publishing subscription lifecycle and notification events |
| Payment Provider      | For processing subscription payments                          |
| Log Aggregation       | For observability and operational monitoring                  |

---

## Open Questions

The following decisions remain open before implementation:

1. **Upgrade payment policy:** Immediate upgrade with prorated payment, immediate upgrade with full payment, or upgrade at the next renewal.
2. **Payment retry policy:** Maximum attempts, retry intervals and final failure handling.
3. **Renewal policy:** Whether automatic renewal is supported initially, and how renewal payment failures are handled.
4. **Downgrade payment adjustment:** Whether any refund or credit applies when downgrading.
5. **Concurrent plan changes:** Whether a user can request another plan change while a payment is pending.
6. **Free plan configuration:** Whether Free plan entitlements are resolved through a configured default plan or a dedicated fallback rule.
7. **One applicable subscription per user (DB enforcement):** Decide whether to enforce decision 05 with a partial unique index, e.g. `UNIQUE (USER_ID) WHERE STATUS IN ('CREATED', 'ACTIVE')`. This depends on whether a `CANCELLED` but unexpired subscription blocks a new purchase.
8. **Failed payment notification tracking:** SUB-BG-02 needs a way to record that a notification was sent (e.g. a `NOTIFIED_AT` column on PAYMENT).
9. **Email recipient:** The Subscription Service stores only `USER_ID`. Decide whether the Notification Service resolves the email address, or the Subscription Service fetches it from the Identity Service.
10. **Table name `LIMIT`:** `LIMIT` is a reserved word in PostgreSQL and would need quoting. Consider renaming it to `USAGE_LIMIT` (and `PLAN_LIMIT` to `PLAN_USAGE_LIMIT`).
11. **Requests per second:** Expected peak RPS for each API is not yet defined.
12. **Catalog changes and entitlements:** Updating or disabling a plan, feature or usage limit changes the entitlements of existing subscribers, but no event is published for it. Decide whether to publish a `PLAN_UPDATED` event for the Entitlement Service, or to snapshot entitlements at purchase time.
