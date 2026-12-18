# AI Assistant Management Service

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

### AiAMS-API-00 Health Check Endpoint

| Attribute                        | Value                       |
|----------------------------------|-----------------------------|
| **Protocol**                     | REST                        |
| **Method**                       | GET                         |
| **Endpoint**                     | `/assistants/api/v1/health` |
| **Authentication**               | No                          |
| **Authorization**                | No                          |
| **Caching**                      | No                          |
| **Audit**                        | No                          |
| **Synchronous/Asynchronous**     | Synchronous                 |
| **Number of request per second** | 1                           |
| **Idempotency**                  | Yes                         |
| **Pagination**                   | No                          |
| **Internal/External**            | External                    |
| **Read/Write Heavy**             | Read Heavy                  |

### AiAMS-API-01 Register MCP

| Attribute                        | Value                             |
|----------------------------------|-----------------------------------|
| **Protocol**                     | REST                              |
| **Method**                       | POST                              |
| **Endpoint**                     | `/assistants/api/v1/register/mcp` |
| **Authentication**               | Yes                               |
| **Authorization**                | No                                |
| **Caching**                      | No                                |
| **Audit**                        | Yes                               |
| **Synchronous/Asynchronous**     | Synchronous                       |
| **Number of request per second** |                                   |
| **Idempotency**                  | No                                |
| **Pagination**                   | No                                |
| **Internal/External**            | External                          |
| **Read/Write Heavy**             | Write Heavy                       |

### AiAMS-API-02 Update Registered MCP

| Attribute                        | Value                                     |
|----------------------------------|-------------------------------------------|
| **Protocol**                     | REST                                      |
| **Method**                       | PUT                                       |
| **Endpoint**                     | `/assistants/api/v1/register/mcp/{mcpId}` |
| **Authentication**               | Yes                                       |
| **Authorization**                | No                                        |
| **Caching**                      | No                                        |
| **Audit**                        | Yes                                       |
| **Synchronous/Asynchronous**     | Synchronous                               |
| **Number of request per second** |                                           |
| **Idempotency**                  | No                                        |
| **Pagination**                   | No                                        |
| **Internal/External**            | External                                  |
| **Read/Write Heavy**             | Write Heavy                               |

- Support enable and disable of MCP, Agent, and Skills.
- Should store credentials securely.

### AiAMS-API-03 Delete Registered MCP

| Attribute                        | Value                                     |
|----------------------------------|-------------------------------------------|
| **Protocol**                     | REST                                      |
| **Method**                       | DELETE                                    |
| **Endpoint**                     | `/assistants/api/v1/register/mcp/{mcpId}` |
| **Authentication**               | Yes                                       |
| **Authorization**                | No                                        |
| **Caching**                      | No                                        |
| **Audit**                        | Yes                                       |
| **Synchronous/Asynchronous**     | Synchronous                               |
| **Number of request per second** |                                           |
| **Idempotency**                  | No                                        |
| **Pagination**                   | No                                        |
| **Internal/External**            | External                                  |
| **Read/Write Heavy**             | Write Heavy                               |

### AiAMS-API-04 Register Agent

| Attribute                        | Value                               |
|----------------------------------|-------------------------------------|
| **Protocol**                     | REST                                |
| **Method**                       | POST                                |
| **Endpoint**                     | `/assistants/api/v1/register/agent` |
| **Authentication**               | Yes                                 |
| **Authorization**                | No                                  |
| **Caching**                      | No                                  |
| **Audit**                        | Yes                                 |
| **Synchronous/Asynchronous**     | Synchronous                         |
| **Number of request per second** |                                     |
| **Idempotency**                  | No                                  |
| **Pagination**                   | No                                  |
| **Internal/External**            | External                            |
| **Read/Write Heavy**             | Write Heavy                         |

### AiAMS-API-05 Update Registered Agent

| Attribute                        | Value                                         |
|----------------------------------|-----------------------------------------------|
| **Protocol**                     | REST                                          |
| **Method**                       | PUT                                           |
| **Endpoint**                     | `/assistants/api/v1/register/agent/{agentId}` |
| **Authentication**               | Yes                                           |
| **Authorization**                | No                                            |
| **Caching**                      | No                                            |
| **Audit**                        | Yes                                           |
| **Synchronous/Asynchronous**     | Synchronous                                   |
| **Number of request per second** |                                               |
| **Idempotency**                  | No                                            |
| **Pagination**                   | No                                            |
| **Internal/External**            | External                                      |
| **Read/Write Heavy**             | Write Heavy                                   |

### AiAMS-API-06 Delete Registered Agent

| Attribute                        | Value                                         |
|----------------------------------|-----------------------------------------------|
| **Protocol**                     | REST                                          |
| **Method**                       | DELETE                                        |
| **Endpoint**                     | `/assistants/api/v1/register/agent/{agentId}` |
| **Authentication**               | Yes                                           |
| **Authorization**                | No                                            |
| **Caching**                      | No                                            |
| **Audit**                        | Yes                                           |
| **Synchronous/Asynchronous**     | Synchronous                                   |
| **Number of request per second** |                                               |
| **Idempotency**                  | No                                            |
| **Pagination**                   | No                                            |
| **Internal/External**            | External                                      |
| **Read/Write Heavy**             | Write Heavy                                   |

### AiAMS-API-07 Register Skill

| Attribute                        | Value                               |
|----------------------------------|-------------------------------------|
| **Protocol**                     | REST                                |
| **Method**                       | POST                                |
| **Endpoint**                     | `/assistants/api/v1/register/skill` |
| **Authentication**               | Yes                                 |
| **Authorization**                | No                                  |
| **Caching**                      | No                                  |
| **Audit**                        | Yes                                 |
| **Synchronous/Asynchronous**     | Synchronous                         |
| **Number of request per second** |                                     |
| **Idempotency**                  | No                                  |
| **Pagination**                   | No                                  |
| **Internal/External**            | External                            |
| **Read/Write Heavy**             | Write Heavy                         |

### AiAMS-API-08 Update Registered Skill

| Attribute                        | Value                                         |
|----------------------------------|-----------------------------------------------|
| **Protocol**                     | REST                                          |
| **Method**                       | PUT                                           |
| **Endpoint**                     | `/assistants/api/v1/register/skill/{skillId}` |
| **Authentication**               | Yes                                           |
| **Authorization**                | No                                            |
| **Caching**                      | No                                            |
| **Audit**                        | Yes                                           |
| **Synchronous/Asynchronous**     | Synchronous                                   |
| **Number of request per second** |                                               |
| **Idempotency**                  | No                                            |
| **Pagination**                   | No                                            |
| **Internal/External**            | External                                      |
| **Read/Write Heavy**             | Write Heavy                                   |

### AiAMS-API-09 Delete Registered Skill

| Attribute                        | Value                                         |
|----------------------------------|-----------------------------------------------|
| **Protocol**                     | REST                                          |
| **Method**                       | DELETE                                        |
| **Endpoint**                     | `/assistants/api/v1/register/skill/{skillId}` |
| **Authentication**               | Yes                                           |
| **Authorization**                | No                                            |
| **Caching**                      | No                                            |
| **Audit**                        | Yes                                           |
| **Synchronous/Asynchronous**     | Synchronous                                   |
| **Number of request per second** |                                               |
| **Idempotency**                  | No                                            |
| **Pagination**                   | No                                            |
| **Internal/External**            | External                                      |
| **Read/Write Heavy**             | Write Heavy                                   |

