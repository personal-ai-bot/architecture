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
    - [User Login and Session Management](#user-login-and-session-management)
    - [User Logout and Session Revocation](#user-logout-and-session-revocation)
    - [User Profile Management](#user-profile-management)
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

| Attribute                        | Value                            | 
|----------------------------------|----------------------------------|
| **Protocol**                     | HTTP                             |  
| **Method**                       | POST                             |  
| **Endpoint**                     | `/identity/api/v1/token/refresh` |
| **Authentication**               | No                               |
| **Authorization**                | No                               |
| **Caching**                      | No                               |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | No                               |
| **Pagination**                   | NA                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |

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

#### User Login and Session Management

#### User Logout and Session Revocation

#### User Profile Management

#### Token Refresh Flow

#### Delete User Account Flow

## Dependencies

### Application Services

| Attribute            | Description                              |
|----------------------|------------------------------------------|
| Notification Service | For sending email notifications to users |

### Infrastructure Service

| Attribute             | Description                              |
|-----------------------|------------------------------------------|
| Secret Service        | For central secret management            |
| Configuration Service | For central configuration management     |
| SQL Database          | For storing user and device data         |
| Email Service         | For sending email notifications          |
| Authorization Service | For managing user, permissions and roles |

