# Conversation Component

## Introduction

- The Conversation Component is the system of record for user conversations and their associated messages, feedback and AI execution history.
- Every conversation belongs to exactly one workspace (owned by the Assistant Component). The workspace is fixed when the conversation is created and decides which MCPs, Agents and Skills are used in it.
- It provides APIs for users to create, view, continue, rename and delete conversations. It also stores execution details supplied by the Orchestration Component so that downstream components can consume reliable completion events.

---

## Requirements

### Functional Requirements

| ID | Description                                                                                                                                                                                                                                         |
|----|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Create and update conversation metadata (including rename)                                                                                                                                                                                          |
| 02 | List a user's conversations within a workspace, with pagination                                                                                                                                                                                     |
| 03 | Retrieve messages for a conversation with pagination and sorting                                                                                                                                                                                    |
| 04 | Persist user and assistant messages, including execution status                                                                                                                                                                                     |
| 05 | Store feedback on individual assistant responses                                                                                                                                                                                                    |
| 06 | Store AI execution metadata and ordered tool execution history                                                                                                                                                                                      |
| 07 | Enforce conversation ownership and message-level authorization                                                                                                                                                                                      |
| 08 | Delete conversations and apply configured data-retention and deletion policies                                                                                                                                                                      |
| 09 | Associate every conversation with exactly one workspace; a conversation can't move between workspaces ([Workspace and Multi-Tenancy Management](../../requirements/functional/workspaces-and-assistants.md#workspace-and-multi-tenancy-management)) |

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). List only component-specific NFRs here.

| ID | Category        | Description                                                                                                                              |
|----|-----------------|------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Security        | Derive `USER_ID` from the authenticated access token/service identity; never trust a request-body user ID                                |
| 02 | Security        | Every conversation, message, feedback and execution operation must verify ownership                                                      |
| 03 | Security        | Reject access to deleted conversations                                                                                                   |
| 04 | Security        | Verify that feedback targets an assistant message in the specified conversation                                                          |
| 05 | Data Protection | Protect stored prompts, outputs and tool data as user content                                                                            |
| 06 | Data Protection | Apply encryption at rest, access controls, audit logging and appropriate retention                                                       |
| 07 | Data Protection | Tool input/output: apply size limits, redaction, access controls and retention rules; avoid storing secrets or unrestricted raw payloads |
| 08 | Security        | Use authenticated service-to-service communication for gRPC calls                                                                        |
| 09 | Reliability     | Write APIs must be idempotent to support retries                                                                                         |
| 10 | Isolation       | Never return a conversation through a workspace it doesn't belong to ([Tenant Isolation](../../requirements/security-requirements.md))   |

---

## Responsibility and boundary definition

### Conversation Component responsibilities

- Own conversation, message, feedback, execution and tool-execution records (system of record).
- Validate ownership and relationships for every conversation, message, feedback and execution operation.
- Persist execution details supplied by the Orchestration Component.

### Boundary definition

The following are out of scope for the Conversation Component:

- Executing AI models or streaming generated responses.
- Managing MCP, Agent or Skill configurations.
- Managing subscription plans, payments or entitlements.
- Calculating usage quotas or billing.
- Creating long-term memory.
- Sending notifications.

---

## Technology and architecture decisions

### Technology Decisions

| Decision Area            | Decision Taken                       |
|--------------------------|--------------------------------------|
| Backend framework        | Java, Spring Boot                    |
| Database                 | AWS RDS (PostgreSQL)                 |
| Cache                    | Redis                                |
| Secret Management        | AWS Secrets Manager                  |
| Configuration Management | AWS Parameter Store                  |
| Identifier generation    | UUIDv7 for all generated identifiers |

### Architecture Decisions

