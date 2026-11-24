# File Management Service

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
| **Method**                       | GET                              |  
| **Endpoint**                     | `/file-management/api/v1/health` |
| **Authentication**               | No                               |
| **Authorization**                | No                               |
| **Caching**                      | No                               |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** | 1                                |
| **Idempotency**                  | Yes                              |

### FMS-API-01 File Upload (Multipart Form Data)

| Attribute                        | Value                            | 
|----------------------------------|----------------------------------|
| **Method**                       | POST                             |  
| **Endpoint**                     | `/file-management/api/v1/upload` |
| **Authentication**               | Yes                              |
| **Authorization**                | No                               |
| **Caching**                      | No                               |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous (Client Upload)      |
| **Number of request per second** |                                  |
| **Idempotency**                  | No                               |

### FMS-API-02 File Download

| Attribute                        | Value                              | 
|----------------------------------|------------------------------------|
| **Method**                       | POST                               |  
| **Endpoint**                     | `/file-management/api/v1/download` |
| **Authentication**               | Yes                                |
| **Authorization**                | No                                 |
| **Caching**                      | No                                 |
| **Audit**                        | No                                 |
| **Synchronous/Asynchronous**     | Synchronous                        |
| **Number of request per second** |                                    |
| **Idempotency**                  | No                                 |


### FMS-API-03 File Delete

| Attribute                        | Value                              | 
|----------------------------------|------------------------------------|
| **Method**                       | POST                               |  
| **Endpoint**                     | `/file-management/api/v1/delete`   |
| **Authentication**               | Yes                                |
| **Authorization**                | No                                 |
| **Caching**                      | No                                 |
| **Audit**                        | No                                 |
| **Synchronous/Asynchronous**     | Synchronous                        |
| **Number of request per second** |                                    |
| **Idempotency**                  | No                                 |
