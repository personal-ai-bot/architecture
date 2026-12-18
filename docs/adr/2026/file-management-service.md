# File Management Component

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

### FMS-API-00 Health Check Endpoint

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | GET                              |
| **Endpoint**                     | `/file-management/api/v1/health` |
| **Authentication**               | No                               |
| **Authorization**                | No                               |
| **Caching**                      | No                               |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** | 1                                |
| **Idempotency**                  | Yes                              |
| **Pagination**                   | No                               |
| **Internal/External**            | Internal                         |
| **Read/Write Heavy**             | Read Heavy                       |

### FMS-API-01 File Upload (Multipart Form Data)

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | POST                             |
| **Endpoint**                     | `/file-management/api/v1/upload` |
| **Authentication**               | Yes                              |
| **Authorization**                | No                               |
| **Caching**                      | No                               |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous (Client Upload)      |
| **Number of request per second** |                                  |
| **Idempotency**                  | No                               |
| **Pagination**                   | No                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |

### FMS-API-02 File Download

| Attribute                        | Value                              |
|----------------------------------|------------------------------------|
| **Protocol**                     | REST                               |
| **Method**                       | POST                               |
| **Endpoint**                     | `/file-management/api/v1/download` |
| **Authentication**               | Yes                                |
| **Authorization**                | No                                 |
| **Caching**                      | No                                 |
| **Audit**                        | No                                 |
| **Synchronous/Asynchronous**     | Synchronous                        |
| **Number of request per second** |                                    |
| **Idempotency**                  | No                                 |
| **Pagination**                   | No                                 |
| **Internal/External**            | External                           |
| **Read/Write Heavy**             | Read Heavy                         |


### FMS-API-03 File Delete

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | POST                             |
| **Endpoint**                     | `/file-management/api/v1/delete` |
| **Authentication**               | Yes                              |
| **Authorization**                | No                               |
| **Caching**                      | No                               |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | No                               |
| **Pagination**                   | No                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |

### FMS-API-04 File Upload (Presigned URL)

| Attribute                        | Value                                      |
|----------------------------------|--------------------------------------------|
| **Protocol**                     | REST                                       |
| **Method**                       | PUT                                        |
| **Endpoint**                     | `/file-management/api/v1/presigned/upload` |
| **Authentication**               | Yes                                        |
| **Authorization**                | No                                         |
| **Caching**                      | No                                         |
| **Audit**                        | No                                         |
| **Synchronous/Asynchronous**     | Synchronous (Client Upload)                |
| **Number of request per second** |                                            |
| **Idempotency**                  | No                                         |
| **Pagination**                   | No                                         |
| **Internal/External**            | External                                   |
| **Read/Write Heavy**             | Write Heavy                                |

### FMS-API-05 File Download (Presigned URL)

| Attribute                        | Value                                        |
|----------------------------------|----------------------------------------------|
| **Protocol**                     | REST                                         |
| **Method**                       | GET                                          |
| **Endpoint**                     | `/file-management/api/v1/presigned/download` |
| **Authentication**               | Yes                                          |
| **Authorization**                | No                                           |
| **Caching**                      | No                                           |
| **Audit**                        | No                                           |
| **Synchronous/Asynchronous**     | Synchronous                                  |
| **Number of request per second** |                                              |
| **Idempotency**                  | No                                           |
| **Pagination**                   | No                                           |
| **Internal/External**            | External                                     |
| **Read/Write Heavy**             | Read Heavy                                   |


### FMS-API-06 File Delete (Presigned URL)

| Attribute                        | Value                                      |
|----------------------------------|--------------------------------------------|
| **Protocol**                     | REST                                       |
| **Method**                       | DELETE                                     |
| **Endpoint**                     | `/file-management/api/v1/presigned/delete` |
| **Authentication**               | Yes                                        |
| **Authorization**                | No                                         |
| **Caching**                      | No                                         |
| **Audit**                        | No                                         |
| **Synchronous/Asynchronous**     | Synchronous                                |
| **Number of request per second** |                                            |
| **Idempotency**                  | No                                         |
| **Pagination**                   | No                                         |
| **Internal/External**            | External                                   |
| **Read/Write Heavy**             | Write Heavy                                |

