# General Guidelines

## Non-Functional Requirements

| ID | Category                                           | Description                                                                       |
|----|----------------------------------------------------|-----------------------------------------------------------------------------------|
| 01 | Security                                           | All communication must use HTTPS/TLS                                              |
| 02 | Availability                                       | Target 99.9% component availability.                                              |
| 03 | Performance                                        | API response time: P95 under 500 ms, excluding external component execution time. |
| 04 | Scalability                                        | Support horizontal scaling of application component instances.                    |
| 05 | Reliability                                        | Retry transient failures without affecting the operations.                        |
| 06 | Observability                                      | Maintain structured logs, metrics and distributed traces.                         |
| 07 | Auditability                                       | Record important access and modification events for auditing purposes.            |
| 08 | Maintainability                                    | Support independent deployment and configuration of the application components.   |
| 09 | Disaster recovery – RTO (Recovery Time Objective)  | 1 hour, Maximum acceptable time to restore the component after a disaster.        |
| 10 | Disaster recovery – RPO (Recovery Point Objective) | 15 min, Maximum acceptable amount of data loss, measured in time.                 |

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

- Request/response headers, distributed tracing, the error response format and HTTP status codes are defined in the [API Guidelines](../../guidelines/api-guidelines.md). Event equivalents are in the [Event Guidelines](../../guidelines/event-guidelines.md).

- **Audit Logging:** APIs must log relevant audit events for critical operations by publishing them to the [Audit Details topic](../audit-service/readme.md#audit-details-topic) (see the [Audit Component](../audit-service/readme.md)). Audit logs should include the following information:


| Property           | Description                                     |
|--------------------|-------------------------------------------------|
| **User ID**        | User Id initiating the action                   |
| **Timestamp**      | Timestamp of the event                          |
| **Action**         | Action performed (e.g., create, update, delete) |
| **Resource**       | Resource affected (e.g., resource type and ID)  |
| **Outcome**        | Outcome of the action (success or failure)      |
| **Correlation ID** | Correlation ID for tracing                      |
| **Device**         | Device information (if applicable)              |

