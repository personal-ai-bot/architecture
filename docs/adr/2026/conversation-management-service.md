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

### CMS-API-00 Health Check Endpoint

| Attribute                        | Value                          |
|----------------------------------|--------------------------------|
| **Protocol**                     | REST                           |
| **Method**                       | GET                            |
| **Endpoint**                     | `/conversations/api/v1/health` |
| **Authentication**               | No                             |
| **Authorization**                | No                             |
| **Caching**                      | No                             |
| **Audit**                        | No                             |
| **Synchronous/Asynchronous**     | Synchronous                    |
| **Number of request per second** | 1                              |
| **Idempotency**                  | Yes                            |
| **Pagination**                   | No                             |
| **Internal/External**            | Internal                       |
| **Read/Write Heavy**             | Read Heavy                     |

### CMS-API-01 Create conversation

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | POST                                 |
| **Endpoint**                     | `/conversations/api/v1/conversation` |
| **Authentication**               | Yes                                  |
| **Authorization**                | No                                   |
| **Caching**                      | No                                   |
| **Audit**                        | No                                   |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | No                                   |
| **Pagination**                   | No                                   |
| **Internal/External**            | Internal                             |
| **Read/Write Heavy**             | Write Heavy                          |

### CMS-API-02 Update conversation

| Attribute                        | Value                                                 |
|----------------------------------|-------------------------------------------------------|
| **Protocol**                     | REST                                                  |
| **Method**                       | PUT                                                   |
| **Endpoint**                     | `/conversations/api/v1/conversation/{conversationId}` |
| **Authentication**               | Yes                                                   |
| **Authorization**                | No                                                    |
| **Caching**                      | No                                                    |
| **Audit**                        | No                                                    |
| **Synchronous/Asynchronous**     | Synchronous                                           |
| **Number of request per second** |                                                       |
| **Idempotency**                  | Yes                                                   |
| **Pagination**                   | No                                                    |
| **Internal/External**            | Internal                                              |
| **Read/Write Heavy**             | Write Heavy                                           |

### CMS-API-03 Delete conversation

| Attribute                        | Value                                                 |
|----------------------------------|-------------------------------------------------------|
| **Protocol**                     | REST                                                  |
| **Method**                       | DELETE                                                |
| **Endpoint**                     | `/conversations/api/v1/conversation/{conversationId}` |
| **Authentication**               | Yes                                                   |
| **Authorization**                | No                                                    |
| **Caching**                      | No                                                    |
| **Audit**                        | No                                                    |
| **Synchronous/Asynchronous**     | Synchronous                                           |
| **Number of request per second** |                                                       |
| **Idempotency**                  | Yes                                                   |
| **Pagination**                   | No                                                    |
| **Internal/External**            | Internal                                              |
| **Read/Write Heavy**             | Write Heavy                                           |


### CMS-API-04 Create conversation Message

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | POST                                                          |
| **Endpoint**                     | `/conversations/api/v1/conversation/{conversationId}/message` |
| **Authentication**               | Yes                                                           |
| **Authorization**                | No                                                            |
| **Caching**                      | No                                                            |
| **Audit**                        | No                                                            |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Number of request per second** |                                                               |
| **Idempotency**                  | No                                                            |
| **Pagination**                   | No                                                            |
| **Internal/External**            | Internal                                                      |
| **Read/Write Heavy**             | Write Heavy                                                   |

### CMS-API-05 Update conversation Message

| Attribute                        | Value                                                                     |
|----------------------------------|---------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                      |
| **Method**                       | PUT                                                                       |
| **Endpoint**                     | `/conversations/api/v1/conversation/{conversationId}/message/{messageId}` |
| **Authentication**               | Yes                                                                       |
| **Authorization**                | No                                                                        |
| **Caching**                      | No                                                                        |
| **Audit**                        | No                                                                        |
| **Synchronous/Asynchronous**     | Synchronous                                                               |
| **Number of request per second** |                                                                           |
| **Idempotency**                  | Yes                                                                       |
| **Pagination**                   | No                                                                        |
| **Internal/External**            | Internal                                                                  |
| **Read/Write Heavy**             | Write Heavy                                                               |

### CMS-API-06 Delete conversation Message

