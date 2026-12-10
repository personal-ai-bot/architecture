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
    - [Entity Relationship Diagram](#entity-relationship-diagram)
    - [Database Schema](#database-schema)
  - [API Specifications](#api-specifications)
    - [Health Check Endpoint API](#health-check-endpoint-api)
    - [User Registration API](#user-registration-api)
    - [Verify OTP API](#verify-otp-api)
    - [User Login API](#user-login-api)
    - [User Logout API](#user-logout-api)
    - [Update Profile Details API](#update-profile-details-api)
    - [Read Profile Details API](#read-profile-details-api)
    - [Export User Data API](#export-user-data-api)
    - [Delete User Account API](#delete-user-account-api)
  - [Sequence Diagrams](#sequence-diagrams)
    - [User Registration](#user-registration)
    - [User Login](#user-login)
    - [User Logout](#user-logout)
    - [Password Reset](#password-reset)
    - [Profile Management](#profile-management)
    - [Account Deletion](#account-deletion)
  - [Security Architecture](#security-architecture)
  - [Error Handling and Logging](#error-handling-and-logging)
- [Dependencies](#dependencies)
    - [Application Services](#application-services)
    - [Infrastructure Service](#infrastructure-service)
- [Security](#security)
- [Non Functional Requirements](#non-functional-requirements)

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

### Sequence Diagrams

### Security Architecture

### Error Handling and Logging
---

## Use cases

### User Registration

- Users should be able to register using their email address and password.
- First, we need to verify if the email address is valid and not already in use.
- If already in use, the user should be informed and prompted to log in instead.
- If the email address is valid and not in use, the user should be prompted to create a password or use a one-time password (OTP) sent to their email address for verification.
- Once the user has successfully created a password or verified the OTP, their account should be activated, and they should be able to see the home page.
- The user should receive a confirmation email upon successful registration.
- The User should be able to register using external identity providers such as Google, Microsoft and LinkedIn.

### User Login

- Users should be able to log in securely using their registered email address and password.
- Users should be able to log in using external identity providers such as Google, Microsoft and LinkedIn.
- Users should be able to log in using a one-time password (OTP) sent to their email address.

### User Logout

- Users should be able to log out securely from the system, terminating their session and invalidating any active tokens.

### Password Reset

- Users should be able to reset forgotten passwords through a secure password-reset process.
- Users should receive a password reset link or OTP via email to initiate the password reset process.
- Once the user has successfully reset their password, they should be able to log in with the new password.

### Profile Management

- Users should be able to manage their profile information, including name, profile picture and preferred language.
- Users should be able to update their profile information securely.
- Users should be able to view their profile information and make changes as needed.

### Account Deletion

- Users should be able to delete their accounts, which will remove all personal data associated with the account from the system.
- Users should receive a confirmation email upon successful account deletion.

### Data Export

- Users should be able to export their personal data in a zip file (e.g., JSON, CSV) for their records or to transfer to another service.
- Users should receive a confirmation email upon successful data export with a link to download the exported data.

## API Endpoints

### Health Check Endpoint API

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


### User Registration API

| Attribute                        | Value                             | 
|----------------------------------|-----------------------------------|
| **Protocol**                     | HTTP                              |  
| **Method**                       | POST                              |  
| **Endpoint**                     | `/identity/api/v1/registration`   |
| **Authentication**               | No                                |
| **Authorization**                | No                                |
| **Caching**                      | No                                |
| **Audit**                        | Yes                               |
| **Synchronous/Asynchronous**     | ASynchronous                      |
| **Number of request per second** |                                   |
| **Idempotency**                  | Yes                               |
| **Pagination**                   | NA                                |
| **Internal/External**            | External                          |
| **Read/Write Heavy**             | Write Heavy                       |

**Request Payload**:

```json
{
  "email": "<email_address>",
  "password": "<password>",
  "type": "<type>" // type can be PASSWORD or OTP
}
```

**Response Payload**: NA

### Verify Email (Verify OTP) API

| Attribute                        | Value                                                                                           | 
|----------------------------------|-------------------------------------------------------------------------------------------------|
| **Protocol**                     | HTTP                                                                                            |  
| **Method**                       | POST                                                                                            |  
| **Endpoint**                     | `/identity/api/v1/registration/confirmation` and `/identity/api/v1/password/reset/confirmation` |
| **Authentication**               | No                                                                                              |
| **Authorization**                | No                                                                                              |
| **Caching**                      | No                                                                                              |
| **Audit**                        | Yes                                                                                             |
| **Synchronous/Asynchronous**     | Synchronous                                                                                     |
| **Number of request per second** |                                                                                                 |
| **Idempotency**                  | No                                                                                              |
| **Pagination**                   | NA                                                                                              |
| **Internal/External**            | External                                                                                        |
| **Read/Write Heavy**             | Write Heavy                                                                                     |

**Request Payload**:

```json
{
  "email": "<email_address>",
  "otp": "<otp>"
}
```

**Response Payload**: NA

### User Login API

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
  "email": "<email_address>",
  "type": "<type>", // type can be PASSWORD or OTP
  "password": "<password>",
  "otp": "<otp>"
}
```

**Response Payload**: NA

### User Logout API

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

**Response Payload**: NA

### Update Profile Details API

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
  "first_name": "<name>",
  "last_name": "<name>",
  "display_name": "<name>",
  "profile_picture": "<profilePicture>",
  "preferred_language": "<preferredLanguage>"
}
```

**Response Payload**: NA

### Read Profile Details API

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
  "first_name": "<name>",
  "last_name": "<name>",
  "display_name": "<name>",
  "profile_picture": "<profilePicture>",
  "preferred_language": "<preferredLanguage>"
}
```

### Delete User Account API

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

**Response Payload**: NA


### Decide Database

| Attribute                     | Description                   |
|-------------------------------|-------------------------------|
| **ACID**                      | No                            |
| **CAP**                       | Consistency over Availability |
| **Structured / Unstructured** | Structured                    |
| **Read Heavy / Write Heavy**  | Write Heavy                   |

- Based on the characteristics of the Identity Service, a relational database is recommended for storing user and device data. 
- A relational database provides strong consistency guarantees, supports structured data, and is well-suited for write-heavy workloads.


## Dependencies

### Application Services

| Attribute            | Description                              |
|----------------------|------------------------------------------|
| Notification Service | For sending email notifications to users |
| Asset Service        | For profile picture upload               |

### Infrastructure Service

| Attribute             | Description                              |
|-----------------------|------------------------------------------|
| Secret Service        | For central secret management            |
| Configuration Service | For central configuration management     |
| SQL Database          | For storing user and device data         |
| Email Service         | For sending email notifications          |
| Authorization Service | For managing user, permissions and roles |


## Security


How would token refresh be hanlded ? API gateway ?
### Operations

- Query by user email
- Query by user email and status
- 

### IDS-BG-01 Remove Expired OTP from DB

| Attribute                    | Value                                          | 
|------------------------------|------------------------------------------------|
| **Description**              | Remove the expired OTP from the DB             |  
| **Interval**                 | Once every 5 minutes                           |
| **Comment**                  | Update the expired OTP and expiry time to NULL |
| **Leader election required** | Yes                                            |

### IDS-BG-02 Republish Unsent Email Notifications

| Attribute                        | Value                                        | 
|----------------------------------|----------------------------------------------|
| **Description**                  | Republish unsent email notifications         |  
| **Interval**                     | Once every 1 minutes                         |
| **Comment**                      | Publishes the unsent email and update the DB |
| **Leader election required**     | Yes                                          |
