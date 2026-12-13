# User Management Service

## API Guidelines

- Default Request Headers

| Header Name          | Required            | Comment                                              |
|----------------------|---------------------|------------------------------------------------------|
| **X-Correlation-Id** | false               | If not provided, generate one and use it for tracing |
| **Content-Type**     | true (for POST/PUT) | Must be `application/json` for JSON payloads         |
| **Accept**           | true                | Must be `application/json` for JSON payloads         |

- Default Response Headers

| Header Name          | Required | Comment                            |
|----------------------|----------|------------------------------------|
| **X-Correlation-Id** | true     | The correlationId used for tracing |
| **Content-Type**     | true     | Must be `application/json`         |

## API Design

### UMS-API-00 Health Check Endpoint

| Attribute                        | Value                  | 
|----------------------------------|------------------------|
| **Method**                       | GET                    |  
| **Endpoint**                     | `/users/api/v1/health` |
| **Authentication**               | No                     |
| **Authorization**                | No                     |
| **Caching**                      | No                     |
| **Audit**                        | No                     |
| **Synchronous/Asynchronous**     | Synchronous            |
| **Number of request per second** | 1                      |
| **Idempotency**                  | Yes                    |
| **Pagination**                   | No                     |
| **Internal/External**            | External               |
| **Read/Write Heavy**             | Read Heavy             |

### UMS-API-01 Register User

| Attribute                        | Value                    | 
|----------------------------------|--------------------------|
| **Method**                       | POST                     |  
| **Endpoint**                     | `/users/api/v1/register` |
| **Authentication**               | No                       |
| **Authorization**                | No                       |
| **Caching**                      | No                       |
| **Audit**                        | Yes                      |
| **Synchronous/Asynchronous**     | Synchronous              |
| **Number of request per second** |                          |
| **Idempotency**                  | No                       |
| **Pagination**                   | No                       |
| **Internal/External**            | External                 |
| **Read/Write Heavy**             | Write Heavy              |

### UMS-API-02 Activate User

| Attribute                        | Value                    |
|----------------------------------|--------------------------|
| **Method**                       | POST                     |
| **Endpoint**                     | `/users/api/v1/activate` | 
| **Authentication**               | No                       | 
| **Authorization**                | No                       |
| **Caching**                      | No                       |
| **Audit**                        | Yes                      |
| **Synchronous/Asynchronous**     | Synchronous              |
| **Number of request per second** |                          |
| **Idempotency**                  | No                       |
| **Pagination**                   | No                       |
| **Internal/External**            | External                 |
| **Read/Write Heavy**             | Write Heavy              |

### UMS-API-03 Login

| Attribute                        | Value                 |
|----------------------------------|-----------------------|
| **Method**                       | POST                  |
| **Endpoint**                     | `/users/api/v1/login` |
| **Authentication**               | No                    |
| **Authorization**                | No                    |
| **Caching**                      | No                    |
| **Audit**                        | Yes                   |
| **Synchronous/Asynchronous**     | Synchronous           |
| **Number of request per second** |                       |
| **Idempotency**                  | No                    |
| **Pagination**                   | No                    |
| **Internal/External**            | External              |
| **Read/Write Heavy**             | Read Heavy            |

### UMS-API-04 Logout

| Attribute                        | Value                                                                                                                             |
|----------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| **Method**                       | DELETE                                                                                                                            |
| **Endpoint**                     | `/users/api/v1/logout`                                                                                                            |
| **Authentication**               | Yes                                                                                                                               |
| **Authorization**                | No                                                                                                                                |
| **Caching**                      | No                                                                                                                                |
| **Audit**                        | Yes                                                                                                                               |
| **Synchronous/Asynchronous**     | Synchronous                                                                                                                       |
| **Number of request per second** |                                                                                                                                   |
| **Idempotency**                  | No                                                                                                                                |
| **Comment**                      | Same endpoint handles multiple sessions; invalidates all active sessions or a specific session token depending on request payload |
| **Pagination**                   | No                                                                                                                                |
| **Internal/External**            | External                                                                                                                          |
| **Read/Write Heavy**             | Write Heavy                                                                                                                       |

