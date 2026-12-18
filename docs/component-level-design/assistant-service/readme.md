# Assistant Component

## Introduction

- The Assistant Component manages user-configured assistant artifacts: MCP server registrations, Agents and Skills.
- It provides validated, authorized and enabled artifact configurations to Orchestration Component during AI execution.

!!! warning

    A successful connectivity test does not prove that an MCP server or Agent is safe. A reachable server can still expose malicious or unsafe tools. For the MVP, use a curated/allowlisted catalog and restrict what can be invoked.

---

## Requirements

### Functional Requirements

| ID | Description                                                                                     |
|----|-------------------------------------------------------------------------------------------------|
| 01 | Create, retrieve, update, enable, disable and delete MCP configurations                         |
| 02 | Create, retrieve, update, enable, disable and delete Agent configurations                       |
| 03 | Upload, retrieve, update, enable, disable and delete Skill files and metadata                   |
| 04 | Validate MCP and Agent connectivity/configuration before creation or update                     |
| 05 | Discover tools exposed by registered MCP servers                                                |
| 06 | Provide a consolidated API to retrieve a user's enabled artifacts (for Orchestration Component) |
| 07 | Enforce artifact ownership and access permissions                                               |
| 08 | Enforce applicable subscription restrictions when users create or enable artifacts              |
| 09 | Store references to integration secrets securely                                                |
| 10 | Support individual users and user-owned artifacts (MVP)                                         |
| 11 | Initially allow only public/curated MCP servers and Agents (MVP)                                |
| 12 | Support Skill file upload to object storage (MVP)                                               |

!!! note

    MVP scope defers comprehensive automated malicious-content/security analysis to a later phase, but does not defer basic security controls, ownership checks or safe network-access protections (see the Non-Functional Requirements below).

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). List only component-specific NFRs here.

| ID | Category      | Description                                                                                                                                                                   |
|----|---------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Security      | Allowlist approved public MCP/Agent sources for the MVP                                                                                                                       |
| 02 | Security      | Prevent server-side request forgery (SSRF), including access to loopback, private, link-local and cloud metadata addresses                                                    |
| 03 | Security      | Revalidate DNS resolution and destination addresses to reduce DNS-rebinding risk                                                                                              |
| 04 | Security      | Restrict outbound network access to approved destinations and ports                                                                                                           |
| 05 | Security      | Never execute untrusted code inside the main application process                                                                                                              |
| 06 | Resilience    | Apply connection, response-size and execution time limits                                                                                                                     |
| 07 | Security      | Store credentials in a secrets manager; encrypt and restrict access                                                                                                           |
| 08 | Security      | Never return secret values from artifact APIs                                                                                                                                 |
| 09 | Security      | Enforce least-privilege access to discovered tools and resources                                                                                                              |
| 10 | Auditability  | Record audit information for create, update, enable, disable and delete operations                                                                                            |
| 11 | Authorization | Derive user identity from the validated access token; never trust a request-body `userId`                                                                                     |
| 12 | Authorization | Verify ownership for every read, update, enable, disable and delete operation                                                                                                 |
| 13 | Authorization | Return only artifacts the caller is authorized to use; Orchestration Component must receive only enabled artifacts that are authorized for the current user                   |
| 14 | Authorization | Check subscription restrictions server-side before creating or enabling artifacts where plan limits apply; do not rely solely on the UI to enforce artifact or feature access |
| 15 | Security      | Apply file-size limits, content-type validation, malware scanning when available, and object access controls for Skill files                                                  |

---

## Responsibility and boundary definition

### Assistant Component responsibilities

- Manage the lifecycle (create, retrieve, update, enable, disable, delete) of MCP, Agent and Skill artifacts.
- Validate MCP and Agent configuration and connectivity, and discover MCP tools.
- Validate Skill files and upload them to object storage.
- Persist artifact metadata, non-secret configuration and secret references.
- Enforce ownership, access permissions and subscription restrictions.
- Return enabled, authorized artifacts and required non-secret configuration to Orchestration Component.

### Boundary definition

- Orchestration Component uses the artifacts within the permitted execution boundary. The Assistant Component does not execute AI conversations or model inference.
- Conversation messages and feedback are persisted by Conversation Component, not here.
- Subscription plans and payments are managed by Subscription Component.
- Notifications are sent by Notification Component.
- Credentials live in the Secret Provider. The Assistant Component stores references only and is not a general-purpose secrets manager.
- Skill files live in object storage. PostgreSQL holds metadata and the object key only.
- Client-side validation is not treated as an authorization boundary.

---

## Technology and architecture decisions

### Technology Decisions