| Attribute                        | Value                                                                     |
|----------------------------------|---------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                      |
| **Method**                       | DELETE                                                                    |
| **Endpoint**                     | `/conversations/api/v1/conversation/{conversationId}/message/{messageId}` |
| **Authentication**               | Yes                                                                       |
| **Authorization**                | No                                                                        |
| **Caching**                      | No                                                                        |
| **Audit**                        | No                                                                        |
| **Synchronous/Asynchronous**     | Synchronous                                                               |
| **Number of request per second** |                                                                           |
| **Idempotency**                  | Yes                                                                       |
| **Pagination**                   | No                                                                        |
| **Internal/External**            | Internal                                                                  |
| **Read/Write Heavy**             | Write Heavy                                                               |


### CMS-API-07 Search conversation

| Attribute                        | Value                          |
|----------------------------------|--------------------------------|
| **Protocol**                     | REST                           |
| **Method**                       | POST                           |
| **Endpoint**                     | `/conversations/api/v1/search` |
| **Authentication**               | Yes                            |
| **Authorization**                | No                             |
| **Caching**                      | No                             |
| **Audit**                        | No                             |
| **Synchronous/Asynchronous**     | Synchronous                    |
| **Number of request per second** |                                |
| **Idempotency**                  | No                             |
| **Pagination**                   | Yes                            |
| **Internal/External**            | Internal                       |
| **Read/Write Heavy**             | Read Heavy                     |


### CMS-API-08 Export conversation

| Attribute                        | Value                                           |
|----------------------------------|-------------------------------------------------|
| **Protocol**                     | REST                                            |
| **Method**                       | POST                                            |
| **Endpoint**                     | `/conversations/api/v1/export/{conversationId}` |
| **Authentication**               | Yes                                             |
| **Authorization**                | No                                              |
| **Caching**                      | No                                              |
| **Audit**                        | No                                              |
| **Synchronous/Asynchronous**     | Synchronous                                     |
| **Number of request per second** |                                                 |
| **Idempotency**                  | No                                              |
| **Pagination**                   | No                                              |
| **Internal/External**            | Internal                                        |
| **Read/Write Heavy**             | Read Heavy                                      |

### CMS-API-09 Create/Update Message Feedback

| Attribute                        | Value                                                                              |
|----------------------------------|------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                               |
| **Method**                       | POST                                                                               |
| **Endpoint**                     | `/conversations/api/v1/conversation/{conversationId}/message/{messageId}/feedback` |
| **Authentication**               | Yes                                                                                |
| **Authorization**                | No                                                                                 |
| **Caching**                      | No                                                                                 |
| **Audit**                        | No                                                                                 |
| **Synchronous/Asynchronous**     | Synchronous                                                                        |
| **Number of request per second** |                                                                                    |
| **Idempotency**                  | Yes                                                                                |
| **Pagination**                   | No                                                                                 |
| **Internal/External**            | Internal                                                                           |
| **Read/Write Heavy**             | Write Heavy                                                                        |

### CMS-API-10 Delete Message Feedback

| Attribute                        | Value                                                                                           |
|----------------------------------|-------------------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                            |
| **Method**                       | DELETE                                                                                          |
| **Endpoint**                     | `/conversations/api/v1/conversation/{conversationId}/message/{messageId}/feedback/{feedbackId}` |
| **Authentication**               | Yes                                                                                             |
| **Authorization**                | No                                                                                              |
| **Caching**                      | No                                                                                              |
| **Audit**                        | No                                                                                              |
| **Synchronous/Asynchronous**     | Synchronous                                                                                     |
| **Number of request per second** |                                                                                                 |
| **Idempotency**                  | Yes                                                                                             |
| **Pagination**                   | No                                                                                              |
| **Internal/External**            | Internal                                                                                        |
| **Read/Write Heavy**             | Write Heavy                                                                                     |


## Background JOB

### CMS-BG-00 Conversation Expiration Job

| Attribute       | Value                                                                                                                                                              |
|-----------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Description** | Conversation Expiration Job                                                                                                                                        |
| **Interval**    | Once Per Day                                                                                                                                                       |
| **Comment**     | If the user have more than 200 conversations and conversations is more than 365 days old then delete those conversations, messages and feedback (along with files) |
