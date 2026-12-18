# Notification Service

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
- [Dependencies](#dependencies)
    - [Application Services](#application-services)
    - [Infrastructure Service](#infrastructure-service)

---

## Introduction

The Notification Service is responsible for sending notifications to users via various channels such as email, SMS, and push notifications.

It provides a unified interface for sending notifications and ensures that messages are delivered reliably and efficiently.

---

## Requirements

### Functional Requirements

| ID | Description                                                                     |
|----|---------------------------------------------------------------------------------|
| 01 | Notification service should be able to send emails to registered user addresses |

### Non-Functional Requirements

| ID | Category    | Description                                                                                                                |
|----|-------------|----------------------------------------------------------------------------------------------------------------------------|
| 01 | Performance | The system should be able to handle a high volume of notifications without significant delays.                             |
| 02 | Reliability | The system should ensure that notifications are delivered successfully and provide retry mechanisms for failed deliveries. |

---

## Responsibility and boundary definition

### Notification Service responsibilities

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

| Sl No | Decision Area            | Decision Taken                 |
|-------|--------------------------|--------------------------------|
| 01    | Backend framework        | Java, Spring Boot              |
| 02    | Database                 | AWS RDS                        |
| 03    | Cache                    | Redis                          |
| 04    | Secret Management        | AWS Secrets Manager            |
| 05    | Configuration Management | AWS Parameter Store            |
| 06    | Messaging Service        | Kafka                          |
| 07    | Email Service            | AWS SES (Simple email Service) |

### Architecture Decisions

| Sl No | Decision Area        | Decision Taken                           |
|-------|----------------------|------------------------------------------|
| 01    | Service architecture | Microservices                            |
| 02    | API communication    | REST APIs (Synchronous and Asynchronous) |

### Notification Service Decisions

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

- Based on the characteristics and requirements of the Notification Service, a relational database is recommended for storing notification data.

- A relational database provides ACID transaction support, strong consistency, structured data management, referential integrity and unique constraints. These capabilities are particularly important
  for Transactional Outbox Pattern.

- It is also suitable for the service's write-oriented workload, where multiple related records may need to be created or updated atomically.

- We can go with Amazon RDS for PostgreSQL for the Notification Service database.

#### Entity Relationship Diagram

![Notification ER Diagram](./docs/er-diagram.svg)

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
| SOURCE              | VARCHAR     | 100  | NOT NULL            | Name of the event-producing service                                            |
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

View required: **No**. The service has a single EVENT table, so there is nothing to join or reuse.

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

**Request Payload**: None

**Response Payload**:

```json
{
  "status": "UP"
}
```

### Topic Specifications

#### Email Notification Topic

| Attribute             | Value                                                      |
|-----------------------|------------------------------------------------------------|
| **Topic Name**        | `paia.send-email-notification.<env>.topic`                 |
| **Publisher Service** | Identity Service, Subscription Service                     |
| **Consumer Service**  | Notification Service                                       |
| **Consumer Name**     | `paia.notification.send-email-notification.<env>.consumer` |
| **DLQ Name**          | `paia.notification.send-email-notification.<env>.dlq`      |
| **Idempotency**       | Yes                                                        |
| **Audit**             | No                                                         |
| **Read/Write Heavy**  | Write Heavy                                                |
| **Batch Supported**   | No                                                         |
| **Key**               | User Id (So that user emails are sent in sequence)         |

**Kafka Success Payload**:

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

**Kafka Failure Payload**:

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

#### NS-BG-01 Deletes the expired and unwanted notifications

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

#### NS-BG-02 Retry failed notifications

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

1. Identity Service publishes an email notification event to the Kafka topic `paia.send-email-notification.<env>.topic`.

2. Notification Service consumes the event from the Kafka topic.

3. Notification Service validates the incoming event payload, including mandatory fields, event type and required notification details.

4. If the event is invalid:
    - Notification Service routes the event to the Dead Letter Queue (DLQ).
    - Notification Service publishes a notification failure event for Identity Service.
    - Processing ends.

5. If the event is valid, Notification Service persists the event details in the Notification DB with status `PROCESSING`.

6. After successful database persistence, Notification Service acknowledges the Kafka message.

7. Notification Service derives the email details, including recipient, template, template version, and email content.

8. Notification Service sends the email through the External Email Service (AWS SES).

9. Based on the email service response:
    - **On success:**
        - Notification Service updates the event status to `COMPLETED`.
        - Notification Service publishes a notification success event for Identity Service.
    - **On failure:**
        - Notification Service updates the event status, attempt count, and error details in the Notification DB.
        - Notification Service publishes a notification failure event for Identity Service.

**Note:** The success/failure result events should be published reliably, preferably using a Transactional Outbox Pattern, so that database updates and result-event publishing do not become
inconsistent.

---

## Dependencies

### Application Services

NA

### Infrastructure Service

| Attribute             | Description                          |
|-----------------------|--------------------------------------|
| Secret Service        | For central secret management        |
| Configuration Service | For central configuration management |
| SQL Database          | For storing notification data        |
| Email Service         | For sending email notifications      |
