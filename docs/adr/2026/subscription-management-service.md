# Subscription Management Service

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

### SMS-API-00 Health Check Endpoint

| Attribute                        | Value                         | 
|----------------------------------|-------------------------------|
| **Method**                       | GET                           |  
| **Endpoint**                     | `/entitlements/api/v1/health` |
| **Authentication**               | No                            |
| **Authorization**                | No                            |
| **Caching**                      | No                            |
| **Audit**                        | No                            |
| **Synchronous/Asynchronous**     | Synchronous                   |
| **Number of request per second** | 1                             |
| **Idempotency**                  | Yes                           |
| **Public/Private Endpoint**      | Private                       |
| **Pagination**                   | No                            |
| **Internal/External**            | Internal                      |
| **Read/Write Heavy**             | Read Heavy                    |

### SMS-API-01 List Subscriptions

| Attribute                        | Value                                | 
|----------------------------------|--------------------------------------|
| **Method**                       | GET                                  |  
| **Endpoint**                     | `/entitlements/api/v1/subscriptions` |
| **Authentication**               | Yes                                  |
| **Authorization**                | No                                   |
| **Caching**                      | Yes                                  |
| **Audit**                        | No                                   |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Public/Private Endpoint**      | Public                               |
| **Pagination**                   | Yes                                  |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Read Heavy                           |

### SMS-API-02 Create/Purchase Subscriptions

| Attribute                        | Value                                                                      | 
|----------------------------------|----------------------------------------------------------------------------|
| **Method**                       | POST                                                                       |  
| **Endpoint**                     | `/entitlements/api/v1/subscription`                                        |
| **Authentication**               | Yes                                                                        |
| **Authorization**                | No                                                                         |
| **Caching**                      | No                                                                         |
| **Audit**                        | Yes                                                                        |
| **Synchronous/Asynchronous**     | Synchronous                                                                |
| **Number of request per second** |                                                                            |
| **Idempotency**                  | Yes (can't purchase same subscription twice and pay twice for same period) |
| **Public/Private Endpoint**      | Public                                                                     |
| **Pagination**                   | No                                                                         |
| **Internal/External**            | External                                                                   |
| **Read/Write Heavy**             | Write Heavy                                                                |

### SMS-API-03 Upgrade/Downgrade/Cancel Subscriptions

| Attribute                        | Value                                                | 
|----------------------------------|------------------------------------------------------|
| **Method**                       | PUT                                                  |  
| **Endpoint**                     | `/entitlements/api/v1/subscription/{subscriptionId}` |
| **Authentication**               | Yes                                                  |
| **Authorization**                | No                                                   |
| **Caching**                      | No                                                   |
| **Audit**                        | No                                                   |
| **Synchronous/Asynchronous**     | Synchronous                                          |
| **Number of request per second** |                                                      |
| **Idempotency**                  | Yes                                                  |
| **Public/Private Endpoint**      | Public                                               |
| **Pagination**                   | No                                                   |
| **Internal/External**            | External                                             |
| **Read/Write Heavy**             | Write Heavy                                          |

## Background JOB

### SMS-BG-00 Subscription Expiration Job

| Attribute                        | Value                                                            | 
|----------------------------------|------------------------------------------------------------------|
| **Description**                  | Subscription Expiration Job                                      |  
| **Interval**                     | Once Per Day                                                     |
| **Comment**                      | Mark the subscription as expired and send an email to the user   |
