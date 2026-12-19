# Assistant Component

## Introduction

- The Assistant Component manages **workspaces** and the user-configured assistant artifacts inside them: MCP server registrations, Agents and Skills.
- A user can create several workspaces, each with its own set of MCPs, Agents and Skills for a different purpose. A workspace is a complete assistant definition: its **configuration** (default model, system prompt, temperature, memory on/off) plus its **artifacts** (MCPs, Agents, Skills). Every user has a default workspace ([Workspace Model decision](../../requirements/pending-product-decisions.md)). Every artifact and every conversation belongs to exactly one workspace.
- It provides the validated, authorized and enabled artifact configurations of a given workspace to Orchestration Component during AI execution.

!!! warning

    A successful connectivity test does not prove that an MCP server or Agent is safe. A reachable server can still expose malicious or unsafe tools. For the MVP, use a curated/allowlisted catalog and restrict what can be invoked.

---

## Requirements

### Functional Requirements

| ID | Description                                                                                                                                                                                                                                                       |
|----|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Create, retrieve, update, enable, disable and delete MCP configurations                                                                                                                                                                                           |
| 02 | Create, retrieve, update, enable, disable and delete Agent configurations                                                                                                                                                                                         |
| 03 | Upload, retrieve, update, enable, disable and delete Skill files and metadata                                                                                                                                                                                     |
| 04 | Validate MCP and Agent connectivity/configuration before creation or update                                                                                                                                                                                       |
| 05 | Discover tools exposed by registered MCP servers                                                                                                                                                                                                                  |
| 06 | Provide a consolidated API to retrieve a workspace's enabled artifacts (for Orchestration Component)                                                                                                                                                              |
| 07 | Enforce artifact ownership and access permissions                                                                                                                                                                                                                 |
| 08 | Enforce applicable subscription restrictions when users create or enable artifacts                                                                                                                                                                                |
| 09 | Store references to integration secrets securely                                                                                                                                                                                                                  |
| 10 | Support individual users and user-owned workspaces; workspace sharing is not supported ([Workspace Model decision](../../requirements/pending-product-decisions.md))                                                                                              |
| 11 | Initially allow only public/curated MCP servers and Agents (MVP)                                                                                                                                                                                                  |
| 12 | Support Skill file upload to object storage (MVP)                                                                                                                                                                                                                 |
| 13 | Create, retrieve, list, update and delete (disable) workspaces ([Workspace and Multi-Tenancy Management](../../requirements/functional/workspaces-and-assistants.md#workspace-and-multi-tenancy-management))                                                      |
| 14 | Provide every user with a default workspace ([Workspace Model decision](../../requirements/pending-product-decisions.md))                                                                                                                                         |
| 15 | Associate every MCP, Agent and Skill with exactly one workspace ([Workspace and Multi-Tenancy Management](../../requirements/functional/workspaces-and-assistants.md#workspace-and-multi-tenancy-management))                                                     |
| 16 | Create, retrieve, replace and remove a workspace's execution configuration: default model, system prompt, temperature and memory on/off (see [AI Assistant Customization](../../requirements/functional/workspaces-and-assistants.md#ai-assistant-customization)) |
| 17 | Return the workspace configuration together with the enabled artifacts in one retrieval operation for Orchestration Component                                                                                                                                     |
| 18 | Let the user enable or disable memory per workspace; memory is off until the user enables it ([AI Memory and Personalization](../../requirements/functional/knowledge-and-memory.md#ai-memory-and-personalization))                                               |

!!! note

    MVP scope defers comprehensive automated malicious-content/security analysis to a later phase, but does not defer basic security controls, ownership checks or safe network-access protections (see the Non-Functional Requirements below).

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). List only component-specific NFRs here.

| ID | Category      | Description                                                                                                                                                                                              |
|----|---------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Security      | Allowlist approved public MCP/Agent sources for the MVP                                                                                                                                                  |
| 02 | Security      | Prevent server-side request forgery (SSRF), including access to loopback, private, link-local and cloud metadata addresses                                                                               |
| 03 | Security      | Revalidate DNS resolution and destination addresses to reduce DNS-rebinding risk                                                                                                                         |
| 04 | Security      | Restrict outbound network access to approved destinations and ports                                                                                                                                      |
| 05 | Security      | Never execute untrusted code inside the main application process                                                                                                                                         |
| 06 | Resilience    | Apply connection, response-size and execution time limits                                                                                                                                                |
| 07 | Security      | Store credentials in a secrets manager; encrypt and restrict access                                                                                                                                      |
| 08 | Security      | Never return secret values from artifact APIs                                                                                                                                                            |
| 09 | Security      | Enforce least-privilege access to discovered tools and resources                                                                                                                                         |
| 10 | Auditability  | Record audit information for create, update, enable, disable and delete operations                                                                                                                       |
| 11 | Authorization | Derive user identity from the validated access token; never trust a request-body `userId`                                                                                                                |
| 12 | Authorization | Verify workspace ownership for every read, update, enable, disable and delete operation, on the workspace and on the artifact                                                                            |
| 13 | Authorization | Return only artifacts the caller is authorized to use; Orchestration Component must receive only enabled artifacts that are authorized for the current user                                              |
| 14 | Authorization | Check subscription restrictions server-side before creating or enabling artifacts where plan limits apply; do not rely solely on the UI to enforce artifact or feature access                            |
| 15 | Security      | Apply file-size limits, content-type validation, malware scanning when available, and object access controls for Skill files                                                                             |
| 16 | Isolation     | Enforce strict isolation between workspaces ([Tenant Isolation](../../requirements/security-requirements.md)): artifacts of one workspace are never returned for, or modified through, another workspace |
| 17 | Validation    | `DEFAULT_MODEL` must be a supported model the user can access; `TEMPERATURE` must be within the platform's supported range (0 to 2); `SYSTEM_PROMPT` is limited to 8,000 characters (estimate)           |
| 18 | Security      | The workspace system prompt is user-configured instructions. It is layered after, and never replaces, the platform-level system and security instructions                                                |

---

## Responsibility and boundary definition

### Assistant Component responsibilities

- Manage the lifecycle of workspaces (create, retrieve, list, update, delete as disable), including the user's default workspace.
- Manage the lifecycle (create, retrieve, update, enable, disable, delete) of MCP, Agent and Skill artifacts within a workspace.
- Manage the workspace's execution configuration (default model, system prompt, temperature, memory on/off) and validate it against the model catalog.
- Validate MCP and Agent configuration and connectivity, and discover MCP tools.
- Validate Skill files and upload them to object storage.
- Persist artifact metadata, non-secret configuration and secret references.
- Enforce ownership, access permissions and subscription restrictions.
- Return enabled, authorized artifacts and required non-secret configuration to Orchestration Component.

### Boundary definition

- Orchestration Component uses the artifacts within the permitted execution boundary. The Assistant Component does not execute AI conversations or model inference.
- Conversation messages and feedback are persisted by Conversation Component, not here. Conversation Component stores the owning `WORKSPACE_ID` as a reference; the Assistant Component remains the owner of the workspace itself.
- Subscription plans and payments are managed by Subscription Component.
- Notifications are sent by Notification Component.
- Credentials live in the Secret Provider. The Assistant Component stores references only and is not a general-purpose secrets manager.
- Skill files live in object storage. PostgreSQL holds metadata and the object key only.
- Client-side validation is not treated as an authorization boundary.

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area            | Decision Taken                                                          |
|--------------------------|-------------------------------------------------------------------------|
| Backend framework        | Java, Spring Boot                                                       |
| Database                 | AWS RDS (PostgreSQL) for artifact metadata                              |
| Cache                    | Redis                                                                   |
| Secret Management        | AWS Secrets Manager (integration credentials; provider to be confirmed) |
| Configuration Management | AWS Parameter Store                                                     |
| Skill file storage       | Object storage                                                          |

!!! note

    No Kafka topics are defined for the Assistant Component, so the Messaging Provider row is omitted. See [Open Questions](#open-questions).

### Architecture Decisions

| Decision Area                                    | Decision Taken                                                                                                                                                                                                    |
|--------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture                           | Microservices                                                                                                                                                                                                     |
| API communication                                | REST APIs (Synchronous and Asynchronous)                                                                                                                                                                          |
| Public/client-facing APIs                        | HTTP (REST)                                                                                                                                                                                                       |
| Internal synchronous component-to-component APIs | gRPC (calls from Orchestration Component)                                                                                                                                                                         |
| Asynchronous communication                       | Not used yet. The component owns and consumes no Kafka topics; all interactions are synchronous (REST for clients, gRPC for Orchestration). Revisit if downstream caches need artifact or workspace change events |

### Assistant Component Decisions

| Decision Area            | Decision Taken                                                                                                                                                                                                                                                      |
|--------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Resource naming          | Use consistent plural resource names (`mcps`, `agents`, `skills`) and `workspaces`                                                                                                                                                                                  |
| State changes            | Use PATCH (`{"enabled": true}`) to enable or disable an artifact                                                                                                                                                                                                    |
| Identifiers              | UUIDv7 for all generated identifiers                                                                                                                                                                                                                                |
| Skill content            | Skill file in object storage; PostgreSQL stores metadata and object key, not file bytes                                                                                                                                                                             |
| MCP content              | The initial design does not retain raw MCP BLOB content. Security-analysis snapshots and historical versions can be introduced later if required                                                                                                                    |
| Secrets                  | Store secret references only; never store secret values in Agent/MCP configuration or PostgreSQL BLOB columns                                                                                                                                                       |
| MVP artifact sources     | Curated/allowlisted catalog of public MCP servers and Agents                                                                                                                                                                                                        |
| Connectivity validation  | Performed before create/update with strict timeouts and safe network restrictions; not a security certification                                                                                                                                                     |
| Future enhancement       | Artifact versioning and security revalidation are considered as a later enhancement                                                                                                                                                                                 |
| Workspace scoping        | Every MCP, Agent and Skill belongs to one workspace; artifact APIs are nested under `/workspaces/{workspaceId}/` so ownership is checked on the path                                                                                                                |
| Default workspace        | Created lazily by the List Workspaces API when the user has none (`IS_DEFAULT = TRUE`); exactly one per user; it cannot be deleted                                                                                                                                  |
| Workspace deletion       | Disable only (MVP): DELETE sets `ENABLED = FALSE`. The workspace, its artifacts and its conversations are retained; no new prompts can be submitted in it                                                                                                           |
| Workspace sharing        | Not supported ([Workspace Model decision](../../requirements/pending-product-decisions.md)); the creator is the only owner                                                                                                                                          |
| Workspace configuration  | One-to-one with the workspace (`UNIQUE (WORKSPACE_ID)`); the configuration is identified by the workspace, so its APIs have no `{configurationId}`                                                                                                                  |
| Missing configuration    | Optional. When none exists, Retrieve Enabled Artifacts returns `"configuration": null` and Orchestration Component applies platform defaults, with memory off                                                                                                       |
| Single retrieval         | Configuration and enabled artifacts are returned by one operation, so Orchestration Component makes one call per prompt                                                                                                                                             |
| Memory opt-in            | Memory is off by default and enabled per workspace by the user (`enableMemory`). Orchestration Component reads and writes memory only when the flag is true, and passes it on the execution result so the Memory Component stores nothing for workspaces without it |
| Configuration versioning | Not in the MVP. Can be added later to reproduce the behavior of earlier conversations                                                                                                                                                                               |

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

=== "Diagram"

    ```mermaid
    erDiagram
        WORKSPACES ||--o| WORKSPACE_CONFIGURATIONS : "configured by"
        WORKSPACES ||--o{ MCPS : "contains"
        WORKSPACES ||--o{ AGENTS : "contains"
        WORKSPACES ||--o{ SKILLS : "contains"
        WORKSPACES {
            UUID ID PK
            UUID USER_ID "Identity-owned, no FK"
            VARCHAR NAME
            TEXT DESCRIPTION
            BOOLEAN IS_DEFAULT
            BOOLEAN ENABLED
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        WORKSPACE_CONFIGURATIONS {
            UUID ID PK
            UUID WORKSPACE_ID FK, UK
            VARCHAR DEFAULT_MODEL
            TEXT SYSTEM_PROMPT
            DECIMAL TEMPERATURE "DECIMAL(3,2)"
            BOOLEAN ENABLE_MEMORY "default FALSE"
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        MCPS {
            UUID ID PK
            UUID WORKSPACE_ID FK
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
            UUID WORKSPACE_ID FK
            VARCHAR NAME
            JSONB CONFIGURATION
            BOOLEAN ENABLED
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        SKILLS {
            UUID ID PK
            UUID WORKSPACE_ID FK
            VARCHAR NAME
            VARCHAR OBJECT_KEY
            BOOLEAN ENABLED
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
    ```

    !!! note

        `WORKSPACES` is the parent of `WORKSPACE_CONFIGURATIONS` (zero or one), `MCPS`, `AGENTS` and `SKILLS` (same database, real foreign keys). `WORKSPACES.USER_ID` references the owner identity managed by Identity Component (no cross-component FK); artifact ownership is derived through the workspace. Agent references to MCPs and Skills are held inside the Agent `CONFIGURATION` and validated by the component.

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: [`docs/er-diagram.txt`](docs/er-diagram.txt).

    ```text
    --8<-- "docs/component-level-design/assistant-service/docs/er-diagram.txt"
    ```

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, JSONB, TEXT). Blank sizes are not decided yet (see [Open Questions](#open-questions)).

##### **1. WORKSPACES**

| Column      | Data Type   | Size | Constraint              | Description                                                                                                           |
|-------------|-------------|------|-------------------------|-----------------------------------------------------------------------------------------------------------------------|
| ID          | UUID        | -    | PK, NOT NULL            | UUIDv7, unique identifier                                                                                             |
| USER_ID     | UUID        | -    | NOT NULL                | Owner identity reference; no cross-component database foreign key                                                     |
| NAME        | VARCHAR     | 100  | NOT NULL                | Workspace name                                                                                                        |
| DESCRIPTION | TEXT        | -    | NULL                    | Purpose of the workspace                                                                                              |
| IS_DEFAULT  | BOOLEAN     | -    | NOT NULL, DEFAULT FALSE | `TRUE` for the user's default workspace ([Workspace Model decision](../../requirements/pending-product-decisions.md)) |
| ENABLED     | BOOLEAN     | -    | NOT NULL, DEFAULT TRUE  | `FALSE` once the workspace is deleted (disable-only delete)                                                           |
| CREATED_AT  | TIMESTAMPTZ | -    | NOT NULL                | Record creation timestamp                                                                                             |
| UPDATED_AT  | TIMESTAMPTZ | -    | NOT NULL                | Last record update timestamp                                                                                          |

**Constraints**

| Constraint Name | Constraint Type | Definition         |
|-----------------|-----------------|--------------------|
| PK_WORKSPACES   | PRIMARY KEY     | `PRIMARY KEY (ID)` |

**Additional Indexes**

| Index Name                       | Definition                                       | Purpose                                                                |
|----------------------------------|--------------------------------------------------|------------------------------------------------------------------------|
| IDX_WORKSPACES_USER_ID_ENABLED   | `INDEX (USER_ID, ENABLED)`                       | List Workspaces API and ownership checks                               |
| UK_WORKSPACES_USER_ID_IS_DEFAULT | `UNIQUE INDEX (USER_ID) WHERE IS_DEFAULT = TRUE` | At most one default workspace per user (guards the lazy-creation race) |

**Design notes:**

- Delete is disable-only for the MVP: `ENABLED = FALSE`. Disabled workspaces are excluded from the List Workspaces API, their artifacts are not returned to Orchestration Component, and new prompts in them are rejected.
- The default workspace (`IS_DEFAULT = TRUE`) cannot be deleted or disabled.
- `IS_DEFAULT` is not in the source table; it is derived from [Workspace Model decision](../../requirements/pending-product-decisions.md) so the default workspace can be found and protected (see [Open Questions](#open-questions)).

##### **2. WORKSPACE_CONFIGURATIONS**

| Column        | Data Type    | Size | Constraint              | Description                                                                                                 |
|---------------|--------------|------|-------------------------|-------------------------------------------------------------------------------------------------------------|
| ID            | UUID         | -    | PK, NOT NULL            | UUIDv7, unique identifier                                                                                   |
| WORKSPACE_ID  | UUID         | -    | FK, UK, NOT NULL        | Owning workspace; at most one configuration per workspace                                                   |
| DEFAULT_MODEL | VARCHAR      | 100  | NULL                    | Model ID from the model catalog (e.g. `gpt-4.1`); `NULL` means the platform default                         |
| SYSTEM_PROMPT | TEXT         | -    | NULL                    | User-configured instructions, max 8,000 characters; layered after platform system and security instructions |
| TEMPERATURE   | DECIMAL(3,2) | -    | NULL                    | Sampling temperature; `NULL` means the platform default                                                     |
| ENABLE_MEMORY | BOOLEAN      | -    | NOT NULL, DEFAULT FALSE | Whether persistent memory is used in this workspace; off until the user enables it                          |
| CREATED_AT    | TIMESTAMPTZ  | -    | NOT NULL                | Record creation timestamp                                                                                   |
| UPDATED_AT    | TIMESTAMPTZ  | -    | NOT NULL                | Last record update timestamp                                                                                |

**Constraints**

| Constraint Name                            | Constraint Type | Definition                                                                |
|--------------------------------------------|-----------------|---------------------------------------------------------------------------|
| PK_WORKSPACE_CONFIGURATIONS                | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                        |
| FK_WORKSPACE_CONFIGURATIONS_WORKSPACES     | FOREIGN KEY     | `FOREIGN KEY (WORKSPACE_ID) REFERENCES WORKSPACES(ID) ON DELETE RESTRICT` |
| UK_WORKSPACE_CONFIGURATIONS_WORKSPACE_ID   | UNIQUE          | `UNIQUE (WORKSPACE_ID)`                                                   |
| CHK_WORKSPACE_CONFIGURATIONS_TEMPERATURE   | CHECK           | `CHECK (TEMPERATURE IS NULL OR TEMPERATURE BETWEEN 0 AND 2)`              |
| CHK_WORKSPACE_CONFIGURATIONS_SYSTEM_PROMPT | CHECK           | `CHECK (SYSTEM_PROMPT IS NULL OR CHAR_LENGTH(SYSTEM_PROMPT) <= 8000)`     |

**Additional Indexes**

NA. `UK_WORKSPACE_CONFIGURATIONS_WORKSPACE_ID` already serves the only lookup (by workspace).

**Design notes:**

- One-to-one with `WORKSPACES`. The unique constraint prevents a second configuration for the same workspace; history or versions would need a different design.
- The CHECK constraints are outer safety bounds. The component validates the real rules before writing: the model is in the list of models available to the user, and the temperature is within the platform range.
- `SYSTEM_PROMPT` is user content: protect it like conversation content and never log it in full.
- `ENABLE_MEMORY` is the only non-nullable setting: memory is an explicit opt-in, so an absent configuration row, an omitted field and a deleted configuration all mean memory is off.
- Disabling the workspace keeps its configuration (disable-only delete).

##### **3. MCPS**

| Column           | Data Type   | Size | Constraint   | Description                                                |
|------------------|-------------|------|--------------|------------------------------------------------------------|
| ID               | UUID        | -    | PK, NOT NULL | UUIDv7, unique identifier                                  |
| WORKSPACE_ID     | UUID        | -    | FK, NOT NULL | Owning workspace                                           |
| NAME             | VARCHAR     |      | NOT NULL     | MCP name                                                   |
| DESCRIPTION      | TEXT        | -    | NULL         | Description                                                |
| URL              | VARCHAR     |      | NOT NULL     | MCP server endpoint                                        |
| ENABLED          | BOOLEAN     | -    | NOT NULL     | Enable/disable state                                       |
| CONFIGURATION    | JSONB       | -    | NULL         | Non-secret MCP configuration                               |
| SECRET_REFERENCE | VARCHAR     |      | NULL         | Reference to credentials in a secrets manager, if required |
| CREATED_AT       | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                                  |
| UPDATED_AT       | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp                               |

**Constraints**

| Constraint Name    | Constraint Type | Definition                                                                |
|--------------------|-----------------|---------------------------------------------------------------------------|
| PK_MCPS            | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                        |
| FK_MCPS_WORKSPACES | FOREIGN KEY     | `FOREIGN KEY (WORKSPACE_ID) REFERENCES WORKSPACES(ID) ON DELETE RESTRICT` |

**Additional Indexes**

| Index Name                    | Definition                      | Purpose                                          |
|-------------------------------|---------------------------------|--------------------------------------------------|
| IDX_MCPS_WORKSPACE_ID_ENABLED | `INDEX (WORKSPACE_ID, ENABLED)` | Workspace lookups and enabled-artifact retrieval |

**Design notes:**

- The initial design does not retain raw MCP BLOB content. Security-analysis snapshots and historical versions can be introduced later if required.
- Secret values are never stored; only `SECRET_REFERENCE`.

##### **4. AGENTS**

| Column        | Data Type   | Size | Constraint   | Description                  |
|---------------|-------------|------|--------------|------------------------------|
| ID            | UUID        | -    | PK, NOT NULL | UUIDv7, unique identifier    |
| WORKSPACE_ID  | UUID        | -    | FK, NOT NULL | Owning workspace             |
| NAME          | VARCHAR     |      | NOT NULL     | Agent name                   |
| DESCRIPTION   | TEXT        | -    | NULL         | Description                  |
| CONFIGURATION | JSONB       | -    | NOT NULL     | Agent configuration          |
| ENABLED       | BOOLEAN     | -    | NOT NULL     | Enable/disable state         |
| CREATED_AT    | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp    |
| UPDATED_AT    | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp |

**Constraints**

| Constraint Name      | Constraint Type | Definition                                                                |
|----------------------|-----------------|---------------------------------------------------------------------------|
| PK_AGENTS            | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                        |
| FK_AGENTS_WORKSPACES | FOREIGN KEY     | `FOREIGN KEY (WORKSPACE_ID) REFERENCES WORKSPACES(ID) ON DELETE RESTRICT` |

**Additional Indexes**

| Index Name                      | Definition                      | Purpose                                          |
|---------------------------------|---------------------------------|--------------------------------------------------|
| IDX_AGENTS_WORKSPACE_ID_ENABLED | `INDEX (WORKSPACE_ID, ENABLED)` | Workspace lookups and enabled-artifact retrieval |

**Design notes:**

- Do not store secret values directly in the Agent configuration.

##### **5. SKILLS**

| Column       | Data Type   | Size | Constraint   | Description                  |
|--------------|-------------|------|--------------|------------------------------|
| ID           | UUID        | -    | PK, NOT NULL | UUIDv7, unique identifier    |
| WORKSPACE_ID | UUID        | -    | FK, NOT NULL | Owning workspace             |
| NAME         | VARCHAR     |      | NOT NULL     | Skill name                   |
| DESCRIPTION  | TEXT        | -    | NULL         | Description                  |
| OBJECT_KEY   | VARCHAR     |      | NOT NULL     | Object storage reference     |
| ENABLED      | BOOLEAN     | -    | NOT NULL     | Enable/disable state         |
| CREATED_AT   | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp    |
| UPDATED_AT   | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp |

**Constraints**

| Constraint Name      | Constraint Type | Definition                                                                |
|----------------------|-----------------|---------------------------------------------------------------------------|
| PK_SKILLS            | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                        |
| FK_SKILLS_WORKSPACES | FOREIGN KEY     | `FOREIGN KEY (WORKSPACE_ID) REFERENCES WORKSPACES(ID) ON DELETE RESTRICT` |

**Additional Indexes**

| Index Name                      | Definition                      | Purpose                                          |
|---------------------------------|---------------------------------|--------------------------------------------------|
| IDX_SKILLS_WORKSPACE_ID_ENABLED | `INDEX (WORKSPACE_ID, ENABLED)` | Workspace lookups and enabled-artifact retrieval |

**Design notes:**

- Object storage holds the Skill file. The database holds metadata and the object key, not the file bytes.

**Views**

View required: **No**. Each API reads one workspace row plus a single configuration or artifact table filtered by `WORKSPACE_ID`; the consolidated artifacts response is assembled from three simple per-table queries.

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
| **Idempotency**                  | Yes                                 |
| **Pagination**                   | No                                  |
| **Internal/External API**        | Internal                            |
| **Read/Write Heavy Operation**   | NA                                  |
| **Number of request per second** | 1                                   |
| **Success Http Status Code**     | 200 OK                              |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```


#### Create Workspace API

| Attribute                        | Value                          |
|----------------------------------|--------------------------------|
| **Protocol**                     | REST                           |
| **Method**                       | POST                           |
| **Endpoint**                     | `/assistant/api/v1/workspaces` |
| **Timeout**                      | 60 seconds                     |
| **Authentication**               | Yes                            |
| **Authorization**                | Yes                            |
| **Caching**                      | No                             |
| **Audit**                        | Yes                            |
| **Synchronous/Asynchronous**     | Synchronous                    |
| **Idempotency**                  | Yes (see note)                 |
| **Pagination**                   | NA                             |
| **Internal/External API**        | External                       |
| **Read/Write Heavy Operation**   | Write Heavy                    |
| **Number of request per second** |                                |
| **Success Http Status Code**     | 201 CREATED                    |

=== "Request"

    ```json
    {
      "name": "Research",
      "description": "MCPs and agents for literature research"
    }
    ```

=== "Response"

    ```json
    {
      "id": "<UUIDv7>",
      "name": "Research",
      "description": "MCPs and agents for literature research",
      "isDefault": false,
      "enabled": true,
      "createdAt": "2026-12-19T10:00:00Z",
      "updatedAt": "2026-12-19T10:00:00Z"
    }
    ```

!!! note

    The owner is the authenticated user (from the access token). Idempotency: the client may send an `Idempotency-Key` header; a retried request with the same key returns the original workspace instead of creating a second one.

#### Update Workspace API

| Attribute                        | Value                                        |
|----------------------------------|----------------------------------------------|
| **Protocol**                     | REST                                         |
| **Method**                       | PUT                                          |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}` |
| **Timeout**                      | 60 seconds                                   |
| **Authentication**               | Yes                                          |
| **Authorization**                | Yes (workspace owner)                        |
| **Caching**                      | No                                           |
| **Audit**                        | Yes                                          |
| **Synchronous/Asynchronous**     | Synchronous                                  |
| **Idempotency**                  | Yes                                          |
| **Pagination**                   | NA                                           |
| **Internal/External API**        | External                                     |
| **Read/Write Heavy Operation**   | Write Heavy                                  |
| **Number of request per second** |                                              |
| **Success Http Status Code**     | 200 OK                                       |

=== "Request"

    ```json
    {
      "name": "Research",
      "description": "Updated purpose"
    }
    ```

=== "Response"

    ```json
    {
      "id": "<UUIDv7>",
      "name": "Research",
      "description": "MCPs and agents for literature research",
      "isDefault": false,
      "enabled": true,
      "createdAt": "2026-12-19T10:00:00Z",
      "updatedAt": "2026-12-19T10:00:00Z"
    }
    ```

!!! note

    Only `name` and `description` can be changed. `isDefault` and `enabled` are not writable through this API. Returns 404 if the workspace does not exist or belongs to another user, and 422 if it is disabled.

#### Delete Workspace API

| Attribute                        | Value                                        |
|----------------------------------|----------------------------------------------|
| **Protocol**                     | REST                                         |
| **Method**                       | DELETE                                       |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}` |
| **Timeout**                      | 60 seconds                                   |
| **Authentication**               | Yes                                          |
| **Authorization**                | Yes (workspace owner)                        |
| **Caching**                      | No                                           |
| **Audit**                        | Yes                                          |
| **Synchronous/Asynchronous**     | Synchronous                                  |
| **Idempotency**                  | Yes                                          |
| **Pagination**                   | NA                                           |
| **Internal/External API**        | External                                     |
| **Read/Write Heavy Operation**   | Write Heavy                                  |
| **Number of request per second** |                                              |
| **Success Http Status Code**     | 204 NO_CONTENT                               |

=== "Request"

    None

=== "Response"

    None

!!! note

    MVP behavior is **disable only**: the component sets `ENABLED = FALSE`. The workspace, its MCPs, Agents and Skills, and its conversations are retained; the workspace disappears from the List Workspaces API and Orchestration Component can no longer submit prompts in it.
    
    The default workspace cannot be deleted: the API returns 422 UNPROCESSABLE_ENTITY. Deleting an already-disabled workspace returns 204 (idempotent).

#### Get Workspace API

| Attribute                        | Value                                        |
|----------------------------------|----------------------------------------------|
| **Protocol**                     | REST                                         |
| **Method**                       | GET                                          |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}` |
| **Timeout**                      | 60 seconds                                   |
| **Authentication**               | Yes                                          |
| **Authorization**                | Yes (workspace owner)                        |
| **Caching**                      | No                                           |
| **Audit**                        | No                                           |
| **Synchronous/Asynchronous**     | Synchronous                                  |
| **Idempotency**                  | Yes                                          |
| **Pagination**                   | NA                                           |
| **Internal/External API**        | External                                     |
| **Read/Write Heavy Operation**   | Read Heavy                                   |
| **Number of request per second** |                                              |
| **Success Http Status Code**     | 200 OK                                       |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "<UUIDv7>",
      "name": "Research",
      "description": "MCPs and agents for literature research",
      "isDefault": false,
      "enabled": true,
      "createdAt": "2026-12-19T10:00:00Z",
      "updatedAt": "2026-12-19T10:00:00Z"
    }
    ```

!!! note

    Returns 404 if the workspace does not exist or belongs to another user, so the existence of other users' workspaces is not revealed.

#### List Workspaces API

| Attribute                        | Value                                         |
|----------------------------------|-----------------------------------------------|
| **Protocol**                     | REST                                          |
| **Method**                       | GET                                           |
| **Endpoint**                     | `/assistant/api/v1/workspaces?page=0&size=20` |
| **Timeout**                      | 60 seconds                                    |
| **Authentication**               | Yes                                           |
| **Authorization**                | Yes                                           |
| **Caching**                      | No                                            |
| **Audit**                        | No                                            |
| **Synchronous/Asynchronous**     | Synchronous                                   |
| **Idempotency**                  | Yes                                           |
| **Pagination**                   | Yes                                           |
| **Internal/External API**        | External                                      |
| **Read/Write Heavy Operation**   | Read Heavy                                    |
| **Number of request per second** |                                               |
| **Success Http Status Code**     | 200 OK                                        |

=== "Request"

    None

=== "Response"

    ```json
    {
      "workspaces": [
        {
          "id": "<UUIDv7>",
          "name": "Default",
          "description": null,
          "isDefault": true,
          "enabled": true,
          "createdAt": "2026-12-19T10:00:00Z",
          "updatedAt": "2026-12-19T10:00:00Z"
        }
      ],
      "page": 0,
      "size": 20,
      "hasMore": false
    }
    ```

!!! note

    Returns only the caller's enabled workspaces, default first. If the caller has no workspace yet, the component creates the default workspace (`name = "Default"`, `IS_DEFAULT = TRUE`) in the same request; the partial unique index `UK_WORKSPACES_USER_ID_IS_DEFAULT` makes concurrent first calls safe (the loser re-reads the existing row).

#### Create Workspace Configuration API

| Attribute                        | Value                                                      |
|----------------------------------|------------------------------------------------------------|
| **Protocol**                     | REST                                                       |
| **Method**                       | POST                                                       |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/configuration` |
| **Timeout**                      | 60 seconds                                                 |
| **Authentication**               | Yes                                                        |
| **Authorization**                | Yes (workspace owner)                                      |
| **Caching**                      | No                                                         |
| **Audit**                        | Yes                                                        |
| **Synchronous/Asynchronous**     | Synchronous                                                |
| **Idempotency**                  | Yes (one configuration per workspace)                      |
| **Pagination**                   | NA                                                         |
| **Internal/External API**        | External                                                   |
| **Read/Write Heavy Operation**   | Write Heavy                                                |
| **Number of request per second** |                                                            |
| **Success Http Status Code**     | 201 CREATED                                                |

=== "Request"

    ```json
    {
      "defaultModel": "gpt-4.1",
      "systemPrompt": "You are a software architect. Answer with trade-offs.",
      "temperature": 0.7,
      "enableMemory": true
    }
    ```

=== "Response"

    ```json
    {
      "workspaceId": "<UUIDv7>",
      "defaultModel": "gpt-4.1",
      "systemPrompt": "You are a software architect. Answer with trade-offs.",
      "temperature": 0.7,
      "enableMemory": true,
      "createdAt": "2026-12-19T10:00:00Z",
      "updatedAt": "2026-12-19T10:00:00Z"
    }
    ```

!!! note

    Returns 422 UNPROCESSABLE_ENTITY if the workspace already has a configuration (use PUT to change it). A retried POST with an identical body after a successful create returns the existing configuration with 200 OK.

    Validation (all configuration writes): `defaultModel` must exist in the model catalog and be accessible to the user; `temperature` must be within the platform's supported range (0 to 2); `systemPrompt` is at most 8,000 characters. A failed rule returns 422 UNPROCESSABLE_ENTITY; a malformed body returns 400 BAD_REQUEST. Any other field may be omitted or `null` to use the platform default; `enableMemory` must be a boolean when present, and an omitted or `null` value means `false` (memory off). The owner is taken from the access token; a `userId` in the body is ignored.

#### Update Workspace Configuration API

| Attribute                        | Value                                                      |
|----------------------------------|------------------------------------------------------------|
| **Protocol**                     | REST                                                       |
| **Method**                       | PUT                                                        |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/configuration` |
| **Timeout**                      | 60 seconds                                                 |
| **Authentication**               | Yes                                                        |
| **Authorization**                | Yes (workspace owner)                                      |
| **Caching**                      | No                                                         |
| **Audit**                        | Yes                                                        |
| **Synchronous/Asynchronous**     | Synchronous                                                |
| **Idempotency**                  | Yes                                                        |
| **Pagination**                   | NA                                                         |
| **Internal/External API**        | External                                                   |
| **Read/Write Heavy Operation**   | Write Heavy                                                |
| **Number of request per second** |                                                            |
| **Success Http Status Code**     | 200 OK                                                     |

=== "Request"

    ```json
    {
      "defaultModel": "gpt-4.1",
      "systemPrompt": "You are a software architect. Answer with trade-offs.",
      "temperature": 0.7,
      "enableMemory": true
    }
    ```

=== "Response"

    ```json
    {
      "workspaceId": "<UUIDv7>",
      "defaultModel": "gpt-4.1",
      "systemPrompt": "You are a software architect. Answer with trade-offs.",
      "temperature": 0.7,
      "enableMemory": true,
      "createdAt": "2026-12-19T10:00:00Z",
      "updatedAt": "2026-12-19T10:00:00Z"
    }
    ```

!!! note

    Replaces the whole configuration: a field left out is set back to `null` (platform default), and `enableMemory` back to `false`. Returns 404 NOT_FOUND if the workspace has no configuration yet.

    Validation (all configuration writes): `defaultModel` must exist in the model catalog and be accessible to the user; `temperature` must be within the platform's supported range (0 to 2); `systemPrompt` is at most 8,000 characters. A failed rule returns 422 UNPROCESSABLE_ENTITY; a malformed body returns 400 BAD_REQUEST. Any other field may be omitted or `null` to use the platform default; `enableMemory` must be a boolean when present, and an omitted or `null` value means `false` (memory off). The owner is taken from the access token; a `userId` in the body is ignored.

#### Get Workspace Configuration API

| Attribute                        | Value                                                      |
|----------------------------------|------------------------------------------------------------|
| **Protocol**                     | REST                                                       |
| **Method**                       | GET                                                        |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/configuration` |
| **Timeout**                      | 60 seconds                                                 |
| **Authentication**               | Yes                                                        |
| **Authorization**                | Yes (workspace owner)                                      |
| **Caching**                      | No                                                         |
| **Audit**                        | No                                                         |
| **Synchronous/Asynchronous**     | Synchronous                                                |
| **Idempotency**                  | Yes                                                        |
| **Pagination**                   | NA                                                         |
| **Internal/External API**        | External                                                   |
| **Read/Write Heavy Operation**   | Read Heavy                                                 |
| **Number of request per second** |                                                            |
| **Success Http Status Code**     | 200 OK                                                     |

=== "Request"

    None

=== "Response"

    ```json
    {
      "workspaceId": "<UUIDv7>",
      "defaultModel": "gpt-4.1",
      "systemPrompt": "You are a software architect. Answer with trade-offs.",
      "temperature": 0.7,
      "enableMemory": true,
      "createdAt": "2026-12-19T10:00:00Z",
      "updatedAt": "2026-12-19T10:00:00Z"
    }
    ```

!!! note

    Returns 404 NOT_FOUND if the workspace doesn't exist, belongs to another user, or has no configuration. The Web Application then shows the platform defaults.

#### Delete Workspace Configuration API

| Attribute                        | Value                                                      |
|----------------------------------|------------------------------------------------------------|
| **Protocol**                     | REST                                                       |
| **Method**                       | DELETE                                                     |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/configuration` |
| **Timeout**                      | 60 seconds                                                 |
| **Authentication**               | Yes                                                        |
| **Authorization**                | Yes (workspace owner)                                      |
| **Caching**                      | No                                                         |
| **Audit**                        | Yes                                                        |
| **Synchronous/Asynchronous**     | Synchronous                                                |
| **Idempotency**                  | Yes                                                        |
| **Pagination**                   | NA                                                         |
| **Internal/External API**        | External                                                   |
| **Read/Write Heavy Operation**   | Write Heavy                                                |
| **Number of request per second** |                                                            |
| **Success Http Status Code**     | 204 NO_CONTENT                                             |

=== "Request"

    None

=== "Response"

    None

!!! note

    Removes the configuration row, so the workspace falls back to the platform defaults. Deleting a configuration that doesn't exist returns 204 (idempotent). The workspace and its artifacts are not affected.

!!! note "Workspace scoping of artifact APIs"

    Every configuration, MCP, Agent and Skill API is nested under `/workspaces/{workspaceId}/`. For each call the component first loads the workspace and checks that it belongs to the authenticated user (404 NOT_FOUND otherwise, so other users' workspaces are not revealed). Write operations (create, update, enable) are also rejected with 422 UNPROCESSABLE_ENTITY when the workspace is disabled. An artifact ID that exists but belongs to a different workspace is treated as not found.

#### Create MCP API

| Attribute                        | Value                                             |
|----------------------------------|---------------------------------------------------|
| **Protocol**                     | REST                                              |
| **Method**                       | POST                                              |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/mcps` |
| **Timeout**                      |                                                   |
| **Authentication**               | Yes                                               |
| **Authorization**                | Yes                                               |
| **Caching**                      | No                                                |
| **Audit**                        | Yes                                               |
| **Synchronous/Asynchronous**     | Synchronous                                       |
| **Idempotency**                  | No                                                |
| **Pagination**                   | NA                                                |
| **Internal/External API**        | External                                          |
| **Read/Write Heavy Operation**   | Write Heavy                                       |
| **Number of request per second** |                                                   |
| **Success Http Status Code**     | 201 CREATED                                       |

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

| Attribute                        | Value                                                     |
|----------------------------------|-----------------------------------------------------------|
| **Protocol**                     | REST                                                      |
| **Method**                       | PUT                                                       |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/mcps/{mcpId}` |
| **Timeout**                      |                                                           |
| **Authentication**               | Yes                                                       |
| **Authorization**                | Yes                                                       |
| **Caching**                      | No                                                        |
| **Audit**                        | Yes                                                       |
| **Synchronous/Asynchronous**     | Synchronous                                               |
| **Idempotency**                  | Yes                                                       |
| **Pagination**                   | NA                                                        |
| **Internal/External API**        | External                                                  |
| **Read/Write Heavy Operation**   | Write Heavy                                               |
| **Number of request per second** |                                                           |
| **Success Http Status Code**     | 200 OK                                                    |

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

| Attribute                        | Value                                                     |
|----------------------------------|-----------------------------------------------------------|
| **Protocol**                     | REST                                                      |
| **Method**                       | GET                                                       |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/mcps/{mcpId}` |
| **Timeout**                      |                                                           |
| **Authentication**               | Yes                                                       |
| **Authorization**                | Yes                                                       |
| **Caching**                      | TBD                                                       |
| **Audit**                        | No                                                        |
| **Synchronous/Asynchronous**     | Synchronous                                               |
| **Idempotency**                  | Yes                                                       |
| **Pagination**                   | NA                                                        |
| **Internal/External API**        | External                                                  |
| **Read/Write Heavy Operation**   | Read Heavy                                                |
| **Number of request per second** |                                                           |
| **Success Http Status Code**     | 200 OK                                                    |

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

| Attribute                        | Value                                                     |
|----------------------------------|-----------------------------------------------------------|
| **Protocol**                     | REST                                                      |
| **Method**                       | DELETE                                                    |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/mcps/{mcpId}` |
| **Timeout**                      |                                                           |
| **Authentication**               | Yes                                                       |
| **Authorization**                | Yes                                                       |
| **Caching**                      | No                                                        |
| **Audit**                        | Yes                                                       |
| **Synchronous/Asynchronous**     | Synchronous                                               |
| **Idempotency**                  | Yes                                                       |
| **Pagination**                   | NA                                                        |
| **Internal/External API**        | External                                                  |
| **Read/Write Heavy Operation**   | Write Heavy                                               |
| **Number of request per second** |                                                           |
| **Success Http Status Code**     | 204 NO_CONTENT                                            |

=== "Request"

    None

=== "Response"

    None

#### Enable or Disable MCP API

| Attribute                        | Value                                                     |
|----------------------------------|-----------------------------------------------------------|
| **Protocol**                     | REST                                                      |
| **Method**                       | PATCH                                                     |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/mcps/{mcpId}` |
| **Timeout**                      |                                                           |
| **Authentication**               | Yes                                                       |
| **Authorization**                | Yes                                                       |
| **Caching**                      | No                                                        |
| **Audit**                        | Yes                                                       |
| **Synchronous/Asynchronous**     | Synchronous                                               |
| **Idempotency**                  | Yes                                                       |
| **Pagination**                   | NA                                                        |
| **Internal/External API**        | External                                                  |
| **Read/Write Heavy Operation**   | Write Heavy                                               |
| **Number of request per second** |                                                           |
| **Success Http Status Code**     | 200 OK                                                    |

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

| Attribute                        | Value                                               |
|----------------------------------|-----------------------------------------------------|
| **Protocol**                     | REST                                                |
| **Method**                       | POST                                                |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/agents` |
| **Timeout**                      |                                                     |
| **Authentication**               | Yes                                                 |
| **Authorization**                | Yes                                                 |
| **Caching**                      | No                                                  |
| **Audit**                        | Yes                                                 |
| **Synchronous/Asynchronous**     | Synchronous                                         |
| **Idempotency**                  | No                                                  |
| **Pagination**                   | NA                                                  |
| **Internal/External API**        | External                                            |
| **Read/Write Heavy Operation**   | Write Heavy                                         |
| **Number of request per second** |                                                     |
| **Success Http Status Code**     | 201 CREATED                                         |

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

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | PUT                                                           |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/agents/{agentId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | No                                                            |
| **Audit**                        | Yes                                                           |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Write Heavy                                                   |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 200 OK                                                        |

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

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | GET                                                           |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/agents/{agentId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | TBD                                                           |
| **Audit**                        | No                                                            |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Read Heavy                                                    |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 200 OK                                                        |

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

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | DELETE                                                        |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/agents/{agentId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | No                                                            |
| **Audit**                        | Yes                                                           |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Write Heavy                                                   |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 204 NO_CONTENT                                                |

=== "Request"

    None

=== "Response"

    None

#### Enable or Disable Agent API

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | PATCH                                                         |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/agents/{agentId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | No                                                            |
| **Audit**                        | Yes                                                           |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Write Heavy                                                   |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 200 OK                                                        |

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

| Attribute                        | Value                                               |
|----------------------------------|-----------------------------------------------------|
| **Protocol**                     | REST                                                |
| **Method**                       | POST                                                |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/skills` |
| **Timeout**                      |                                                     |
| **Authentication**               | Yes                                                 |
| **Authorization**                | Yes                                                 |
| **Caching**                      | No                                                  |
| **Audit**                        | Yes                                                 |
| **Synchronous/Asynchronous**     | Synchronous                                         |
| **Idempotency**                  | No                                                  |
| **Pagination**                   | NA                                                  |
| **Internal/External API**        | External                                            |
| **Read/Write Heavy Operation**   | Write Heavy                                         |
| **Number of request per second** |                                                     |
| **Success Http Status Code**     | 201 CREATED                                         |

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

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | PUT                                                           |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/skills/{skillId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | No                                                            |
| **Audit**                        | Yes                                                           |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Write Heavy                                                   |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 200 OK                                                        |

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

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | GET                                                           |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/skills/{skillId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | TBD                                                           |
| **Audit**                        | No                                                            |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Read Heavy                                                    |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 200 OK                                                        |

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

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | DELETE                                                        |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/skills/{skillId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | No                                                            |
| **Audit**                        | Yes                                                           |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Write Heavy                                                   |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 204 NO_CONTENT                                                |

=== "Request"

    None

=== "Response"

    None

#### Enable or Disable Skill API

| Attribute                        | Value                                                         |
|----------------------------------|---------------------------------------------------------------|
| **Protocol**                     | REST                                                          |
| **Method**                       | PATCH                                                         |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/skills/{skillId}` |
| **Timeout**                      |                                                               |
| **Authentication**               | Yes                                                           |
| **Authorization**                | Yes                                                           |
| **Caching**                      | No                                                            |
| **Audit**                        | Yes                                                           |
| **Synchronous/Asynchronous**     | Synchronous                                                   |
| **Idempotency**                  | Yes                                                           |
| **Pagination**                   | NA                                                            |
| **Internal/External API**        | External                                                      |
| **Read/Write Heavy Operation**   | Write Heavy                                                   |
| **Number of request per second** |                                                               |
| **Success Http Status Code**     | 200 OK                                                        |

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

| Attribute                        | Value                                                  |
|----------------------------------|--------------------------------------------------------|
| **Protocol**                     | REST (public), gRPC (Orchestration Component)          |
| **Method**                       | GET                                                    |
| **Endpoint**                     | `/assistant/api/v1/workspaces/{workspaceId}/artifacts` |
| **Timeout**                      |                                                        |
| **Authentication**               | Yes                                                    |
| **Authorization**                | Yes                                                    |
| **Caching**                      | TBD                                                    |
| **Audit**                        | No                                                     |
| **Synchronous/Asynchronous**     | Synchronous                                            |
| **Idempotency**                  | Yes                                                    |
| **Pagination**                   | No                                                     |
| **Internal/External API**        | External and Internal                                  |
| **Read/Write Heavy Operation**   | Read Heavy                                             |
| **Number of request per second** |                                                        |
| **Success Http Status Code**     | 200 OK                                                 |

!!! note

    Orchestration Component calls this operation over gRPC (internal synchronous call), passing the `workspaceId` received with the prompt. The HTTP path describes the public resource contract.

    The component verifies that the workspace belongs to the user and is enabled before returning anything: 404 NOT_FOUND if it doesn't exist or belongs to another user, 422 UNPROCESSABLE_ENTITY if it is disabled. Only enabled artifacts of **that** workspace are returned ([Tenant Isolation](../../requirements/security-requirements.md)), together with its configuration. If the workspace has no configuration, `configuration` is `null` and Orchestration Component applies the platform defaults; this keeps it to a single call per prompt.

    The endpoint returns the configuration needed by Orchestration Component, not secret values. Secret references may be resolved only through a trusted server-side mechanism with least-privilege access.

=== "Request"

    None

=== "Response"

    ```json
    {
      "workspaceId": "<UUIDv7>",
      "configuration": {
        "defaultModel": "gpt-4.1",
        "systemPrompt": "You are a software architect...",
        "temperature": 0.7,
        "enableMemory": true
      },
      "mcps": [],
      "agents": [],
      "skills": []
    }
    ```


### Topic Specifications

NA. The Assistant Component neither produces nor consumes Kafka topics.

### Scheduled Jobs

No cleanup scheduler is required for the MVP unless object-storage upload workflows create temporary or abandoned files. The jobs below are potential later (post-MVP) jobs; their operational attributes are not decided yet.

#### Artifact revalidation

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
| **Audit**                     | Yes                                                                                                                   |

#### Orphaned object cleanup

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
| **Audit**                     | No                                                                                                                                                                                                 |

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
    Client->>AC: POST or PUT /assistant/api/v1/workspaces/{workspaceId}/{mcps|agents|skills}
    AC->>AC: Authenticate caller, check workspace ownership and enabled state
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

1. User submits an MCP, Agent or Skill create/update request for the selected workspace.
2. Assistant Component authenticates the caller and checks that the workspace belongs to the user and is enabled.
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
    Client->>AC: PATCH /assistant/api/v1/workspaces/{workspaceId}/{mcps|agents|skills}/{id}
    AC->>DB: Load artifact
    DB-->>AC: Artifact
    AC->>AC: Verify workspace ownership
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
2. Assistant Component loads the artifact within the workspace and verifies workspace ownership.
3. When enabling, Assistant Component validates required configuration and checks subscription restrictions server-side where plan limits apply.
4. Assistant Component updates the enable/disable state, records audit information, and returns the artifact metadata.

#### List Workspaces and Default Workspace Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant AC as Assistant Service
    participant DB as PostgreSQL

    User->>Client: Open the application
    Client->>AC: GET /assistant/api/v1/workspaces?page=0&size=20
    AC->>AC: Authenticate caller, derive user identity
    AC->>DB: Select enabled WORKSPACES for user
    DB-->>AC: Workspaces
    opt User has no workspace yet
        AC->>DB: Insert default WORKSPACES row (IS_DEFAULT = TRUE)
        alt Inserted
            DB-->>AC: Default workspace
        else Unique violation (concurrent first call)
            DB-->>AC: Conflict on UK_WORKSPACES_USER_ID_IS_DEFAULT
            AC->>DB: Re-read default workspace
            DB-->>AC: Default workspace
        end
    end
    AC-->>Client: 200 OK with workspaces (default first)
    User->>Client: Select a workspace
```

1. User opens the application; the Web Application lists the user's workspaces.
2. Assistant Component authenticates the caller and derives the user identity from the access token.
3. Assistant Component loads the user's enabled workspaces.
4. If the user has none, Assistant Component creates the default workspace ([Workspace Model decision](../../requirements/pending-product-decisions.md)). If a concurrent request already created it, the unique index rejects the second insert and the component re-reads the existing row.
5. Assistant Component returns the workspaces, default first. The Web Application keeps the selected `workspaceId` and sends it with every artifact, conversation and prompt request.

#### Create or Update Workspace Configuration Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant AC as Assistant Service
    participant OC as Orchestration Service
    participant DB as PostgreSQL

    User->>Client: Set default model, system prompt, temperature and memory on/off
    Client->>AC: POST or PUT /assistant/api/v1/workspaces/{workspaceId}/configuration
    AC->>AC: Authenticate caller, derive user identity
    AC->>DB: Load WORKSPACES row by workspaceId
    DB-->>AC: Workspace
    alt Workspace not found, not owned or disabled
        AC-->>Client: 404 NOT_FOUND / 422 UNPROCESSABLE_ENTITY
    else Workspace valid
        AC->>OC: List available models for user (gRPC, cached)
        OC-->>AC: Models available to the user
        AC->>AC: Validate defaultModel is in the list, temperature range, systemPrompt length, enableMemory is boolean
        alt Valid
            AC->>DB: Insert or replace WORKSPACE_CONFIGURATIONS row
            DB-->>AC: Saved
            AC-->>Client: 201 CREATED / 200 OK with configuration
        else Invalid
            AC-->>Client: 422 UNPROCESSABLE_ENTITY
        end
    end
```

1. User sets the workspace's default model, system prompt, temperature and whether memory is enabled (off unless the user turns it on).
2. Assistant Component authenticates the caller and loads the workspace; it must belong to the user and be enabled.
3. Assistant Component reads the models available to this user from Orchestration Component (cached). The list contains only models the user's plan allows.
4. Assistant Component validates that the default model is in that list, that the temperature is within the platform range (0 to 2), the system prompt length, and that `enableMemory` is a boolean (omitted means `false`).
5. Assistant Component saves the configuration (insert for POST, replace for PUT) and returns it.
- **On failure:** an invalid workspace returns 404 or 422 before any validation; an unsupported or inaccessible model, an out-of-range temperature or an oversized prompt returns 422 and nothing is saved.

!!! note "Important Considerations"

    - The model check here is for early feedback only. A plan can change after the configuration is saved, so Orchestration Component still validates model access at execution time.
    - The workspace system prompt never replaces the platform system and security instructions; Orchestration Component layers it after them.

#### Retrieve Enabled Artifacts Flow

```mermaid
sequenceDiagram
    autonumber
    participant OC as Orchestration Service
    participant AC as Assistant Service
    participant DB as PostgreSQL

    OC->>AC: gRPC retrieve enabled artifacts (current user, workspaceId)
    AC->>AC: Authenticate caller, derive user identity
    AC->>DB: Load WORKSPACES row by workspaceId
    DB-->>AC: Workspace
    alt Workspace owned by user and enabled
        AC->>DB: Query WORKSPACE_CONFIGURATIONS and enabled MCPS, AGENTS, SKILLS for WORKSPACE_ID
        DB-->>AC: Configuration (or none) and enabled artifacts
        AC-->>OC: Workspace configuration (or null), enabled artifacts and non-secret configuration
        OC->>OC: Use artifacts within the permitted execution boundary
    else Not found, not owned or disabled
        AC-->>OC: NOT_FOUND / UNPROCESSABLE_ENTITY
    end
```

1. During conversation execution, Orchestration Component calls Assistant Component with the `workspaceId` of the conversation.
2. Assistant Component derives the user identity and loads the workspace.
3. If the workspace belongs to the user and is enabled, Assistant Component loads that workspace's configuration and its enabled artifacts only.
4. Assistant Component returns the workspace configuration (`null` if none), the enabled, authorized artifacts and their non-secret configuration. Secret values are never returned.
- **On failure:** a workspace that doesn't exist or belongs to another user returns NOT_FOUND; a disabled workspace returns UNPROCESSABLE_ENTITY. Orchestration Component stops the execution and reports the error to the client.

!!! note "Important Considerations"

    - Isolation ([Tenant Isolation](../../requirements/security-requirements.md)): artifacts are always selected by `WORKSPACE_ID` after the ownership check, never by `USER_ID` alone, so one workspace's MCPs, Agents and Skills never leak into another workspace's conversation.
    - The workspace check and the artifact read are both read-only; the call is safe to retry.

---

## Dependencies

### Application Components

| Attribute               | Description                                                                                                                                                                               |
|-------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Orchestration Component | Consumer of a workspace's configuration and enabled artifacts (gRPC, with `workspaceId`); provider of the model catalog used to validate `DEFAULT_MODEL` and `TEMPERATURE` (gRPC, cached) |
| Conversation Component  | Stores conversations against workspace IDs owned here (reference only; no call in either direction)                                                                                       |
| Subscription Component  | Subscription restriction checks when creating or enabling artifacts                                                                                                                       |
| Audit Component         | Receives an `AUDIT_ACTIVITY_RECORDED` event on [`paia.audit-details.<env>.topic`](../audit-service/readme.md#audit-details-topic) for every API, job and topic marked Audit = Yes         |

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
- Artifact delete semantics: soft vs hard delete, removal of the Skill object and the secret, and handling of Agents that reference a deleted MCP/Skill.
- `VARCHAR` sizes for `NAME`, `URL`, `SECRET_REFERENCE`, `OBJECT_KEY`, and whether names must be unique per user.
- Mechanism for subscription restriction checks (which Subscription Component API) and the gRPC contract with Orchestration Component.
- Whether any Kafka events are needed (e.g. artifact disabled/deleted for downstream cache invalidation).
- Operational attributes of the post-MVP jobs (schedule, locking, retry, batch size).
- Retention for artifact data ([Data Retention decision](../../requirements/pending-product-decisions.md) states 180 days for conversations, files and similar data).

Workspace change (2026-12-19):

- Workspace delete is disable-only (agreed). There is no API to re-enable or permanently purge a workspace; decide whether one is needed and how it relates to the retention rule ([Data Retention decision](../../requirements/pending-product-decisions.md), 180 days).
- Should a disabled workspace's conversations stay readable (history), or be hidden with the workspace? Assumed: hidden from the UI with the workspace, retained in Conversation Component.
- `IS_DEFAULT` column and the lazy creation of the default workspace by the List Workspaces API are derived from [Workspace Model decision](../../requirements/pending-product-decisions.md); the default workspace's name (`Default`) is assumed.
- Should workspace names be unique per user? Not enforced yet (a unique constraint would also block reusing the name of a disabled workspace).
- [Workspace and Multi-Tenancy Management](../../requirements/functional/workspaces-and-assistants.md#workspace-and-multi-tenancy-management) also asks to **duplicate** a workspace and for workspace-level roles and permissions; neither is in this design ([Workspace Model decision](../../requirements/pending-product-decisions.md): no sharing, creator is the owner).
- `DESCRIPTION` columns on `MCPS`, `AGENTS` and `SKILLS` are kept from the earlier schema although the updated source table lists omit them; confirm.
- Subscription limits on the number of workspaces per plan ([Workspace and Multi-Tenancy Management](../../requirements/functional/workspaces-and-assistants.md#workspace-and-multi-tenancy-management): workspace-level usage limits and entitlements).
- Timeouts for the new workspace APIs use the guideline default (60 seconds); requests per second are not stated.

Workspace configuration (2026-12-19):

- Model catalog dependency: Assistant Component calls Orchestration Component's List Available Models operation to validate the configuration, while Orchestration calls Assistant during execution. The calls never nest, but it is a two-way dependency; the alternative is a shared model catalog in the Configuration Provider.
- Get Available Models returns only `id`, `name` and `provider`, so temperature is validated against the platform range (0 to 2), not per model. Add per-model ranges later if providers differ.
- `SYSTEM_PROMPT` limit of 8,000 characters and `TEMPERATURE` bounds of 0 to 2 are estimates; confirm against the providers in use.
- `DEFAULT_MODEL`, `SYSTEM_PROMPT` and `TEMPERATURE` are assumed optional (`NULL` = platform default); `ENABLE_MEMORY` is `NOT NULL DEFAULT FALSE`.
- Turning memory off: assumed it stops memory reads and writes for the workspace but does not delete stored memories. Whether disabling also deletes them, and whether memory can be enabled per user across workspaces, is for the Memory Component design ([AI Memory and Personalization](../../requirements/functional/knowledge-and-memory.md#ai-memory-and-personalization)).
- Whether enabling memory is limited by subscription plan.
- The [AI Assistant Customization](../../requirements/functional/workspaces-and-assistants.md#ai-assistant-customization) requirement also lists personality and language. They are not separate fields here; they can be expressed in the system prompt, or added as columns later.
- Table named `WORKSPACE_CONFIGURATIONS` (plural, per the database guideline) instead of `WORKSPACE_CONFIGURATION`.
- A saved `DEFAULT_MODEL` that is later removed from the catalog or no longer allowed by the user's plan: assumed Orchestration falls back to the platform default and reports it.
