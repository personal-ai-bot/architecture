# <Component Name> Component


## Introduction

- <One or two sentences on what the component is responsible for.>

---

## Requirements

### Functional Requirements

| ID | Description |
|----|-------------|
| 01 |             |


### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](general-guidelines/readme.md). List only component-specific NFRs here.

| ID | Category | Description |
|----|----------|-------------|
| 01 |          |             |

---

## Responsibility and boundary definition

| Responsibility | <Component Name> Component | <External / Neighbouring System> |
|----------------|----------------------------|----------------------------------|
|                | Yes / No / Partially       | Yes / No / <detail>              |

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area            | Decision Taken      |
|--------------------------|---------------------|
| Backend framework        | Java, Spring Boot   |
| Database                 | AWS RDS             |
| Cache                    | Redis               |
| Secret Management        | AWS Secrets Manager |
| Configuration Management | AWS Parameter Store |
| Messaging Provider       | Kafka               |

### Architecture Decisions

| Decision Area              | Decision Taken                                                                                                                                                                                                           |
|----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture     | Microservices                                                                                                                                                                                                            |
| API communication          | REST APIs (Synchronous and Asynchronous)                                                                                                                                                                                 |
| Asynchronous communication | Event-Driven Architecture over Kafka: <topics produced / consumed>. Publish through the Transactional Outbox; consume idempotently (`EVENT` table) with a DLQ and retry. Write `Not used` if the component has no topics |
| Event delivery             | At-least-once (outbox + idempotent consumer)                                                                                                                                                                             |

### <Component Name> Component Decisions

| Decision Area | Decision Taken |
|---------------|----------------|
|               |                |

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

- <Why this database type fits the component's characteristics.>
- We can go with <engine, e.g. Amazon RDS for PostgreSQL> for the <Component Name> Component database.

#### Entity Relationship Diagram

=== "Diagram"

    ```mermaid
    erDiagram
        TABLE_A ||--o{ TABLE_B : "has"
        TABLE_A {
            UUID ID PK
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        TABLE_B {
            UUID ID PK
            UUID TABLE_A_ID FK
        }
    ```

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: `docs/er-diagram.txt`. Generate it with `tables_to_dbml.py <page> -o docs/er-diagram.txt`, then remove the leading `;` from the snippet line (it only keeps this template building).

    ```text
    ;--8<-- "docs/component-level-design/<component>-service/docs/er-diagram.txt"
    ```

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, JSONB, TEXT).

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
|            |            |         |

**Views**

View required: **Yes / No**. <Why: e.g. a business rule or multi-table join reused by several APIs or jobs. If No, one line on why plain table queries suffice.>

<If Yes, list each view and give its creation statement:>

| View Name | Purpose |
|-----------|---------|
| V_<NAME>  |         |

