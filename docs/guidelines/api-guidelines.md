# API Guidelines

- The following table provides a template for documenting the key attributes of an API endpoint:

| Attribute                        | Value                                                                                                                                 |
|----------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| **Protocol**                     | REST / GRAPH QL / GRPC / Web Socket / Webhook / SSE                                                                                   |
| **Method**                       | GET / PUT / POST / PATCH / DELETE / QUERY                                                                                             |
| **Endpoint**                     | `/<service-differentiator>/api/<version>/<endpoint>`                                                                                  |
| **Timeout**                      | 60 seconds                                                                                                                            |
| **Authentication**               | Yes / No                                                                                                                              |
| **Authorization**                | Yes / No                                                                                                                              |
| **Caching**                      | Yes / No                                                                                                                              |
| **Audit**                        | Yes (publish an audit event to the [Audit Details topic](../component-level-design/audit-service/readme.md#audit-details-topic)) / No |
| **Synchronous/Asynchronous**     | Synchronous / Asynchronous                                                                                                            |
| **Idempotency**                  | Yes / No                                                                                                                              |
| **Pagination**                   | Yes / No (Only for GET and QUERY)                                                                                                     |
| **Internal/External API**        | Internal / External                                                                                                                   |
| **Read/Write Heavy Operation**   | Read Heavy / Write Heavy                                                                                                              |
| **Number of request per second** | Expected peak RPS (blank if unknown)                                                                                                  |
| **Success Http Status Code**     | 200 OK / 201 CREATED / 202 ACCEPTED / 204 NO_CONTENT                                                                                  |

- Default Request Headers

| Header Name          | Required                              | Comment                                              |
|----------------------|---------------------------------------|------------------------------------------------------|
| **X-Correlation-Id** | false                                 | If not provided, generate one and use it for tracing |
| **Content-Type**     | true (for POST/PUT)                   | Must be `application/json` for JSON payloads         |
| **Accept**           | true                                  | Must be `application/json` for JSON payloads         |
| **Authorization**    | false (Must for authorized endpoints) | Must be `Bearer token` for authentication            |


- Default Response Headers

| Header Name          | Required | Comment                            |
|----------------------|----------|------------------------------------|
| **X-Correlation-Id** | true     | The correlationId used for tracing |
| **Content-Type**     | true     | Must be `application/json`         |


- **Distributed Tracing:** An `X-Correlation-Id` header must be propagated in all API requests and async messages (e.g., Kafka events) to enable end-to-end tracing and debugging.

- **Error Response Format:** All APIs must return errors in the following standard format:

```json
{
  "code": "<error_code>",
  "service": "<service_name>",
  "correlationId": "<correlation_id>",
  "timestamp": "<timestamp>",
  "error": {
    "technical_error": [
      {
        "message": "<technical error message>"
      }
    ],
    "business_error": [
      {
        "component": "<component_name>",
        "message": "<business error message>"
      }
    ]
  }
}
```

- All APIs must use standardized **Http Status** codes for common scenarios to facilitate consistent error handling across components.

| Scenario                                                       | Status code                 |
|----------------------------------------------------------------|-----------------------------|
| **Successful**                                                 | 200 (OK)                    |
| **Resource Created**                                           | 201 (CREATED)               |
| **Request accepted for asynchronous processing**               | 202 (ACCEPTED)              |
| **Successful operation without response body**                 | 204 (NO_CONTENT)            |
| **Invalid Input**                                              | 400 (BAD_REQUEST)           |
| **Authentication required / invalid**                          | 401 (UNAUTHORIZED)          |
| **Insufficient permissions**                                   | 403 (FORBIDDEN)             |
| **Resource Not Found**                                         | 404 (NOT_FOUND)             |
| **Request validation failed (optional convention)**            | 422 (UNPROCESSABLE_ENTITY)  |
| **Quota or rate limit exceeded**                               | 429 (TOO_MANY_REQUESTS)     |
| **Internal Server Error**                                      | 500 (INTERNAL_SERVER_ERROR) |
| **Dependency unavailable; request cannot be safely processed** | 503 (SERVICE_UNAVAILABLE)   |
 
- Use camelCase for all query parameters, request body fields, and response body fields. This is a common convention in JSON and helps maintain consistency across APIs.

- All external APIs must use HTTPS for secure communication. Internal APIs may use HTTP if they are not exposed to external clients, but HTTPS is recommended for all APIs to ensure data security.

- Do not expose internal implementation details in error responses.
