# General Guidelines

## Table of Contents

- [API Guidelines](#api-guidelines)

## API Guidelines

- Default Request Headers

| Header Name          | Required            | Comment                                              |
|----------------------|---------------------|------------------------------------------------------|
| **X-Correlation-Id** | false               | If not provided, generate one and use it for tracing |
| **Content-Type**     | true (for POST/PUT) | Must be `application/json` for JSON payloads         |
| **Accept**           | true                | Must be `application/json` for JSON payloads         |
| **Authorization**    | false               | Must be `Bearer token` for authentication            |


- Default Response Headers

| Header Name          | Required | Comment                              |
|----------------------|----------|--------------------------------------|
| **X-Correlation-Id** | true     | The correlationId used for tracing   |
| **Content-Type**     | true     | Must be `application/json`           |
| **X-Access-Token**   | false    | Must be `Bearer token` used for flow |


- **Distributed Tracing:** An `X-Correlation-Id` header must be propagated in all API requests and async messages (e.g., Kafka events) to enable end-to-end tracing and debugging.

- **Error Response Format:** All APIs must return errors in the following standard format:

```json
{
  "error": [
    {
      "code": "<error_code>",
      "service": "<service_name>",
      "correlationId": "<correlation_id>",
      "technical_error": [
        {
          "component": "<component_name>", 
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
  ]
}
```

- **Error Codes:** All APIs must use standardized error codes for common scenarios to facilitate consistent error handling across services.


| Scenario                  | Status code                         | 
|---------------------------|-------------------------------------|
| **Invalid Input**         | 400 (BAD_REQUEST)                   |  
| **Unauthorized**          | 401 (UNAUTHORIZED)                  |
| **Forbidden**             | 403 (FORBIDDEN)                     |
| **Resource Not Found**    | 404 (NOT_FOUND)                     |
| **Internal Server Error** | 500 (INTERNAL_SERVER_ERROR)         |
 

- **Audit Logging:** APIs must log relevant audit events for critical operations. Audit logs should include the following information:


| Property            | Description                                     | 
|---------------------|-------------------------------------------------|
| **User ID**         | User Id initiating the action                   |  
| **Timestamp**       | Timestamp of the event                          |
| **Action**          | Action performed (e.g., create, update, delete) |
| **Resource**        | Resource affected (e.g., resource type and ID)  |
| **Outcome**         | Outcome of the action (success or failure)      |
| **Correlation ID**  | Correlation ID for tracing                      |
| **Device**          | Device information (if applicable)              |

