# Identity Component

## Introduction

- The Identity Component is a critical part responsible for managing user identities, authentication, and authorization within the system.
- It ensures secure access to resources and provides mechanisms for user registration, login, and profile management.

---

## Requirements

### Functional Requirements

| ID | Description                           |
|----|---------------------------------------|
| 01 | Register using email and password     |
| 02 | Verify email address with otp         |
| 03 | Login in using email and password/otp |
| 04 | Logout                                |
| 05 | Manage user profile                   |
| 06 | Manage active session                 |
| 07 | Delete user account                   |
| 08 | Refresh authorization session         |


### Non-Functional Requirements

| ID | Category    | Description                                                                  |
|----|-------------|------------------------------------------------------------------------------|
| 01 | Security    | Passwords must be hashed and salted as per industry standard algorithms      |
| 02 | Reliability | Handle Authorization Server failures gracefully.                             |
| 03 | Security    | Access tokens and refresh tokens must be protected from unauthorized access. |

---

## Responsibility and boundary definition

| Responsibility                  | Identity Component                                 | Identity and Access Management |
|---------------------------------|----------------------------------------------------|--------------------------------|
| User registration orchestration | Yes                                                | Supports account creation      |
| User identity mapping           | Yes                                                | Subject Identifier             |
| Password Storage                | No                                                 | Yes                            |
| Password verification           | No                                                 | Yes                            |
| Authentication                  | No                                                 | Yes                            |
| Access-token issuance           | No                                                 | Yes                            |
| Refresh-token management        | No                                                 | Yes                            |
| User profile                    | Yes                                                | No                             |
| Email for OTP                   | Partially (Will be sent by Notification Component) | No                             |

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area                  | Decision Taken      |
|--------------------------------|---------------------|
| Backend framework              | Java, Spring Boot   |
| Database                       | AWS RDS             |
| Cache                          | Redis               |
| Secret Management              | AWS Secrets Manager |
| Configuration Management       | AWS Parameter Store |
| Identity and Access Management | AWS Cognito         |
| Messaging Provider             | Kafka               |

### Architecture Decisions

| Decision Area              | Decision Taken                                                                                                                                                                                                                                        |
|----------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture     | Microservices                                                                                                                                                                                                                                         |
| API communication          | REST APIs (Synchronous and Asynchronous)                                                                                                                                                                                                              |
| Asynchronous communication | Event-Driven Architecture over Kafka. Email notifications (registration and password OTPs) are published to `paia.send-email-notification.<env>.topic` through the Transactional Outbox; results arrive on `paia.sent-email-notification.<env>.topic` |
| Event delivery             | At-least-once with the Transactional Outbox (`OUTBOX_EVENTS` + retry job); consumers are idempotent by `eventId`                                                                                                                                      |

### Identity Component Decisions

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
| **Read Replicas**                     | Required                      |
| **Automated backups**                 | Required                      |
| **Point in time recovery**            | Required                      |
| **Encryption at rest and in transit** | Required                      |
| **Multi-region disaster recovery**    | Required                      |

- Based on the characteristics and requirements of the Identity Component, a relational database is recommended for storing user, profile, device and authentication identity data.

- A relational database provides ACID transaction support, strong consistency, structured data management, referential integrity and unique constraints. These capabilities are particularly important for registration, email verification and the Transactional Outbox Pattern.

- It is also suitable for the component's write-oriented workload, where multiple related records may need to be created or updated atomically.

- We can go with Amazon RDS for PostgreSQL for the Identity Component database.

#### Entity Relationship Diagram

=== "Diagram"

    ![ER Diagram](docs/er-diagram.svg)

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: [`docs/er-diagram.txt`](docs/er-diagram.txt).

    ```text
    --8<-- "docs/component-level-design/identity-service/docs/er-diagram.txt"
    ```

#### Database Schema

Below are the eight tables with recommended sizes, assuming **PostgreSQL**.

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, INET, JSONB, TEXT).

##### **1. USERS**

| Column            | Data Type   | Size | Constraint   | Description                                                          |
|-------------------|-------------|------|--------------|----------------------------------------------------------------------|
| ID                | UUID        | -    | PK           | Unique internal user identifier                                      |
| EMAIL             | VARCHAR     | 254  | NOT NULL, UK | User's email address                                                 |
| ACCOUNT_STATUS    | VARCHAR     | 30   | NOT NULL     | ACTIVE, PENDING_VERIFICATION, DEACTIVATED, DELETION_PENDING, DELETED |
| EMAIL_VERIFIED_AT | TIMESTAMPTZ | -    | Nullable     | Email verification timestamp                                         |
| CREATED_AT        | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                                            |
| UPDATED_AT        | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                                               |

**Constraints**

| Constraint Name          | Constraint Type | Definition                                                                                                   |
|--------------------------|-----------------|--------------------------------------------------------------------------------------------------------------|
| PK_USERS                 | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                                           |
| UK_USERS_EMAIL           | UNIQUE          | `UNIQUE (EMAIL)`                                                                                             |
| CHK_USERS_ACCOUNT_STATUS | CHECK           | `CHECK (ACCOUNT_STATUS IN ('ACTIVE', 'PENDING_VERIFICATION', 'DEACTIVATED', 'DELETED', 'DELETION_PENDING'))` |

**Additional Indexes**

| Index Name               | Definition               | Purpose                                |
|--------------------------|--------------------------|----------------------------------------|
| IDX_USERS_ACCOUNT_STATUS | `INDEX (ACCOUNT_STATUS)` | Retrieve users based on account status |

##### **2. USER_AUTH_IDENTITY**

| Column              | Data Type   | Size | Constraint   | Description                               |
|---------------------|-------------|------|--------------|-------------------------------------------|
| ID                  | UUID        | -    | PK           | Unique authentication identity identifier |
| USER_ID             | UUID        | -    | FK, NOT NULL | Reference to USERS.ID                     |
| PROVIDER            | VARCHAR     | 50   | NOT NULL     | LOCAL, GOOGLE, MICROSOFT, etc.            |
| PROVIDER_SUBJECT_ID | VARCHAR     | 255  | NOT NULL     | Provider-specific user identifier         |
| CREATED_AT          | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                 |
| UPDATED_AT          | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp                    |

**Constraints**

| Constraint Name                        | Constraint Type | Definition                                                     |
|----------------------------------------|-----------------|----------------------------------------------------------------|
| PK_USER_AUTH_IDENTITY                  | PRIMARY KEY     | `PRIMARY KEY (ID)`                                             |
| FK_USER_AUTH_IDENTITY_USER             | FOREIGN KEY     | `FOREIGN KEY (USER_ID) REFERENCES USERS(ID) ON DELETE CASCADE` |
| UK_USER_AUTH_IDENTITY_PROVIDER_SUBJECT | UNIQUE          | `UNIQUE (PROVIDER, PROVIDER_SUBJECT_ID)`                       |
| CHK_USER_AUTH_IDENTITY_PROVIDER        | CHECK           | `CHECK (PROVIDER IN ('LOCAL', 'GOOGLE', 'MICROSOFT'))`         |

**Additional Indexes**

| Index Name                     | Definition        | Purpose                                                   |
|--------------------------------|-------------------|-----------------------------------------------------------|
| IDX_USER_AUTH_IDENTITY_USER_ID | `INDEX (USER_ID)` | Retrieve authentication identities associated with a user |


##### **3. OTP**

