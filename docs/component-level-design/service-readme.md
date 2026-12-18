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

| Sl No | Decision Area            | Decision Taken      |
|-------|--------------------------|---------------------|
| 01    | Backend framework        | Java, Spring Boot   |
| 02    | Database                 | AWS RDS             |
| 03    | Cache                    | Redis               |
| 04    | Secret Management        | AWS Secrets Manager |
| 05    | Configuration Management | AWS Parameter Store |
| 06    | Messaging Provider       | Kafka               |

### Architecture Decisions

| Sl No | Decision Area          | Decision Taken                           |
|-------|------------------------|------------------------------------------|
| 01    | Component architecture | Microservices                            |
| 02    | API communication      | REST APIs (Synchronous and Asynchronous) |

### <Component Name> Component Decisions

| Sl No | Decision Area | Decision Taken |
|-------|---------------|----------------|
| 01    |               |                |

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
| **Number of request per second** | 1                                   |
| **Idempotency**                  | Yes                                 |
| **Pagination**                   | No                                  |
| **Internal/External**            | Internal                            |
| **Read/Write Heavy**             | NA                                  |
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

#### <ABBR>-BG-01 <Job Title>

| Attribute                     | Value                                      |
|-------------------------------|--------------------------------------------|
| **Job Name**                  |                                            |
| **Purpose**                   |                                            |
| **Description**               |                                            |
| **Interval / Schedule**       |                                            |
| **Timezone**                  | UTC (unless explicitly required otherwise) |
| **Leader election required**  |                                            |
| **Execution Mode**            |                                            |
| **Distributed Lock Required** |                                            |
| **Execution Timeout**         |                                            |
| **Retry Policy**              |                                            |
| **Failure Handling**          |                                            |
| **Idempotency**               |                                            |
| **Batch Size**                |                                            |
| **Concurrency**               |                                            |
| **Monitoring and Alerting**   |                                            |
| **Audit**                     |                                            |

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