| Decision Area              | Decision Taken                                                                                                                                                                                                                                                                        |
|----------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture     | Microservices                                                                                                                                                                                                                                                                         |
| API communication          | HTTP (REST) for public/client-facing APIs; gRPC for internal synchronous calls from the Orchestration Component                                                                                                                                                                       |
| Cross-component workflows  | Eventual consistency using events; no distributed transactions                                                                                                                                                                                                                        |
| Asynchronous communication | Not used: the component publishes and consumes no events. Execution results are published by the Orchestration Component after this component acknowledges the final save ([User Query Execution Result Topic](../orchestration-service/readme.md#user-query-execution-result-topic)) |

### Conversation Component Decisions

| Decision Area              | Decision Taken                                                                                                                                                                                                                                              |
|----------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Transactions               | PostgreSQL with local ACID transactions                                                                                                                                                                                                                     |
| Consistency                | Strong consistency for conversation/message writes and ownership checks                                                                                                                                                                                     |
| Completion atomicity       | Persist the final assistant message, final execution status, token usage and tool history atomically where they form one completion operation                                                                                                               |
| Initial execution state    | The initial user message and `PROCESSING` execution state may be committed before model execution begins                                                                                                                                                    |
| Identifiers                | UUIDv7 for conversation, message, feedback, execution and tool-execution records; the UI generates conversation and message IDs                                                                                                                             |
| Conversation deletion      | Soft delete (MVP); deleted conversations must not appear in list, retrieval or message APIs                                                                                                                                                                 |
| Message representation     | Each user or assistant message is a separate record; user input and assistant output are never combined in one row                                                                                                                                          |
| Execution data             | Actual user input and assistant output remain in `MESSAGE` and are not duplicated in `EXECUTION`                                                                                                                                                            |
| Cross-component references | No database foreign keys to Identity or Assistant component databases                                                                                                                                                                                       |
| Failed/cancelled execution | Persisted with its final status and any billable token usage the provider reported                                                                                                                                                                          |
| gRPC contract              | Internal gRPC service methods follow the equivalent resource operations of the HTTP endpoint paths                                                                                                                                                          |
| Workspace association      | `WORKSPACE_ID` is set when the conversation is created and is immutable. Orchestration Component validates the workspace with Assistant Component before creating the conversation; Conversation Component stores it as a reference (no cross-component FK) |

!!! note

    ACID and CAP are different concepts. Local ACID transactions remain useful even when the broader distributed platform uses eventual consistency.

---

## Detailed Design

### Database Design

#### Chosen Database

| Attribute                             | Requirement                   |
|---------------------------------------|-------------------------------|
| **ACID**                              | Yes                           |
| **CAP**                               | Consistency over Availability |
| **Structured / Unstructured**         | Structured                    |
| **Read Heavy / Write Heavy**          | Write Heavy                   |
| **High Availability**                 | Yes                           |
| **Multi-AZ support**                  | Required                      |
| **Read Replicas**                     | Required                      |
| **Automated backups**                 | Required                      |
| **Point in time recovery**            | Required                      |
| **Encryption at rest and in transit** | Required                      |
| **Multi-region disaster recovery**    | Required                      |

- A relational database fits the component: conversation/message writes and ownership checks require strong consistency.
- Local ACID transactions let the final assistant message, execution status and tool history be committed together.
- Foreign keys are enforced within this component's database, and unique constraints support ID uniqueness and idempotency.
- We can go with Amazon RDS for PostgreSQL for the Conversation Component database.

#### Entity Relationship Diagram

=== "Diagram"

    ```mermaid
    erDiagram
        CONVERSATION ||--o{ MESSAGE : "contains"
        CONVERSATION ||--o{ EXECUTION : "has"
        MESSAGE ||--o{ FEEDBACK : "receives"
        MESSAGE ||--o{ EXECUTION : "is user message of"
        MESSAGE |o--o| EXECUTION : "is assistant message of"
        EXECUTION ||--o{ EXECUTION_TOOL : "invokes"
        CONVERSATION {
            UUID ID PK
            UUID USER_ID "Identity-owned, no FK"
            UUID WORKSPACE_ID "Assistant-owned, no FK"
            VARCHAR NAME "max 255"
            BOOLEAN DELETED
            TIMESTAMPTZ CONVERSATION_CREATED_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        MESSAGE {
            UUID ID PK
            UUID CONVERSATION_ID FK
            VARCHAR ROLE "max 20; USER, ASSISTANT"
            TEXT CONTENT
            VARCHAR STATUS "max 20; PENDING, COMPLETED, FAILED, CANCELLED"
            VARCHAR MODEL "max 100"
            VARCHAR PROVIDER "max 100"
            TIMESTAMPTZ MESSAGE_CREATED_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        FEEDBACK {
            UUID ID PK
            UUID MESSAGE_ID FK
            UUID USER_ID "Identity-owned, no FK"
            VARCHAR FEEDBACK_TYPE "max 20; THUMBS_UP, THUMBS_DOWN"
            TEXT COMMENTS
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        EXECUTION {
            UUID ID PK
            UUID CONVERSATION_ID FK
            UUID USER_MESSAGE_ID FK
            UUID ASSISTANT_MESSAGE_ID FK, UK
            VARCHAR MODEL "max 100"
            VARCHAR PROVIDER "max 100"
            VARCHAR STATUS "max 20; PROCESSING, COMPLETED, FAILED, CANCELLED"
            INTEGER INPUT_TOKENS
            INTEGER OUTPUT_TOKENS
            TIMESTAMPTZ STARTED_AT
            TIMESTAMPTZ COMPLETED_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
        EXECUTION_TOOL {
            UUID ID PK
            UUID EXECUTION_ID FK
            INTEGER SEQUENCE_NUMBER
            VARCHAR TOOL_TYPE "max 20; MCP, AGENT, SKILL"
            VARCHAR TOOL_ID "max 100"
            VARCHAR TOOL_NAME "max 255"
            JSONB INPUT
            JSONB OUTPUT
            VARCHAR STATUS "max 20; SUCCESS, FAILED"
            TIMESTAMPTZ STARTED_AT
            TIMESTAMPTZ COMPLETED_AT
            TIMESTAMPTZ CREATED_AT
            TIMESTAMPTZ UPDATED_AT
        }
    ```

=== "DBML (er-diagram.txt)"

    Source for [dbdiagram.io](../../tools/dbdiagram.md), generated from the schema tables below: [`docs/er-diagram.txt`](docs/er-diagram.txt).

    ```text
    --8<-- "docs/component-level-design/conversation-service/docs/er-diagram.txt"
    ```

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, JSONB, TEXT).

!!! note

    The source notes define column names and descriptions only. Data types and sizes below are proposed and listed under [Open Questions](#open-questions). All `ID` values are UUIDv7.

##### **1. CONVERSATION**

| Column                  | Data Type   | Size | Constraint              | Description                                                                                               |
|-------------------------|-------------|------|-------------------------|-----------------------------------------------------------------------------------------------------------|
| ID                      | UUID        | -    | PK, NOT NULL            | UUIDv7, generated by the UI                                                                               |
| USER_ID                 | UUID        | -    | NOT NULL                | Owner's identity reference; no cross-component database foreign key                                       |
| WORKSPACE_ID            | UUID        | -    | NOT NULL                | Owning workspace (Assistant Component); no cross-component database foreign key; immutable after creation |
| NAME                    | VARCHAR     | 255  | NULL                    | Conversation name                                                                                         |
| DELETED                 | BOOLEAN     | -    | NOT NULL, DEFAULT FALSE | Soft-delete indicator                                                                                     |
| CONVERSATION_CREATED_AT | TIMESTAMPTZ | -    | NOT NULL                | Business creation timestamp                                                                               |
| CREATED_AT              | TIMESTAMPTZ | -    | NOT NULL                | Record creation timestamp                                                                                 |
| UPDATED_AT              | TIMESTAMPTZ | -    | NOT NULL                | Last record update timestamp                                                                              |

**Constraints**

| Constraint Name | Constraint Type | Definition         |
|-----------------|-----------------|--------------------|
| PK_CONVERSATION | PRIMARY KEY     | `PRIMARY KEY (ID)` |

**Additional Indexes**

| Index Name                                       | Definition                                  | Purpose                                           |
|--------------------------------------------------|---------------------------------------------|---------------------------------------------------|
| IDX_CONVERSATION_USER_ID_WORKSPACE_ID_UPDATED_AT | `INDEX (USER_ID, WORKSPACE_ID, UPDATED_AT)` | Paginated conversation listing within a workspace |

**Design notes:**

- One user can own many conversations.
- The PUT operation must never overwrite another user's conversation: an existing `ID` is updated only if `USER_ID` matches the authenticated user.
- One workspace can hold many conversations; a conversation belongs to exactly one workspace. A PUT for an existing conversation with a different `workspaceId` is rejected (422 UNPROCESSABLE_ENTITY), so a conversation can't be moved.

##### **2. MESSAGE**

| Column             | Data Type   | Size | Constraint   | Description                                          |
|--------------------|-------------|------|--------------|------------------------------------------------------|
| ID                 | UUID        | -    | PK, NOT NULL | UUIDv7, generated by the UI                          |
| CONVERSATION_ID    | UUID        | -    | FK, NOT NULL | Parent conversation (CONVERSATION.ID)                |
| ROLE               | VARCHAR     | 20   | NOT NULL     | USER, ASSISTANT (additional roles only if required)  |
| CONTENT            | TEXT        | -    | NULL         | Message content or structured content reference      |
| STATUS             | VARCHAR     | 20   | NOT NULL     | PENDING, COMPLETED, FAILED, CANCELLED, as applicable |
| MODEL              | VARCHAR     | 100  | NULL         | Model used for assistant response, where applicable  |
| PROVIDER           | VARCHAR     | 100  | NULL         | Provider used, where applicable                      |
| MESSAGE_CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Business message timestamp                           |
| CREATED_AT         | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                            |
| UPDATED_AT         | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp                         |

**Constraints**

| Constraint Name         | Constraint Type | Definition                                                                    |
|-------------------------|-----------------|-------------------------------------------------------------------------------|
| PK_MESSAGE              | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                            |
| FK_MESSAGE_CONVERSATION | FOREIGN KEY     | `FOREIGN KEY (CONVERSATION_ID) REFERENCES CONVERSATION(ID) ON DELETE CASCADE` |
| CHK_MESSAGE_ROLE        | CHECK           | `CHECK (ROLE IN ('USER', 'ASSISTANT'))`                                       |
| CHK_MESSAGE_STATUS      | CHECK           | `CHECK (STATUS IN ('PENDING', 'COMPLETED', 'FAILED', 'CANCELLED'))`           |

**Additional Indexes**

| Index Name                                     | Definition                                    | Purpose         |
|------------------------------------------------|-----------------------------------------------|-----------------|
| IDX_MESSAGE_CONVERSATION_ID_MESSAGE_CREATED_AT | `INDEX (CONVERSATION_ID, MESSAGE_CREATED_AT)` | Message history |

**Design notes:**

- One conversation can contain many messages. Each user or assistant message is a separate record.
- A message ID must not be reusable to overwrite a message in another conversation; a write for an existing `ID` with a different `CONVERSATION_ID` is rejected.
- For multimodal content, define a structured content representation or object-storage reference rather than assuming all content is plain text.

##### **3. FEEDBACK**

| Column        | Data Type   | Size | Constraint   | Description                              |
|---------------|-------------|------|--------------|------------------------------------------|
| ID            | UUID        | -    | PK, NOT NULL | UUIDv7                                   |
| MESSAGE_ID    | UUID        | -    | FK, NOT NULL | Assistant message reference (MESSAGE.ID) |
| USER_ID       | UUID        | -    | NOT NULL     | Authenticated user who gave the feedback |
| FEEDBACK_TYPE | VARCHAR     | 20   | NOT NULL     | THUMBS_UP, THUMBS_DOWN                   |
| COMMENTS      | TEXT        | -    | NULL         | Optional written feedback                |
| CREATED_AT    | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                |
| UPDATED_AT    | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp             |

**Constraints**

| Constraint Name            | Constraint Type | Definition                                                          |
|----------------------------|-----------------|---------------------------------------------------------------------|
| PK_FEEDBACK                | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                  |
| FK_FEEDBACK_MESSAGE        | FOREIGN KEY     | `FOREIGN KEY (MESSAGE_ID) REFERENCES MESSAGE(ID) ON DELETE CASCADE` |
| CHK_FEEDBACK_FEEDBACK_TYPE | CHECK           | `CHECK (FEEDBACK_TYPE IN ('THUMBS_UP', 'THUMBS_DOWN'))`             |

**Additional Indexes**

| Index Name              | Definition           | Purpose                         |
|-------------------------|----------------------|---------------------------------|
| IDX_FEEDBACK_MESSAGE_ID | `INDEX (MESSAGE_ID)` | Retrieve feedback for a message |

**Design notes:**

- The source requires the authenticated user identity to be recorded or otherwise associated with feedback so ownership and duplicate-feedback rules can be enforced; it is modelled here as `USER_ID`.
- If the feedback cardinality rule is "one feedback per user per assistant message", enforce it with `UK_FEEDBACK_MESSAGE_ID_USER_ID UNIQUE (MESSAGE_ID, USER_ID)`, which also serves the "feedback by user identity" lookup. Pending decision (see [Open Questions](#open-questions)).

##### **4. EXECUTION**

| Column               | Data Type   | Size | Constraint          | Description                                                                  |
|----------------------|-------------|------|---------------------|------------------------------------------------------------------------------|
| ID                   | UUID        | -    | PK, NOT NULL        | UUIDv7, generated by the Orchestration Component (the quota reservation key) |
| CONVERSATION_ID      | UUID        | -    | FK, NOT NULL        | Conversation reference (CONVERSATION.ID)                                     |
| USER_MESSAGE_ID      | UUID        | -    | FK, NOT NULL        | User message reference (MESSAGE.ID)                                          |
| ASSISTANT_MESSAGE_ID | UUID        | -    | FK, UK, NULL        | Assistant message reference (MESSAGE.ID)                                     |
| MODEL                | VARCHAR     | 100  | NULL                | Selected model                                                               |
| PROVIDER             | VARCHAR     | 100  | NULL                | AI provider                                                                  |
| STATUS               | VARCHAR     | 20   | NOT NULL            | PROCESSING, COMPLETED, FAILED, CANCELLED                                     |
| INPUT_TOKENS         | INTEGER     | -    | NOT NULL, DEFAULT 0 | Input token count                                                            |
| OUTPUT_TOKENS        | INTEGER     | -    | NOT NULL, DEFAULT 0 | Output token count                                                           |
| STARTED_AT           | TIMESTAMPTZ | -    | NULL                | Execution start timestamp                                                    |
| COMPLETED_AT         | TIMESTAMPTZ | -    | NULL                | Execution completion timestamp                                               |
| CREATED_AT           | TIMESTAMPTZ | -    | NOT NULL            | Record creation timestamp                                                    |
| UPDATED_AT           | TIMESTAMPTZ | -    | NOT NULL            | Last record update timestamp                                                 |

**Constraints**

| Constraint Name                   | Constraint Type | Definition                                                                    |
|-----------------------------------|-----------------|-------------------------------------------------------------------------------|
| PK_EXECUTION                      | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                            |
| FK_EXECUTION_CONVERSATION         | FOREIGN KEY     | `FOREIGN KEY (CONVERSATION_ID) REFERENCES CONVERSATION(ID) ON DELETE CASCADE` |
| FK_EXECUTION_USER_MESSAGE         | FOREIGN KEY     | `FOREIGN KEY (USER_MESSAGE_ID) REFERENCES MESSAGE(ID) ON DELETE CASCADE`      |
| FK_EXECUTION_ASSISTANT_MESSAGE    | FOREIGN KEY     | `FOREIGN KEY (ASSISTANT_MESSAGE_ID) REFERENCES MESSAGE(ID) ON DELETE CASCADE` |
| UK_EXECUTION_ASSISTANT_MESSAGE_ID | UNIQUE          | `UNIQUE (ASSISTANT_MESSAGE_ID)`                                               |
| CHK_EXECUTION_STATUS              | CHECK           | `CHECK (STATUS IN ('PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED'))`        |
| CHK_EXECUTION_INPUT_TOKENS        | CHECK           | `CHECK (INPUT_TOKENS >= 0)`                                                   |
| CHK_EXECUTION_OUTPUT_TOKENS       | CHECK           | `CHECK (OUTPUT_TOKENS >= 0)`                                                  |

**Additional Indexes**

| Index Name                    | Definition                | Purpose                                |
|-------------------------------|---------------------------|----------------------------------------|
| IDX_EXECUTION_CONVERSATION_ID | `INDEX (CONVERSATION_ID)` | Retrieve executions for a conversation |

**Design notes:**

- Execution metadata is supplied by the Orchestration Component. One execution refers to its user message and assistant message.
- A user message can have several executions (the original response and each regeneration); an assistant message is produced by exactly one execution (`UK_EXECUTION_ASSISTANT_MESSAGE_ID`).
- `ON DELETE CASCADE` on every foreign key: conversations are soft-deleted in the MVP, so cascades only run when a retention purge physically removes a conversation, and then remove its messages, feedback, executions and tool history with it.
- `ASSISTANT_MESSAGE_ID` is nullable while it is undecided whether the assistant message is created as `PENDING` before execution (see [Open Questions](#open-questions)).
- An additional index on the relevant status/time fields is required by the source; its exact columns depend on the query paths (see [Open Questions](#open-questions)).

##### **5. EXECUTION_TOOL**

| Column          | Data Type   | Size | Constraint   | Description                                               |
|-----------------|-------------|------|--------------|-----------------------------------------------------------|
| ID              | UUID        | -    | PK, NOT NULL | UUIDv7                                                    |
| EXECUTION_ID    | UUID        | -    | FK, NOT NULL | Execution reference (EXECUTION.ID)                        |
| SEQUENCE_NUMBER | INTEGER     | -    | NOT NULL     | Order in which the tool was executed                      |
| TOOL_TYPE       | VARCHAR     | 20   | NOT NULL     | MCP, AGENT, SKILL                                         |
| TOOL_ID         | VARCHAR     | 100  | NOT NULL     | Artifact reference                                        |
| TOOL_NAME       | VARCHAR     | 255  | NOT NULL     | Executed tool name                                        |
| INPUT           | JSONB       | -    | NULL         | Tool input, subject to redaction and data-handling rules  |
| OUTPUT          | JSONB       | -    | NULL         | Tool output, subject to redaction and data-handling rules |
| STATUS          | VARCHAR     | 20   | NOT NULL     | SUCCESS, FAILED                                           |
| STARTED_AT      | TIMESTAMPTZ | -    | NULL         | Tool execution start                                      |
| COMPLETED_AT    | TIMESTAMPTZ | -    | NULL         | Tool execution completion                                 |
| CREATED_AT      | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp                                 |
| UPDATED_AT      | TIMESTAMPTZ | -    | NOT NULL     | Last record update timestamp                              |

**Constraints**

| Constraint Name              | Constraint Type | Definition                                                              |
|------------------------------|-----------------|-------------------------------------------------------------------------|
| PK_EXECUTION_TOOL            | PRIMARY KEY     | `PRIMARY KEY (ID)`                                                      |
| FK_EXECUTION_TOOL_EXECUTION  | FOREIGN KEY     | `FOREIGN KEY (EXECUTION_ID) REFERENCES EXECUTION(ID) ON DELETE CASCADE` |
| CHK_EXECUTION_TOOL_TOOL_TYPE | CHECK           | `CHECK (TOOL_TYPE IN ('MCP', 'AGENT', 'SKILL'))`                        |
| CHK_EXECUTION_TOOL_STATUS    | CHECK           | `CHECK (STATUS IN ('SUCCESS', 'FAILED'))`                               |

**Additional Indexes**

| Index Name                                      | Definition                              | Purpose                            |
|-------------------------------------------------|-----------------------------------------|------------------------------------|
| IDX_EXECUTION_TOOL_EXECUTION_ID_SEQUENCE_NUMBER | `INDEX (EXECUTION_ID, SEQUENCE_NUMBER)` | Ordered tool history per execution |

**Design notes:**

- Stores the tools invoked during an execution in their execution order. One execution can contain many ordered tool-execution records.
- Tool input/output can contain sensitive information. Apply size limits, redaction, access controls and retention rules. Avoid storing secrets or unrestricted raw payloads.
- `CREATED_AT` / `UPDATED_AT` are added to match the mandatory-column convention; they are not in the source notes.

**Views**

View required: **No**. The documented access paths are single-table queries served by the indexes above.

!!! note

    Use deterministic ordering for pagination. Review query plans and add indexes based on measured workload.

### API Specifications

!!! note

    All user identity is derived from the validated access token. The client must not send `userId` as an authority for access control. Public/client-facing APIs use HTTP; internal synchronous calls from the Orchestration Component use gRPC, with service methods that follow the equivalent resource operations of the endpoints below.

#### Health Check Endpoint API

| Attribute                        | Value                                  |
|----------------------------------|----------------------------------------|
| **Protocol**                     | REST                                   |
| **Method**                       | GET                                    |
| **Endpoint**                     | `/internal/conversation/api/v1/health` |
| **Timeout**                      | 60 seconds                             |
| **Authentication**               | No                                     |
| **Authorization**                | No                                     |
| **Caching**                      | No                                     |
| **Audit**                        | No                                     |
| **Synchronous/Asynchronous**     | Synchronous                            |
| **Idempotency**                  | Yes                                    |
| **Pagination**                   | No                                     |
| **Internal/External API**        | Internal                               |
| **Read/Write Heavy Operation**   | NA                                     |
| **Number of request per second** | 1                                      |
| **Success Http Status Code**     | 200 OK                                 |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```

#### Create or Update Conversation API

| Attribute                        | Value                                                                  |
|----------------------------------|------------------------------------------------------------------------|
| **Protocol**                     | gRPC (internal, from Orchestration Component); resource contract below |
| **Method**                       | PUT                                                                    |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}`                  |
| **Timeout**                      | 60 seconds                                                             |
| **Authentication**               | Yes                                                                    |
| **Authorization**                | Yes                                                                    |
| **Caching**                      | No                                                                     |
| **Audit**                        | Yes                                                                    |
| **Synchronous/Asynchronous**     | Synchronous                                                            |
| **Idempotency**                  | Yes                                                                    |
| **Pagination**                   | NA                                                                     |
| **Internal/External API**        | Internal                                                               |
| **Read/Write Heavy Operation**   | Write Heavy                                                            |
| **Number of request per second** |                                                                        |
| **Success Http Status Code**     | 201 CREATED (created) / 200 OK (updated)                               |

=== "Request"

    ```json
    {
      "workspaceId": "<UUIDv7>",
      "name": "Microservices architecture"
    }
    ```

=== "Response"

    To be defined (see Open Questions).

!!! note

    The UI generates the conversation ID using UUIDv7. The Orchestration Component calls this API to ensure the conversation exists and to update its generated name when appropriate. The operation may create a conversation if it does not exist, or update permitted metadata if it exists and belongs to the authenticated user. It must never overwrite another user's conversation.

    `workspaceId` is required when the conversation is created and must match the stored value on later calls. For an existing conversation Orchestration Component takes it from the Get Conversation API rather than from the client. Orchestration Component has already confirmed with Assistant Component that the workspace belongs to the user and is enabled.

#### Get Conversation API

| Attribute                        | Value                                                                       |
|----------------------------------|-----------------------------------------------------------------------------|
| **Protocol**                     | gRPC (internal, from Orchestration Component); REST resource contract below |
| **Method**                       | GET                                                                         |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}`                       |
| **Timeout**                      | 60 seconds                                                                  |
| **Authentication**               | Yes                                                                         |
| **Authorization**                | Yes (conversation owner)                                                    |
| **Caching**                      | No                                                                          |
| **Audit**                        | No                                                                          |
| **Synchronous/Asynchronous**     | Synchronous                                                                 |
| **Idempotency**                  | Yes                                                                         |
| **Pagination**                   | NA                                                                          |
| **Internal/External API**        | Internal and External                                                       |
| **Read/Write Heavy Operation**   | Read Heavy                                                                  |
| **Number of request per second** |                                                                             |
| **Success Http Status Code**     | 200 OK                                                                      |

=== "Request"

    None

=== "Response"

    ```json
    {
      "id": "<UUIDv7>",
      "userId": "<UUIDv7>",
      "workspaceId": "<UUIDv7>",
      "name": "Microservices architecture",
      "createdAt": "2026-12-18T10:00:00Z",
      "updatedAt": "2026-12-18T10:30:00Z"
    }
    ```

!!! note

    Orchestration Component calls this first for every prompt, to check ownership and to take the conversation's `workspaceId` before it asks Assistant Component for the workspace configuration. Returns 404 NOT_FOUND if the conversation doesn't exist (the prompt then starts a new conversation), belongs to another user or is soft-deleted.

#### Rename Conversation API

| Attribute                        | Value                                                 |
|----------------------------------|-------------------------------------------------------|
| **Protocol**                     | REST                                                  |
| **Method**                       | PATCH                                                 |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}` |
| **Timeout**                      | 60 seconds                                            |
| **Authentication**               | Yes                                                   |
| **Authorization**                | Yes                                                   |
| **Caching**                      | No                                                    |
| **Audit**                        | Yes                                                   |
| **Synchronous/Asynchronous**     | Synchronous                                           |
| **Idempotency**                  | Yes                                                   |
| **Pagination**                   | NA                                                    |
| **Internal/External API**        | External                                              |
| **Read/Write Heavy Operation**   | Write Heavy                                           |
| **Number of request per second** |                                                       |
| **Success Http Status Code**     | 200 OK                                                |

=== "Request"

    ```json
    {
      "name": "Distributed systems"
    }
    ```

=== "Response"

    To be defined (see Open Questions).

#### Delete Conversation API

| Attribute                        | Value                                                 |
|----------------------------------|-------------------------------------------------------|
| **Protocol**                     | REST                                                  |
| **Method**                       | DELETE                                                |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}` |
| **Timeout**                      | 60 seconds                                            |
| **Authentication**               | Yes                                                   |
| **Authorization**                | Yes                                                   |
| **Caching**                      | No                                                    |
| **Audit**                        | Yes                                                   |
| **Synchronous/Asynchronous**     | Synchronous                                           |
| **Idempotency**                  | Yes                                                   |
| **Pagination**                   | NA                                                    |
| **Internal/External API**        | External                                              |
| **Read/Write Heavy Operation**   | Write Heavy                                           |
| **Number of request per second** |                                                       |
| **Success Http Status Code**     | 204 NO_CONTENT                                        |

=== "Request"

    None

=== "Response"

    None

!!! note

    MVP behavior: soft-delete the conversation (`DELETED = TRUE`). Deleted conversations must not appear in normal list, retrieval or message APIs.

#### List Conversations API

| Attribute                        | Value                                                                         |
|----------------------------------|-------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                          |
| **Method**                       | GET                                                                           |
| **Endpoint**                     | `/conversation/api/v1/conversations?workspaceId={workspaceId}&page=0&size=20` |
| **Timeout**                      | 60 seconds                                                                    |
| **Authentication**               | Yes                                                                           |
| **Authorization**                | Yes                                                                           |
| **Caching**                      | No                                                                            |
| **Audit**                        | No                                                                            |
| **Synchronous/Asynchronous**     | Synchronous                                                                   |
| **Idempotency**                  | Yes                                                                           |
| **Pagination**                   | Yes                                                                           |
| **Internal/External API**        | External                                                                      |
| **Read/Write Heavy Operation**   | Read Heavy                                                                    |
| **Number of request per second** |                                                                               |
| **Success Http Status Code**     | 200 OK                                                                        |

=== "Request"

    None

=== "Response"

    ```json
    {
      "conversations": [
        {
          "id": "<UUIDv7>",
          "workspaceId": "<UUIDv7>",
          "name": "Microservices architecture",
          "lastMessage": "Explain service boundaries",
          "createdAt": "2026-12-18T10:00:00Z",
          "updatedAt": "2026-12-18T10:30:00Z"
        }
      ],
      "page": 0,
      "size": 20,
      "hasMore": true
    }
    ```

!!! note

    `workspaceId` is required: only the caller's non-deleted conversations in that workspace are returned (filtered by `USER_ID` and `WORKSPACE_ID`, so another user's workspace ID returns an empty list).

    Return conversation metadata and a lightweight last-message preview only. Do not return the last 20 full messages for every conversation on the home page.

#### Retrieve Conversation Messages API

| Attribute                        | Value                                                                                             |
|----------------------------------|---------------------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                              |
| **Method**                       | GET                                                                                               |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}/messages?page=0&size=20&sort=createdAt,desc` |
| **Timeout**                      | 60 seconds                                                                                        |
| **Authentication**               | Yes                                                                                               |
| **Authorization**                | Yes                                                                                               |
| **Caching**                      | No                                                                                                |
| **Audit**                        | No                                                                                                |
| **Synchronous/Asynchronous**     | Synchronous                                                                                       |
| **Idempotency**                  | Yes                                                                                               |
| **Pagination**                   | Yes                                                                                               |
| **Internal/External API**        | External                                                                                          |
| **Read/Write Heavy Operation**   | Read Heavy                                                                                        |
| **Number of request per second** |                                                                                                   |
| **Success Http Status Code**     | 200 OK                                                                                            |

=== "Request"

    None

=== "Response"

    To be defined (see Open Questions).

!!! note

    Messages are retrieved only when the user opens a conversation. Support pagination and a deterministic secondary sort (for example, message ID) to avoid unstable ordering when timestamps match.

#### Create Feedback API

| Attribute                        | Value                                                                               |
|----------------------------------|-------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                |
| **Method**                       | POST                                                                                |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}/messages/{messageId}/feedback` |
| **Timeout**                      | 60 seconds                                                                          |
| **Authentication**               | Yes                                                                                 |
| **Authorization**                | Yes                                                                                 |
| **Caching**                      | No                                                                                  |
| **Audit**                        | Yes                                                                                 |
| **Synchronous/Asynchronous**     | Synchronous                                                                         |
| **Idempotency**                  | Yes                                                                                 |
| **Pagination**                   | NA                                                                                  |
| **Internal/External API**        | External                                                                            |
| **Read/Write Heavy Operation**   | Write Heavy                                                                         |
| **Number of request per second** |                                                                                     |
| **Success Http Status Code**     | 201 CREATED                                                                         |

=== "Request"

    ```json
    {
      "feedbackType": "THUMBS_UP",
      "comments": "The explanation was helpful."
    }
    ```

=== "Response"

    To be defined (see Open Questions).

!!! note

    Supported types: `THUMBS_UP` and `THUMBS_DOWN`. Written comments are optional. Feedback must refer to an assistant message, in the specified conversation, owned by the authenticated user. How idempotency is achieved depends on the feedback cardinality decision (see [Open Questions](#open-questions)); if one feedback record per user per assistant message is allowed, enforce it with a database constraint.

#### Update Feedback API

| Attribute                        | Value                                                                                            |
|----------------------------------|--------------------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                             |
| **Method**                       | PUT                                                                                              |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}/messages/{messageId}/feedback/{feedbackId}` |
| **Timeout**                      | 60 seconds                                                                                       |
| **Authentication**               | Yes                                                                                              |
| **Authorization**                | Yes                                                                                              |
| **Caching**                      | No                                                                                               |
| **Audit**                        | Yes                                                                                              |
| **Synchronous/Asynchronous**     | Synchronous                                                                                      |
| **Idempotency**                  | Yes                                                                                              |
| **Pagination**                   | NA                                                                                               |
| **Internal/External API**        | External                                                                                         |
| **Read/Write Heavy Operation**   | Write Heavy                                                                                      |
| **Number of request per second** |                                                                                                  |
| **Success Http Status Code**     | 200 OK                                                                                           |

=== "Request"

    To be defined (see Open Questions).

=== "Response"

    To be defined (see Open Questions).

#### Retrieve Feedback API

| Attribute                        | Value                                                                                            |
|----------------------------------|--------------------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                             |
| **Method**                       | GET                                                                                              |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}/messages/{messageId}/feedback/{feedbackId}` |
| **Timeout**                      | 60 seconds                                                                                       |
| **Authentication**               | Yes                                                                                              |
| **Authorization**                | Yes                                                                                              |
| **Caching**                      | No                                                                                               |
| **Audit**                        | No                                                                                               |
| **Synchronous/Asynchronous**     | Synchronous                                                                                      |
| **Idempotency**                  | Yes                                                                                              |
| **Pagination**                   | NA                                                                                               |
| **Internal/External API**        | External                                                                                         |
| **Read/Write Heavy Operation**   | Read Heavy                                                                                       |
| **Number of request per second** |                                                                                                  |
| **Success Http Status Code**     | 200 OK                                                                                           |

=== "Request"

    None

=== "Response"

    To be defined (see Open Questions).

#### Delete Feedback API

| Attribute                        | Value                                                                                            |
|----------------------------------|--------------------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                             |
| **Method**                       | DELETE                                                                                           |
| **Endpoint**                     | `/conversation/api/v1/conversations/{conversationId}/messages/{messageId}/feedback/{feedbackId}` |
| **Timeout**                      | 60 seconds                                                                                       |
| **Authentication**               | Yes                                                                                              |
| **Authorization**                | Yes                                                                                              |
| **Caching**                      | No                                                                                               |
| **Audit**                        | Yes                                                                                              |
| **Synchronous/Asynchronous**     | Synchronous                                                                                      |
| **Idempotency**                  | Yes                                                                                              |
| **Pagination**                   | NA                                                                                               |
| **Internal/External API**        | External                                                                                         |
| **Read/Write Heavy Operation**   | Write Heavy                                                                                      |
| **Number of request per second** |                                                                                                  |
| **Success Http Status Code**     | 204 NO_CONTENT                                                                                   |

=== "Request"

    None

=== "Response"

    None

### Topic Specifications

NA. The component neither publishes nor consumes topics. Execution results (completed, failed, cancelled, with token usage) are published by the Orchestration Component once this component acknowledges the final save; see the [User Query Execution Result Topic](../orchestration-service/readme.md#user-query-execution-result-topic) for the payload.

### Scheduled Jobs

NA. No scheduler is required yet. Data retention and eventual deletion requirements should still be documented; a cleanup job can be introduced when retention rules and operational needs are defined (see [Open Questions](#open-questions)).

### Sequence Diagrams

#### Conversation Message Execution Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Orch as Orchestration Service
    participant Conv as Conversation Service
    participant DB as PostgreSQL
    participant Kafka as Message Broker
    participant Usage as Usage Service
    participant Mem as Memory Service

    User->>Client: Submit prompt
    Client->>Client: Generate UUIDv7 conversation and message IDs
    Client->>Orch: Submit prompt (workspaceId)
    Orch->>Conv: Create/ensure conversation in workspaceId, persist user message and initial execution with its executionId (gRPC)
    Conv->>Conv: New conversation: store WORKSPACE_ID. Existing: check it matches
    Conv->>DB: Commit conversation, user message, EXECUTION (STATUS = PROCESSING)
    DB-->>Conv: Committed
    Conv-->>Orch: Acknowledged
    Orch->>Orch: Execute request
    Orch-->>Client: Stream response
    Orch->>Conv: Submit assistant message, final execution status, model/provider/tokens, ordered tool executions (gRPC)
    Conv->>Conv: Validate ownership and relationships
    alt Execution completed
        Conv->>DB: Commit assistant message, EXECUTION (COMPLETED) with token usage, EXECUTION_TOOL rows (one transaction)
    else Execution failed or cancelled
        Conv->>DB: Commit final records with STATUS = FAILED / CANCELLED (one transaction)
    end
    DB-->>Conv: Committed
    Conv-->>Orch: Acknowledged
    Orch->>Kafka: Publish execution result (paia.user-query-execution-result.<env>.topic)
    Kafka->>Usage: Consume event
    Kafka->>Mem: Consume event
```

1. The UI (Web Application) generates UUIDv7 conversation and message IDs.
2. The UI submits the prompt, with the selected `workspaceId`, to the Orchestration Component.
3. The Orchestration Component (after validating the workspace with the Assistant Component) asks the Conversation Component to create/ensure the conversation in that workspace and persist the user message and initial execution state. The execution ID is generated by the Orchestration Component, which has already reserved quota with it in the Usage Component; a retried call with the same ID is idempotent.
    - A new conversation stores `WORKSPACE_ID`; for an existing conversation the stored value must match, otherwise the call is rejected.
    - The initial user message and `PROCESSING` execution state may be committed before model execution begins.
4. The Orchestration Component executes the request and streams the response.
5. The Orchestration Component submits the assistant message, final execution status, model/provider/token details and ordered tool-execution records.
6. The Conversation Component validates ownership and relationships.
7. The Conversation Component commits the relevant final records in one local transaction:
    - Final assistant message.
    - Final execution status and token usage.
    - Ordered tool history.
8. After the acknowledgement, the Orchestration Component publishes the execution result to the [User Query Execution Result Topic](../orchestration-service/readme.md#user-query-execution-result-topic).
9. The Usage Component and the Memory Component consume the event independently. The Usage Component reconciles the quota reservation made before execution.

- **On failure or cancellation:** a failed or cancelled execution is also persisted with its final status, and the Orchestration Component publishes `USER_QUERY_EXECUTION_FAILED` or `USER_QUERY_EXECUTION_CANCELLED`.

!!! note

    Cross-component workflows use eventual consistency; distributed transactions are not introduced. Write operations are idempotent so that the Orchestration Component can retry safely.

---

## Dependencies

### Application Components

| Attribute               | Description                                                                                                                                                                       |
|-------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Orchestration Component | Caller over gRPC; ensures conversations exist (with their `workspaceId`) and supplies messages and execution details                                                              |
| Assistant Component     | Owner of the workspaces that conversations reference by `WORKSPACE_ID` (reference only; no call)                                                                                  |
| Audit Component         | Receives an `AUDIT_ACTIVITY_RECORDED` event on [`paia.audit-details.<env>.topic`](../audit-service/readme.md#audit-details-topic) for every API, job and topic marked Audit = Yes |

### Infrastructure Providers

| Attribute              | Description                                                                                            |
|------------------------|--------------------------------------------------------------------------------------------------------|
| Secret Provider        | For central secret management                                                                          |
| Configuration Provider | For central configuration management                                                                   |
| SQL Database           | For storing conversation, message, feedback and execution data                                         |
| Message Broker         | NA. The component publishes no events (execution results are published by the Orchestration Component) |

---

## Open Questions

| ID | Question                                                                                                                                                                             |
|----|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Exact representation and storage of multimodal message content                                                                                                                       |
| 02 | Whether assistant messages are created as `PENDING` before execution or created only when final output is available                                                                  |
| 03 | Whether partial streamed content is persisted incrementally                                                                                                                          |
| 04 | Feedback cardinality: one current feedback per user/message or multiple feedback records (drives `UK_FEEDBACK_MESSAGE_ID_USER_ID` and Create Feedback idempotency)                   |
| 05 | Retention and deletion policy for messages, feedback, execution history, tool inputs/outputs, backups and downstream copies                                                          |
| 06 | Whether the Memory Component needs fields beyond the execution-result payload owned by the Orchestration Component                                                                   |
| 07 | API contracts (endpoints/gRPC methods) for persisting the user message and initial execution, and for submitting the assistant message, final execution status and tool executions   |
| 08 | Response payloads for Create or Update Conversation, Rename Conversation, Retrieve Conversation Messages, Create/Update/Retrieve Feedback; request payload for Update Feedback       |
| 09 | Whether Create or Update Conversation should move under the `/internal/` prefix, given it is called only by the Orchestration Component                                              |
| 10 | Data types and sizes for all columns (proposed above), and the status/time index for `EXECUTION`                                                                                     |
| 11 | Whether a retention cleanup job is needed once retention rules are defined                                                                                                           |
| 12 | Whether the component uses Redis (baseline technology row kept; the source does not mention a cache)                                                                                 |
| 13 | Expected requests per second for each API                                                                                                                                            |
| 14 | Visibility of conversations in a disabled (deleted) workspace: assumed hidden in the UI with the workspace and retained here; confirm, and whether retention cleanup applies to them |
