# Notification Component

## Introduction

The Notification Component is responsible for sending notifications to users via various channels such as email, SMS, and push notifications.

It provides a unified interface for sending notifications and ensures that messages are delivered reliably and efficiently.

---

## Requirements

### Functional Requirements

| ID | Description                                                                       |
|----|-----------------------------------------------------------------------------------|
| 01 | Notification component should be able to send emails to registered user addresses |

### Non-Functional Requirements

| ID | Category    | Description                                                                                                                |
|----|-------------|----------------------------------------------------------------------------------------------------------------------------|
| 01 | Performance | The system should be able to handle a high volume of notifications without significant delays.                             |
| 02 | Reliability | The system should ensure that notifications are delivered successfully and provide retry mechanisms for failed deliveries. |

---

## Responsibility and boundary definition

### Notification Component responsibilities

- Consume notification events from the message broker.
- Validate and process incoming notification requests.
- Select the appropriate notification template.
- Populate templates with event-specific data.
- Deliver notifications through configured providers (initially email).
- Handle transient delivery failures and retries.
- Track notification delivery status.
- Handle failed messages through a DLQ or equivalent mechanism.

### Boundary definition

- Email notifications will be sent using AWS SES (Simple Email Service).

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area            | Decision Taken                 |
|--------------------------|--------------------------------|
| Backend framework        | Java, Spring Boot              |
| Database                 | AWS RDS                        |
| Cache                    | Redis                          |
| Secret Management        | AWS Secrets Manager            |
| Configuration Management | AWS Parameter Store            |
| Messaging Provider       | Kafka                          |
| Email Provider           | AWS SES (Simple email Service) |

### Architecture Decisions

| Decision Area              | Decision Taken                                                                                                                                                                                                                                                     |
|----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture     | Microservices                                                                                                                                                                                                                                                      |
| API communication          | REST APIs (Synchronous and Asynchronous)                                                                                                                                                                                                                           |
| Asynchronous communication | Event-Driven Architecture over Kafka. Consumes email requests from `paia.send-email-notification.<env>.topic` (shared inbox topic owned by this component) and publishes the result to `paia.sent-email-notification.<env>.topic` through the Transactional Outbox |
| Event delivery             | At-least-once; idempotent consumer via the `EVENT` table, DLQ `paia.notification.send-email-notification.<env>.dlq` and a failed-event retry job                                                                                                                   |

### Notification Component Decisions

- Use Transactional Outbox Pattern for email notification publish.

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
| **Read Replicas**                     | No                            |
| **Automated backups**                 | Required                      |
| **Point in time recovery**            | Required                      |
| **Encryption at rest and in transit** | Required                      |
| **Multi-region disaster recovery**    | Required                      |

- Based on the characteristics and requirements of the Notification Component, a relational database is recommended for storing notification data.

- A relational database provides ACID transaction support, strong consistency, structured data management, referential integrity and unique constraints. These capabilities are particularly important
  for Transactional Outbox Pattern.

- It is also suitable for the component's write-oriented workload, where multiple related records may need to be created or updated atomically.

- We can go with Amazon RDS for PostgreSQL for the Notification Component database.

#### Entity Relationship Diagram

=== "Diagram"

    ![Notification ER Diagram](./docs/er-diagram.svg)

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: [`docs/er-diagram.txt`](docs/er-diagram.txt).

    ```text
    --8<-- "docs/component-level-design/notification-service/docs/er-diagram.txt"
    ```

#### Database Schema

#### **1. EVENT Table**

| Column              | Data Type   | Size | Constraint          | Description                                                                    |
|---------------------|-------------|------|---------------------|--------------------------------------------------------------------------------|
| ID                  | UUID        | -    | PK, NOT NULL        | Internal unique identifier                                                     |
| EVENT_ID            | VARCHAR     | 100  | UK, NOT NULL        | Unique identifier of the incoming event                                        |
| EVENT_TYPE          | VARCHAR     | 100  | NOT NULL            | Event type (e.g., USER_PARTIALLY_REGISTERED, USER_REQUESTED_OTP)               |
| TOPIC_NAME          | VARCHAR     | 200  | NOT NULL            | Topic Name                                                                     |
| CORRELATION_ID      | VARCHAR     | 100  | NOT NULL            | Correlation identifier for tracing the request                                 |
| CHANNEL             | VARCHAR     | 20   | NOT NULL            | Notification channel (e.g., EMAIL)                                             |
| SOURCE              | VARCHAR     | 100  | NOT NULL            | Name of the event-producing component                                          |
| EVENT_KEY           | VARCHAR     | 1024 | NULL                | Event Key                                                                      |
| VALUE               | BYTEA       | -    | NOT NULL            | Event payload (Encrypted)                                                      |
| EVENT_TIMESTAMP     | TIMESTAMPTZ | -    | NOT NULL            | Timestamp when the business event occurred                                     |
| EXPIRY_TIMESTAMP    | TIMESTAMPTZ | -    | NULL                | Time after which the notification must not be sent                             |
| RETRY_ATTEMPT_COUNT | INTEGER     | -    | NOT NULL, DEFAULT 0 | Number of delivery attempts                                                    |
| STATUS              | VARCHAR     | 30   | NOT NULL            | Processing status: PENDING, PROCESSING, COMPLETED, FAILED, EXPIRED, FAILED_DLQ |
| ERROR_MESSAGE       | TEXT        | -    | NULL                | Latest sanitized error details                                                 |
| COMPLETED_AT        | TIMESTAMPTZ | -    | NULL                | Timestamp when notification processing completed                               |
| CREATED_AT          | TIMESTAMPTZ | -    | NOT NULL            | Record creation timestamp                                                      |
| UPDATED_AT          | TIMESTAMPTZ | -    | NOT NULL            | Last record update timestamp                                                   |

