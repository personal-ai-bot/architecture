# Identity Service

## Table of Contents

- [Introduction](#introduction)
- [Responsibilities](#responsibilities)
- [Use cases](#use-cases)
    - [User Registration](#user-registration)
    - [User Login](#user-login)
    - [User Logout](#user-logout)
    - [Password Reset](#password-reset)
    - [Profile Management](#profile-management)
    - [Session Management](#session-management)
    - [Account Deletion](#account-deletion)
    - [Data Export](#data-export)
- [High Level Architecture](#high-level-architecture)
- [Database Design](#database-design)
  - [Entity](#entity)
  - [Decide Database](#decide-database)
  - [ER Diagram](#er-diagram)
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

## Responsibilities

- Users should be able to register using their email address and password.
- Email verification should be required before account activation.
- Users should be able to log in securely using their registered credentials.
- Users should be able to log out securely.
- Users should be able to reset forgotten passwords through a secure password-reset process.
- Users should be able to manage their profile information, including name, profile picture and preferred language.
- Users should be able to manage active sessions and revoke sessions from other devices.
- Users should be able to delete their accounts.
- Users should be able to export their personal data in a commonly usable format.
- Users should be able to register and log in using external identity providers such as Google, Microsoft and LinkedIn in a future release.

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

#### Sequence Diagram for User Registration with password

1. User enters email and password in Frontend UI.
2. Frontend sends registration details to Identity Service.
3. Identity Service validates the details and generates User UUID.
4. Identity Service creates a `PENDING_REGISTRATION` user record.
5. Identity Service provisions the user account in the external Authorization Server.
6. Authorization Server returns its external subject ID.
7. Identity Service generates an email verification OTP.
8. Identity Service requests Notification Service to send the OTP email.
9. User submits OTP through Frontend UI.
10. Identity Service validates the OTP.
11. Identity Service activates the user's email and account.
12. Identity Service assigns the default `USER` role in the Authorization Server.
13. Identity Service updates the user status to `ACTIVE`.
14. Identity Service returns registration success to Frontend.

![User Registration Sequence Diagram](./docs/user-registration-username-pwd-sequence-diagram.svg)

#### Sequence Diagram for User Registration with Social Identity Providers

1. User selects a social identity provider (Google, Microsoft, LinkedIn, etc.).
2. Frontend sends a social registration request to Identity Service.
3. Identity Service initiates federated authentication through Authorization Server.
4. Authorization Server returns the social provider authorization URL.
5. Identity Service returns the authorization URL to Frontend.
6. Frontend redirects the user to the Social Identity Provider.
7. User authenticates and grants required permissions.
8. Social Identity Provider returns the authentication response to Authorization Server.
9. Authorization Server validates the social identity and processes federated authentication.
10. Authorization Server redirects the user to Frontend with an authorization code.
11. Frontend sends the authorization code to Identity Service.
12. Identity Service exchanges the authorization code with Authorization Server.
13. Authorization Server returns identity claims and external subject ID.
14. Identity Service checks whether the user already exists in Identity DB.

**If the user is new:**

15. Identity Service generates a User UUID.
16. Identity Service creates a user record with `ACTIVE` status.
17. Identity Service links the external subject ID to the User UUID.
18. Identity Service assigns the default `USER` role in Authorization Server.

**If the user already exists:**

19. Identity Service retrieves the existing user record.

20. Identity Service establishes the authenticated session.
21. Identity Service returns authentication success to Frontend.
22. Frontend redirects the user to the Application Home Page.

![User Registration with Social Identity Providers Sequence Diagram](./docs/user-registration-sso-sequence-diagram.svg)

### User Login

- Users should be able to log in securely using their registered email address and password.
- Users should be able to log in using external identity providers such as Google, Microsoft and LinkedIn.
- Users should be able to log in using a one-time password (OTP) sent to their email address.

#### Sequence Diagram for User Login (Email and password login + SSO Login + OTP Login)

**Common initial step**

1. User opens the login page.

**Scenario A – Email and Password**

2. User enters registered email and password.
3. Frontend sends credentials to Identity Service.
4. Identity Service requests authentication from Authorization Server.
5. Authorization Server validates credentials.
6. Authorization Server returns the authentication result.

**Scenario B – Social Identity Provider**

7. User selects a social identity provider.
8. Frontend sends a social login request to Identity Service.
9. Identity Service initiates federated authentication through Authorization Server.
10. Authorization Server returns the authorization URL.
11. Frontend redirects the user to the Social Identity Provider.
12. User authenticates with the provider.
13. Social Identity Provider returns the authentication response to Authorization Server.
14. Authorization Server validates the social identity.
15. Authorization Server redirects to Frontend with an authorization code.
16. Frontend sends the authorization code to Identity Service.
17. Identity Service exchanges the authorization code with Authorization Server and retrieves identity claims and tokens.

**Scenario C – Email OTP**

18. User enters registered email address.
19. Frontend requests an OTP from Identity Service.
20. Identity Service checks whether the user account exists and is active.
21. Identity Service generates an OTP.
22. Identity Service requests Notification Service to send the OTP email.
23. User submits the OTP through Frontend.
24. Identity Service validates the OTP.
25. Identity Service requests authentication from Authorization Server.

**Common completion**

26. Identity Service retrieves the user details.
27. Identity Service establishes the authenticated session.
28. Identity Service returns authentication success to Frontend.
29. Frontend redirects the user to the Application Home Page.

![User Login Sequence Diagram](./docs/user-login-sequence-diagram.svg)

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

### Session Management

- Users should be able to manage active sessions and revoke sessions from other devices.

### Account Deletion

- Users should be able to delete their accounts, which will remove all personal data associated with the account from the system.
- Users should receive a confirmation email upon successful account deletion.

### Data Export

- Users should be able to export their personal data in a zip file (e.g., JSON, CSV) for their records or to transfer to another service.
- Users should receive a confirmation email upon successful data export with a link to download the exported data.

## API Endpoints

### Health Check Endpoint

| Attribute                        | Value                                      | 
|----------------------------------|--------------------------------------------|
| **Method**                       | GET                                        |  
| **Endpoint**                     | `/internal/identity-service/api/v1/health` |
| **Authentication**               | No                                         |
| **Authorization**                | No                                         |
| **Caching**                      | No                                         |
| **Audit**                        | No                                         |
| **Synchronous/Asynchronous**     | Synchronous                                |
| **Number of request per second** | 1                                          |
| **Idempotency**                  | Yes                                        |
| **Pagination**                   | No                                         |
| **Internal/External**            | Internal                                   |
| **Read/Write Heavy**             | NA                                         |

**Request Payload**: None

**Response Payload**:

```json
{
  "status": "UP"
}
```

### Email Verification

| Attribute                        | Value                                   | 
|----------------------------------|-----------------------------------------|
| **Protocol**                     | HTTP                                    |  
| **Method**                       | POST                                    |  
| **Endpoint**                     | `/identity-service/api/v1/verify/email` |
| **Authentication**               | No                                      |
| **Authorization**                | No                                      |
| **Caching**                      | No                                      |
| **Audit**                        | No                                      |
| **Synchronous/Asynchronous**     | Synchronous                             |
| **Number of request per second** |                                         |
| **Idempotency**                  | NA                                      |
| **Pagination**                   | NA                                      |
| **Internal/External**            | External                                |
| **Read/Write Heavy**             | Read Heavy                              |

**Request Payload**:

```json
{
  "email": "<email_address>"
}
```

**Response Payload**:

```json
{
  "status": "Available/Not Available"
}
```

### User Registration

| Attribute                        | Value                                   | 
|----------------------------------|-----------------------------------------|
| **Protocol**                     | HTTP                                    |  
| **Method**                       | POST                                    |  
| **Endpoint**                     | `/identity-service/api/v1/registration` |
| **Authentication**               | No                                      |
| **Authorization**                | No                                      |
| **Caching**                      | No                                      |
| **Audit**                        | Yes                                     |
| **Synchronous/Asynchronous**     | ASynchronous                            |
| **Number of request per second** |                                         |
| **Idempotency**                  | Yes                                     |
| **Pagination**                   | NA                                      |
| **Internal/External**            | External                                |
| **Read/Write Heavy**             | Write Heavy                             |

**Request Payload**:

```json
{
  "email": "<email_address>",
  "password": "<password>"
}
```

**Response Payload**:

```json
{
  "status": "ok"
}
```

### Verify User Registration

| Attribute                        | Value                                          | 
|----------------------------------|------------------------------------------------|
| **Protocol**                     | HTTP                                           |  
| **Method**                       | POST                                           |  
| **Endpoint**                     | `/identity-service/api/v1/registration/verify` |
| **Authentication**               | No                                             |
| **Authorization**                | No                                             |
| **Caching**                      | No                                             |
| **Audit**                        | Yes                                            |
| **Synchronous/Asynchronous**     | Synchronous                                    |
| **Number of request per second** |                                                |
| **Idempotency**                  | Yes                                            |
| **Pagination**                   | NA                                             |
| **Internal/External**            | External                                       |
| **Read/Write Heavy**             | Write Heavy                                    |

**Request Payload**:

```json
{
  "email": "<email_address>",
  "otp": "<otp>"
}
```

**Response Payload**:

```json
{
  "status": "Success"
}
```

### User Login

| Attribute                        | Value                             | 
|----------------------------------|-----------------------------------|
| **Protocol**                     | HTTP                              |  
| **Method**                       | POST                              |  
| **Endpoint**                     | `/identity-service/api/v1/login`  |
| **Authentication**               | No                                |
| **Authorization**                | No                                |
| **Caching**                      | No                                |
| **Audit**                        | Yes                               |
| **Synchronous/Asynchronous**     | Synchronous                       |
| **Number of request per second** |                                   |
| **Idempotency**                  | No                                |
| **Pagination**                   | NA                                |
| **Internal/External**            | External                          |
| **Read/Write Heavy**             | Write Heavy                       |

**Request Payload**:

```json
{
  "email": "<email_address>",
  "password": "<password>",
  "otp": "<otp>"
}
```

**Response Payload**:

```json
{
  "status": "Success"
}
```

### User Logout

| Attribute                        | Value                             | 
|----------------------------------|-----------------------------------|
| **Protocol**                     | HTTP                              |  
| **Method**                       | POST                              |  
| **Endpoint**                     | `/identity-service/api/v1/logout` |
| **Authentication**               | Yes                               |
| **Authorization**                | No                                |
| **Caching**                      | No                                |
| **Audit**                        | Yes                               |
| **Synchronous/Asynchronous**     | Synchronous                       |
| **Number of request per second** |                                   |
| **Idempotency**                  | Yes                               |
| **Pagination**                   | NA                                |
| **Internal/External**            | External                          |
| **Read/Write Heavy**             | Write Heavy                       |

**Request Payload**:

```json
{
  "scope" : "CURRENT_SESSION/ALL_SESSIONS"
}
```

**Response Payload**: NA

### Update Profile Details

| Attribute                        | Value                                | 
|----------------------------------|--------------------------------------|
| **Protocol**                     | HTTP                                 |  
| **Method**                       | PUT                                  |  
| **Endpoint**                     | `/identity-service/api/v1/profile`   |
| **Authentication**               | Yes                                  |
| **Authorization**                | No                                   |
| **Caching**                      | No                                   |
| **Audit**                        | No                                   |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |

**Request Payload**:

```json
{
  "name": "<name>",
  "profilePicture": "<profilePicture>",
  "preferredLanguage": "<preferredLanguage>"
}
```

**Response Payload**: NA

### Read Profile Details

| Attribute                        | Value                              | 
|----------------------------------|------------------------------------|
| **Protocol**                     | HTTP                               |  
| **Method**                       | GET                                |  
| **Endpoint**                     | `/identity-service/api/v1/profile` |
| **Authentication**               | Yes                                |
| **Authorization**                | No                                 |
| **Caching**                      | No                                 |
| **Audit**                        | No                                 |
| **Synchronous/Asynchronous**     | Synchronous                        |
| **Number of request per second** |                                    |
| **Idempotency**                  | Yes                                |
| **Pagination**                   | NA                                 |
| **Internal/External**            | External                           |
| **Read/Write Heavy**             | Write Heavy                        |

**Request Payload**: NA

**Response Payload**:

```json
{
  "name": "<name>",
  "profilePicture": "<profilePicture>",
  "preferredLanguage": "<preferredLanguage>"
}
```

### Export User Data

| Attribute                        | Value                                       | 
|----------------------------------|---------------------------------------------|
| **Protocol**                     | HTTP                                        |  
| **Method**                       | GET                                         |  
| **Endpoint**                     | `/identity-service/api/v1/export/user-data` |
| **Authentication**               | Yes                                         |
| **Authorization**                | No                                          |
| **Caching**                      | No                                          |
| **Audit**                        | Yes                                         |
| **Synchronous/Asynchronous**     | ASynchronous                                |
| **Number of request per second** |                                             |
| **Idempotency**                  | No                                          |
| **Pagination**                   | NA                                          |
| **Internal/External**            | External                                    |
| **Read/Write Heavy**             | Read Heavy                                  |

**Request Payload**: NA

**Response Payload**: NA

### Delete User Account

| Attribute                        | Value                                | 
|----------------------------------|--------------------------------------|
| **Protocol**                     | HTTP                                 |  
| **Method**                       | DELETE                               |  
| **Endpoint**                     | `/identity-service/api/v1/account`   |
| **Authentication**               | Yes                                  |
| **Authorization**                | No                                   |
| **Caching**                      | No                                   |
| **Audit**                        | Yes                                  |
| **Synchronous/Asynchronous**     | ASynchronous                         |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |

**Request Payload**: NA

**Response Payload**: NA

## High Level Architecture

## Database Design

### Operations

- Query by user email
- Query by user email and status
- 

### Entity

#### Entity: User

```json
{
  "userId": "<userId>", // PK
  "email": "<email>",   // unique
  "otp": "<otp>",
  "otpExpiry": "<otpExpiry>",
  "status": "<status>", // PENDING_REGISTRATION, REGISTERED, INACTIVE
  "active": false,
  "deleted": false,
  "createdAt": "<createdAt>",
  "updatedAt": "<updatedAt>"
}
```

#### Entity: Device

```json
{
  "userId": "<userId>",
  "deviceId": "<deviceId>",
  "deviceName": "<deviceName>",
  "deviceType": "<deviceType>",
  "createdAt": "<createdAt>",
  "updatedAt": "<updatedAt>"
}
```

#### Entity: UserProfile

```json
{
  "userId": "<userId>",
  "name": "<name>",
  "profilePicture": "<profilePicture>",
  "preferredLanguage": "<preferredLanguage>",
  "createdAt": "<createdAt>",
  "updatedAt": "<updatedAt>"
}
```

### Decide Database

| Attribute                     | Description                   |
|-------------------------------|-------------------------------|
| **ACID**                      | No                            |
| **CAP**                       | Consistency over Availability |
| **Structured / Unstructured** | Structured                    |
| **Read Heavy / Write Heavy**  | Write Heavy                   |

- Based on the characteristics of the Identity Service, a relational database is recommended for storing user and device data. 
- A relational database provides strong consistency guarantees, supports structured data, and is well-suited for write-heavy workloads.

### ER Diagram

## Dependencies

### Application Services

| Attribute            | Description                              |
|----------------------|------------------------------------------|
| Notification Service | For sending email notifications to users |
| Asset Service        | For profile picture upload               |

### Infrastructure Service

| Attribute             | Description                          |
|-----------------------|--------------------------------------|
| Secret Service        | For central secret management        |
| Configuration Service | For central configuration management |
| SQL Database          | For storing user and device data     |
| Email Service         | For sending email notifications      |


## Security


## Non Functional Requirements


How would token refresh be hanlded ? API gateway ?
