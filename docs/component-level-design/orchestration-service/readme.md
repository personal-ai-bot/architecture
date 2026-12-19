# Orchestration Component

## Introduction

- The Orchestration Component coordinates an AI request from the client through model execution and returns the response to the client.
- It manages request execution, streaming, cancellation, model/provider integration, and coordination with supporting components.
- It does not own conversation data or assistant configuration data.

---

## Requirements

### Functional Requirements

| ID | Description                                                                                                                                                                                                           |
|----|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Accept user prompts and supported input modalities                                                                                                                                                                    |
| 02 | Generate AI responses using supported output modalities                                                                                                                                                               |
| 03 | Stream responses to clients                                                                                                                                                                                           |
| 04 | Support stopping/cancelling an ongoing execution                                                                                                                                                                      |
| 05 | Support response regeneration                                                                                                                                                                                         |
| 06 | Continue conversations using previously stored context                                                                                                                                                                |
| 07 | Retrieve the configuration (default model, system prompt, temperature) and the enabled MCP, Agent and Skill artifacts of the conversation's workspace from Assistant Component in one call, passing the `workspaceId` |
| 08 | Validate the selected model and requested capabilities against the user's subscription entitlements                                                                                                                   |
| 09 | Handle AI provider/model failures and configured fallback behavior                                                                                                                                                    |
| 10 | Provide execution status and meaningful errors                                                                                                                                                                        |
| 11 | Coordinate persistence with Conversation Component                                                                                                                                                                    |
| 12 | Publish completion events through Conversation Component's Transactional Outbox                                                                                                                                       |
| 13 | Accept the selected `workspaceId` with every prompt, validate it with Assistant Component before any other call, and pass it to Conversation Component                                                                |

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). List only component-specific NFRs here.

| ID | Category    | Description                                                                                                                                                |
|----|-------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Security    | Derive user identity from the validated access token; never trust a client-supplied user ID                                                                |
| 02 | Security    | Authorize access to the conversation and message before execution or cancellation                                                                          |
| 03 | Security    | Validate model and feature access server-side through Subscription Component or trusted entitlement data                                                   |
| 04 | Security    | Do not expose provider credentials to the client                                                                                                           |
| 05 | Security    | Protect prompts, model outputs and tool results from unauthorized access                                                                                   |
| 06 | Security    | Apply request size limits, rate limits and timeouts                                                                                                        |
| 07 | Security    | Redact secrets and sensitive data from logs and tool execution diagnostics                                                                                 |
| 08 | Security    | Use service-to-service identity for internal gRPC calls                                                                                                    |
| 09 | Reliability | Apply timeouts to provider and internal component calls                                                                                                    |
| 10 | Reliability | Support cancellation propagation where provider capabilities allow it                                                                                      |
| 11 | Reliability | Handle provider throttling, unavailability and malformed responses                                                                                         |
| 12 | Reliability | Apply fallback only where policy allows it; do not silently switch models if the user explicitly selected a model and the change affects expected behavior |
| 13 | Reliability | Use bounded concurrency and backpressure for streaming                                                                                                     |
| 14 | Reliability | Treat client disconnects explicitly                                                                                                                        |
| 15 | Reliability | Ensure retries do not create duplicate messages or executions; use UUIDv7 identifiers and idempotent persistence operations                                |
| 16 | Reliability | Persist final status as `COMPLETED`, `FAILED` or `CANCELLED`                                                                                               |

---

## Responsibility and boundary definition

| Responsibility                                                     | Orchestration Component                        | AI Model Provider                |
|--------------------------------------------------------------------|------------------------------------------------|----------------------------------|
| Validate the selected model against subscription entitlements      | Yes                                            | No                               |
| Invoke models                                                      | Yes (through the AI Model Gateway abstraction) | Partially (executes the model)   |
| Handle provider-specific behavior                                  | Yes (AI Model Gateway)                         | No                               |
| Stream response chunks to the client                               | Yes                                            | No                               |
| Cancel an ongoing upstream operation                               | Yes (requests and propagates cancellation)     | Partially (only where supported) |
| Handle provider throttling, unavailability and malformed responses | Yes                                            | No                               |
| Apply model fallback                                               | Yes (only where policy allows)                 | No                               |
| Keep provider credentials away from the client                     | Yes                                            | No                               |