**Constraints**

| Constraint Name               | Constraint Type | Definition                                                                                  |
|-------------------------------|-----------------|---------------------------------------------------------------------------------------------|
| PK_EVENT                      | PRIMARY KEY     | PRIMARY KEY (ID)                                                                            |
| UK_EVENT_EVENT_ID             | UNIQUE          | UNIQUE (EVENT_ID)                                                                           |
| CHK_EVENT_RETRY_ATTEMPT_COUNT | CHECK           | CHECK (RETRY_ATTEMPT_COUNT >= 0)                                                            |
| CHK_EVENT_STATUS              | CHECK           | CHECK (STATUS IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED', 'EXPIRED', 'FAILED_DLQ')) |
| CHK_EVENT_CHANNEL             | CHECK           | CHECK (CHANNEL IN ('EMAIL'))                                                                |

**Design notes:**

- `EVENT_ID` uniqueness provides idempotency when one incoming event produces exactly one notification.
- `ERROR_MESSAGE` should contain sanitized details only. Never store OTP values or sensitive event payloads.
- The template code and version are stored inside the encrypted `VALUE` payload, so retries use the same template version as the original notification.
- `COMPLETED_AT` records successful processing time. `FAILED` and `EXPIRED` records should retain their final status for troubleshooting.

**Views**

View required: **No**. The component has a single EVENT table, so there is nothing to join or reuse.

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                                  |
|----------------------------------|----------------------------------------|
| **Protocol**                     | REST                                   |
| **Method**                       | GET                                    |
| **Endpoint**                     | `/internal/notification/api/v1/health` |
| **Authentication**               | No                                     |
| **Authorization**                | No                                     |
| **Caching**                      | No                                     |
| **Audit**                        | No                                     |
| **Synchronous/Asynchronous**     | Synchronous                            |
| **Number of request per second** | 1                                      |
| **Idempotency**                  | Yes                                    |
| **Pagination**                   | No                                     |
| **Internal/External**            | Internal                               |
| **Read/Write Heavy**             | NA                                     |
| **Success Http Status Code**     | 200 OK                                 |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```


### Topic Specifications

#### Email Notification Topic

| Attribute               | Value                                                      |
|-------------------------|------------------------------------------------------------|
| **Topic Name**          | `paia.send-email-notification.<env>.topic`                 |
| **Publisher Component** | Identity Component, Subscription Component                 |
| **Consumer Component**  | Notification Component                                     |
| **Consumer Name**       | `paia.notification.send-email-notification.<env>.consumer` |
| **DLQ Name**            | `paia.notification.send-email-notification.<env>.dlq`      |
| **Idempotency**         | Yes                                                        |
| **Audit**               | No                                                         |
| **Read/Write Heavy**    | Write Heavy                                                |
| **Batch Supported**     | No                                                         |
| **Key**                 | User Id (So that user emails are sent in sequence)         |

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<user id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "USER_PARTIALLY_REGISTERED",
        "source": "identity-service",
        "timestamp": "2026-12-13T10:30:00Z",
        "expiryTimestamp": null,
        "data": {
          "template": {
            "code": "<TemplateCode>",
            "version": "<TemplateVersion>"
          },
          "recipient": {
            "email": [
              "<RecipientEmailAddress>"
            ]
          },
          "payload": {
            "otp": "12345",
            "otpExpiryTimestamp": "<OTPExpiryTimestamp>"
          }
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
        "eventType": "USER_PARTIALLY_REGISTERED_RESPONSE",
        "source": "notification-service",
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


### Scheduled Jobs

#### Deletes the expired and unwanted notifications

| Attribute                     | Value                                                                                                                                   |
|-------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Delete the expired and unwanted notifications                                                                                           |
| **Purpose**                   | Delete expired and unwanted notifications from the system                                                                               |
| **Description**               | Delete all the entries in notification table where currentTimeStamp > EXPIRY_TIMESTAMP and the status IN COMPLETED, EXPIRED, FAILED_DLQ |
| **Interval / Schedule**       | Daily                                                                                                                                   |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                              |
| **Leader election required**  | Yes                                                                                                                                     |
| **Execution Mode**            | Single instance                                                                                                                         |
| **Distributed Lock Required** | Yes                                                                                                                                     |
| **Execution Timeout**         | 60 second                                                                                                                               |
| **Retry Policy**              | NA                                                                                                                                      |
| **Failure Handling**          | Log and Skip                                                                                                                            |
| **Idempotency**               | Yes                                                                                                                                     |
| **Batch Size**                | NA                                                                                                                                      |
| **Concurrency**               | NA                                                                                                                                      |
| **Monitoring and Alerting**   | NA                                                                                                                                      |
| **Audit**                     | No                                                                                                                                      |

#### Retry failed notifications

| Attribute                     | Value                                                                                                                                                                               |
|-------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Retry failed notifications                                                                                                                                                          |
| **Purpose**                   | Retry failed notifications from the system                                                                                                                                          |
| **Description**               | Fetch batch of 100 entries from Notifications table where status = FAILED  AND RETRY_ATTEMPT_COUNT < :maxRetryCount; and form the topic message and publish in same topic of record |
| **Interval / Schedule**       | 1 minute                                                                                                                                                                            |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                                          |
| **Leader election required**  | Yes                                                                                                                                                                                 |
| **Execution Mode**            | Single instance (Kafka publish will distribute the load)                                                                                                                            |
| **Distributed Lock Required** | Yes                                                                                                                                                                                 |
| **Execution Timeout**         | 60 second                                                                                                                                                                           |
| **Retry Policy**              | NA                                                                                                                                                                                  |
| **Failure Handling**          | Log and Skip                                                                                                                                                                        |
| **Idempotency**               | Yes                                                                                                                                                                                 |
| **Batch Size**                | 100                                                                                                                                                                                 |
| **Concurrency**               | Yes                                                                                                                                                                                 |
| **Monitoring and Alerting**   | NA                                                                                                                                                                                  |
| **Audit**                     | No                                                                                                                                                                                  |

### Sequence Diagrams

#### Email Notification flow

```mermaid
sequenceDiagram
    autonumber
    participant IS as Identity Service
    participant K as Kafka Topic
    participant NC as Notification Service
    participant DB as Notification DB
    participant SES as External Email Service

    IS->>K: Publish email notification event
    Note over K: paia.send-email-notification.<env>.topic

    K->>NC: Consume event
    NC->>NC: Validate event payload

    alt Invalid event
        NC->>K: Route to DLQ
        NC->>IS: Publish notification failure event
    else Valid event
        NC->>DB: Persist event details (status = PROCESSING)
        DB-->>NC: Persistence successful
        NC->>K: Acknowledge message

        NC->>NC: Derive recipient, template and email content
        NC->>SES: Send email

        alt Email sent successfully
            SES-->>NC: Success response
            NC->>DB: Update status = COMPLETED
            NC->>IS: Publish notification success event
        else Email delivery failed
            SES-->>NC: Failure response
            NC->>DB: Update status, attempt count and error details
            NC->>IS: Publish notification failure event
        end
    end
```

1. Identity Component publishes an email notification event to the Kafka topic `paia.send-email-notification.<env>.topic`.

2. Notification Component consumes the event from the Kafka topic.

3. Notification Component validates the incoming event payload, including mandatory fields, event type and required notification details.

4. If the event is invalid:
    - Notification Component routes the event to the Dead Letter Queue (DLQ).
    - Notification Component publishes a notification failure event for Identity Component.
    - Processing ends.

5. If the event is valid, Notification Component persists the event details in the Notification DB with status `PROCESSING`.

6. After successful database persistence, Notification Component acknowledges the Kafka message.

7. Notification Component derives the email details, including recipient, template, template version, and email content.

8. Notification Component sends the email through the External Email Provider (AWS SES).

9. Based on the email provider response:
    - **On success:**
        - Notification Component updates the event status to `COMPLETED`.
        - Notification Component publishes a notification success event for Identity Component.
    - **On failure:**
        - Notification Component updates the event status, attempt count, and error details in the Notification DB.
        - Notification Component publishes a notification failure event for Identity Component.

!!! note

    The success/failure result events should be published reliably, preferably using a Transactional Outbox Pattern, so that database updates and result-event publishing do not become
    inconsistent.

---

## Dependencies

### Application Components

NA

### Infrastructure Providers

| Attribute              | Description                          |
|------------------------|--------------------------------------|
| Secret Provider        | For central secret management        |
| Configuration Provider | For central configuration management |
| SQL Database           | For storing notification data        |
| Email Provider         | For sending email notifications      |
