# Orchestration Component

## Introduction

- The Orchestration Component coordinates an AI request from the client through model execution and returns the response to the client.
- It manages request execution, streaming, cancellation, model/provider integration, and coordination with supporting components.
- It does not own conversation data or assistant configuration data.

---

## Requirements

### Functional Requirements

| ID | Description                                                                                         |
|----|-----------------------------------------------------------------------------------------------------|
| 01 | Accept user prompts and supported input modalities                                                  |
| 02 | Generate AI responses using supported output modalities                                             |
| 03 | Stream responses to clients                                                                         |
| 04 | Support stopping/cancelling an ongoing execution                                                    |
| 05 | Support response regeneration                                                                       |
| 06 | Continue conversations using previously stored context                                              |
| 07 | Retrieve enabled MCP, Agent and Skill artifacts from Assistant Component                            |
| 08 | Validate the selected model and requested capabilities against the user's subscription entitlements |
| 09 | Handle AI provider/model failures and configured fallback behavior                                  |
| 10 | Provide execution status and meaningful errors                                                      |
| 11 | Coordinate persistence with Conversation Component                                                  |
| 12 | Publish completion events through Conversation Component's Transactional Outbox                     |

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
| 03    | Cache                      | Redis                                                                                |
| 04    | Secret Management          | AWS Secrets Manager                                                                  |
| 05    | Configuration Management   | AWS Parameter Store                                                                  |
| 06    | Messaging Provider         | Kafka (asynchronous downstream events, published by Conversation Component's outbox) |
| 07    | Model provider integration | AI Model Gateway abstraction                                                         |

### Architecture Decisions

| Sl No | Decision Area                        | Decision Taken                           |
|-------|--------------------------------------|------------------------------------------|
| 01    | Component architecture               | Microservices                            |
| 02    | API communication                    | REST APIs (Synchronous and Asynchronous) |
| 03    | Client-facing streaming              | HTTP + Server-Sent Events (SSE)          |
| 04    | Internal synchronous component calls | gRPC                                     |

### Orchestration Component Decisions

| Sl No | Decision Area                   | Decision Taken                                                                                                                                                                                                                                                                 |
|-------|---------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01    | Prompt submission and streaming | A single HTTP POST request with an SSE response (MVP). The request body carries the prompt and the response streams generated content. This avoids placing a potentially large or sensitive prompt in a GET URL and avoids a separate POST-to-GET in-memory execution hand-off |
| 02    | Identifier generation           | The UI generates `conversationId` and `messageId`. All generated IDs use UUIDv7                                                                                                                                                                                                |
| 03    | Completion event publication    | No separate outbox in the Orchestration Component. Conversation Component owns the durable execution record and the event publication transaction (Transactional Outbox)                                                                                                       |
| 04    | Execution state                 | Transient execution state lives in memory while a request runs; it must never be the only durable record of a completed or failed execution                                                                                                                                    |
| 05    | Entitlement enforcement         | The selected model and entitlement are always validated server-side during execution; client-side checks are for user experience, not security enforcement                                                                                                                     |
| 06    | Cancellation                    | Best-effort. Cancellation is propagated to the execution and the upstream provider operation where supported, not just to network output                                                                                                                                       |
| 07    | Regeneration                    | Regeneration creates a new assistant response/message ID and must not overwrite the previous assistant response                                                                                                                                                                |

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
| **Number of request per second** | 1                                       |
| **Idempotency**                  | Yes                                     |
| **Pagination**                   | No                                      |
| **Internal/External**            | Internal                                |
| **Read/Write Heavy**             | NA                                      |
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

Returns models and their availability for the authenticated user's subscription.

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
| **Number of request per second** |                                                                 |
| **Idempotency**                  | Yes                                                             |
| **Pagination**                   | No                                                              |
| **Internal/External**            | External                                                        |
| **Read/Write Heavy**             | Read Heavy                                                      |
| **Success Http Status Code**     | 200 OK                                                          |

=== "Request"

    None

=== "Response"

    ```json
    {
      "models": [
        {
          "model": "gpt-4.1",
          "name": "GPT 4.1",
          "accessible": true,
          "restriction": null
        },
        {
          "model": "gpt-4.1-pro",
          "name": "GPT 4.1 Pro",
          "accessible": false,
          "restriction": "PLAN_NOT_SUPPORTED"
        }
      ]
    }
    ```

!!! note
    The model list may be cached. The selected model and entitlement must still be validated server-side during execution; client-side checks are for user experience, not security enforcement.

#### Submit Prompt and Stream Response API

| Attribute                        | Value                                                           |
|----------------------------------|-----------------------------------------------------------------|
| **Protocol**                     | SSE (HTTP POST with `text/event-stream` response)               |
| **Method**                       | POST                                                            |
| **Endpoint**                     | `/orchestration/api/v1/conversations/{conversationId}/messages` |
| **Timeout**                      |                                                                 |
| **Authentication**               | Yes                                                             |
| **Authorization**                | Yes (conversation ownership and model/feature entitlement)      |
| **Caching**                      | No                                                              |
| **Audit**                        | Yes                                                             |
| **Synchronous/Asynchronous**     | Synchronous (streaming)                                         |
| **Number of request per second** |                                                                 |
| **Idempotency**                  | Yes (UUIDv7 `messageId` and idempotent persistence operations)  |
| **Pagination**                   | NA                                                              |
| **Internal/External**            | External                                                        |
| **Read/Write Heavy**             | Write Heavy                                                     |
| **Success Http Status Code**     | 200 OK                                                          |

=== "Request"

    ```json
    {
      "messageId": "<UUIDv7>",
      "userInput": "Explain microservices architecture",
      "model": "gpt-4.1"
    }
    ```

=== "Response"

    ```text
    event: message
    data: {"messageId":"<assistant-message-id>","content":"Microservices architecture"}

    event: message
    data: {"messageId":"<assistant-message-id>","content":" is an architectural style..."}

    event: completed
    data: {"messageId":"<assistant-message-id>","status":"COMPLETED"}
    ```

!!! note
    - Request headers, in addition to the defaults in the [API Guidelines](../../guidelines/api-guidelines.md): `Authorization: Bearer <accessToken>`, `Content-Type: application/json`, `Accept: text/event-stream`.
    - The UI generates `conversationId` and `messageId` using UUIDv7. The Orchestration Component creates or ensures the conversation exists before proceeding, then coordinates execution and persistence.
    - The assistant message ID may be generated by the UI or the Orchestration Component; the implementation must use one consistent contract. All generated IDs use UUIDv7.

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
| **Number of request per second** |                                                                                             |
| **Idempotency**                  | Yes                                                                                         |
| **Pagination**                   | NA                                                                                          |
| **Internal/External**            | External                                                                                    |
| **Read/Write Heavy**             | Write Heavy                                                                                 |
| **Success Http Status Code**     | 202 ACCEPTED                                                                                |

=== "Request"

    None

=== "Response"

    Not yet defined (see [Open Questions](#open-questions)).

!!! note
    - This endpoint is exposed if cancellation must be independent of the streaming connection. With a single POST + SSE connection the client can also close the stream; the server must then propagate cancellation to the execution rather than merely stopping network output.
    - Cancellation is best-effort: a provider may not support immediate cancellation. The component should distinguish `CANCELLATION_REQUESTED` from the final `CANCELLED` status where necessary.

#### Regenerate Response API

!!! note
    The exact API contract is not finalized; it will be defined with the message lifecycle design (see [Open Questions](#open-questions)). Agreed rules so far:

    - A regeneration operation identifies the original user message.
    - It creates a new assistant response/message ID.
    - It must not overwrite the previous assistant response.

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
    participant Subs as Subscription Service
    participant Asst as Assistant Service
    participant Gateway as AI Model Gateway / Provider
    participant Kafka as Message Broker

    User->>Client: Enter prompt
    Client->>Orch: POST /orchestration/api/v1/conversations/{conversationId}/messages (UUIDv7 ids)
    Orch->>Orch: Authenticate caller from access token context
    Orch->>Conv: Ensure conversation exists, persist user message / initial execution state (gRPC)
    Conv-->>Orch: Acknowledged
    Orch->>Subs: Check model access and subscription restrictions (gRPC or trusted cache)
    Subs-->>Orch: Entitlement result
    Orch->>Asst: Retrieve enabled, authorized artifacts (gRPC)
    Asst-->>Orch: MCP, Agent and Skill artifacts
    Orch->>Conv: Retrieve conversation context (gRPC)
    Conv-->>Orch: Conversation history
    Orch->>Gateway: Invoke model
    loop For each response chunk
        Gateway-->>Orch: Response chunk
        Orch-->>Client: SSE event: message
    end
    Orch->>Orch: Capture model/provider details, token usage, status, ordered tool execution details
    Orch->>Conv: Submit final assistant message and execution details (gRPC)
    Conv->>Conv: Commit records and outbox event in a local transaction
    Conv-->>Orch: Acknowledged
    Orch-->>Client: SSE event: completed
    Conv->>Kafka: Outbox publisher publishes completion event
```

1. Client submits a prompt with UUIDv7 conversation and message identifiers.
2. Orchestration Component authenticates the caller using the access token context.
3. Orchestration Component ensures the conversation exists in Conversation Component and persists the user message / initial execution state as agreed.
4. Orchestration Component checks model access and relevant subscription restrictions through Subscription Component or a trusted cached result.
5. Orchestration Component retrieves enabled, authorized artifacts from Assistant Component.
6. Orchestration Component assembles the conversation context from Conversation Component and any required memory context.
7. Orchestration Component invokes the AI Model Gateway/provider.
8. Orchestration Component streams response chunks to the client.
9. Orchestration Component captures model/provider details, token usage, execution status and ordered tool execution details.
10. Orchestration Component submits the final assistant message and execution details to Conversation Component.
11. Conversation Component commits the relevant records and an outbox event in a local transaction.
12. Conversation Component's outbox publisher publishes the event to Kafka for downstream consumers such as Usage Component and Memory Component.

!!! note
    The exact persistence timing of partial output can be decided separately. At minimum, user input should not be lost if execution fails. A failed or cancelled execution should also have a durable status (`COMPLETED`, `FAILED` or `CANCELLED`).

#### Cancel Ongoing Response Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Client as Web Application
    participant Orch as Orchestration Service
    participant Gateway as AI Model Gateway / Provider
    participant Conv as Conversation Service

    User->>Client: Stop response
    alt Cancel endpoint
        Client->>Orch: POST /orchestration/api/v1/conversations/{conversationId}/messages/{assistantMessageId}/cancel
        Orch->>Orch: Verify ownership
        Orch-->>Client: 202 ACCEPTED
    else Client closes the SSE stream
        Client-xOrch: Close stream
    end
    Orch->>Gateway: Request cancellation of upstream operation (where supported)
    Orch->>Orch: Stop forwarding further chunks
    Orch->>Conv: Record final status (gRPC)
```

1. User stops the ongoing response.
    - **Cancel endpoint:** Client calls the cancel API; Orchestration Component verifies ownership of the conversation and message and accepts the request.
    - **Stream closed:** Client closes the SSE stream; Orchestration Component treats the disconnect explicitly.
2. Orchestration Component requests cancellation of the execution and the upstream provider operation where supported.
3. Orchestration Component stops forwarding further chunks.
4. Orchestration Component records the final status through Conversation Component.

!!! note
    Cancellation is best-effort: a provider may not support immediate cancellation. Distinguish `CANCELLATION_REQUESTED` from the final `CANCELLED` status where necessary. Closing the stream must propagate cancellation to the execution rather than merely stopping network output.

---

## Dependencies

### Application Components

| Attribute              | Description                                                                                                                                                   |
|------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Conversation Component | gRPC. Create/update conversation, persist messages, retrieve history, persist execution and tool details. Owns the Transactional Outbox for completion events |
| Assistant Component    | gRPC. Retrieve enabled MCP, Agent and Skill artifacts                                                                                                         |
| Subscription Component | gRPC. Validate subscription-based model and feature access                                                                                                    |

### Infrastructure Providers

| Attribute              | Description                                                                                                                |
|------------------------|----------------------------------------------------------------------------------------------------------------------------|
| AI Model Provider      | Invoked through the AI Model Gateway (internal component / provider integration), which handles provider-specific behavior |
| Message Broker         | Kafka. Asynchronous, via Conversation Component's outbox; distributes completed execution/conversation events              |
| Distributed Cache      | Cached model list and trusted entitlement results                                                                          |
| Secret Provider        | For central secret management (provider credentials)                                                                       |
| Configuration Provider | For central configuration management                                                                                       |
| SQL Database           | NA. No owned database; data is persisted by Conversation Component                                                         |

---

## Open Questions

- Exact API contract for regeneration.
- Whether partial assistant output is persisted incrementally or only at completion.
- Provider-specific cancellation behavior and timeout policy (API `Timeout` values are left blank until decided).
- Model fallback policy.
- Supported input/output modalities for the MVP.
- Execution concurrency and per-user rate limits (API `Number of request per second` values are left blank until decided).
- Whether the assistant message ID is generated by the UI or by the Orchestration Component.
- Response body of the Cancel Ongoing Response API, and whether it returns `202 ACCEPTED` with `CANCELLATION_REQUESTED` (assumed here because cancellation is best-effort).
- Whether the cancel endpoint is needed for the MVP or stream closure is sufficient.
- Where `ORCH-BG-01` reads `PROCESSING` executions from, since the Orchestration Component owns no database and Conversation Component owns the execution records; staleness threshold and batch size for both jobs. Leader election, lock, timeout, retry and failure-handling values for the jobs are house defaults, not source decisions.
- Whether `ORCH-BG-02` is needed at all (only if temporary files or generated artifacts exist).
- Source of "required memory context" in the request flow (Memory Component call or not).
- Whether the AI Model Gateway is a separate deployable component or a module inside the Orchestration Component.
- Name and topic of the completion event published by Conversation Component.
- Audit values for the APIs follow house conventions (state changes audited); confirm.