### Boundary definition

The Orchestration Component does not own the following; they belong to other components:

- Conversation, message or feedback records (Conversation Component).
- MCP, Agent or Skill configurations (Assistant Component).
- Subscription plans or payment lifecycle (Subscription Component).
- Usage tracking as the system of record (Usage Component; the Orchestration Component does not track usage directly).
- Long-term user memory (Memory Component; not managed directly).
- Sending notifications (Notification Component).

---

## Technology and architecture decisions

### Technology Decisions

| Sl No | Decision Area              | Decision Taken                                                                       |
|-------|----------------------------|--------------------------------------------------------------------------------------|
| 01    | Backend framework          | Java, Spring Boot                                                                    |
| 02    | Database                   | NA (no owned database; data is persisted by Conversation Component)                  |
| 03    | Cache                      | Redis (model list cache, entitlement cache, cross-instance cancellation signals)     |
| 04    | Secret Management          | AWS Secrets Manager                                                                  |
| 05    | Configuration Management   | AWS Parameter Store                                                                  |
| 06    | Messaging Provider         | Kafka (asynchronous downstream events, published by Conversation Component's outbox) |
| 07    | Model provider integration | AI Model Gateway abstraction                                                         |

### Architecture Decisions

| Sl No | Decision Area                        | Decision Taken                                                                                                                                                                                                                                      |
|-------|--------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01    | Component architecture               | Microservices                                                                                                                                                                                                                                       |
| 02    | API communication                    | REST APIs (Synchronous and Asynchronous)                                                                                                                                                                                                            |
| 03    | Client-facing streaming              | HTTP + Server-Sent Events (SSE)                                                                                                                                                                                                                     |
| 04    | Internal synchronous component calls | gRPC                                                                                                                                                                                                                                                |
| 05    | Asynchronous communication           | Event-Driven Architecture, indirectly: the component owns no topics. Completion events are published by Conversation Component's Transactional Outbox in the same transaction that stores the execution, so no event is lost if Orchestration fails |

### Orchestration Component Decisions

| Sl No | Decision Area                                  | Decision Taken                                                                                                                                                                                                                                                                                                                                                                                  |
|-------|------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01    | Prompt submission and streaming                | A single HTTP POST request with an SSE response (MVP). The request body carries the prompt and the response streams generated content. This avoids placing a potentially large or sensitive prompt in a GET URL and avoids a separate POST-to-GET in-memory execution hand-off                                                                                                                  |
| 02    | Identifier generation                          | The UI generates `conversationId` and `messageId`. All generated IDs use UUIDv7                                                                                                                                                                                                                                                                                                                 |
| 03    | Completion event publication                   | No separate outbox in the Orchestration Component. Conversation Component owns the durable execution record and the event publication transaction (Transactional Outbox)                                                                                                                                                                                                                        |
| 04    | Execution state                                | Transient execution state lives in memory while a request runs; it must never be the only durable record of a completed or failed execution                                                                                                                                                                                                                                                     |
| 05    | Entitlement enforcement                        | The selected model and entitlement are always validated server-side during execution; client-side checks are for user experience, not security enforcement                                                                                                                                                                                                                                      |
| 06    | Cancellation                                   | Best-effort. Cancellation is propagated to the execution and the upstream provider operation where supported, not just to network output                                                                                                                                                                                                                                                        |
| 07    | Regeneration                                   | Regeneration creates a new assistant response/message ID and must not overwrite the previous assistant response                                                                                                                                                                                                                                                                                 |
| 08    | Workspace context                              | The workspace comes from the conversation. Only the first message of a new conversation carries `workspaceId`; for an existing conversation a different value is rejected. Assistant Component validates the workspace (owned by the user, enabled) and returns its configuration and artifacts **before** the user message is persisted, so no conversation is created in an invalid workspace |
| 09    | Execution configuration                        | Model: the request's `model` if given, else the workspace `defaultModel`, else the platform default; the result is always entitlement-checked. Temperature: workspace value, else platform default. Instructions are layered as platform system and security instructions, then the workspace system prompt, then conversation context; the workspace prompt never replaces the platform layers |
| 10    | Separate GET streaming endpoint                | Not required. Submission (POST) and streaming (SSE) share one HTTP request lifecycle                                                                                                                                                                                                                                                                                                            |
| 11    | Execution context                              | Request-scoped, held in memory by the instance handling the POST. The load balancer keeps the connection on that instance for its whole lifetime                                                                                                                                                                                                                                                |
| 12    | Distributed execution state                    | Not required for streaming. The only cross-instance need is cancellation, handled by a Redis cancellation signal (key with TTL + pub/sub)                                                                                                                                                                                                                                                       |
| 13    | Cancellation                                   | Separate POST endpoint, reachable on any instance; it signals the executing instance through Redis. Closing the SSE connection also cancels                                                                                                                                                                                                                                                     |
| 14    | Conversation persistence and execution history | Owned by Conversation Component; Orchestration keeps nothing durable                                                                                                                                                                                                                                                                                                                            |
| 15    | Instance failure                               | The stream disconnects. The client reloads the persisted history and retries or regenerates; `ORCH-BG-01` marks executions left in `PROCESSING` as failed                                                                                                                                                                                                                                       |
| 16    | SSE event names                                | `message.started`, `message.delta`, then exactly one of `message.completed`, `message.failed` or `message.cancelled`                                                                                                                                                                                                                                                                            |

---

## Detailed Design

### Database Design

#### Chosen Database

NA. The Orchestration Component is execution-focused and does not own a business database for conversation or execution history.

- Conversation-related data (conversations, messages, execution and tool details) is persisted by Conversation Component.
- Transient execution state may exist in memory while a request is running. It must not be the only durable record of a completed or failed execution.
- For the MVP, a single POST + SSE request avoids sharing execution state between separate POST and GET request threads.

!!! note
    If a separate submission/stream architecture is introduced later, execution state and stream delivery must work across multiple application instances; thread-local variables or a local map alone are not sufficient.

#### Entity Relationship Diagram

NA. The component owns no tables.

#### Database Schema

NA. See Conversation Component for the persisted conversation and execution records.

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                                   |
|----------------------------------|-----------------------------------------|
| **Protocol**                     | REST                                    |
| **Method**                       | GET                                     |
| **Endpoint**                     | `/internal/orchestration/api/v1/health` |
| **Timeout**                      | 60 seconds                              |
| **Authentication**               | No                                      |
| **Authorization**                | No                                      |
| **Caching**                      | No                                      |
| **Audit**                        | No                                      |
| **Synchronous/Asynchronous**     | Synchronous                             |
| **Idempotency**                  | Yes                                     |
| **Pagination**                   | No                                      |
| **Internal/External API**        | Internal                                |
| **Read/Write Heavy Operation**   | NA                                      |
| **Number of request per second** | 1                                       |
| **Success Http Status Code**     | 200 OK                                  |

=== "Request"

    None

=== "Response"

    ```json
    {
      "status": "UP"
    }
    ```

#### List Available Models API

Returns the models available to the authenticated user, based on their subscription and the platform configuration. Models the user can't use are left out.

| Attribute                        | Value                                                           |
|----------------------------------|-----------------------------------------------------------------|
| **Protocol**                     | REST                                                            |
| **Method**                       | GET                                                             |
| **Endpoint**                     | `/orchestration/api/v1/models`                                  |
| **Timeout**                      |                                                                 |
| **Authentication**               | Yes                                                             |
| **Authorization**                | Yes (availability is evaluated against the user's subscription) |
| **Caching**                      | Yes (the model list may be cached)                              |
| **Audit**                        | No                                                              |
| **Synchronous/Asynchronous**     | Synchronous                                                     |
| **Idempotency**                  | Yes                                                             |
| **Pagination**                   | No                                                              |
| **Internal/External API**        | External                                                        |
| **Read/Write Heavy Operation**   | Read Heavy                                                      |
| **Number of request per second** |                                                                 |
| **Success Http Status Code**     | 200 OK                                                          |

=== "Request"

    None

=== "Response"

    ```json
    {
      "models": [
        {
          "id": "gpt-4.1",
          "name": "GPT 4.1",
          "provider": "OpenAI"
        }
      ]
    }
    ```

!!! note
    Request headers: `Authorization: Bearer <accessToken>`.

    Assistant Component also calls this operation (gRPC) to check that a workspace's `defaultModel` is in the user's list.

    The model list may be cached. The selected model and entitlement must still be validated server-side during execution; client-side checks are for user experience, not security enforcement.

#### Submit Prompt and Stream Response API

| Attribute                        | Value                                                                           |
|----------------------------------|---------------------------------------------------------------------------------|
| **Protocol**                     | SSE (HTTP POST with `text/event-stream` response)                               |
| **Method**                       | POST                                                                            |
| **Endpoint**                     | `/orchestration/api/v1/conversations/{conversationId}/messages`                 |
| **Timeout**                      |                                                                                 |
| **Authentication**               | Yes                                                                             |
| **Authorization**                | Yes (conversation ownership, workspace ownership and model/feature entitlement) |
| **Caching**                      | No                                                                              |
| **Audit**                        | Yes                                                                             |
| **Synchronous/Asynchronous**     | Synchronous (streaming)                                                         |
| **Idempotency**                  | Yes (UUIDv7 `messageId` and idempotent persistence operations)                  |
| **Pagination**                   | NA                                                                              |
| **Internal/External API**        | External                                                                        |
| **Read/Write Heavy Operation**   | Write Heavy                                                                     |
| **Number of request per second** |                                                                                 |
| **Success Http Status Code**     | 200 OK                                                                          |

=== "Request"

    ```json
    {
      "workspaceId": "<UUIDv7>",
      "messageId": "<UUIDv7>",
      "userInput": "Explain microservices architecture",
      "model": "gpt-4.1"
    }
    ```

    | Field       | Type   | Required                    | Description                                                                                                                                    |
    |-------------|--------|-----------------------------|------------------------------------------------------------------------------------------------------------------------------------------------|
    | workspaceId | UUID   | Only for a new conversation | Workspace of a new conversation. For an existing conversation the workspace is read from Conversation Component; a different value is rejected |
    | messageId   | UUID   | Yes                         | Client-generated UUIDv7 identifying the user message                                                                                           |
    | userInput   | String | Yes                         | User's input                                                                                                                                   |
    | model       | String | No                          | Requested model. If omitted, the workspace's default model is used, then the platform default                                                  |

=== "Response"

    `Content-Type: text/event-stream`

    ```text
    event: message.started
    data: {"messageId":"<assistant-message-id>","status":"PROCESSING"}

    event: message.delta
    data: {"messageId":"<assistant-message-id>","content":"Microservices"}

    event: message.delta
    data: {"messageId":"<assistant-message-id>","content":" architecture is..."}

    event: message.completed
    data: {"messageId":"<assistant-message-id>","status":"COMPLETED"}
    ```

    A stream ends with exactly one terminal event: `message.completed`, `message.failed` (`"status":"FAILED"`, with a sanitized error code) or `message.cancelled` (`"status":"CANCELLED"`).

!!! note
    - Request headers: `Authorization: Bearer <accessToken>` (required), `X-Correlation-Id` (recommended), `Content-Type: application/json` (required), `Accept: text/event-stream` (required). Header names follow the [API Guidelines](../../guidelines/api-guidelines.md).
    - The POST request and its SSE response are one HTTP request. The instance that accepts the POST runs the execution and streams the response on the same connection, so no other request ever needs to find this execution's state on another instance. There is no separate GET stream endpoint.
    - Responsibilities, in order:
        1. Validate the access token and derive the authenticated user ID.
        2. Read the conversation from Conversation Component. If it exists, validate ownership and take its `workspaceId`. If it doesn't, use the request's `workspaceId` (required in that case).
        3. Retrieve the workspace configuration and enabled MCPs, Agents and Skills from Assistant Component; this also validates that the workspace is the user's and is enabled.
        4. Ensure the conversation exists and persist the user message through Conversation Component.
        5. Validate model access and applicable subscription restrictions through Subscription Component.
        6. Execute the model request.
        7. Stream response events to the client using SSE.
        8. Persist the assistant response, execution status and tool execution history through Conversation Component.
        9. Close the SSE connection when the execution completes, fails or is cancelled.
    - The UI generates `conversationId` and `messageId` using UUIDv7. The assistant message ID may be generated by the UI or the Orchestration Component; the implementation must use one consistent contract.
    - If the instance crashes, the stream disconnects without a terminal event. The client then reloads the persisted conversation history and decides whether to retry or regenerate. The user message is already persisted (step 4); `ORCH-BG-01` marks the orphaned execution as failed.

#### Cancel Ongoing Response API

| Attribute                        | Value                                                                                       |
|----------------------------------|---------------------------------------------------------------------------------------------|
| **Protocol**                     | REST                                                                                        |
| **Method**                       | POST                                                                                        |
| **Endpoint**                     | `/orchestration/api/v1/conversations/{conversationId}/messages/{assistantMessageId}/cancel` |
| **Timeout**                      |                                                                                             |
| **Authentication**               | Yes                                                                                         |
| **Authorization**                | Yes (conversation and message ownership)                                                    |
| **Caching**                      | No                                                                                          |
| **Audit**                        | Yes                                                                                         |
| **Synchronous/Asynchronous**     | Asynchronous (best-effort cancellation)                                                     |
| **Idempotency**                  | Yes                                                                                         |
| **Pagination**                   | NA                                                                                          |
| **Internal/External API**        | External                                                                                    |
| **Read/Write Heavy Operation**   | Write Heavy                                                                                 |
| **Number of request per second** |                                                                                             |
| **Success Http Status Code**     | 202 ACCEPTED                                                                                |

=== "Request"

    None

=== "Response"

    ```json
    {
      "messageId": "<assistant-message-id>",
      "status": "CANCELLATION_REQUESTED"
    }
    ```

!!! note
    - Request headers: `Authorization: Bearer <accessToken>` (required), `X-Correlation-Id` (recommended). No request body.
    - **This request can land on a different instance** from the one streaming the response. The receiving instance therefore doesn't look for the execution in its own memory. It validates conversation and message ownership, then writes a cancellation signal to the Distributed Cache (Redis): the key `cancel:{assistantMessageId}` with a short TTL, plus a pub/sub message on the cancellation channel. It returns 202 ACCEPTED straight away.
    - The instance running the execution subscribes to the channel (and checks the key between model chunks and tool calls, in case a message is missed). On a match it signals cancellation to the model provider and any active tool execution where supported, records `CANCELLED` through Conversation Component, sends `message.cancelled` and closes the stream.
    - Responsibilities: validate conversation ownership; locate the active execution (through the cancellation signal); signal cancellation to the provider and active tools; update the execution status through Conversation Component; stop streaming response events.
    - Cancellation is best-effort: the execution may already have completed when the request arrives, in which case the signal expires unused and the completed response stands. Calling it twice is safe.
    - The client can also cancel by closing the SSE connection. That always reaches the right instance, which must then cancel the execution, not just stop sending output.

#### Regenerate Response API

!!! note
    The exact API contract is not finalized; it will be defined with the message lifecycle design (see [Open Questions](#open-questions)). Agreed rules so far:

    - A regeneration operation identifies the original user message.
    - It creates a new assistant response/message ID.
    - It must not overwrite the previous assistant response.
    - It runs in the original conversation's workspace: Orchestration Component uses that conversation's `workspaceId` for the Assistant Component call.

### Topic Specifications

NA. The Orchestration Component neither owns nor consumes topics.

!!! note
    Completion events are published to Kafka by Conversation Component's Transactional Outbox, for downstream consumers such as Usage Component and Memory Component. The Orchestration Component does not maintain a separate outbox for conversation completion events.

### Scheduled Jobs

No scheduled job is required for the core synchronous execution path. The following jobs may be introduced for operational hygiene.

#### ORCH-BG-01 Stale execution reconciliation

| Attribute                     | Value                                                                                                             |
|-------------------------------|-------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Stale execution reconciliation                                                                                    |
| **Purpose**                   | Find executions left in `PROCESSING` due to crashes or interrupted requests and reconcile/mark them appropriately |
| **Description**               | Executions with status `PROCESSING` that are stale; exact staleness threshold and batch to be defined             |
| **Interval / Schedule**       | Every 5 minutes                                                                                                   |
| **Timezone**                  | UTC                                                                                                               |
| **Leader election required**  | Yes                                                                                                               |
| **Execution Mode**            | Single instance                                                                                                   |
| **Distributed Lock Required** | Yes                                                                                                               |
| **Execution Timeout**         | 60 seconds                                                                                                        |
| **Retry Policy**              | Next scheduled run                                                                                                |
| **Failure Handling**          | Log and Skip                                                                                                      |
| **Idempotency**               | Yes                                                                                                               |
| **Batch Size**                |                                                                                                                   |
| **Concurrency**               | Sequential                                                                                                        |
| **Monitoring and Alerting**   | Success/failure metrics, reconciled record count and execution duration                                           |
| **Audit**                     | No                                                                                                                |

#### ORCH-BG-02 Temporary artifact cleanup

| Attribute                     | Value                                                                              |
|-------------------------------|------------------------------------------------------------------------------------|
| **Job Name**                  | Temporary artifact cleanup                                                         |
| **Purpose**                   | Remove abandoned temporary files or generated artifacts, if any                    |
| **Description**               | Abandoned temporary files or generated artifacts; selection criteria to be defined |
| **Interval / Schedule**       | Daily                                                                              |
| **Timezone**                  | UTC                                                                                |
| **Leader election required**  | Yes                                                                                |
| **Execution Mode**            | Single instance                                                                    |
| **Distributed Lock Required** | Yes                                                                                |
| **Execution Timeout**         | 60 seconds                                                                         |
| **Retry Policy**              | Next scheduled run                                                                 |
| **Failure Handling**          | Log and Skip                                                                       |
| **Idempotency**               | Yes                                                                                |
| **Batch Size**                |                                                                                    |
| **Concurrency**               | Sequential                                                                         |
| **Monitoring and Alerting**   | Success/failure metrics, deleted artifact count and execution duration             |
| **Audit**                     | No                                                                                 |

!!! note
    Execution data retention cleanup is not owned by the Orchestration Component: Conversation Component owns the execution records and handles them through its retention policy. Conversation Component also owns outbox publication and cleanup of its persisted conversation/execution records. Do not create duplicate cleanup ownership in the Orchestration Component.

### Sequence Diagrams

#### Submit Prompt and Stream Response Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Orch as Orchestration Service
    participant Conv as Conversation Service
    participant Asst as Assistant Service
    participant Subs as Subscription Service
    participant Gateway as AI Model Gateway / Provider
    participant Kafka as Message Broker

    User->>Client: Enter prompt
    Client->>Orch: POST /orchestration/api/v1/conversations/{conversationId}/messages (Accept: text/event-stream)
    Orch->>Orch: Validate access token, derive user ID
    Orch->>Conv: Read conversation (gRPC)
    alt Conversation exists
        Conv-->>Orch: Owner and workspaceId
        Orch->>Orch: Check owner is the caller
    else New conversation
        Conv-->>Orch: NOT_FOUND
        Orch->>Orch: Use workspaceId from request (required)
    end
    Orch->>Asst: Retrieve workspace configuration and enabled artifacts for workspaceId (gRPC)
    alt Workspace owned by user and enabled
        Asst-->>Orch: Configuration (or null) and MCP, Agent and Skill artifacts
    else Not found, not owned or disabled
        Asst-->>Orch: NOT_FOUND / UNPROCESSABLE_ENTITY
        Orch-->>Client: Error response (nothing persisted)
    end
    Orch->>Conv: Ensure conversation, persist user message and initial execution (gRPC)
    Conv-->>Orch: Acknowledged
    Orch->>Orch: Resolve model (request, workspace default, platform default) and temperature
    Orch->>Subs: Check access to the resolved model and subscription restrictions (gRPC or trusted cache)
    Subs-->>Orch: Entitlement result
    Orch-->>Client: SSE event: message.started
    Orch->>Conv: Retrieve conversation context (gRPC)
    Conv-->>Orch: Conversation history
    Orch->>Orch: Layer platform instructions, workspace system prompt, conversation context
    Orch->>Gateway: Invoke model with temperature and the workspace's artifacts
    loop For each response chunk
        Gateway-->>Orch: Response chunk
        Orch-->>Client: SSE event: message.delta
    end
    Orch->>Conv: Persist assistant message, execution status and tool history (gRPC)
    Conv->>Conv: Commit records and outbox event in a local transaction
    Conv-->>Orch: Acknowledged
    Orch-->>Client: SSE event: message.completed, then close the stream
    Conv->>Kafka: Outbox publisher publishes completion event (includes workspaceId)
```

1. The client submits the prompt with a UUIDv7 `messageId` (and `workspaceId` if the conversation is new). The request and the SSE stream share one HTTP connection, held by one instance.
2. Orchestration Component validates the access token and derives the user ID.
3. Orchestration Component reads the conversation from Conversation Component.
    - **Existing conversation:** it checks ownership and takes the conversation's `workspaceId`. A different `workspaceId` in the request is rejected.
    - **New conversation:** it uses the `workspaceId` from the request; without one the request is rejected.
4. Orchestration Component retrieves the workspace configuration and enabled artifacts from Assistant Component, which also validates the workspace.
    - **On failure:** a workspace that doesn't exist, belongs to another user or is disabled returns an error, and nothing is persisted.
5. Orchestration Component ensures the conversation exists and persists the user message and initial execution state through Conversation Component.
6. Orchestration Component resolves the model (the request's `model`, else the workspace default, else the platform default) and the temperature, then checks model access and subscription restrictions through Subscription Component or a trusted cached result.
7. Orchestration Component sends `message.started` and assembles the conversation context.
8. Orchestration Component builds the instructions in a fixed order (platform system and security instructions, then the workspace system prompt, then the conversation context) and invokes the AI Model Gateway/provider.
9. Orchestration Component streams each chunk as `message.delta`.
10. Orchestration Component persists the assistant response, execution status and tool execution history through Conversation Component, which commits them with an outbox event in one local transaction.
11. Orchestration Component sends `message.completed` and closes the stream.
12. Conversation Component's outbox publisher publishes the event, including `workspaceId`, for Usage Component and Memory Component.

- **On failure:** the execution is persisted as `FAILED` and the stream ends with `message.failed`.
- **On instance crash:** the stream disconnects without a terminal event. The client reloads the persisted history and decides whether to retry or regenerate; `ORCH-BG-01` later marks the execution left in `PROCESSING` as failed.

#### Cancel Ongoing Response Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant OrchA as Orchestration Service (instance A, streaming)
    participant OrchB as Orchestration Service (instance B, any)
    participant Redis as Distributed Cache (Redis)
    participant Gateway as AI Model Gateway / Provider
    participant Conv as Conversation Service

    Note over Client,OrchA: SSE stream open on instance A
    User->>Client: Stop response
    alt Cancel endpoint
        Client->>OrchB: POST /orchestration/api/v1/conversations/{conversationId}/messages/{assistantMessageId}/cancel
        OrchB->>OrchB: Validate conversation and message ownership
        OrchB->>Redis: SET cancel:{assistantMessageId} (TTL) and PUBLISH cancellation
        Redis-->>OrchB: OK
        OrchB-->>Client: 202 ACCEPTED (CANCELLATION_REQUESTED)
        Redis-)OrchA: Cancellation message for assistantMessageId
    else Client closes the SSE stream
        Client-xOrchA: Close stream
    end
    alt Execution still running
        OrchA->>Gateway: Cancel upstream operation and active tools (where supported)
        Gateway-->>OrchA: Cancelled
        OrchA->>Conv: Record status CANCELLED and partial tool history (gRPC)
        Conv-->>OrchA: Acknowledged
        OrchA-->>Client: SSE event: message.cancelled, then close the stream
    else Already completed
        OrchA->>OrchA: Ignore signal (key expires by TTL)
    end
```

1. The SSE stream for the execution is open on instance A.
2. The user stops the response.
    - **Cancel endpoint:** the request may reach any instance (here B). B validates ownership of the conversation and message, writes `cancel:{assistantMessageId}` with a TTL to Redis, publishes a cancellation message, and returns `202 ACCEPTED` with `CANCELLATION_REQUESTED`.
    - **Stream closed:** the client closes the SSE connection, which always reaches instance A.
3. Instance A receives the pub/sub message (or finds the key when it checks between chunks and tool calls).
4. If the execution is still running, instance A cancels the provider operation and any active tool execution where supported.
5. Instance A records `CANCELLED` through Conversation Component.
6. Instance A sends `message.cancelled` and closes the stream.

- **Already completed:** the signal is ignored and expires by TTL; the completed response stands.

!!! note "Important Considerations"

    - Cancellation is best-effort. A provider may not support immediate cancellation; the status is `CANCELLATION_REQUESTED` until the execution actually stops, then `CANCELLED`.
    - The Redis key is the fallback for a missed pub/sub message, so the executing instance must check it between chunks and tool calls.
    - Closing the stream must cancel the execution, not just stop sending output.

---

## Dependencies

### Application Components

| Attribute              | Description                                                                                                                                                                                                    |
|------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Conversation Component | gRPC. Read conversation (ownership and `workspaceId`), create/update conversation, persist messages, retrieve history, persist execution and tool details. Owns the Transactional Outbox for completion events |
| Assistant Component    | Returns the workspace's configuration and enabled artifacts and validates the workspace (gRPC). Also calls this component's List Available Models to check a workspace's `defaultModel`                        |
| Subscription Component | gRPC. Validate subscription-based model and feature access                                                                                                                                                     |

### Infrastructure Providers

| Attribute              | Description                                                                                                                                                   |
|------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|
| AI Model Provider      | Invoked through the AI Model Gateway (internal component / provider integration), which handles provider-specific behavior                                    |
| Message Broker         | Kafka. Asynchronous, via Conversation Component's outbox; distributes completed execution/conversation events                                                 |
| Distributed Cache      | Cached model list and trusted entitlement results; cancellation signals (`cancel:{assistantMessageId}` keys with TTL and a pub/sub channel) between instances |
| Secret Provider        | For central secret management (provider credentials)                                                                                                          |
| Configuration Provider | For central configuration management                                                                                                                          |
| SQL Database           | NA. No owned database; data is persisted by Conversation Component                                                                                            |

---

## Open Questions

- Exact API contract for regeneration.
- Whether partial assistant output is persisted incrementally or only at completion.
- Provider-specific cancellation behavior and timeout policy (API `Timeout` values are left blank until decided).
- Model fallback policy.
- Supported input/output modalities for the MVP.
- Execution concurrency and per-user rate limits (API `Number of request per second` values are left blank until decided).
- Whether the assistant message ID is generated by the UI or by the Orchestration Component.
- Where `ORCH-BG-01` reads `PROCESSING` executions from, since the Orchestration Component owns no database and Conversation Component owns the execution records; staleness threshold and batch size for both jobs. Leader election, lock, timeout, retry and failure-handling values for the jobs are house defaults, not source decisions.
- Whether `ORCH-BG-02` is needed at all (only if temporary files or generated artifacts exist).
- Source of "required memory context" in the request flow (Memory Component call or not).
- Whether the AI Model Gateway is a separate deployable component or a module inside the Orchestration Component.
- Name and topic of the completion event published by Conversation Component.
- Audit values for the APIs follow house conventions (state changes audited); confirm.
- Platform defaults (model, temperature) applied when the workspace has no configuration are not yet defined.
- If the workspace `defaultModel` is no longer available or allowed, assumed: fall back to the platform default and tell the client in the SSE stream.
- Cancellation signal: TTL of the `cancel:{assistantMessageId}` key (assumed a few minutes, longer than the longest execution timeout) and the pub/sub channel name.
- Payload of `message.failed` (error codes exposed to the client) is not defined; `message.failed` and `message.cancelled` are added to the four events in the source so every stream has a terminal event.
- The model list returns only `id`, `name` and `provider`; it no longer carries temperature ranges, so Assistant Component validates temperature against the platform range only.
- Conversation Component needs an internal read operation (by `conversationId`) returning owner and `workspaceId`; see Conversation Component Open Questions.