```sql
CREATE VIEW V_<NAME> AS
SELECT ...;
```

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                               |
|----------------------------------|-------------------------------------|
| **Protocol**                     | REST                                |
| **Method**                       | GET                                 |
| **Endpoint**                     | `/internal/<service>/api/v1/health` |
| **Timeout**                      | 60 seconds                          |
| **Authentication**               | No                                  |
| **Authorization**                | No                                  |
| **Caching**                      | No                                  |
| **Audit**                        | No                                  |
| **Synchronous/Asynchronous**     | Synchronous                         |
| **Idempotency**                  | Yes                                 |
| **Pagination**                   | No                                  |
| **Internal/External API**        | Internal                            |
| **Read/Write Heavy Operation**   | NA                                  |
| **Number of request per second** | 1                                   |
| **Success Http Status Code**     | 200 OK                              |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```


### Topic Specifications

#### <Event Name> Topic

| Attribute            | Value                                                 |
|----------------------|-------------------------------------------------------|
| **Topic Name**       | `paia.<event-category>.<env>.topic`                   |
| **Owner**            | <Owning component>                                    |
| **Consumer Name**    | `paia.<consumers>.<event-category>.<env>.consumer`    |
| **DLQ Name**         | `paia.<consumers>.<event-category>.<env>.dlq`         |
| **Idempotency**      | Yes                                                   |
| **Audit**            | No                                                    |
| **Read/Write Heavy** | Write Heavy                                           |
| **Batch Supported**  | No                                                    |
| **Key**              | <Stable business id> (<why: ordering / partitioning>) |

!!! note "Topic prefix"
    `paia` is the project prefix (`<project>` in the [Event Guidelines](../guidelines/event-guidelines.md#2-event-naming-conventions)):
    **P**ersonal **AI** **A**ssistant. Always use the literal `<env>` placeholder for the environment.

**Event Ownership**

| Attribute                | Value                                                      |
|--------------------------|------------------------------------------------------------|
| **Event Name**           | <EVENT_TYPE> (past-tense business fact)                    |
| **Producer**             | <Producing component>                                      |
| **Consumers**            | <Consuming components>                                     |
| **Trigger**              | <Business operation that generates the event>              |
| **Payload Schema**       | See the Kafka Success / Kafka Failure tabs below           |
| **Delivery Requirement** | At-least-once (transactional outbox + idempotent consumer) |
| **Ordering Requirement** | <Yes, per key / No>                                        |
| **Retry Policy**         | <N retries, exponential backoff, then DLQ>                 |
| **Retention**            | <Broker retention, e.g. 7 days>                            |
| **Sensitivity**          | <Public / Internal / Confidential / Restricted>            |

**Partition Configuration**

| Attribute                    | Value                                          |
|------------------------------|------------------------------------------------|
| **Number of Partitions**     | <Based on throughput and consumer parallelism> |
| **Replication Factor**       | 3                                              |
| **Minimum In-Sync Replicas** | 2                                              |
| **Producer Acknowledgment**  | acks=all                                       |
| **Partition Key**            | <Same as Key above>                            |
| **Retention Period**         | <Same as Retention above>                      |
| **Cleanup Policy**           | delete                                         |
| **Maximum Message Size**     | <e.g. 1 MB>                                    |

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<PartitionKey>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "<EVENT_TYPE>",
        "source": "<producer-service>",
        "timestamp": "<UTC timestamp>",
        "expiryTimestamp": null,
        "data": {
          "...": "event-specific payload"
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
      "key": "<PartitionKey>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "<EVENT_TYPE>_RESPONSE",
        "source": "<consumer-service>",
        "timestamp": "<UTC timestamp>",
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


### Scheduled Jobs

#### <Job Title>

| Attribute                     | Value                                                             |
|-------------------------------|-------------------------------------------------------------------|
| **Job Name**                  | <Unique name of the scheduled job>                                |
| **Purpose**                   | <What the job is responsible for>                                 |
| **Description**               | <Exact selection criteria / processing logic (e.g. query, batch)> |
| **Interval / Schedule**       | <Daily / Hourly / Every 5 minutes / Cron expression>              |
| **Timezone**                  | UTC (unless explicitly required otherwise)                        |
| **Leader election required**  | <Yes / No>                                                        |
| **Execution Mode**            | <Single instance / Multiple instances / Distributed>              |
| **Distributed Lock Required** | <Yes / No>                                                        |
| **Execution Timeout**         | <Maximum allowed execution duration>                              |
| **Retry Policy**              | <Number of retries and retry interval>                            |
| **Failure Handling**          | <Retry / Skip / Dead Letter Queue / Manual intervention>          |
| **Idempotency**               | <Yes / No>                                                        |
| **Batch Size**                | <Number of records processed per execution>                       |
| **Concurrency**               | <Sequential / Parallel>                                           |
| **Monitoring and Alerting**   | <Success/failure metrics, execution duration and alerts>          |
| **Audit**                     | <Yes / No>                                                        |

### Sequence Diagrams

#### <Flow Name> Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Svc as <Service Name> Service
    participant DB as PostgreSQL

    User->>Client: <action>
    Client->>Svc: <METHOD> /<endpoint>
    Svc->>DB: <operation>
    DB-->>Svc: <result>
    Svc-->>Client: <status>
```

1. <Actor> <does step 1>.
2. <Actor> <does step 2>.

---

## Dependencies

### Application Components

| Attribute | Description |
|-----------|-------------|
|           |             |

### Infrastructure Providers

| Attribute              | Description                          |
|------------------------|--------------------------------------|
| Secret Provider        | For central secret management        |
| Configuration Provider | For central configuration management |
| SQL Database           | For storing <component> data         |
