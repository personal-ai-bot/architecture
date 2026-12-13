# Notification Management Service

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

### NMS-API-00 Health Check Endpoint

| Attribute                        | Value                          | 
|----------------------------------|--------------------------------|
| **Method**                       | GET                            |  
| **Endpoint**                     | `/notifications/api/v1/health` |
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

### NMS-API-01 Send Email Notification

| Attribute                        | Value                              | 
|----------------------------------|------------------------------------|
| **Method**                       | POST                               |  
| **Endpoint**                     | `/notifications/api/v1/send-email` |
| **Authentication**               | Yes                                |
| **Authorization**                | No                                 |
| **Caching**                      | No                                 |
| **Audit**                        | No                                 |
| **Synchronous/Asynchronous**     | Synchronous                        |
| **Number of request per second** |                                    |
| **Idempotency**                  | No                                 |
| **Pagination**                   | No                                 |
| **Internal/External**            | Internal                           |
| **Read/Write Heavy**             | Write Heavy                        |
