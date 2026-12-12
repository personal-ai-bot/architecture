# General Guidelines

## Table of Contents

- [Non-Functional Requirements](#non-functional-requirements)
- [Security Guidelines](#security-guidelines)
- [API Guidelines](#api-guidelines)

## Non-Functional Requirements

| ID | Category                                            | Description                                                                     |
|----|-----------------------------------------------------|---------------------------------------------------------------------------------|
| 01 | Security                                            | All communication must use HTTPS/TLS                                            |
| 02 | Availability                                        | Target 99.9% service availability.                                              |
| 03 | Performance                                         | API response time: P95 under 500 ms, excluding external service execution time. |
| 04 | Scalability                                         | Support horizontal scaling of application component instances.                  |
| 05 | Reliability                                         | Retry transient failures without affecting the operations.                      |
| 06 | Observability                                       | Maintain structured logs, metrics and distributed traces.                       |
| 07 | Auditability                                        | Record important access and modification events for auditing purposes.          |
| 08 | Maintainability                                     | Support independent deployment and configuration of the application components. |
| 09 | Disaster recovery – RTO (Recovery Time Objective)   | 1 hour, Maximum acceptable time to restore the service after a disaster.        |
| 10 | Disaster recovery – RPO (Recovery Point Objective)  | 15 min, Maximum acceptable amount of data loss, measured in time.               |

## Security Guidelines

- All communication must use HTTPS/TLS to ensure data confidentiality and integrity.
- Data at rest must be encrypted using industry-standard encryption algorithms.
- The principle of least privilege must be applied to all access controls.
- All sensitive information, such as passwords and API keys, must be stored securely and not hard-coded in the source code.
- All user input must be validated and sanitized to prevent injection attacks.
- All APIs must implement proper authentication and authorization mechanisms, such as OAuth 2.0 or JWT.
- Regular security audits and vulnerability assessments must be conducted to identify and mitigate potential security risks.
- All third-party libraries and dependencies must be kept up to date to avoid known vulnerabilities.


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