| Column        | Data Type   | Size | Constraint          | Description                             |
|---------------|-------------|------|---------------------|-----------------------------------------|
| ID            | UUID        | -    | PK                  | Unique OTP challenge identifier         |
| USER_ID       | UUID        | -    | FK, NOT NULL        | Reference to USERS.ID                   |
| PURPOSE       | VARCHAR     | 50   | NOT NULL            | EMAIL_VERIFICATION, LOGIN               |
| OTP_HASH      | VARCHAR     | 255  | NOT NULL            | Securely hashed OTP                     |
| OTP_EXPIRY    | TIMESTAMPTZ | -    | NOT NULL            | OTP expiration timestamp                |
| ATTEMPT_COUNT | INTEGER     | -    | NOT NULL, DEFAULT 0 | Failed verification attempts            |
| STATUS        | VARCHAR     | 20   | NOT NULL            | PENDING, VERIFIED, EXPIRED, INVALIDATED |
| VERIFIED_AT   | TIMESTAMPTZ | -    | Nullable            | OTP verification timestamp              |
| CREATED_AT    | TIMESTAMPTZ | -    | NOT NULL            | Record creation timestamp               |
| UPDATED_AT    | TIMESTAMPTZ | -    | NOT NULL            | Last updated timestamp                  |

**Constraints**

| Constraint Name       | Constraint Type | Definition                                                                                                    |
|-----------------------|-----------------|---------------------------------------------------------------------------------------------------------------|
| PK_OTP                | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                                            |
| FK_OTP_USER           | FOREIGN KEY     | `FOREIGN KEY (USER_ID) REFERENCES USERS(ID) ON DELETE CASCADE`                                                |
| CHK_OTP_PURPOSE       | CHECK           | `CHECK (PURPOSE IN ('EMAIL_VERIFICATION', 'LOGIN'))`                                                          |
| CHK_OTP_STATUS        | CHECK           | `CHECK (STATUS IN ('PENDING', 'VERIFIED', 'EXPIRED', 'INVALIDATED'))`                                         |
| CHK_OTP_ATTEMPT_COUNT | CHECK           | `CHECK (ATTEMPT_COUNT >= 0)`                                                                                  |
| CHK_OTP_VERIFIED_AT   | CHECK           | `CHECK ((STATUS = 'VERIFIED' AND VERIFIED_AT IS NOT NULL) OR (STATUS <> 'VERIFIED' AND VERIFIED_AT IS NULL))` |

**Additional Indexes**

| Index Name            | Definition                   | Purpose                                              |
|-----------------------|------------------------------|------------------------------------------------------|
| IDX_OTP_USER_PURPOSE  | `INDEX (USER_ID, PURPOSE)`   | Retrieve OTP records for a user and purpose          |
| IDX_OTP_STATUS_EXPIRY | `INDEX (STATUS, OTP_EXPIRY)` | Identify expired and pending OTP records for cleanup |

##### **4. USER_PROFILE**

| Column             | Data Type   | Size | Constraint | Description                         |
|--------------------|-------------|------|------------|-------------------------------------|
| USER_ID            | UUID        | -    | PK, FK     | Reference to USERS.ID               |
| FIRST_NAME         | VARCHAR     | 100  | Nullable   | User's first name                   |
| LAST_NAME          | VARCHAR     | 100  | Nullable   | User's last name                    |
| DISPLAY_NAME       | VARCHAR     | 150  | Nullable   | User's display name                 |
| PROFILE_PICTURE    | VARCHAR     | 2048 | Nullable   | Profile picture URL                 |
| PREFERRED_LANGUAGE | VARCHAR     | 20   | Nullable   | Preferred language (e.g. en, en-US) |
| CREATED_AT         | TIMESTAMPTZ | -    | NOT NULL   | Record creation timestamp           |
| UPDATED_AT         | TIMESTAMPTZ | -    | NOT NULL   | Last updated timestamp              |

**Constraints**

| Constraint Name      | Constraint Type | Definition                                                     |
|----------------------|-----------------|----------------------------------------------------------------|
| PK_USER_PROFILE      | PRIMARY KEY     | `PRIMARY KEY (USER_ID)`                                        |
| FK_USER_PROFILE_USER | FOREIGN KEY     | `FOREIGN KEY (USER_ID) REFERENCES USERS(ID) ON DELETE CASCADE` |


##### **5. DEVICE**

| Column     | Data Type   | Size | Constraint   | Description                  |
|------------|-------------|------|--------------|------------------------------|
| ID         | UUID        | -    | PK           | Unique device identifier     |
| USER_ID    | UUID        | -    | FK, NOT NULL | Reference to USERS.ID        |
| NAME       | VARCHAR     | 150  | Nullable     | Device name                  |
| TYPE       | VARCHAR     | 30   | Nullable     | MOBILE, DESKTOP, TABLET      |
| PLATFORM   | VARCHAR     | 50   | Nullable     | Android, iOS, Windows, macOS |
| BROWSER    | VARCHAR     | 100  | Nullable     | Browser information          |
| IP         | INET        | -    | Nullable     | IPv4 or IPv6 address         |
| LAST_SEEN  | TIMESTAMPTZ | -    | Nullable     | Last activity timestamp      |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp    |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp       |

**Constraints**

| Constraint Name | Constraint Type | Definition                                                        |
|-----------------|-----------------|-------------------------------------------------------------------|
| PK_DEVICE       | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                |
| FK_DEVICE_USER  | FOREIGN KEY     | `FOREIGN KEY (USER_ID) REFERENCES USERS(ID) ON DELETE CASCADE`    |
| CHK_DEVICE_TYPE | CHECK           | `CHECK (TYPE IS NULL OR TYPE IN ('MOBILE', 'DESKTOP', 'TABLET'))` |

**Additional Indexes**

| Index Name         | Definition        | Purpose                                        |
|--------------------|-------------------|------------------------------------------------|
| IDX_DEVICE_USER_ID | `INDEX (USER_ID)` | Retrieve device records associated with a user |

##### **6. OUTBOX_EVENTS**

| Column       | Data Type   | Size | Constraint          | Description                         |
|--------------|-------------|------|---------------------|-------------------------------------|
| ID           | UUID        | -    | PK                  | Unique event identifier             |
| EVENT_TYPE   | VARCHAR     | 100  | NOT NULL            | Event type                          |
| PAYLOAD      | JSONB       | -    | NOT NULL            | Notification event payload          |
| RETRY_COUNT  | INTEGER     | -    | NOT NULL, DEFAULT 0 | Number of publishing attempts       |
| STATUS       | VARCHAR     | 20   | NOT NULL            | PENDING, SKIPPED, PUBLISHED, FAILED |
| PUBLISHED_AT | TIMESTAMPTZ | -    | Nullable            | Successful publishing timestamp     |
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

| Index Name                   | Definition                                    | Purpose                                            |
|------------------------------|-----------------------------------------------|----------------------------------------------------|
| IDX_OUTBOX_EVENTS_PENDING    | `INDEX (CREATED_AT) WHERE STATUS = 'PENDING'` | Efficiently retrieve pending events for publishing |
| IDX_OUTBOX_EVENTS_EVENT_TYPE | `INDEX (EVENT_TYPE)`                          | Filter events by event type                        |
| IDX_OUTBOX_EVENTS_STATUS     | `INDEX (STATUS)`                              | Efficiently retrieve events based on status        |

##### **7. ACCOUNT_DELETION_REQUESTS**

