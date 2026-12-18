# Knowledge Management Component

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

### KMS-API-00 Health Check Endpoint

| Attribute                        | Value                      |
|----------------------------------|----------------------------|
| **Protocol**                     | REST                       |
| **Method**                       | GET                        |
| **Endpoint**                     | `/knowledge/api/v1/health` |
| **Authentication**               | No                         |
| **Authorization**                | No                         |
| **Caching**                      | No                         |
| **Audit**                        | No                         |
| **Synchronous/Asynchronous**     | Synchronous                |
| **Number of request per second** | 1                          |
| **Idempotency**                  | Yes                        |
| **Pagination**                   | No                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Read Heavy                 |

### KMS-API-01 Create Knowledge Base

| Attribute                        | Value                    |
|----------------------------------|--------------------------|
| **Protocol**                     | REST                     |
| **Method**                       | POST                     |
| **Endpoint**                     | `/knowledge/api/v1/feed` |
| **Authentication**               | Yes                      |
| **Authorization**                | No                       |
| **Caching**                      | No                       |
| **Audit**                        | Yes                      |
| **Synchronous/Asynchronous**     | ASynchronous             |
| **Number of request per second** |                          |
| **Idempotency**                  | No                       |
| **Pagination**                   | No                       |
| **Internal/External**            | External                 |
| **Read/Write Heavy**             | Write Heavy              |

- Create knowledge base uses files that are already uploaded by file management component.
- Keep the source information to show in user responses.
- Maintain document versioning to support rollback and history.
- Handle access management for knowledge base retrieval and updates.
- Reindexing of knowledge base content to support search and retrieval.

### KMS-API-02 Update Knowledge Base

| Attribute                        | Value                             |
|----------------------------------|-----------------------------------|
| **Protocol**                     | REST                              |
| **Method**                       | PUT                               |
| **Endpoint**                     | `/knowledge/api/v1/feed/{feedId}` |
| **Authentication**               | Yes                               |
| **Authorization**                | No                                |
| **Caching**                      | No                                |
| **Audit**                        | Yes                               |
| **Synchronous/Asynchronous**     | ASynchronous                      |
| **Number of request per second** |                                   |
| **Idempotency**                  | No                                |
| **Pagination**                   | No                                |
| **Internal/External**            | External                          |
| **Read/Write Heavy**             | Write Heavy                       |


### KMS-API-03 Delete Knowledge Base

| Attribute                        | Value                             |
|----------------------------------|-----------------------------------|
| **Protocol**                     | REST                              |
| **Method**                       | DELETE                            |
| **Endpoint**                     | `/knowledge/api/v1/feed/{feedId}` |
| **Authentication**               | Yes                               |
| **Authorization**                | No                                |
| **Caching**                      | No                                |
| **Audit**                        | Yes                               |
| **Synchronous/Asynchronous**     | ASynchronous                      |
| **Number of request per second** |                                   |
| **Idempotency**                  | No                                |
| **Pagination**                   | No                                |
| **Internal/External**            | External                          |
| **Read/Write Heavy**             | Write Heavy                       |


### KMS-API-04 Search Knowledge Base

| Attribute                        | Value                      |
|----------------------------------|----------------------------|
| **Protocol**                     | REST                       |
| **Method**                       | POST                       |
| **Endpoint**                     | `/knowledge/api/v1/search` |
| **Authentication**               | Yes                        |
| **Authorization**                | No                         |
| **Caching**                      | No                         |
| **Audit**                        | Yes                        |
| **Synchronous/Asynchronous**     | Synchronous                |
| **Number of request per second** |                            |
| **Idempotency**                  | No                         |
| **Pagination**                   | No                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Write Heavy                |
