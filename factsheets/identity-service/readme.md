# Identity Service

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
    - [Health Check Endpoint API](#health-check-endpoint-api)
    - [User Registration API](#user-registration-api)
    - [Verify Email Using OTP API](#verify-email-using-otp-api)
    - [Resend Verification OTP API](#resend-verification-otp-api)
    - [User Login API](#user-login-api)
    - [User Login Confirmation API](#user-login-confirmation-api)
    - [Refresh Access Token API](#refresh-access-token-api)
    - [User Logout API](#user-logout-api)
    - [Update Profile Details API](#update-profile-details-api)
    - [Read Profile Details API](#read-profile-details-api)
    - [List Active Sessions API](#list-active-sessions-api)
    - [Revoke Active Session API](#revoke-active-session-api)
    - [Revoke all Sessions API](#revoke-all-sessions-api)
    - [Delete User Account API](#delete-user-account-api)
  - [Scheduled Jobs](#scheduled-jobs)
  - [Sequence Diagrams](#sequence-diagrams)
    - [User Registration and Email Verification](#user-registration-and-email-verification)
    - [User Login](#user-login)
    - [User Logout](#user-logout)
    - [Token Refresh Flow](#token-refresh-flow)
    - [Delete User Account Flow](#delete-user-account-flow)
- [Dependencies](#dependencies)
    - [Application Services](#application-services)
    - [Infrastructure Service](#infrastructure-service)

---

## Introduction

- The Identity Service is a critical part responsible for managing user identities, authentication, and authorization within the system.
- It ensures secure access to resources and provides mechanisms for user registration, login, and profile management.

---

## Requirements

### Functional Requirements

| ID | Description                       |
|----|-----------------------------------|
| 01 | Register using email and password |
| 02 | Verify email address with otp     |
| 03 | Login in using email and password |
| 04 | Logout                            |
| 05 | Forgot/Reset Password             |
| 06 | Manege user profile               |
| 07 | Manege active session             |
| 08 | Deactivate/delete account         |
| 09 | Refresh authorization session     |


### Non-Functional Requirements

| ID | Category      | Description                                                                   |
|----|---------------|-------------------------------------------------------------------------------|
| 01 | Security      | Passwords must be hashed and salted as per industry standard algorithms       |
| 02 | Reliability   | Handle Authorization Server failures gracefully.                              |
| 03 | Security      | Access tokens and refresh tokens must be protected from unauthorized access.  |

---

## Responsibility and boundary definition

| Responsibility                  | Identity Service                                  | Identity Service          |
|---------------------------------|---------------------------------------------------|---------------------------|
| User registration orchestration | Yes                                               | Supports account creation |
| User identity mapping           | Yes                                               | Subject Identifier        |
| Password Storage                | No                                                | Yes                       |
| Password verification           | No                                                | Yes                       |
| Authentication                  | No                                                | Yes                       |
| Access-token issuance           | No                                                | Yes                       |
| Refresh-token management        | No                                                | Yes                       |
| User profile                    | Yes                                               | No                        |
| Email for OTP                   | Partially (Will be sent by Notification Service)  | No                        |

---

## Technology and architecture decisions

### Technology Decisions

| SI No | Decision Area            | Decision Taken      |
|-------|--------------------------|---------------------|
| 01    | Backend framework        | Java, Spring Boot   |
| 02    | Database                 | AWS RDS             |
| 03    | Cache                    | Redis               |
| 04    | Secret Management        | AWS Secrets Manager |
| 05    | Configuration Management | AWS App Config      |
| 06    | Identity Provider        | AWS Cognito         |
| 07    | Messaging Service        | AWS SNS             |

### Architecture Decisions

| SI No | Decision Area                     | Decision Taken                             |
|-------|-----------------------------------|--------------------------------------------|
| 01    | Service architecture              | Microservices                              |
| 02    | API communication                 | REST APIs (Synchronous and Asynchronous)   |

### Identity Service Decisions

| SI No | Decision Area                                   | Decision Taken                    |
|-------|-------------------------------------------------|-----------------------------------|
| 01    | Technique to use for email notification publish | Use Transactional Outbox Pattern  |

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

- Based on the characteristics and requirements of the Identity Service, a relational database is recommended for storing user, profile, device and authentication identity data.

- A relational database provides ACID transaction support, strong consistency, structured data management, referential integrity and unique constraints. These capabilities are particularly important for registration, email verification and the Transactional Outbox Pattern.

- It is also suitable for the service's write-oriented workload, where multiple related records may need to be created or updated atomically.

- We can go with Amazon RDS for PostgreSQL for identity service Database.

#### Entity Relationship Diagram

![ER Diagram](./docs/er-diagram.svg)

#### Database Schema

Below are the six tables with recommended sizes, assuming **PostgreSQL**.

Note: `VARCHAR(n)` specifies the maximum number of characters, not fixed storage size. UUID occupies 16 bytes and TIMESTAMP typically occupies 8 bytes.

##### **1. users**

| Column            | Data Type | Size       | Constraint    | Description                                        |
|-------------------|-----------|------------|---------------|----------------------------------------------------|
| id                | UUID      | 16 bytes   | PK            | Unique internal user identifier                    |
| email             | VARCHAR   | 254        | NOT NULL, UK  | User's email address                               |
| account_status    | VARCHAR   | 30         | NOT NULL      | ACTIVE, PENDING_VERIFICATION, DEACTIVATED, DELETED |
| email_verified_at | TIMESTAMP | 8 bytes    | Nullable      | Email verification timestamp                       |
| created_at        | TIMESTAMP | 8 bytes    | NOT NULL      | Record creation timestamp                          |
| updated_at        | TIMESTAMP | 8 bytes    | NOT NULL      | Last updated timestamp                             |

##### **2. user_auth_identity**

| Column              | Data Type | Size      | Constraint   | Description                                 |
|---------------------|-----------|-----------|--------------|---------------------------------------------|
| id                  | UUID      | 16 bytes  | PK           | Unique authentication identity identifier   |
| user_id             | UUID      | 16 bytes  | FK, NOT NULL | Reference to users.id                       |
| provider            | VARCHAR   | 50        | NOT NULL     | LOCAL, GOOGLE, MICROSOFT, etc.              |
| provider_subject_id | VARCHAR   | 255       | NOT NULL     | Provider-specific user identifier           |
| created_at          | TIMESTAMP | 8 bytes   | NOT NULL     | Record creation timestamp                   |
| updated_at          | TIMESTAMP | 8 bytes   | NOT NULL     | Last updated timestamp                      |

**Unique constraint:** `(provider, provider_subject_id)`

##### **3. otp**

| Column          | Data Type  | Size     | Constraint          | Description                             |
|-----------------|------------|----------|---------------------|-----------------------------------------|
| id              | UUID       | 16 bytes | PK                  | Unique OTP challenge identifier         |
| user_id         | UUID       | 16 bytes | FK, NOT NULL        | Reference to users.id                   |
| purpose         | VARCHAR    | 50       | NOT NULL            | EMAIL_VERIFICATION, PASSWORD_RESET      |
| otp_hash        | VARCHAR    | 255      | NOT NULL            | Securely hashed OTP                     |
| otp_expiry      | TIMESTAMP  | 8 bytes  | NOT NULL            | OTP expiration timestamp                |
| attempt_count   | INTEGER    | 4 bytes  | NOT NULL, DEFAULT 0 | Failed verification attempts            |
| status          | VARCHAR    | 20       | NOT NULL            | PENDING, VERIFIED, EXPIRED, INVALIDATED |
| verified_at     | TIMESTAMP  | 8 bytes  | Nullable            | OTP verification timestamp              |
| created_at      | TIMESTAMP  | 8 bytes  | NOT NULL            | Record creation timestamp               |
| updated_at      | TIMESTAMP  | 8 bytes  | NOT NULL            | Last updated timestamp                  |

##### **4. user_profile**

| Column              | Data Type | Size       | Constraint   | Description                         |
|---------------------|-----------|------------|--------------|-------------------------------------|
| user_id             | UUID      | 16 bytes   | PK, FK       | Reference to users.id               |
| first_name          | VARCHAR   | 100        | Nullable     | User's first name                   |
| last_name           | VARCHAR   | 100        | Nullable     | User's last name                    |
| display_name        | VARCHAR   | 150        | Nullable     | User's display name                 |
| profile_picture     | VARCHAR   | 2048       | Nullable     | Profile picture URL                 |
| preferred_language  | VARCHAR   | 20         | Nullable     | Preferred language (e.g. en, en-US) |
| created_at          | TIMESTAMP | 8 bytes    | NOT NULL     | Record creation timestamp           |
| updated_at          | TIMESTAMP | 8 bytes    | NOT NULL     | Last updated timestamp              |

##### **5. device**

| Column      | Data Type  | Size           | Constraint    | Description                   |
|-------------|------------|----------------|---------------|-------------------------------|
| id          | UUID       | 16 bytes       | PK            | Unique device identifier      |
| user_id     | UUID       | 16 bytes       | FK, NOT NULL  | Reference to users.id         |
| name        | VARCHAR    | 150            | Nullable      | Device name                   |
| type        | VARCHAR    | 30             | Nullable      | MOBILE, DESKTOP, TABLET       |
| platform    | VARCHAR    | 50             | Nullable      | Android, iOS, Windows, macOS  |
| browser     | VARCHAR    | 100            | Nullable      | Browser information           |
| ip          | INET       | 4 or 16 bytes  | Nullable      | IPv4 or IPv6 address          |
| last_seen   | TIMESTAMP  | 8 bytes        | Nullable      | Last activity timestamp       |
| created_at  | TIMESTAMP  | 8 bytes        | NOT NULL      | Record creation timestamp     |
| updated_at  | TIMESTAMP  | 8 bytes        | NOT NULL      | Last updated timestamp        |

##### **6. outbox_events**

| Column        | Data Type  | Size       | Constraint          | Description                         |
|---------------|------------|------------|---------------------|-------------------------------------|
| id            | UUID       | 16 bytes   | PK                  | Unique event identifier             |
| event_type    | VARCHAR    | 100        | NOT NULL            | Event type                          |
| payload       | JSONB      | Variable   | NOT NULL            | Notification event payload          |
| retry_count   | INTEGER    | 4 bytes    | NOT NULL, DEFAULT 0 | Number of publishing attempts       |
| status        | VARCHAR    | 20         | NOT NULL            | PENDING, SKIPPED, PUBLISHED, FAILED |
| published_at  | TIMESTAMP  | 8 bytes    | Nullable            | Successful publishing timestamp     |
| created_at    | TIMESTAMP  | 8 bytes    | NOT NULL            | Record creation timestamp           |
| updated_at    | TIMESTAMP  | 8 bytes    | NOT NULL            | Last updated timestamp              |

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                               | 
|----------------------------------|-------------------------------------|
| **Method**                       | GET                                 |  
| **Endpoint**                     | `/internal/identity/api/v1/health`  |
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

**Request Payload**: None

**Response Payload**:

```json
{
  "status": "UP"
}
```

#### User Registration API

| Attribute                        | Value                            | 
|----------------------------------|----------------------------------|
| **Protocol**                     | HTTP                             |  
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

**Request Payload**:

```json
{
  "email": "user@example.com",
  "password": "examplePassword@123"
}
```

**Response Payload**: 

```json
{
  "requestId": "547ac10b-58cc-4372-a567-0e02b2c3d479",
  "message": "Registration initiated. Please verify your email address.",
  "status": "PENDING_VERIFICATION"
}
```


#### Verify Email Using OTP API

| Attribute                        | Value                                    | 
|----------------------------------|------------------------------------------|
| **Protocol**                     | HTTP                                     |  
| **Method**                       | POST                                     |  
| **Endpoint**                     | `/identity/api/v1/email-verifications`   |
| **Authentication**               | No                                       |
| **Authorization**                | No                                       |
| **Caching**                      | No                                       |
| **Audit**                        | Yes                                      |
| **Synchronous/Asynchronous**     | Synchronous                              |
| **Number of request per second** |                                          |
| **Idempotency**                  | No                                       |
| **Pagination**                   | NA                                       |
| **Internal/External**            | External                                 |
| **Read/Write Heavy**             | Write Heavy                              |

**Request Payload**:

```json
{
  "email": "user@example.com",
  "otp": "12345"
}
```

**Response Payload**: 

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

| Attribute                        | Value                                          | 
|----------------------------------|------------------------------------------------|
| **Protocol**                     | HTTP                                           |  
| **Method**                       | POST                                           |  
| **Endpoint**                     | `/identity/api/v1/email-verifications/resend`  |
| **Authentication**               | No                                             |
| **Authorization**                | No                                             |
| **Caching**                      | No                                             |
| **Audit**                        | Yes                                            |
| **Synchronous/Asynchronous**     | Synchronous                                    |
| **Number of request per second** |                                                |
| **Idempotency**                  | No                                             |
| **Pagination**                   | NA                                             |
| **Internal/External**            | External                                       |
| **Read/Write Heavy**             | Write Heavy                                    |

**Request Payload**:

```json
{
  "email": "<email_address>"
}
```

**Response Payload**: NA

#### User Login API

| Attribute                        | Value                      | 
|----------------------------------|----------------------------|
| **Protocol**                     | HTTP                       |  
| **Method**                       | POST                       |  
| **Endpoint**                     | `/identity/api/v1/login`   |
| **Authentication**               | No                         |
| **Authorization**                | No                         |
| **Caching**                      | No                         |
| **Audit**                        | Yes                        |
| **Synchronous/Asynchronous**     | Synchronous                |
| **Number of request per second** |                            |
| **Idempotency**                  | No                         |
| **Pagination**                   | NA                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Write Heavy                |

**Request Payload**:

```json
{
  "authenticationMethod": "PASSWORD/EMAIL_OTP",
  "email": "user@example.com",
  "password": "SecurePassword@123" // optional if using EMAIL_OTP
}
```

**Response Payload**: 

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
| **Protocol**                     | HTTP                                  |  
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

**Request Payload**:

```json
{
  "challengeId": "<challenge-session>",
  "challengeType": "EMAIL_OTP",
  "email": "user@example.com",
  "otp": "123456"
}
```

**Response Payload**: 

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
| **Protocol**                     | HTTP                        |  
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

**Request Payload**: NA

```json
{
  "refreshToken": "<refresh-token>"
}
```

**Response Payload**:

```json
{
  "accessToken": "<new-access-token>",
  "refreshToken": "<new-refresh-token>",
  "tokenType": "Bearer",
  "expiresIn": 3600
}
```

**Note**: The endpoint is not exposed in identity service, it's an endpoint exposed in gateway service to redirect the request to IAM service for token refresh. The identity service will not handle the refresh token directly.

#### User Logout API

| Attribute                        | Value                     | 
|----------------------------------|---------------------------|
| **Protocol**                     | HTTP                      |  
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

**Request Payload**:

```json
{
  "scope" : "CURRENT_SESSION/ALL_SESSIONS"
}
```

**Response Payload**: 

```json
{
  "message": "User logged out successfully."
}
```

#### Update Profile Details API

| Attribute                        | Value                       | 
|----------------------------------|-----------------------------|
| **Protocol**                     | HTTP                        |  
| **Method**                       | PUT                         |  
| **Endpoint**                     | `/identity/api/v1/profile`  |
| **Authentication**               | Yes                         |
| **Authorization**                | No                          |
| **Caching**                      | No                          |
| **Audit**                        | No                          |
| **Synchronous/Asynchronous**     | Synchronous                 |
| **Number of request per second** |                             |
| **Idempotency**                  | Yes                         |
| **Pagination**                   | NA                          |
| **Internal/External**            | External                    |
| **Read/Write Heavy**             | Write Heavy                 |

**Request Payload**:

```json
{
  "firstName": "John",
  "lastName": "Doe",
  "displayName": "John Doe",
  "profilePicture": "https://example.com/profile.jpg",
  "preferredLanguage": "en"
}
```

**Response Payload**: 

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
| **Protocol**                     | HTTP                       |  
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

**Request Payload**: NA

**Response Payload**:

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
| **Protocol**                     | HTTP                        |  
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

**Request Payload**: NA

**Response Payload**: 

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
| **Protocol**                     | HTTP                                    |  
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

**Request Payload**: NA

**Response Payload**: 

```json
{
  "message": "Session revoked successfully."
}
```

#### Revoke all Sessions API

| Attribute                        | Value                       | 
|----------------------------------|-----------------------------|
| **Protocol**                     | HTTP                        |  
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

**Request Payload**: NA

**Response Payload**:

```json
{
  "message": "All sessions revoked successfully."
}
```

#### Delete User Account API

| Attribute                        | Value                      | 
|----------------------------------|----------------------------|
| **Protocol**                     | HTTP                       |  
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

**Request Payload**: NA

**Response Payload**: 

```json
{
  "requestId": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "status": "DELETION_INITIATED",
  "message": "Account deletion request accepted."
}
```

### Scheduled Jobs

#### IDS-BG-01 Expired OTP cleanup

| Attribute                    | Value                                          | 
|------------------------------|------------------------------------------------|
| **Description**              | Delete expired or old OTP records              |  
| **Interval**                 | Daily once                                     |
| **Leader election required** | Yes                                            |

#### IDS-BG-02 Old outbox cleanup

| Attribute                        | Value                                                               | 
|----------------------------------|---------------------------------------------------------------------|
| **Description**                  | Delete/archive successfully published events after retention period |  
| **Interval**                     | Daily once                                                          |
| **Leader election required**     | Yes                                                                 |


#### IDS-BG-03 Incomplete registration cleanup

| Attribute                        | Value                                                                   | 
|----------------------------------|-------------------------------------------------------------------------|
| **Description**                  | Identify registrations that remain unverified beyond the allowed period |  
| **Interval**                     | Daily once                                                              |
| **Leader election required**     | Yes                                                                     |


#### IDS-BG-04 Account deletion retry

| Attribute                        | Value                                       | 
|----------------------------------|---------------------------------------------|
| **Description**                  | Retry incomplete account deletion workflows |  
| **Interval**                     | 1 hour                                      |
| **Leader election required**     | Yes                                         |


#### IDS-BG-04 Outbox failed event retry

| Attribute                        | Value                                                                          | 
|----------------------------------|--------------------------------------------------------------------------------|
| **Description**                  | Retry publishing pending outbox events or events that failed during publishing |  
| **Interval**                     | every 1 minutes                                                                |
| **Leader election required**     | Yes                                                                            |

### Sequence Diagrams

#### User Registration and Email Verification

![User Registration and Email Verification](./docs/user-registration.svg)

##### 1. Initial Registration Flow

1. User opens the registration page.
2. User enters their email and password and clicks the **Register** button.
3. Web Application sends a `POST /registrations` request to the Identity Service.
4. Identity Service validates the registration details.
5. Identity Service checks whether the email is already registered.
6. Identity Service calls the IAM Service to create the user in an unconfirmed state.
7. IAM Service creates the user and returns the user details.
8. Identity Service starts a database transaction in PostgreSQL:
  - Creates the internal user record with `PENDING_VERIFICATION` status.
  - Generates an OTP, stores its hash and expiry details.
  - Creates an outbox event for the registration OTP notification.
9. Identity Service commits the transaction.
10. Identity Service returns `202 Accepted` to the Web Application.
11. Web Application displays the OTP verification screen to the user.

##### 2. Registration OTP Notification Flow

1. The internal Outbox Publisher, running within the Identity Service, periodically polls PostgreSQL for pending OTP outbox events.
2. Identity Service retrieves the pending registration OTP notification event.
3. Identity Service publishes the event to the Message Broker.
4. After successful broker acknowledgement, Identity Service marks the outbox event as published.
5. Notification Service consumes the event from the Message Broker.
6. Notification Service sends the registration OTP email to the user.

##### 3. OTP Resend Flow

1. User clicks the **Resend OTP** button on the OTP verification screen.
2. Web Application sends a `POST /email-verifications/resend` request to the Identity Service.
3. Identity Service checks whether the registration is still in `PENDING_VERIFICATION` status.
4. Identity Service validates the OTP resend cooldown and rate limits.
5. Identity Service generates a new OTP and its hash.
6. Identity Service starts a database transaction in PostgreSQL:
  - Invalidates the previously generated pending OTP.
  - Stores the new OTP hash, expiry and attempt count.
  - Creates a new outbox event for the OTP resend notification.
7. Identity Service commits the transaction.
8. Identity Service returns `202 Accepted` to the Web Application.
9. Web Application displays a resend confirmation message.
10. The internal Outbox Publisher periodically polls PostgreSQL for pending OTP outbox events.
11. Identity Service retrieves the OTP resend notification event.
12. Identity Service publishes the event to the Message Broker.
13. After successful broker acknowledgement, Identity Service marks the outbox event as published.
14. Notification Service consumes the event.
15. Notification Service sends the new OTP email to the user.

##### 4. OTP Verification Flow

1. User enters the OTP received through email.
2. Web Application sends a `POST /email-verifications` request containing the email and OTP to the Identity Service.
3. Identity Service validates the OTP against the stored hash and checks its expiry and attempt count.

###### 4.1 Valid OTP

4. Identity Service confirms that the OTP is valid.
5. Identity Service calls the IAM Service to confirm the previously created user.
6. IAM Service confirms the user and returns the confirmation result.
7. Identity Service updates the following records in PostgreSQL:
  - Marks the OTP as `VERIFIED`.
  - Updates the user's account status to `ACTIVE`.
  - Sets the email verification timestamp.
8. Identity Service calls the IAM Service to authenticate the user.
9. IAM Service authenticates the user and returns the authentication tokens.
10. Identity Service returns the user details and tokens to the Web Application.
11. Web Application navigates the user to the home page.

###### 4.2 Invalid OTP

4. Identity Service determines that the OTP is invalid or expired.
5. Identity Service returns a verification failure response to the Web Application.
6. Web Application displays an appropriate error message to the user.

##### 5. Important Considerations

- Only one pending OTP should be valid for a registration at any given time.
- Resending an OTP must invalidate the previously generated OTP.
- OTP expiry, maximum verification attempts, resend cooldown and rate limits must be enforced.
- OTP values must never be stored in plain text or included in application logs.
- Outbox events should be marked as published only after successful broker acknowledgement.
- Notification Service should handle duplicate events idempotently because the Outbox Publisher may publish an event more than once.
- Failed message publishing and email delivery should be handled through retries and a Dead Letter Queue (DLQ).
- IAM Service and PostgreSQL do not participate in a single ACID transaction. The registration workflow must account for partial failures, such as IAM user creation succeeding while the local database transaction fails.

##### 6. IAM Service Responsibility

In this architecture, IAM Service is an external identity and authorization provider responsible for:

- User credential management.
- User authentication.
- User confirmation and account status management.
- Authentication challenge handling, where applicable.
- Access token, ID token and refresh token issuance.
- Token refresh and revocation.

#### User Login

![User Login Flow](./docs/user-login.svg)

##### 1. Password-based login
1. User opens the login page.
2. User enters email and password and selects the Password login method.
3. Web Application sends POST /login with authenticationMethod = PASSWORD, email and password.
4. Identity Service validates the request.
5. Identity Service forwards the authentication request to the IAM Service.
6. IAM Service validates the credentials.
7. If credentials are valid, IAM Service authenticates the user and generates authentication tokens.
8. IAM Service returns the tokens to the Identity Service.
9. Identity Service maps the IAM user identifier to the internal user UUID.
10. Identity Service returns user details and tokens to the Web Application.
11. Web Application securely stores the tokens and navigates the user to the home page.
12. If credentials are invalid, Identity Service returns an authentication failure response.
    
##### 2. Email OTP-based login
1. User selects the Email OTP login method and enters their email.
2. Web Application sends POST /login with authenticationMethod = EMAIL_OTP and email.
3. Identity Service validates the request and checks the user's eligibility to log in.
4. Identity Service generates a secure OTP.
5. Identity Service starts a PostgreSQL transaction:
  - Stores the OTP hash, expiry and attempt count.
  - Creates an outbox event for the login OTP notification.
6. Identity Service commits the transaction.
7. Identity Service returns 202 Accepted to the Web Application.
8. Web Application displays the OTP verification screen.
9. The internal Outbox Publisher publishes the OTP notification event to the Message Broker.
10. Notification Service consumes the event and sends the OTP email.
11. User enters the OTP.
12. Web Application sends POST /login/confirmation with email and OTP.
13. Identity Service validates the OTP, expiry and attempt count.
14. If valid, Identity Service marks the OTP as verified.
15. Identity Service invokes the IAM authentication mechanism to authenticate the user and obtain tokens.
16. IAM Service returns authentication tokens.
17. Identity Service maps the IAM user identifier to the internal user UUID.
18. Identity Service returns user details and tokens to the Web Application.
19. Web Application securely stores the tokens and navigates the user to the home page.
20. If the OTP is invalid or expired, Identity Service returns an authentication failure response.

#### User Logout

![User Logout Flow](./docs/user-logout.svg)

##### **1. Logout from Current Session**

1. User clicks the **Logout** button in the Web Application.
2. Web Application sends a `POST /identity/api/v1/logout` request with `scope = CURRENT_SESSION` to the Identity Service.
3. Identity Service validates the access token and identifies the authenticated user.
4. Identity Service requests the IAM Service to revoke the current session.
5. IAM Service revokes the current session and returns the result.
6. Identity Service deletes the corresponding device record from PostgreSQL, if one exists.
7. Identity Service returns a successful response to the Web Application.
8. Web Application clears the locally stored access and refresh tokens.
9. Web Application redirects the user to the login page.

##### **2. Logout from All Sessions**

1. User selects **Logout from all devices** in the Web Application.
2. Web Application sends a `POST /identity/api/v1/logout` request with `scope = ALL_SESSIONS` to the Identity Service.
3. Identity Service validates the access token and identifies the authenticated user.
4. Identity Service requests the IAM Service to revoke all active sessions belonging to the authenticated user.
5. IAM Service revokes all active sessions and returns the result.
6. Identity Service deletes all corresponding device records for the user from PostgreSQL, if maintained.
7. Identity Service returns a successful response to the Web Application.
8. Web Application clears the locally stored access and refresh tokens.
9. Web Application redirects the user to the login page.

##### **Important considerations**

- IAM Service owns session and token revocation.
- Identity Service must not independently revoke IAM tokens.
- The authenticated user's identity must be derived from the validated access token.
- Device records are metadata, not the source of truth for active sessions.
- Delete device records only after successful IAM revocation.
- If local device-record deletion fails after successful revocation, handle it through retry or reconciliation.
- Already-issued access tokens might remain valid until expiry, depending on the IAM provider's revocation and token-validation mechanisms.

#### Token Refresh Flow

![Token Refresh Flow](./docs/refresh-token.svg)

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

7. Identity Service is not involved in the token refresh flow.


#### Delete User Account Flow

![Delete User Account Flow](./docs/user-account-deletion.svg)

1. User selects **Delete Account** in the Web Application.

2. Web Application sends `DELETE /identity/api/v1/account` to Identity Service.

3. Identity Service validates the access token and verifies that the account is eligible for deletion.

4. Identity Service starts a database transaction:
  - Changes the account status to `DELETION_PENDING`.
  - Creates an account deletion request with a unique `deletionRequestId`.
  - Creates an `ACCOUNT_DELETION_REQUESTED` event in the outbox.

5. Identity Service commits the transaction and returns `202 Accepted` to the Web Application.

6. Web Application informs the user that account deletion has been initiated.

7. The internal Outbox Publisher publishes the `ACCOUNT_DELETION_REQUESTED` event to the Message Broker.

8. Each application service that maintains user data consumes the deletion event and:
  - Identifies the user's data using the user ID.
  - Deletes or anonymizes the data it owns.
  - Publishes a `USER_DATA_DELETION_COMPLETED` event after successful cleanup.
  - Handles failures through retries.

9. Identity Service consumes the cleanup completion events and updates the corresponding service cleanup statuses using the `deletionRequestId`.

10. Identity Service periodically checks whether all mandatory service cleanup tasks have completed. Failed or pending tasks are retried.

11. Once all application services confirm successful cleanup, Identity Service requests IAM to revoke all active sessions and delete the user account.

12. IAM deletes the user account and confirms successful deletion.

13. Identity Service deletes or anonymizes the remaining local user data, including profile, authentication identity, OTP and device records.

14. Identity Service marks the account deletion request as `COMPLETED` and the user account as `DELETED`.

15. The deletion workflow is considered complete.

## Important Considerations

- Until deletion is completed, the account remains `DELETION_PENDING` and the user must not be allowed to access the application.
- Failed cleanup operations must remain retryable without repeating already completed operations.
- Each service must handle duplicate deletion events idempotently.
- Each service is responsible for cleaning up only the data it owns.
- Data subject to legal or regulatory retention requirements must be handled according to the applicable retention policy.


## Dependencies

### Application Services

| Attribute            | Description                              |
|----------------------|------------------------------------------|
| Notification Service | For sending email notifications to users |

### Infrastructure Service

| Attribute                              | Description                              |
|----------------------------------------|------------------------------------------|
| Secret Service                         | For central secret management            |
| Configuration Service                  | For central configuration management     |
| SQL Database                           | For storing user and device data         |
| Email Service                          | For sending email notifications          |
| Identity and Access Management Service | For managing user, permissions and roles |