### UMS-API-05 Password Reset

| Attribute                        | Value                          |
|----------------------------------|--------------------------------|
| **Method**                       | POST                           |
| **Endpoint**                     | `/users/api/v1/password-reset` |
| **Authentication**               | Yes                            |
| **Authorization**                | No                             |
| **Caching**                      | No                             |
| **Audit**                        | Yes                            |
| **Synchronous/Asynchronous**     | Synchronous                    |
| **Number of request per second** |                                |
| **Idempotency**                  | No                             |
| **Pagination**                   | No                             |
| **Internal/External**            | External                       |
| **Read/Write Heavy**             | Write Heavy                    |

### UMS-API-06 Update Profile

| Attribute                        | Value                          |
|----------------------------------|--------------------------------|
| **Method**                       | PUT                            |
| **Endpoint**                     | `/users/api/v1/update-profile` |
| **Authentication**               | Yes                            |
| **Authorization**                | No                             |
| **Caching**                      | No                             |
| **Audit**                        | Yes                            |
| **Synchronous/Asynchronous**     | Synchronous                    |
| **Number of request per second** |                                |
| **Idempotency**                  | Yes                            |
| **Pagination**                   | No                             |
| **Internal/External**            | External                       |
| **Read/Write Heavy**             | Write Heavy                    |

### UMS-API-07 Export User Data

| Attribute                        | Value                                                                                                                                                                                                                                             |
|----------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Method**                       | GET                                                                                                                                                                                                                                               |
| **Endpoint**                     | `/users/api/v1/export-user-data`                                                                                                                                                                                                                  |
| **Authentication**               | Yes                                                                                                                                                                                                                                               |
| **Authorization**                | Yes (Only for paid customers)                                                                                                                                                                                                                     |
| **Caching**                      | No                                                                                                                                                                                                                                                |
| **Audit**                        | Yes                                                                                                                                                                                                                                               |
| **Synchronous/Asynchronous**     | Asynchronous                                                                                                                                                                                                                                      |
| **Number of request per second** |                                                                                                                                                                                                                                                   |
| **Idempotency**                  | Yes                                                                                                                                                                                                                                               |
| **Comment**                      | Initiates an async export job. Once complete, the user is notified (in-app or email) with a download link to a point-in-time ZIP archive. Archive filename includes datetime to ensure uniqueness (e.g., `export-{userId}-{YYYYMMDD-HHmmss}.zip`) |
| **Pagination**                   | No                                                                                                                                                                                                                                                |
| **Internal/External**            | External                                                                                                                                                                                                                                          |
| **Read/Write Heavy**             | Read Heavy                                                                                                                                                                                                                                        |

### UMS-API-08 Delete Account

| Attribute                        | Value                                                                                                                               |
|----------------------------------|-------------------------------------------------------------------------------------------------------------------------------------|
| **Method**                       | DELETE                                                                                                                              |
| **Endpoint**                     | `/users/api/v1/delete-account`                                                                                                      |
| **Authentication**               | Yes                                                                                                                                 |
| **Authorization**                | No                                                                                                                                  |
| **Caching**                      | No                                                                                                                                  |
| **Audit**                        | Yes                                                                                                                                 |
| **Synchronous/Asynchronous**     | Asynchronous                                                                                                                        |
| **Number of request per second** |                                                                                                                                     |
| **Idempotency**                  | Yes                                                                                                                                 |
| **Comment**                      | Initiates an async account deletion job. Once complete, the user is notified (in-app or email) that their account has been deleted. |
| **Pagination**                   | No                                                                                                                                  |
| **Internal/External**            | External                                                                                                                            |
| **Read/Write Heavy**             | Write Heavy                                                                                                                         |