| Sl No | Decision Area            | Decision Taken                                                          |
|-------|--------------------------|-------------------------------------------------------------------------|
| 01    | Backend framework        | Java, Spring Boot                                                       |
| 02    | Database                 | AWS RDS (PostgreSQL) for artifact metadata                              |
| 03    | Cache                    | Redis                                                                   |
| 04    | Secret Management        | AWS Secrets Manager (integration credentials; provider to be confirmed) |
| 05    | Configuration Management | AWS Parameter Store                                                     |
| 06    | Skill file storage       | Object storage                                                          |

!!! note

    No Kafka topics are defined for the Assistant Component, so the Messaging Provider row is omitted. See [Open Questions](#open-questions).

### Architecture Decisions

| Sl No | Decision Area                                    | Decision Taken                            |
|-------|--------------------------------------------------|-------------------------------------------|
| 01    | Component architecture                           | Microservices                             |
| 02    | API communication                                | REST APIs (Synchronous and Asynchronous)  |
| 03    | Public/client-facing APIs                        | HTTP (REST)                               |
| 04    | Internal synchronous component-to-component APIs | gRPC (calls from Orchestration Component) |

### Assistant Component Decisions

| Sl No | Decision Area           | Decision Taken                                                                                                                                   |
|-------|-------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| 01    | Resource naming         | Use consistent plural resource names (`mcps`, `agents`, `skills`)                                                                                |
| 02    | State changes           | Use PATCH (`{"enabled": true}`) to enable or disable an artifact                                                                                 |
| 03    | Identifiers             | UUIDv7 for all generated identifiers                                                                                                             |
| 04    | Skill content           | Skill file in object storage; PostgreSQL stores metadata and object key, not file bytes                                                          |
| 05    | MCP content             | The initial design does not retain raw MCP BLOB content. Security-analysis snapshots and historical versions can be introduced later if required |
| 06    | Secrets                 | Store secret references only; never store secret values in Agent/MCP configuration or PostgreSQL BLOB columns                                    |
| 07    | MVP artifact sources    | Curated/allowlisted catalog of public MCP servers and Agents                                                                                     |
| 08    | Connectivity validation | Performed before create/update with strict timeouts and safe network restrictions; not a security certification                                  |
| 09    | Future enhancement      | Artifact versioning and security revalidation are considered as a later enhancement                                                              |

---

## Detailed Design

### Database Design

#### Chosen Database

| Attribute                             | Requirement                   |
|---------------------------------------|-------------------------------|
| **ACID**                              | Yes                           |
| **CAP**                               | Consistency over Availability |
| **Structured / Unstructured**         | Structured                    |
| **Read Heavy / Write Heavy**          | Read Heavy                    |
| **High Availability**                 | Yes                           |
| **Multi-AZ support**                  | Required                      |
| **Read Replicas**                     | Required                      |
| **Automated backups**                 | Required                      |
| **Point in time recovery**            | Required                      |
| **Encryption at rest and in transit** | Required                      |
| **Multi-region disaster recovery**    | Required                      |

- PostgreSQL is the initial metadata database for artifact metadata and configuration.
- Artifact data is structured, user-owned metadata that needs strong consistency for ownership and enable/disable state.
- The workload is read-oriented: Orchestration Component retrieves enabled artifacts during conversation execution, while artifact changes are comparatively infrequent.
- Large Skill files and secret values are not stored in PostgreSQL; they live in object storage and the Secret Provider respectively.
- We can go with Amazon RDS for PostgreSQL for the Assistant Component database.

#### Entity Relationship Diagram

```mermaid
erDiagram
    MCPS {
        UUID ID PK
        UUID USER_ID
        VARCHAR NAME
        VARCHAR URL
        BOOLEAN ENABLED
        JSONB CONFIGURATION
        VARCHAR SECRET_REFERENCE
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
    AGENTS {
        UUID ID PK
        UUID USER_ID
        VARCHAR NAME
        JSONB CONFIGURATION
        BOOLEAN ENABLED
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
    SKILLS {
        UUID ID PK
        UUID USER_ID
        VARCHAR NAME
        VARCHAR OBJECT_KEY
        BOOLEAN ENABLED
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
```

!!! note

    The three tables have no foreign keys between them. `USER_ID` references the owner identity managed by Identity Component (no cross-component FK). Agent references to MCPs and Skills are held inside the Agent `CONFIGURATION` and validated by the component.

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, JSONB, TEXT). Blank sizes are not decided yet (see [Open Questions](#open-questions)).

##### **1. MCPS**

| Column           | Data Type   | Size | Constraint   | Description                                                |
|------------------|-------------|------|--------------|------------------------------------------------------------|
| ID               | UUID        | -    | PK, NOT NULL | UUIDv7, unique identifier                                  |
| USER_ID          | UUID        | -    | NOT NULL     | Owner identity reference                                   |
| NAME             | VARCHAR     |      | NOT NULL     | MCP name                                                   |
| DESCRIPTION      | TEXT        | -    | NULL         | Description                                                |
| URL              | VARCHAR     |      | NOT NULL     | MCP server endpoint                                        |
| ENABLED          | BOOLEAN     | -    | NOT NULL     | Enable/disable state                                       |
| CONFIGURATION    | JSONB       | -    | NULL         | Non-secret MCP configuration                               |
| SECRET_REFERENCE | VARCHAR     |      | NULL         | Reference to credentials in a secrets manager, if required |
| CREATED_AT       | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                                  |
| UPDATED_AT       | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp                               |

**Constraints**

| Constraint Name | Constraint Type | Definition         |
|-----------------|-----------------|--------------------|
| PK_MCPS         | PRIMARY KEY     | `PRIMARY KEY (ID)` |

**Additional Indexes**

| Index Name               | Definition                 | Purpose                                          |
|--------------------------|----------------------------|--------------------------------------------------|
| IDX_MCPS_USER_ID_ENABLED | `INDEX (USER_ID, ENABLED)` | Ownership lookups and enabled-artifact retrieval |

**Design notes:**

- The initial design does not retain raw MCP BLOB content. Security-analysis snapshots and historical versions can be introduced later if required.
- Secret values are never stored; only `SECRET_REFERENCE`.

##### **2. AGENTS**

| Column        | Data Type   | Size | Constraint   | Description                  |
|---------------|-------------|------|--------------|------------------------------|
| ID            | UUID        | -    | PK, NOT NULL | UUIDv7, unique identifier    |
| USER_ID       | UUID        | -    | NOT NULL     | Owner identity reference     |
| NAME          | VARCHAR     |      | NOT NULL     | Agent name                   |
| DESCRIPTION   | TEXT        | -    | NULL         | Description                  |
| CONFIGURATION | JSONB       | -    | NOT NULL     | Agent configuration          |
| ENABLED       | BOOLEAN     | -    | NOT NULL     | Enable/disable state         |
| CREATED_AT    | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp    |
| UPDATED_AT    | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp |

**Constraints**

| Constraint Name | Constraint Type | Definition         |
|-----------------|-----------------|--------------------|
| PK_AGENTS       | PRIMARY KEY     | `PRIMARY KEY (ID)` |

**Additional Indexes**

| Index Name                 | Definition                 | Purpose                                          |
|----------------------------|----------------------------|--------------------------------------------------|
| IDX_AGENTS_USER_ID_ENABLED | `INDEX (USER_ID, ENABLED)` | Ownership lookups and enabled-artifact retrieval |

**Design notes:**

- Do not store secret values directly in the Agent configuration.

##### **3. SKILLS**

| Column      | Data Type   | Size | Constraint   | Description                  |
|-------------|-------------|------|--------------|------------------------------|
| ID          | UUID        | -    | PK, NOT NULL | UUIDv7, unique identifier    |
| USER_ID     | UUID        | -    | NOT NULL     | Owner identity reference     |
| NAME        | VARCHAR     |      | NOT NULL     | Skill name                   |
| DESCRIPTION | TEXT        | -    | NULL         | Description                  |
| OBJECT_KEY  | VARCHAR     |      | NOT NULL     | Object storage reference     |
| ENABLED     | BOOLEAN     | -    | NOT NULL     | Enable/disable state         |
| CREATED_AT  | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp    |
| UPDATED_AT  | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp |

**Constraints**

| Constraint Name | Constraint Type | Definition         |
|-----------------|-----------------|--------------------|
| PK_SKILLS       | PRIMARY KEY     | `PRIMARY KEY (ID)` |

**Additional Indexes**

| Index Name                 | Definition                 | Purpose                                          |
|----------------------------|----------------------------|--------------------------------------------------|
| IDX_SKILLS_USER_ID_ENABLED | `INDEX (USER_ID, ENABLED)` | Ownership lookups and enabled-artifact retrieval |

**Design notes:**

- Object storage holds the Skill file. The database holds metadata and the object key, not the file bytes.

**Views**

View required: **No**. Each API reads a single artifact table filtered by owner; the consolidated artifacts response is assembled from three simple per-table queries.

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                               |
|----------------------------------|-------------------------------------|
| **Protocol**                     | REST                                |
| **Method**                       | GET                                 |
| **Endpoint**                     | `/internal/assistant/api/v1/health` |
| **Timeout**                      | 60 seconds                          |
| **Authentication**               | No                                  |
| **Authorization**                | No                                  |
| **Caching**                      | No                                  |
| **Audit**                        | No                                  |
| **Synchronous/Asynchronous**     | Synchronous                         |
| **Number of request per second** | 1                                   |
| **Idempotency**                  | Yes                                 |
| **Pagination**                   | No                                  |
| **Internal/External**            | Internal                            |
| **Read/Write Heavy**             | NA                                  |
| **Success Http Status Code**     | 200 OK                              |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```


#### Create MCP API

| Attribute                        | Value                    |
|----------------------------------|--------------------------|
| **Protocol**                     | REST                     |
| **Method**                       | POST                     |
| **Endpoint**                     | `/assistant/api/v1/mcps` |
| **Timeout**                      |                          |
| **Authentication**               | Yes                      |
| **Authorization**                | Yes                      |
| **Caching**                      | No                       |
| **Audit**                        | Yes                      |
| **Synchronous/Asynchronous**     | Synchronous              |
| **Number of request per second** |                          |
| **Idempotency**                  | No                       |
| **Pagination**                   | NA                       |
| **Internal/External**            | External                 |
| **Read/Write Heavy**             | Write Heavy              |
| **Success Http Status Code**     | 201 CREATED              |

!!! note

    Creation and update validate the endpoint and configuration and perform a connectivity check before accepting the configuration. The connectivity test must not be an unbounded synchronous operation: apply strict timeouts and safe network restrictions.

    MCP validation steps:

    - Validate URL and required configuration.
    - Verify supported protocol/transport.
    - Establish a connection using strict timeouts.
    - Discover available tools.
    - Validate tool metadata and configuration shape.
    - Store discovered tool metadata if needed for efficient retrieval.

=== "Request"

    ```json
    {
      "name": "GitHub MCP",
      "description": "Curated GitHub MCP server",
      "url": "https://mcp.example.com/github",
      "configuration": {
        "<key>": "<non-secret value>"
      }
    }
    ```

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "GitHub MCP",
      "description": "Curated GitHub MCP server",
      "url": "https://mcp.example.com/github",
      "enabled": true,
      "configuration": {
        "<key>": "<non-secret value>"
      },
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Update MCP API

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | PUT                              |
| **Endpoint**                     | `/assistant/api/v1/mcps/{mcpId}` |
| **Timeout**                      |                                  |
| **Authentication**               | Yes                              |
| **Authorization**                | Yes                              |
| **Caching**                      | No                               |
| **Audit**                        | Yes                              |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | Yes                              |
| **Pagination**                   | NA                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |
| **Success Http Status Code**     | 200 OK                           |

!!! note

    The same validation and connectivity check as [Create MCP API](#create-mcp-api) apply.

=== "Request"

    ```json
    {
      "name": "GitHub MCP",
      "description": "Curated GitHub MCP server",
      "url": "https://mcp.example.com/github",
      "configuration": {
        "<key>": "<non-secret value>"
      }
    }
    ```

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "GitHub MCP",
      "description": "Curated GitHub MCP server",
      "url": "https://mcp.example.com/github",
      "enabled": true,
      "configuration": {
        "<key>": "<non-secret value>"
      },
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Get MCP API

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | GET                              |
| **Endpoint**                     | `/assistant/api/v1/mcps/{mcpId}` |
| **Timeout**                      |                                  |
| **Authentication**               | Yes                              |
| **Authorization**                | Yes                              |
| **Caching**                      | TBD                              |
| **Audit**                        | No                               |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | Yes                              |
| **Pagination**                   | NA                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Read Heavy                       |
| **Success Http Status Code**     | 200 OK                           |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "GitHub MCP",
      "description": "Curated GitHub MCP server",
      "url": "https://mcp.example.com/github",
      "enabled": true,
      "configuration": {
        "<key>": "<non-secret value>"
      },
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Delete MCP API

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | DELETE                           |
| **Endpoint**                     | `/assistant/api/v1/mcps/{mcpId}` |
| **Timeout**                      |                                  |
| **Authentication**               | Yes                              |
| **Authorization**                | Yes                              |
| **Caching**                      | No                               |
| **Audit**                        | Yes                              |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | Yes                              |
| **Pagination**                   | NA                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |
| **Success Http Status Code**     | 204 NO_CONTENT                   |

=== "Request"

    None

=== "Response"

    None

#### Enable or Disable MCP API

| Attribute                        | Value                            |
|----------------------------------|----------------------------------|
| **Protocol**                     | REST                             |
| **Method**                       | PATCH                            |
| **Endpoint**                     | `/assistant/api/v1/mcps/{mcpId}` |
| **Timeout**                      |                                  |
| **Authentication**               | Yes                              |
| **Authorization**                | Yes                              |
| **Caching**                      | No                               |
| **Audit**                        | Yes                              |
| **Synchronous/Asynchronous**     | Synchronous                      |
| **Number of request per second** |                                  |
| **Idempotency**                  | Yes                              |
| **Pagination**                   | NA                               |
| **Internal/External**            | External                         |
| **Read/Write Heavy**             | Write Heavy                      |
| **Success Http Status Code**     | 200 OK                           |

!!! note

    Ownership is verified before the state change. Subscription restrictions are checked server-side before enabling where plan limits apply.

=== "Request"

    ```json
    {
      "enabled": true
    }
    ```

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "GitHub MCP",
      "description": "Curated GitHub MCP server",
      "url": "https://mcp.example.com/github",
      "enabled": true,
      "configuration": {
        "<key>": "<non-secret value>"
      },
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```


!!! note

    Discover MCP tools: tool discovery can be performed as part of MCP validation and/or through a dedicated operation if the UI needs to refresh discovered tools. The exact endpoint and caching behavior can be finalized with the MCP lifecycle contract.

#### Create Agent API

| Attribute                        | Value                      |
|----------------------------------|----------------------------|
| **Protocol**                     | REST                       |
| **Method**                       | POST                       |
| **Endpoint**                     | `/assistant/api/v1/agents` |
| **Timeout**                      |                            |
| **Authentication**               | Yes                        |
| **Authorization**                | Yes                        |
| **Caching**                      | No                         |
| **Audit**                        | Yes                        |
| **Synchronous/Asynchronous**     | Synchronous                |
| **Number of request per second** |                            |
| **Idempotency**                  | No                         |
| **Pagination**                   | NA                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Write Heavy                |
| **Success Http Status Code**     | 201 CREATED                |

!!! note

    Validate Agent configuration and referenced resources before create/update. The exact Agent configuration schema should be defined separately.

    Agent validation steps:

    - Validate the Agent configuration schema.
    - Validate referenced MCPs, Skills and other allowed dependencies.
    - Check that referenced artifacts belong to the user or are otherwise authorized.
    - Validate required configuration before enabling.

=== "Request"

    ```json
    {
      "name": "Research Agent",
      "description": "Curated research agent",
      "configuration": {
        "<key>": "<agent configuration, schema to be defined>"
      }
    }
    ```

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Research Agent",
      "description": "Curated research agent",
      "configuration": {
        "<key>": "<agent configuration, schema to be defined>"
      },
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Update Agent API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | PUT                                  |
| **Endpoint**                     | `/assistant/api/v1/agents/{agentId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | No                                   |
| **Audit**                        | Yes                                  |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |
| **Success Http Status Code**     | 200 OK                               |

!!! note

    The same validation as [Create Agent API](#create-agent-api) applies.

=== "Request"

    ```json
    {
      "name": "Research Agent",
      "description": "Curated research agent",
      "configuration": {
        "<key>": "<agent configuration, schema to be defined>"
      }
    }
    ```

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Research Agent",
      "description": "Curated research agent",
      "configuration": {
        "<key>": "<agent configuration, schema to be defined>"
      },
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Get Agent API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | GET                                  |
| **Endpoint**                     | `/assistant/api/v1/agents/{agentId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | TBD                                  |
| **Audit**                        | No                                   |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Read Heavy                           |
| **Success Http Status Code**     | 200 OK                               |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Research Agent",
      "description": "Curated research agent",
      "configuration": {
        "<key>": "<agent configuration, schema to be defined>"
      },
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Delete Agent API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | DELETE                               |
| **Endpoint**                     | `/assistant/api/v1/agents/{agentId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | No                                   |
| **Audit**                        | Yes                                  |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |
| **Success Http Status Code**     | 204 NO_CONTENT                       |

=== "Request"

    None

=== "Response"

    None

#### Enable or Disable Agent API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | PATCH                                |
| **Endpoint**                     | `/assistant/api/v1/agents/{agentId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | No                                   |
| **Audit**                        | Yes                                  |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |
| **Success Http Status Code**     | 200 OK                               |

!!! note

    Ownership is verified before the state change. Subscription restrictions are checked server-side before enabling where plan limits apply.

=== "Request"

    ```json
    {
      "enabled": true
    }
    ```

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Research Agent",
      "description": "Curated research agent",
      "configuration": {
        "<key>": "<agent configuration, schema to be defined>"
      },
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```


#### Create Skill API

| Attribute                        | Value                      |
|----------------------------------|----------------------------|
| **Protocol**                     | REST                       |
| **Method**                       | POST                       |
| **Endpoint**                     | `/assistant/api/v1/skills` |
| **Timeout**                      |                            |
| **Authentication**               | Yes                        |
| **Authorization**                | Yes                        |
| **Caching**                      | No                         |
| **Audit**                        | Yes                        |
| **Synchronous/Asynchronous**     | Synchronous                |
| **Number of request per second** |                            |
| **Idempotency**                  | No                         |
| **Pagination**                   | NA                         |
| **Internal/External**            | External                   |
| **Read/Write Heavy**             | Write Heavy                |
| **Success Http Status Code**     | 201 CREATED                |

!!! note

    Skill content is uploaded to object storage. PostgreSQL stores its metadata and object reference. Validate file type, size and content according to the accepted Skill format.

=== "Request"

    Skill file and metadata (name, description). Upload format is to be decided, see [Open Questions](#open-questions).

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Meeting Notes Skill",
      "description": "Summarises meeting notes",
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Update Skill API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | PUT                                  |
| **Endpoint**                     | `/assistant/api/v1/skills/{skillId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | No                                   |
| **Audit**                        | Yes                                  |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |
| **Success Http Status Code**     | 200 OK                               |

!!! note

    Skill content is uploaded to object storage. PostgreSQL stores its metadata and object reference. Validate file type, size and content according to the accepted Skill format.

=== "Request"

    Skill file and metadata (name, description). Upload format is to be decided, see [Open Questions](#open-questions).

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Meeting Notes Skill",
      "description": "Summarises meeting notes",
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Get Skill API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | GET                                  |
| **Endpoint**                     | `/assistant/api/v1/skills/{skillId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | TBD                                  |
| **Audit**                        | No                                   |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Read Heavy                           |
| **Success Http Status Code**     | 200 OK                               |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Meeting Notes Skill",
      "description": "Summarises meeting notes",
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```

#### Delete Skill API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | DELETE                               |
| **Endpoint**                     | `/assistant/api/v1/skills/{skillId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | No                                   |
| **Audit**                        | Yes                                  |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |
| **Success Http Status Code**     | 204 NO_CONTENT                       |

=== "Request"

    None

=== "Response"

    None

#### Enable or Disable Skill API

| Attribute                        | Value                                |
|----------------------------------|--------------------------------------|
| **Protocol**                     | REST                                 |
| **Method**                       | PATCH                                |
| **Endpoint**                     | `/assistant/api/v1/skills/{skillId}` |
| **Timeout**                      |                                      |
| **Authentication**               | Yes                                  |
| **Authorization**                | Yes                                  |
| **Caching**                      | No                                   |
| **Audit**                        | Yes                                  |
| **Synchronous/Asynchronous**     | Synchronous                          |
| **Number of request per second** |                                      |
| **Idempotency**                  | Yes                                  |
| **Pagination**                   | NA                                   |
| **Internal/External**            | External                             |
| **Read/Write Heavy**             | Write Heavy                          |
| **Success Http Status Code**     | 200 OK                               |

!!! note

    Ownership is verified before the state change. Subscription restrictions are checked server-side before enabling where plan limits apply.

=== "Request"

    ```json
    {
      "enabled": true
    }
    ```

=== "Response"

    ```json
    {
      "id": "01937a4e-8f2c-7c3a-9b1d-4e5f6a7b8c9d",
      "name": "Meeting Notes Skill",
      "description": "Summarises meeting notes",
      "enabled": true,
      "createdAt": "2026-01-15T10:30:00Z",
      "updatedAt": "2026-01-15T10:30:00Z"
    }
    ```


#### Retrieve Enabled Artifacts API

| Attribute                        | Value                                         |
|----------------------------------|-----------------------------------------------|
| **Protocol**                     | REST (public), gRPC (Orchestration Component) |
| **Method**                       | GET                                           |
| **Endpoint**                     | `/assistant/api/v1/artifacts`                 |
| **Timeout**                      |                                               |
| **Authentication**               | Yes                                           |
| **Authorization**                | Yes                                           |
| **Caching**                      | TBD                                           |
| **Audit**                        | No                                            |
| **Synchronous/Asynchronous**     | Synchronous                                   |
| **Number of request per second** |                                               |
| **Idempotency**                  | Yes                                           |
| **Pagination**                   | No                                            |
| **Internal/External**            | External and Internal                         |
| **Read/Write Heavy**             | Read Heavy                                    |
| **Success Http Status Code**     | 200 OK                                        |

!!! note

    Orchestration Component calls this operation over gRPC (internal synchronous call). The HTTP path describes the public resource contract.

    The endpoint returns the configuration needed by Orchestration Component, not secret values. Secret references may be resolved only through a trusted server-side mechanism with least-privilege access.

=== "Request"

    None

=== "Response"

    ```json
    {
      "mcps": [],
      "agents": [],
      "skills": []
    }
    ```


### Topic Specifications

NA. The Assistant Component neither produces nor consumes Kafka topics.

### Scheduled Jobs

No cleanup scheduler is required for the MVP unless object-storage upload workflows create temporary or abandoned files. The jobs below are potential later (post-MVP) jobs; their operational attributes are not decided yet.

#### ASST-BG-01 Artifact revalidation

| Attribute                     | Value                                                                                                                 |
|-------------------------------|-----------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Artifact revalidation                                                                                                 |
| **Purpose**                   | Periodically recheck configured MCP endpoints and security status                                                     |
| **Description**               | Recheck configured MCP endpoints and their security status. Post-MVP                                                  |
| **Interval / Schedule**       | TBD                                                                                                                   |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                            |
| **Leader election required**  | TBD                                                                                                                   |
| **Execution Mode**            | TBD                                                                                                                   |
| **Distributed Lock Required** | TBD                                                                                                                   |
| **Execution Timeout**         | TBD                                                                                                                   |
| **Retry Policy**              | TBD                                                                                                                   |
| **Failure Handling**          | Do not automatically disable an artifact solely because a temporary connectivity check fails without a defined policy |
| **Idempotency**               | TBD                                                                                                                   |
| **Batch Size**                | TBD                                                                                                                   |
| **Concurrency**               | TBD                                                                                                                   |
| **Monitoring and Alerting**   | TBD                                                                                                                   |
| **Audit**                     | TBD                                                                                                                   |

#### ASST-BG-02 Orphaned object cleanup

| Attribute                     | Value                                                                                                                                                                                              |
|-------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Orphaned object cleanup                                                                                                                                                                            |
| **Purpose**                   | Remove unreferenced Skill objects after a safe retention window                                                                                                                                    |
| **Description**               | Delete Skill objects in object storage that are not referenced by any `SKILLS.OBJECT_KEY`, after a safe retention window. Post-MVP, or MVP if upload workflows create temporary or abandoned files |
| **Interval / Schedule**       | TBD                                                                                                                                                                                                |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                                                                                         |
| **Leader election required**  | TBD                                                                                                                                                                                                |
| **Execution Mode**            | TBD                                                                                                                                                                                                |
| **Distributed Lock Required** | TBD                                                                                                                                                                                                |
| **Execution Timeout**         | TBD                                                                                                                                                                                                |
| **Retry Policy**              | TBD                                                                                                                                                                                                |
| **Failure Handling**          | TBD                                                                                                                                                                                                |
| **Idempotency**               | TBD                                                                                                                                                                                                |
| **Batch Size**                | TBD                                                                                                                                                                                                |
| **Concurrency**               | TBD                                                                                                                                                                                                |
| **Monitoring and Alerting**   | TBD                                                                                                                                                                                                |
| **Audit**                     | TBD                                                                                                                                                                                                |

#### ASST-BG-03 Secret reference audit

| Attribute                     | Value                                                                                                               |
|-------------------------------|---------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Secret/reference audit                                                                                              |
| **Purpose**                   | Detect invalid or revoked secret references                                                                         |
| **Description**               | Check `MCPS.SECRET_REFERENCE` values against the Secret Provider and detect invalid or revoked references. Post-MVP |
| **Interval / Schedule**       | TBD                                                                                                                 |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                          |
| **Leader election required**  | TBD                                                                                                                 |
| **Execution Mode**            | TBD                                                                                                                 |
| **Distributed Lock Required** | TBD                                                                                                                 |
| **Execution Timeout**         | TBD                                                                                                                 |
| **Retry Policy**              | TBD                                                                                                                 |
| **Failure Handling**          | TBD                                                                                                                 |
| **Idempotency**               | TBD                                                                                                                 |
| **Batch Size**                | TBD                                                                                                                 |
| **Concurrency**               | TBD                                                                                                                 |
| **Monitoring and Alerting**   | TBD                                                                                                                 |
| **Audit**                     | TBD                                                                                                                 |

### Sequence Diagrams

#### Create or Update Artifact Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant AC as Assistant Service
    participant Ext as MCP Server / Agent Endpoint
    participant OS as Object Storage
    participant DB as PostgreSQL

    User->>Client: Submit MCP, Agent or Skill create/update
    Client->>AC: POST or PUT /assistant/api/v1/{mcps|agents|skills}
    AC->>AC: Authenticate caller, check ownership/permissions
    AC->>AC: Validate configuration
    alt MCP or Agent
        AC->>Ext: Connectivity check (strict timeouts, safe network restrictions)
        Ext-->>AC: Connection result and discovered tools (MCP)
    end
    AC->>AC: Apply MVP allowlist and basic security restrictions
    alt Skill
        AC->>AC: Validate file type, size and content
        AC->>OS: Upload Skill file
        OS-->>AC: Object key
    end
    alt Validation succeeded
        AC->>DB: Persist artifact metadata and secret references
        DB-->>AC: Persisted
        AC-->>Client: 201 CREATED / 200 OK with artifact metadata
    else Validation failed
        AC-->>Client: Error response
    end
```

1. User submits an MCP, Agent or Skill create/update request.
2. Assistant Component authenticates the caller and checks ownership/permissions.
3. Assistant Component validates the configuration and performs the required connectivity checks (MCP and Agent), including MCP tool discovery.
4. Assistant Component applies the MVP allowlist and basic security restrictions.
5. For Skills, Assistant Component validates the file and uploads it to object storage.
6. Assistant Component persists artifact metadata and secret references in PostgreSQL.
7. Assistant Component returns the artifact metadata to the client.

#### Enable or Disable Artifact Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant AC as Assistant Service
    participant Sub as Subscription Service
    participant DB as PostgreSQL

    User->>Client: Enable or disable an artifact
    Client->>AC: PATCH /assistant/api/v1/{mcps|agents|skills}/{id}
    AC->>DB: Load artifact
    DB-->>AC: Artifact
    AC->>AC: Verify ownership
    alt Enable request
        AC->>AC: Validate required configuration
        AC->>Sub: Check subscription restrictions (where plan limits apply)
        Sub-->>AC: Allowed / not allowed
    end
    alt Allowed
        AC->>DB: Update ENABLED
        AC-->>Client: 200 OK with artifact metadata
    else Not allowed
        AC-->>Client: Error response
    end
```

1. User enables or disables an MCP, Agent or Skill.
2. Assistant Component loads the artifact and verifies ownership.
3. When enabling, Assistant Component validates required configuration and checks subscription restrictions server-side where plan limits apply.
4. Assistant Component updates the enable/disable state, records audit information, and returns the artifact metadata.

#### Retrieve Enabled Artifacts Flow

```mermaid
sequenceDiagram
    autonumber
    participant OC as Orchestration Service
    participant AC as Assistant Service
    participant DB as PostgreSQL

    OC->>AC: gRPC retrieve enabled artifacts (current user)
    AC->>AC: Authenticate caller, derive user identity
    AC->>DB: Query enabled MCPS, AGENTS, SKILLS for user
    DB-->>AC: Enabled artifacts
    AC-->>OC: Enabled, authorized artifacts and non-secret configuration
    OC->>OC: Use artifacts within the permitted execution boundary
```

1. During conversation execution, Orchestration Component calls Assistant Component.
2. Assistant Component derives the user identity and loads the user's enabled artifacts.
3. Assistant Component returns enabled, authorized artifacts and required non-secret configuration. Secret values are never returned.
4. Orchestration Component uses the artifacts within the permitted execution boundary.

---

## Dependencies

### Application Components

| Attribute               | Description                                                         |
|-------------------------|---------------------------------------------------------------------|
| Orchestration Component | Consumer of enabled artifacts (gRPC)                                |
| Subscription Component  | Subscription restriction checks when creating or enabling artifacts |

### Infrastructure Providers

| Attribute                     | Description                                                           |
|-------------------------------|-----------------------------------------------------------------------|
| Secret Provider               | For central secret management and MCP/integration credentials         |
| Configuration Provider        | For central configuration management                                  |
| SQL Database                  | For storing artifact metadata and configuration (PostgreSQL)          |
| Object Storage                | For storing Skill files                                               |
| Distributed Cache             | For caching assistant configuration (Redis)                           |
| MCP Servers / Agent endpoints | Curated public MCP servers and Agents validated and used as artifacts |

---

## Open Questions

Carried over from the source Open Decisions:

- Exact MCP transport/protocols supported in the MVP.
- Exact Agent configuration format and validation rules.
- Whether discovered MCP tool metadata is persisted or discovered on demand.
- Skill file format, size limit and versioning.
- Secrets Manager provider and secret rotation behavior.
- Subscription limits for number of MCPs, Agents and Skills.
- Future security scanning, artifact provenance and periodic revalidation policy.

Gaps found while restructuring:

- Discover MCP tools: dedicated endpoint, request/response and caching behavior are not defined.
- Number of requests per second and timeouts for all business APIs are not stated.
- Success status codes were not stated in the source; the values used (`201 CREATED`, `200 OK`, `204 NO_CONTENT`) follow the API guidelines and need confirmation.
- Idempotency mechanism for the Create APIs (e.g. `Idempotency-Key` header or a unique `USER_ID` + `NAME` constraint) is not defined.
- Caching for the Get and Retrieve Enabled Artifacts APIs is not decided (HLA lists assistant configuration as a Distributed Cache candidate).
- Whether Retrieve Enabled Artifacts needs pagination.
- Request/response payloads are derived from the data model; the final contract, and how MCP credentials are submitted (which produces `SECRET_REFERENCE`), are not defined.
- Skill upload request format (e.g. multipart vs pre-signed URL).
- Delete semantics: soft vs hard delete, removal of the Skill object and the secret, and handling of Agents that reference a deleted MCP/Skill.
- `VARCHAR` sizes for `NAME`, `URL`, `SECRET_REFERENCE`, `OBJECT_KEY`, and whether names must be unique per user.
- Mechanism for subscription restriction checks (which Subscription Component API) and the gRPC contract with Orchestration Component.
- Whether any Kafka events are needed (e.g. artifact disabled/deleted for downstream cache invalidation).
- Operational attributes of the post-MVP jobs (schedule, locking, retry, batch size).
- Retention for artifact data (PD-05 states 180 days for conversations, files and similar data).