| Column       | Data Type   | Size | Constraint       | Description                                          |
|--------------|-------------|------|------------------|------------------------------------------------------|
| ID           | UUID        | -    | PK               | Unique account deletion request identifier           |
| USER_ID      | UUID        | -    | NOT NULL, FK, UK | Reference to the user whose account is being deleted |
| STATUS       | VARCHAR     | 30   | NOT NULL         | PENDING, IN_PROGRESS, COMPLETED, FAILED              |
| REQUESTED_AT | TIMESTAMPTZ | -    | NOT NULL         | Timestamp when account deletion was requested        |
| COMPLETED_AT | TIMESTAMPTZ | -    | Nullable         | Timestamp when account deletion was completed        |
| CREATED_AT   | TIMESTAMPTZ | -    | NOT NULL         | Record creation timestamp                            |
| UPDATED_AT   | TIMESTAMPTZ | -    | NOT NULL         | Last updated timestamp                               |

**Constraints**

| Constraint Name                            | Constraint Type | Definition                                                                                                        |
|--------------------------------------------|-----------------|-------------------------------------------------------------------------------------------------------------------|
| PK_ACCOUNT_DELETION_REQUESTS               | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                                                |
| FK_ACCOUNT_DELETION_REQUESTS_USER          | FOREIGN KEY     | `FOREIGN KEY (USER_ID) REFERENCES USERS(ID) ON DELETE RESTRICT`                                                   |
| UK_ACCOUNT_DELETION_REQUESTS_USER          | UNIQUE          | `UNIQUE (USER_ID)`                                                                                                |
| CHK_ACCOUNT_DELETION_REQUESTS_STATUS       | CHECK           | `CHECK (STATUS IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'FAILED'))`                                             |
| CHK_ACCOUNT_DELETION_REQUESTS_COMPLETED_AT | CHECK           | `CHECK ((STATUS = 'COMPLETED' AND COMPLETED_AT IS NOT NULL) OR (STATUS <> 'COMPLETED' AND COMPLETED_AT IS NULL))` |

**Additional Indexes**

| Index Name                           | Definition       | Purpose                                          |
|--------------------------------------|------------------|--------------------------------------------------|
| IDX_ACCOUNT_DELETION_REQUESTS_STATUS | `INDEX (STATUS)` | Retrieve deletion requests based on their status |

##### **8. ACCOUNT_DELETION_TASKS**

| Column              | Data Type   | Size | Constraint          | Description                                                    |
|---------------------|-------------|------|---------------------|----------------------------------------------------------------|
| ID                  | UUID        | -    | PK                  | Unique deletion task identifier                                |
| DELETION_REQUEST_ID | UUID        | -    | NOT NULL, FK        | Reference to the account deletion request                      |
| SERVICE_NAME        | VARCHAR     | 100  | NOT NULL            | Name of the application component responsible for data cleanup |
| STATUS              | VARCHAR     | 30   | NOT NULL            | PENDING, IN_PROGRESS, COMPLETED, FAILED                        |
| RETRY_COUNT         | INTEGER     | -    | NOT NULL, DEFAULT 0 | Number of cleanup retry attempts                               |
| LAST_ATTEMPT_AT     | TIMESTAMPTZ | -    | Nullable            | Timestamp of the last cleanup attempt                          |
| COMPLETED_AT        | TIMESTAMPTZ | -    | Nullable            | Timestamp when the component completed data cleanup            |
| ERROR_MESSAGE       | TEXT        | -    | Nullable            | Details of the last cleanup failure                            |
| CREATED_AT          | TIMESTAMPTZ | -    | NOT NULL            | Record creation timestamp                                      |
| UPDATED_AT          | TIMESTAMPTZ | -    | NOT NULL            | Last updated timestamp                                         |

**Constraints**


| Constraint Name                           | Constraint Type | Definition                                                                                                        |
|-------------------------------------------|-----------------|-------------------------------------------------------------------------------------------------------------------|
| PK_ACCOUNT_DELETION_TASKS                 | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                                                                |
| FK_ACCOUNT_DELETION_TASKS_REQUEST         | FOREIGN KEY     | `FOREIGN KEY (DELETION_REQUEST_ID) REFERENCES account_deletion_requests(ID) ON DELETE CASCADE`                    |
| UK_ACCOUNT_DELETION_TASKS_REQUEST_SERVICE | UNIQUE          | `UNIQUE (DELETION_REQUEST_ID, SERVICE_NAME)`                                                                      |
| CHK_ACCOUNT_DELETION_TASKS_STATUS         | CHECK           | `CHECK (STATUS IN ('PENDING', 'IN_PROGRESS', 'COMPLETED', 'FAILED'))`                                             |
| CHK_ACCOUNT_DELETION_TASKS_RETRY_COUNT    | CHECK           | `CHECK (RETRY_COUNT >= 0)`                                                                                        |
| CHK_ACCOUNT_DELETION_TASKS_COMPLETED_AT   | CHECK           | `CHECK ((STATUS = 'COMPLETED' AND COMPLETED_AT IS NOT NULL) OR (STATUS <> 'COMPLETED' AND COMPLETED_AT IS NULL))` |

**Additional Indexes**

| Index Name                                | Definition                            | Purpose                                                           |
|-------------------------------------------|---------------------------------------|-------------------------------------------------------------------|
| IDX_ACCOUNT_DELETION_TASKS_REQUEST_STATUS | `INDEX (DELETION_REQUEST_ID, STATUS)` | Retrieve cleanup tasks and their statuses for a deletion request  |
| IDX_ACCOUNT_DELETION_TASKS_STATUS         | `INDEX (STATUS)`                      | Identify pending or failed cleanup tasks across deletion requests |


**Views**
{ #views }

View required: **No**. Every API reads one table, or joins USERS with USER_PROFILE / USER_AUTH_IDENTITY by primary key, so a view would add no shared logic.

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                              |
|----------------------------------|------------------------------------|
| **Protocol**                     | REST                               |
| **Method**                       | GET                                |
| **Endpoint**                     | `/internal/identity/api/v1/health` |
| **Authentication**               | No                                 |
| **Authorization**                | No                                 |
| **Caching**                      | No                                 |
| **Audit**                        | No                                 |
| **Synchronous/Asynchronous**     | Synchronous                        |
| **Number of request per second** | 1                                  |
| **Idempotency**                  | Yes                                |
| **Pagination**                   | No                                 |
| **Internal/External**            | Internal                           |
| **Read/Write Heavy**             | NA                                 |
| **Success Http Status Code**     | 200 OK                             |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```


#### User Registration API

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | POST                             |
| **Endpoint**                     | `/identity/api/v1/registrations` |
| **Authentication**               | No                               |
| **Authorization**                | No                               |
| **Caching**                      | No                               |
| **Audit**                        | Yes                              |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | Yes                              |
| **Pagination**                   | NA                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |
| **Success Http Status Code**     | 201 ACCEPTED                     |

=== "Request"

    ```json
    {
      "email": "user@example.com",
      "password": "examplePassword@123"
    }
    ```

=== "Response"

    ```json
    {
      "requestId": "547ac10b-58cc-4372-a567-0e02b2c3d479",
      "message": "Registration initiated. Please verify your email address.",
      "status": "PENDING_VERIFICATION"
    }
    ```



#### Verify Email Using OTP API

| Attribute                        | Value                                  |
|----------------------------------|----------------------------------------|
| **Protocol**                     | REST                                   |
| **Method**                       | POST                                   |
| **Endpoint**                     | `/identity/api/v1/email-verifications` |
| **Authentication**               | No                                     |
| **Authorization**                | No                                     |
| **Caching**                      | No                                     |
| **Audit**                        | Yes                                    |
| **Synchronous/Asynchronous**     | Synchronous                            |
| **Number of request per second** |                                        |
| **Idempotency**                  | No                                     |
| **Pagination**                   | NA                                     |
| **Internal/External**            | External                               |
| **Read/Write Heavy**             | Write Heavy                            |
| **Success Http Status Code**     | 200 OK                                 |

=== "Request"

    ```json
    {
      "email": "user@example.com",
      "otp": "12345"
    }
    ```

=== "Response"

    ```json
    {
      "userId": "547ac10b-58cc-4372-a567-0e02b2c3d479",
      "email": "user@example.com",
      "emailVerified" : true,
      "status": "ACTIVE",
      "tokens": {
        "accessToken": "<access-token>",
        "refreshToken": "<refresh-token>",
        "tokenType": "Bearer",
        "expiresIn": 3600
      }
    }
    ```


#### Resend Verification OTP API

| Attribute                        | Value                                         |
|----------------------------------|-----------------------------------------------|
| **Protocol**                     | REST                                          |
| **Method**                       | POST                                          |
| **Endpoint**                     | `/identity/api/v1/email-verifications/resend` |
| **Authentication**               | No                                            |
| **Authorization**                | No                                            |
| **Caching**                      | No                                            |
| **Audit**                        | Yes                                           |
| **Synchronous/Asynchronous**     | Synchronous                                   |
| **Number of request per second** |                                               |
| **Idempotency**                  | No                                            |
| **Pagination**                   | NA                                            |
| **Internal/External**            | External                                      |
| **Read/Write Heavy**             | Write Heavy                                   |
| **Success Http Status Code**     | 204 NO_CONTENT                                |

=== "Request"

    ```json
    {
      "email": "<email_address>"
    }
    ```

=== "Response"

    NA


#### User Login API

| Attribute                        | Value                    |
|----------------------------------|--------------------------|
| **Protocol**                     | REST                     |
| **Method**                       | POST                     |
| **Endpoint**                     | `/identity/api/v1/login` |
| **Authentication**               | No                       |
| **Authorization**                | No                       |
| **Caching**                      | No                       |
| **Audit**                        | Yes                      |
| **Synchronous/Asynchronous**     | Synchronous              |
| **Number of request per second** |                          |
| **Idempotency**                  | No                       |
| **Pagination**                   | NA                       |
| **Internal/External**            | External                 |
| **Read/Write Heavy**             | Write Heavy              |
| **Success Http Status Code**     | 200 OK                   |

=== "Request"

    ```json
    {
      "authenticationMethod": "PASSWORD/EMAIL_OTP",
      "email": "user@example.com",
      "password": "SecurePassword@123" // optional if using EMAIL_OTP
    }
    ```

=== "Response"

    None


- Response — Password login successful (200 OK)

```json
{
  "authenticationStatus": "AUTHENTICATED",
  "tokens": {
    "accessToken": "<access-token>",
    "refreshToken": "<refresh-token>",
    "tokenType": "Bearer",
    "expiresIn": 3600
  }
}
```

- Response — OTP challenge initiated (200 OK)

```json
{
  "authenticationStatus": "OTP_VERIFICATION_REQUIRED",
  "challengeId": "<challenge-session>",
  "challengeType": "EMAIL_OTP",
  "message": "OTP sent to your registered email address."
}
```


#### User Login Confirmation API

| Attribute                        | Value                                 |
|----------------------------------|---------------------------------------|
| **Protocol**                     | REST                                  |
| **Method**                       | POST                                  |
| **Endpoint**                     | `/identity/api/v1/login/confirmation` |
| **Authentication**               | No                                    |
| **Authorization**                | No                                    |
| **Caching**                      | No                                    |
| **Audit**                        | Yes                                   |
| **Synchronous/Asynchronous**     | Synchronous                           |
| **Number of request per second** |                                       |
| **Idempotency**                  | No                                    |
| **Pagination**                   | NA                                    |
| **Internal/External**            | External                              |
| **Read/Write Heavy**             | Write Heavy                           |
| **Success Http Status Code**     | 200 OK                                |

=== "Request"

    ```json
    {
      "challengeId": "<challenge-session>",
      "challengeType": "EMAIL_OTP",
      "email": "user@example.com",
      "otp": "123456"
    }
    ```

=== "Response"

    ```json
    {
      "authenticationStatus": "AUTHENTICATED",
      "tokens": {
        "accessToken": "<access-token>",
        "refreshToken": "<refresh-token>",
        "tokenType": "Bearer",
        "expiresIn": 3600
      }
    }
    ```


#### Refresh Access Token API

| Attribute                        | Value                       |
|----------------------------------|-----------------------------|
| **Protocol**                     | REST                        |
| **Method**                       | POST                        |
| **Endpoint**                     | `/iam/api/v1/token/refresh` |
| **Authentication**               | No                          |
| **Authorization**                | No                          |
| **Caching**                      | No                          |
| **Audit**                        | No                          |
| **Synchronous/Asynchronous**     | Synchronous                 |
| **Number of request per second** |                             |
| **Idempotency**                  | No                          |
| **Pagination**                   | NA                          |
| **Internal/External**            | External                    |
| **Read/Write Heavy**             | Write Heavy                 |
| **Success Http Status Code**     | 200 OK                      |

=== "Request"

    NA
    ```json
    {
      "refreshToken": "<refresh-token>"
    }
    ```

=== "Response"

    ```json
    {
      "accessToken": "<new-access-token>",
      "refreshToken": "<new-refresh-token>",
      "tokenType": "Bearer",
      "expiresIn": 3600
    }
    ```


!!! note

    The endpoint is not exposed in identity component, it's an endpoint exposed in gateway component to redirect the request to IAM provider for token refresh. The identity component will not handle the refresh token directly.

#### User Logout API

| Attribute                        | Value                     |
|----------------------------------|---------------------------|
| **Protocol**                     | REST                      |
| **Method**                       | POST                      |
| **Endpoint**                     | `/identity/api/v1/logout` |
| **Authentication**               | Yes                       |
| **Authorization**                | No                        |
| **Caching**                      | No                        |
| **Audit**                        | Yes                       |
| **Synchronous/Asynchronous**     | Synchronous               |
| **Number of request per second** |                           |
| **Idempotency**                  | Yes                       |
| **Pagination**                   | NA                        |
| **Internal/External**            | External                  |
| **Read/Write Heavy**             | Write Heavy               |
| **Success Http Status Code**     | 200 OK                    |

=== "Request"

    ```json
    {
      "scope" : "CURRENT_SESSION/ALL_SESSIONS"
    }
    ```

=== "Response"

    ```json
    {
      "message": "User logged out successfully."
    }
    ```


#### Update Profile Details API

| Attribute                        | Value                      |
|----------------------------------|----------------------------|
| **Protocol**                     | REST                       |
| **Method**                       | PUT                        |
| **Endpoint**                     | `/identity/api/v1/profile` |
| **Authentication**               | Yes                        |
| **Authorization**                | No                         |
| **Caching**                      | No                         |
| **Audit**                        | Yes                        |
| **Synchronous/Asynchronous**     | Synchronous                |
| **Number of request per second** |                            |
| **Idempotency**                  | Yes                        |
| **Pagination**                   | NA                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Write Heavy                |
| **Success Http Status Code**     | 200 OK                     |

=== "Request"

    ```json
    {
      "firstName": "John",
      "lastName": "Doe",
      "displayName": "John Doe",
      "profilePicture": "https://example.com/profile.jpg",
      "preferredLanguage": "en"
    }
    ```

=== "Response"

    ```json
    {
      "userId": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
      "email": "user@example.com",
      "firstName": "John",
      "lastName": "Doe",
      "displayName": "John Doe",
      "profilePicture": "https://example.com/profile.jpg",
      "preferredLanguage": "en",
      "createdAt": "2026-12-12T09:30:00Z",
      "updatedAt": "2026-12-12T09:30:00Z"
    }
    ```


#### Read Profile Details API

| Attribute                        | Value                      |
|----------------------------------|----------------------------|
| **Protocol**                     | REST                       |
| **Method**                       | GET                        |
| **Endpoint**                     | `/identity/api/v1/profile` |
| **Authentication**               | Yes                        |
| **Authorization**                | No                         |
| **Caching**                      | No                         |
| **Audit**                        | No                         |
| **Synchronous/Asynchronous**     | Synchronous                |
| **Number of request per second** |                            |
| **Idempotency**                  | Yes                        |
| **Pagination**                   | NA                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Write Heavy                |
| **Success Http Status Code**     | 200 OK                     |

=== "Request"

    NA

=== "Response"

    ```json
    {
      "userId": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
      "email": "user@example.com",
      "firstName": "John",
      "lastName": "Doe",
      "displayName": "John Doe",
      "profilePicture": "https://example.com/profile.jpg",
      "preferredLanguage": "en",
      "createdAt": "2026-12-12T09:30:00Z",
      "updatedAt": "2026-12-12T09:30:00Z"
    }
    ```


#### List Active Sessions API

| Attribute                        | Value                       |
|----------------------------------|-----------------------------|
| **Protocol**                     | REST                        |
| **Method**                       | GET                         |
| **Endpoint**                     | `/identity/api/v1/sessions` |
| **Authentication**               | Yes                         |
| **Authorization**                | No                          |
| **Caching**                      | No                          |
| **Audit**                        | Yes                         |
| **Synchronous/Asynchronous**     | Synchronous                 |
| **Number of request per second** |                             |
| **Idempotency**                  | Yes                         |
| **Pagination**                   | NA                          |
| **Internal/External**            | External                    |
| **Read/Write Heavy**             | Read Heavy                  |
| **Success Http Status Code**     | 200 OK                      |

=== "Request"

    NA

=== "Response"

    ```json
    {
      "sessions": [
        {
          "sessionId": "device-123",
          "deviceName": "MacBook Pro",
          "platform": "macOS",
          "browser": "Chrome",
          "lastActiveAt": "2026-12-12T09:30:00Z",
          "isCurrentSession": true
        }
      ]
    }
    ```


#### Revoke Active Session API

| Attribute                        | Value                                   |
|----------------------------------|-----------------------------------------|
| **Protocol**                     | REST                                    |
| **Method**                       | DELETE                                  |
| **Endpoint**                     | `/identity/api/v1/sessions/{sessionId}` |
| **Authentication**               | Yes                                     |
| **Authorization**                | No                                      |
| **Caching**                      | No                                      |
| **Audit**                        | Yes                                     |
| **Synchronous/Asynchronous**     | Synchronous                             |
| **Number of request per second** |                                         |
| **Idempotency**                  | Yes                                     |
| **Pagination**                   | NA                                      |
| **Internal/External**            | External                                |
| **Read/Write Heavy**             | Read Heavy                              |
| **Success Http Status Code**     | 204 NO_CONTENT                          |

=== "Request"

    NA

=== "Response"

    NA


#### Revoke all Sessions API

| Attribute                        | Value                       |
|----------------------------------|-----------------------------|
| **Protocol**                     | REST                        |
| **Method**                       | DELETE                      |
| **Endpoint**                     | `/identity/api/v1/sessions` |
| **Authentication**               | Yes                         |
| **Authorization**                | No                          |
| **Caching**                      | No                          |
| **Audit**                        | Yes                         |
| **Synchronous/Asynchronous**     | Synchronous                 |
| **Number of request per second** |                             |
| **Idempotency**                  | Yes                         |
| **Pagination**                   | NA                          |
| **Internal/External**            | External                    |
| **Read/Write Heavy**             | Read Heavy                  |
| **Success Http Status Code**     | 204 NO_CONTENT              |

=== "Request"

    NA

=== "Response"

    NA


#### Delete User Account API

| Attribute                        | Value                      |
|----------------------------------|----------------------------|
| **Protocol**                     | REST                       |
| **Method**                       | DELETE                     |
| **Endpoint**                     | `/identity/api/v1/account` |
| **Authentication**               | Yes                        |
| **Authorization**                | No                         |
| **Caching**                      | No                         |
| **Audit**                        | Yes                        |
| **Synchronous/Asynchronous**     | ASynchronous               |
| **Number of request per second** |                            |
| **Idempotency**                  | Yes                        |
| **Pagination**                   | NA                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Write Heavy                |
| **Success Http Status Code**     | 200 OK                     |

=== "Request"

    NA

=== "Response"

    ```json
    {
      "requestId": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
      "status": "DELETION_INITIATED",
      "message": "Account deletion request accepted."
    }
    ```


### Topic Specifications

#### Email Notification Result Topic

| Attribute               | Value                                              |
|-------------------------|----------------------------------------------------|
| **Topic Name**          | `paia.sent-email-notification.<env>.topic`         |
| **Publisher Component** | Identity Component                                 |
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
        "eventType": "USER_PARTIALLY_REGISTERED_RESPONSE",
        "source": "notification-service",
        "timestamp": "2026-12-13T10:30:00Z",
        "expiryTimestamp": null,
        "data": {
          "status": "SUCCESS"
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

#### Expired OTP cleanup

| Attribute                     | Value                                      |
|-------------------------------|--------------------------------------------|
| **Job Name**                  | Delete expired otp records                 |
| **Purpose**                   | Delete expired OTP records from the system |
| **Interval / Schedule**       | Daily                                      |
| **Timezone**                  | UTC (unless explicitly required otherwise) |
| **Leader election required**  | Yes                                        |
| **Execution Mode**            | Single instance                            |
| **Distributed Lock Required** | Yes                                        |
| **Execution Timeout**         | 60 second                                  |
| **Retry Policy**              | NA                                         |
| **Failure Handling**          | Log and Skip                               |
| **Idempotency**               | Yes                                        |
| **Batch Size**                | NA                                         |
| **Concurrency**               | Yes                                        |
| **Monitoring and Alerting**   | NA                                         |
| **Audit**                     | No                                         |

#### Old outbox cleanup

| Attribute                     | Value                                          |
|-------------------------------|------------------------------------------------|
| **Job Name**                  | Delete unwanted outbox entries                 |
| **Purpose**                   | Delete unwanted outbox entries from the system |
| **Interval / Schedule**       | Daily                                          |
| **Timezone**                  | UTC (unless explicitly required otherwise)     |
| **Leader election required**  | Yes                                            |
| **Execution Mode**            | Single instance                                |
| **Distributed Lock Required** | Yes                                            |
| **Execution Timeout**         | 60 second                                      |
| **Retry Policy**              | NA                                             |
| **Failure Handling**          | Log and Skip                                   |
| **Idempotency**               | Yes                                            |
| **Batch Size**                | NA                                             |
| **Concurrency**               | Yes                                            |
| **Monitoring and Alerting**   | NA                                             |
| **Audit**                     | No                                             |

#### Incomplete registration cleanup

| Attribute                     | Value                                                                             |
|-------------------------------|-----------------------------------------------------------------------------------|
| **Job Name**                  | Incomplete Registration cleanup                                                   |
| **Purpose**                   | Cleanup incomplete registrations that remain unverified beyond the allowed period |
| **Interval / Schedule**       | 15 minute                                                                         |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                        |
| **Leader election required**  | Yes                                                                               |
| **Execution Mode**            | Single instance                                                                   |
| **Distributed Lock Required** | Yes                                                                               |
| **Execution Timeout**         | 60 second                                                                         |
| **Retry Policy**              | NA                                                                                |
| **Failure Handling**          | Log and Skip                                                                      |
| **Idempotency**               | Yes                                                                               |
| **Batch Size**                | 10                                                                                |
| **Concurrency**               | Yes                                                                               |
| **Monitoring and Alerting**   | NA                                                                                |
| **Audit**                     | Yes                                                                               |

#### Account deletion retry

| Attribute                     | Value                                       |
|-------------------------------|---------------------------------------------|
| **Job Name**                  | Account deletion retry                      |
| **Purpose**                   | Retry incomplete account deletion workflows |
| **Interval / Schedule**       | 1 hour                                      |
| **Timezone**                  | UTC (unless explicitly required otherwise)  |
| **Leader election required**  | Yes                                         |
| **Execution Mode**            | Single instance                             |
| **Distributed Lock Required** | Yes                                         |
| **Execution Timeout**         | 60 second                                   |
| **Retry Policy**              | NA                                          |
| **Failure Handling**          | Log and Skip                                |
| **Idempotency**               | Yes                                         |
| **Batch Size**                | 100                                         |
| **Concurrency**               | Yes                                         |
| **Monitoring and Alerting**   | NA                                          |
| **Audit**                     | Yes                                         |

#### Outbox failed event retry

| Attribute                     | Value                                                                          |
|-------------------------------|--------------------------------------------------------------------------------|
| **Job Name**                  | Outbox failed event retry                                                      |
| **Purpose**                   | Retry publishing pending outbox events or events that failed during publishing |
| **Interval / Schedule**       | 1 minute                                                                       |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                     |
| **Leader election required**  | Yes                                                                            |
| **Execution Mode**            | Single instance (Kafka publish will distribute the load)                       |
| **Distributed Lock Required** | Yes                                                                            |
| **Execution Timeout**         | 60 second                                                                      |
| **Retry Policy**              | NA                                                                             |
| **Failure Handling**          | Log and Skip                                                                   |
| **Idempotency**               | Yes                                                                            |
| **Batch Size**                | 100                                                                            |
| **Concurrency**               | Yes                                                                            |
| **Monitoring and Alerting**   | NA                                                                             |
| **Audit**                     | No                                                                             |

### Sequence Diagrams

#### User Registration and Email Verification

```mermaid

sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Identity as Identity Service
    participant DB as PostgreSQL
    participant Broker as Message Broker
    participant Notification as Notification Service
    participant IAM as Identity And Access Management

    User->>Client: Submit registration details
    Client->>Identity: POST /registrations
    Identity->>IAM: Create unconfirmed user
    IAM-->>Identity: User created

    Identity->>DB: Transaction: create user, OTP and outbox event
    DB-->>Identity: Commit successful
    Identity-->>Client: 202 Accepted
    Client-->>User: Show OTP verification screen

    Note over Identity,DB: Internal Outbox Publisher periodically polls pending events
    Identity->>DB: Fetch pending OTP outbox events
    DB-->>Identity: OTP Registration notification event
    Identity->>Broker: Publish OTP registration event
    Identity->>DB: Mark event as published
    Broker->>Notification: Deliver event
    Notification->>User: Send registration OTP email

    alt User requests OTP resend
        User->>Client: Click Resend OTP
        Client->>Identity: POST /email-verifications/resend
        Identity->>DB: Check registration status and resend limits
        DB-->>Identity: Registration pending

        Identity->>Identity: Generate new OTP and hash
        Identity->>DB: Transaction: invalidate old OTP, save new OTP and outbox event
        DB-->>Identity: Commit successful
        Identity-->>Client: 202 Accepted
        Client-->>User: Show resend confirmation

        Note over Identity,DB: Internal Outbox Publisher periodically polls pending events
        Identity->>DB: Fetch pending OTP outbox events
        DB-->>Identity: OTP Resend notification event
        Identity->>Broker: Publish resend event
        Identity->>DB: Mark event as published
        Broker->>Notification: Deliver event
        Notification->>User: Send new OTP email
    end

    User->>Client: Submit OTP
    Client->>Identity: POST /email-verifications
    Identity->>DB: Validate OTP, expiry and attempts

    alt OTP is VALID
        DB-->>Identity: OTP valid

        Identity->>IAM: Confirm user
        IAM-->>Identity: User confirmed
        Identity->>DB: Mark OTP verified, user active and email verified
        Identity->>IAM: Authenticate user
        IAM-->>Identity: Return tokens
        Identity->>Client: Return user details and tokens
        Client-->>User: Navigate to home
    else OTP is INVALID
        Identity->>Client: Verification failure message
        Client-->>User: Show error message
    end
```

##### 1. Initial Registration Flow

1. User opens the registration page.
2. User enters their email and password and clicks the **Register** button.
3. Web Application sends a `POST /registrations` request to the Identity Component.
4. Identity Component validates the registration details.
5. Identity Component checks whether the email is already registered.
6. Identity Component calls the IAM Provider to create the user in an unconfirmed state.
7. IAM Provider creates the user and returns the user details.
8. Identity Component starts a database transaction in PostgreSQL:
  - Creates the internal user record with `PENDING_VERIFICATION` status.
  - Generates an OTP, stores its hash and expiry details.
  - Creates an outbox event for the registration OTP notification.
9. Identity Component commits the transaction.
10. Identity Component returns `202 Accepted` to the Web Application.
11. Web Application displays the OTP verification screen to the user.

##### 2. Registration OTP Notification Flow

1. The internal Outbox Publisher, running within the Identity Component, periodically polls PostgreSQL for pending OTP outbox events.
2. Identity Component retrieves the pending registration OTP notification event.
3. Identity Component publishes the event to the Message Broker.
4. After successful broker acknowledgement, Identity Component marks the outbox event as published.
5. Notification Component consumes the event from the Message Broker.
6. Notification Component sends the registration OTP email to the user.

##### 3. OTP Resend Flow

1. User clicks the **Resend OTP** button on the OTP verification screen.
2. Web Application sends a `POST /email-verifications/resend` request to the Identity Component.
3. Identity Component checks whether the registration is still in `PENDING_VERIFICATION` status.
4. Identity Component validates the OTP resend cooldown and rate limits.
5. Identity Component generates a new OTP and its hash.
6. Identity Component starts a database transaction in PostgreSQL:
  - Invalidates the previously generated pending OTP.
  - Stores the new OTP hash, expiry and attempt count.
  - Creates a new outbox event for the OTP resend notification.
7. Identity Component commits the transaction.
8. Identity Component returns `202 Accepted` to the Web Application.
9. Web Application displays a resend confirmation message.
10. The internal Outbox Publisher periodically polls PostgreSQL for pending OTP outbox events.
11. Identity Component retrieves the OTP resend notification event.
12. Identity Component publishes the event to the Message Broker.
13. After successful broker acknowledgement, Identity Component marks the outbox event as published.
14. Notification Component consumes the event.
15. Notification Component sends the new OTP email to the user.

##### 4. OTP Verification Flow

1. User enters the OTP received through email.
2. Web Application sends a `POST /email-verifications` request containing the email and OTP to the Identity Component.
3. Identity Component validates the OTP against the stored hash and checks its expiry and attempt count.

###### 4.1 Valid OTP

4. Identity Component confirms that the OTP is valid.
5. Identity Component calls the IAM Provider to confirm the previously created user.
6. IAM Provider confirms the user and returns the confirmation result.
7. Identity Component updates the following records in PostgreSQL:
  - Marks the OTP as `VERIFIED`.
  - Updates the user's account status to `ACTIVE`.
  - Sets the email verification timestamp.
8. Identity Component calls the IAM Provider to authenticate the user.
9. IAM Provider authenticates the user and returns the authentication tokens.
10. Identity Component returns the user details and tokens to the Web Application.
11. Web Application navigates the user to the home page.

###### 4.2 Invalid OTP

4. Identity Component determines that the OTP is invalid or expired.
5. Identity Component returns a verification failure response to the Web Application.
6. Web Application displays an appropriate error message to the user.

##### 5. Important Considerations

- Only one pending OTP should be valid for a registration at any given time.
- Resending an OTP must invalidate the previously generated OTP.
- OTP expiry, maximum verification attempts, resend cooldown and rate limits must be enforced.
- OTP values must never be stored in plain text or included in application logs.
- Outbox events should be marked as published only after successful broker acknowledgement.
- Notification Component should handle duplicate events idempotently because the Outbox Publisher may publish an event more than once.
- Failed message publishing and email delivery should be handled through retries and a Dead Letter Queue (DLQ).
- IAM Provider and PostgreSQL do not participate in a single ACID transaction. The registration workflow must account for partial failures, such as IAM user creation succeeding while the local database transaction fails.

##### 6. IAM Provider Responsibility

In this architecture, IAM Provider is an external identity and authorization provider responsible for:

- User credential management.
- User authentication.
- User confirmation and account status management.
- Authentication challenge handling, where applicable.
- Access token, ID token and refresh token issuance.
- Token refresh and revocation.

#### User Login

```mermaid

sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Identity as Identity Service
    participant DB as PostgreSQL
    participant Broker as Message Broker
    participant Notification as Notification Service
    participant IAM as Identity and Access Management

    User->>Client: Enter email and select login method
    Client->>Identity: POST /login

    alt PASSWORD authentication
        Identity->>Identity: Validate request
        Identity->>IAM: Authenticate using email and password
        IAM->>IAM: Validate credentials

        alt Credentials valid
            IAM-->>Identity: Authentication successful + tokens
            Identity->>Identity: Map IAM user ID to internal user UUID
            Identity-->>Client: Return user details and tokens
            Client-->>User: Navigate to home
        else Credentials invalid
            IAM-->>Identity: Authentication failure
            Identity-->>Client: Return authentication error
            Client-->>User: Display error
        end

    else EMAIL_OTP authentication
        Identity->>Identity: Validate request and user eligibility
        Identity->>Identity: Generate OTP
        Identity->>DB: Transaction: store OTP hash and outbox event
        DB-->>Identity: Commit successful
        Identity-->>Client: 202 Accepted
        Client-->>User: Display OTP verification screen

        Note over Identity,DB: Internal Outbox Publisher periodically polls pending events
        Identity->>DB: Fetch pending OTP outbox events
        DB-->>Identity: Login OTP notification event
        Identity->>Broker: Publish OTP event
        Identity->>DB: Mark event as published
        Broker->>Notification: Deliver event
        Notification->>User: Send login OTP email

        User->>Client: Submit OTP
        Client->>Identity: POST /login/confirmation
        Identity->>DB: Validate OTP, expiry and attempts

        alt OTP valid
            DB-->>Identity: OTP valid
            Identity->>DB: Mark OTP as verified
            DB-->>Identity: Update successful
            Identity->>IAM: Authenticate user using supported OTP authentication mechanism
            IAM-->>Identity: Authentication successful + tokens
            Identity->>Identity: Map IAM user ID to internal user UUID
            Identity-->>Client: Return user details and tokens
            Client-->>User: Navigate to home
        else OTP invalid or expired
            DB-->>Identity: OTP invalid or expired
            Identity-->>Client: Return authentication failure
            Client-->>User: Display error
        end
    end
```

##### 1. Password-based login
1. User opens the login page.
2. User enters email and password and selects the Password login method.
3. Web Application sends POST /login with authenticationMethod = PASSWORD, email and password.
4. Identity Component validates the request.
5. Identity Component forwards the authentication request to the IAM Provider.
6. IAM Provider validates the credentials.
7. If credentials are valid, IAM Provider authenticates the user and generates authentication tokens.
8. IAM Provider returns the tokens to the Identity Component.
9. Identity Component maps the IAM user identifier to the internal user UUID.
10. Identity Component returns user details and tokens to the Web Application.
11. Web Application securely stores the tokens and navigates the user to the home page.
12. If credentials are invalid, Identity Component returns an authentication failure response.
    
##### 2. Email OTP-based login
1. User selects the Email OTP login method and enters their email.
2. Web Application sends POST /login with authenticationMethod = EMAIL_OTP and email.
3. Identity Component validates the request and checks the user's eligibility to log in.
4. Identity Component generates a secure OTP.
5. Identity Component starts a PostgreSQL transaction:
  - Stores the OTP hash, expiry and attempt count.
  - Creates an outbox event for the login OTP notification.
6. Identity Component commits the transaction.
7. Identity Component returns 202 Accepted to the Web Application.
8. Web Application displays the OTP verification screen.
9. The internal Outbox Publisher publishes the OTP notification event to the Message Broker.
10. Notification Component consumes the event and sends the OTP email.
11. User enters the OTP.
12. Web Application sends POST /login/confirmation with email and OTP.
13. Identity Component validates the OTP, expiry and attempt count.
14. If valid, Identity Component marks the OTP as verified.
15. Identity Component invokes the IAM authentication mechanism to authenticate the user and obtain tokens.
16. IAM Provider returns authentication tokens.
17. Identity Component maps the IAM user identifier to the internal user UUID.
18. Identity Component returns user details and tokens to the Web Application.
19. Web Application securely stores the tokens and navigates the user to the home page.
20. If the OTP is invalid or expired, Identity Component returns an authentication failure response.

#### User Logout

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Identity as Identity Service
    participant IAM as Identity and Access Management
    participant DB as PostgreSQL

    User->>Client: Click Logout
    Client->>Identity: POST /logout

    alt Logout from current session
        Identity->>IAM: Revoke current session
        IAM-->>Identity: Revocation successful
        Identity->>DB: Delete current device record
        DB-->>Identity: Deletion successful
    else Logout from all sessions
        Identity->>IAM: Revoke all user sessions
        IAM-->>Identity: Revocation successful
        Identity->>DB: Delete all device records for user
        DB-->>Identity: Deletion successful
    end

    Identity-->>Client: Logout successful
    Client->>Client: Clear locally stored tokens
    Client-->>User: Redirect to login page
```

##### **1. Logout from Current Session**

1. User clicks the **Logout** button in the Web Application.
2. Web Application sends a `POST /identity/api/v1/logout` request with `scope = CURRENT_SESSION` to the Identity Component.
3. Identity Component validates the access token and identifies the authenticated user.
4. Identity Component requests the IAM Provider to revoke the current session.
5. IAM Provider revokes the current session and returns the result.
6. Identity Component deletes the corresponding device record from PostgreSQL, if one exists.
7. Identity Component returns a successful response to the Web Application.
8. Web Application clears the locally stored access and refresh tokens.
9. Web Application redirects the user to the login page.

##### **2. Logout from All Sessions**

1. User selects **Logout from all devices** in the Web Application.
2. Web Application sends a `POST /identity/api/v1/logout` request with `scope = ALL_SESSIONS` to the Identity Component.
3. Identity Component validates the access token and identifies the authenticated user.
4. Identity Component requests the IAM Provider to revoke all active sessions belonging to the authenticated user.
5. IAM Provider revokes all active sessions and returns the result.
6. Identity Component deletes all corresponding device records for the user from PostgreSQL, if maintained.
7. Identity Component returns a successful response to the Web Application.
8. Web Application clears the locally stored access and refresh tokens.
9. Web Application redirects the user to the login page.

##### **Important considerations**

- IAM Provider owns session and token revocation.
- Identity Component must not independently revoke IAM tokens.
- The authenticated user's identity must be derived from the validated access token.
- Device records are metadata, not the source of truth for active sessions.
- Delete device records only after successful IAM revocation.
- If local device-record deletion fails after successful revocation, handle it through retry or reconciliation.
- Already-issued access tokens might remain valid until expiry, depending on the IAM provider's revocation and token-validation mechanisms.

#### Token Refresh Flow

```mermaid

sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Gateway as API Gateway
    participant IAM as Identity and Access Management

    Client->>Client: Detect access token expiry
    Client->>Gateway: POST /token/refresh (refresh_token grant)
    Gateway->>IAM: Forward token refresh request
    IAM->>IAM: Validate refresh token

    alt Refresh token is valid
        IAM->>IAM: Generate new access token
        IAM->>IAM: Rotate refresh token (if enabled)
        IAM-->>Gateway: Return new access token and refresh token
        Gateway-->>Client: Return new tokens
        Client->>Client: Update stored tokens
        Client-->>User: Continue application session
    else Refresh token is invalid or expired
        IAM-->>Gateway: Return authentication error
        Gateway-->>Client: Return authentication error
        Client->>Client: Clear stored tokens
        Client-->>User: Redirect to login page
    end
```

1. Web Application detects that the access token has expired or is about to expire.

2. Web Application sends a token refresh request to the API Gateway using the refresh token.

3. API Gateway forwards the request to the IAM token endpoint.

4. IAM validates the refresh token.

5. If the refresh token is valid:
  - IAM generates a new access token.
  - IAM generates a new refresh token if refresh token rotation is enabled.
  - IAM returns the new tokens to API Gateway.
  - API Gateway forwards the response to Web Application.
  - Web Application securely updates the stored tokens.
  - The user continues the existing application session.

6. If the refresh token is invalid or expired:
  - IAM returns an authentication error.
  - API Gateway forwards the error to Web Application.
  - Web Application clears the stored tokens.
  - User is redirected to the login page.

7. Identity Component is not involved in the token refresh flow.


#### Delete User Account Flow

```mermaid

sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Identity as Identity Service
    participant DB as PostgreSQL
    participant Broker as Message Broker
    participant Services as Other Application Services
    participant IAM as Identity and Access Management

    User->>Client: Select Delete Account
    Client->>Identity: DELETE /account
    Identity->>Identity: Validate request and access token

    Identity->>DB: Transaction: mark DELETION_PENDING and create deletion request and outbox event
    DB-->>Identity: Commit successful
    Identity-->>Client: 202 Accepted
    Client-->>User: Deletion initiated

    Note over Identity,DB: Internal Outbox Publisher polls pending events
    Identity->>Broker: Publish ACCOUNT_DELETION_REQUESTED
    Broker-->>Identity: Publish acknowledged

    par Cleanup application data
        Broker->>Services: Deliver account deletion event
        Services->>Services: Delete or anonymize user data
        Services->>Broker: Publish USER_DATA_DELETION_COMPLETED
    and Revoke active sessions
        Identity->>IAM: Revoke all user sessions
        IAM-->>Identity: Sessions revoked
    end

    Broker->>Identity: Deliver cleanup completion events
    Identity->>DB: Update service cleanup statuses

    Note over Identity,DB: Retry failed or pending service cleanups

    Identity->>DB: Check whether all required services completed cleanup
    DB-->>Identity: All services completed

    Identity->>IAM: Delete IAM user
    IAM-->>Identity: User deleted

    Identity->>DB: Delete or anonymize local user data and mark DELETED
    DB-->>Identity: Deletion completed
```

1. User selects **Delete Account** in the Web Application.

2. Web Application sends `DELETE /identity/api/v1/account` to Identity Component.

3. Identity Component validates the access token and verifies that the account is eligible for deletion.

4. Identity Component starts a database transaction:
  - Changes the account status to `DELETION_PENDING`.
  - Creates an account deletion request with a unique `deletionRequestId`.
  - Creates an `ACCOUNT_DELETION_REQUESTED` event in the outbox.

5. Identity Component commits the transaction and returns `202 Accepted` to the Web Application.

6. Web Application informs the user that account deletion has been initiated.

7. The internal Outbox Publisher publishes the `ACCOUNT_DELETION_REQUESTED` event to the Message Broker.

8. Each application component that maintains user data consumes the deletion event and:
  - Identifies the user's data using the user ID.
  - Deletes or anonymizes the data it owns.
  - Publishes a `USER_DATA_DELETION_COMPLETED` event after successful cleanup.
  - Handles failures through retries.

9. Identity Component consumes the cleanup completion events and updates the corresponding component cleanup statuses using the `deletionRequestId`.

10. Identity Component periodically checks whether all mandatory component cleanup tasks have completed. Failed or pending tasks are retried.

11. Once all application components confirm successful cleanup, Identity Component requests IAM to revoke all active sessions and delete the user account.

12. IAM deletes the user account and confirms successful deletion.

13. Identity Component deletes or anonymizes the remaining local user data, including profile, authentication identity, OTP and device records.

14. Identity Component marks the account deletion request as `COMPLETED` and the user account as `DELETED`.

15. The deletion workflow is considered complete.

## Important Considerations

- Until deletion is completed, the account remains `DELETION_PENDING` and the user must not be allowed to access the application.
- Failed cleanup operations must remain retryable without repeating already completed operations.
- Each component must handle duplicate deletion events idempotently.
- Each component is responsible for cleaning up only the data it owns.
- Data subject to legal or regulatory retention requirements must be handled according to the applicable retention policy.


## Dependencies

### Application Components

| Attribute              | Description                                                                                                                                                                       |
|------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Notification Component | For sending email notifications to users                                                                                                                                          |
| Audit Component        | Receives an `AUDIT_ACTIVITY_RECORDED` event on [`paia.audit-details.<env>.topic`](../audit-service/readme.md#audit-details-topic) for every API, job and topic marked Audit = Yes |

### Infrastructure Providers

| Attribute                                | Description                              |
|------------------------------------------|------------------------------------------|
| Secret Provider                          | For central secret management            |
| Configuration Provider                   | For central configuration management     |
| SQL Database                             | For storing user and device data         |
| Email Provider                           | For sending email notifications          |
| Identity and Access Management Component | For managing user, permissions and roles |

