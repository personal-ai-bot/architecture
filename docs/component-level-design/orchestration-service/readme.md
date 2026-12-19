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
| 12 | Publish the result of every user query execution (completed, failed or cancelled, with token usage) to `paia.user-query-execution-result.<env>.topic`                                                                 |
| 13 | Accept the selected `workspaceId` with every prompt, validate it with Assistant Component before any other call, and pass it to Conversation Component                                                                |
| 14 | Reserve quota through Usage Component before every model execution, and reject the request without calling the provider when quota is exhausted or cannot be determined                                               |

### Non-Functional Requirements

Common NFRs are defined in [General Guidelines](../general-guidelines/readme.md). List only component-specific NFRs here.

| ID | Category     | Description                                                                                                                                                |
|----|--------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 01 | Security     | Derive user identity from the validated access token; never trust a client-supplied user ID                                                                |
| 02 | Security     | Authorize access to the conversation and message before execution or cancellation                                                                          |
| 03 | Security     | Validate model and feature access server-side through Subscription Component or trusted entitlement data                                                   |
| 04 | Security     | Do not expose provider credentials to the client                                                                                                           |
| 05 | Cost control | Never invoke a model without a successful quota reservation; pass actual provider token usage to Conversation Component for reconciliation                 |
| 05 | Security     | Protect prompts, model outputs and tool results from unauthorized access                                                                                   |
| 06 | Security     | Apply request size limits, rate limits and timeouts                                                                                                        |
| 07 | Security     | Redact secrets and sensitive data from logs and tool execution diagnostics                                                                                 |
| 08 | Security     | Use service-to-service identity for internal gRPC calls                                                                                                    |
| 09 | Reliability  | Apply timeouts to provider and internal component calls                                                                                                    |
| 10 | Reliability  | Support cancellation propagation where provider capabilities allow it                                                                                      |
| 11 | Reliability  | Handle provider throttling, unavailability and malformed responses                                                                                         |
| 12 | Reliability  | Apply fallback only where policy allows it; do not silently switch models if the user explicitly selected a model and the change affects expected behavior |
| 13 | Reliability  | Use bounded concurrency and backpressure for streaming                                                                                                     |
| 14 | Reliability  | Treat client disconnects explicitly                                                                                                                        |
| 15 | Reliability  | Ensure retries do not create duplicate messages or executions; use UUIDv7 identifiers and idempotent persistence operations                                |
| 16 | Reliability  | Persist final status as `COMPLETED`, `FAILED` or `CANCELLED`                                                                                               |

---

## Responsibility and boundary definition

| Responsibility                                                     | Orchestration Component                        | AI Model Provider                |
|--------------------------------------------------------------------|------------------------------------------------|----------------------------------|
| Validate the selected model against subscription entitlements      | Yes                                            | No                               |
| Reserve quota before model execution                               | Yes (calls Usage Component)                    | No                               |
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

| Decision Area              | Decision Taken                                                                   |
|----------------------------|----------------------------------------------------------------------------------|
| Backend framework          | Java, Spring Boot                                                                |
| Database                   | NA (no owned database; data is persisted by Conversation Component)              |
| Cache                      | Redis (model list cache, entitlement cache, cross-instance cancellation signals) |
| Secret Management          | AWS Secrets Manager                                                              |
| Configuration Management   | AWS Parameter Store                                                              |
| Messaging Provider         | Kafka (owns and publishes `paia.user-query-execution-result.<env>.topic`)        |
| Model provider integration | AI Model Gateway abstraction                                                     |

### Architecture Decisions

| Decision Area                        | Decision Taken                                                                                                                                                                                                                                                                           |
|--------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Component architecture               | Microservices                                                                                                                                                                                                                                                                            |
| API communication                    | REST APIs (Synchronous and Asynchronous)                                                                                                                                                                                                                                                 |
| Client-facing streaming              | HTTP + Server-Sent Events (SSE)                                                                                                                                                                                                                                                          |
| Internal synchronous component calls | gRPC                                                                                                                                                                                                                                                                                     |
| Asynchronous communication           | Event-Driven Architecture over Kafka. Owns and publishes `paia.user-query-execution-result.<env>.topic` after Conversation Component has persisted the result. No Transactional Outbox (the component owns no database): publication uses an idempotent producer with in-process retries |
| Event delivery                       | At-least-once while the publishing instance is alive (`acks=all`, idempotent producer, retries). An instance crash between the Conversation save and the publish loses the event; Usage Component's stale-reservation recovery bounds the impact                                         |

### Orchestration Component Decisions

| Decision Area                                  | Decision Taken                                                                                                                                                                                                                                                                                                                                                                                  |
|------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Prompt submission and streaming                | A single HTTP POST request with an SSE response (MVP). The request body carries the prompt and the response streams generated content. This avoids placing a potentially large or sensitive prompt in a GET URL and avoids a separate POST-to-GET in-memory execution hand-off                                                                                                                  |
| Identifier generation                          | The UI generates `conversationId` and `messageId`. All generated IDs use UUIDv7                                                                                                                                                                                                                                                                                                                 |
| Completion event publication                   | The Orchestration Component publishes the execution result itself, directly to Kafka, once Conversation Component acknowledges the final save. It is the topic owner: it defines the event types and payload                                                                                                                                                                                    |
| Execution state                                | Transient execution state lives in memory while a request runs; it must never be the only durable record of a completed or failed execution                                                                                                                                                                                                                                                     |
| Entitlement enforcement                        | The selected model and entitlement are always validated server-side during execution; client-side checks are for user experience, not security enforcement                                                                                                                                                                                                                                      |
| Cancellation                                   | Best-effort. Cancellation is propagated to the execution and the upstream provider operation where supported, not just to network output                                                                                                                                                                                                                                                        |
| Regeneration                                   | Regeneration creates a new assistant response/message ID and must not overwrite the previous assistant response                                                                                                                                                                                                                                                                                 |
| Workspace context                              | The workspace comes from the conversation. Only the first message of a new conversation carries `workspaceId`; for an existing conversation a different value is rejected. Assistant Component validates the workspace (owned by the user, enabled) and returns its configuration and artifacts **before** the user message is persisted, so no conversation is created in an invalid workspace |
| Execution configuration                        | Model: the request's `model` if given, else the workspace `defaultModel`, else the platform default; the result is always entitlement-checked. Temperature: workspace value, else platform default. Instructions are layered as platform system and security instructions, then the workspace system prompt, then conversation context; the workspace prompt never replaces the platform layers |
| Separate GET streaming endpoint                | Not required. Submission (POST) and streaming (SSE) share one HTTP request lifecycle                                                                                                                                                                                                                                                                                                            |
| Execution context                              | Request-scoped, held in memory by the instance handling the POST. The load balancer keeps the connection on that instance for its whole lifetime                                                                                                                                                                                                                                                |
| Distributed execution state                    | Not required for streaming. The only cross-instance need is cancellation, handled by a Redis cancellation signal (key with TTL + pub/sub)                                                                                                                                                                                                                                                       |
| Cancellation                                   | Separate POST endpoint, reachable on any instance; it signals the executing instance through Redis. Closing the SSE connection also cancels                                                                                                                                                                                                                                                     |
| Conversation persistence and execution history | Owned by Conversation Component; Orchestration keeps nothing durable                                                                                                                                                                                                                                                                                                                            |
| Instance failure                               | The stream disconnects. The client reloads the persisted history and retries or regenerates; the [Stale execution reconciliation](#stale-execution-reconciliation) job marks executions left in `PROCESSING` as failed                                                                                                                                                                          |
| SSE event names                                | `message.started`, `message.delta`, then exactly one of `message.completed`, `message.failed` or `message.cancelled`                                                                                                                                                                                                                                                                            |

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
        3. Retrieve the workspace configuration and enabled MCPs, Agents and Skills from Assistant Component; this also validates that the workspace is the user's and is enabled. Memory is used only when the configuration has `enableMemory: true` (a `null` configuration means memory off).
        4. Resolve the model and temperature, and validate model access and applicable subscription restrictions through Subscription Component.
        5. Generate the execution ID (UUIDv7) and reserve quota through Usage Component. On `429 QUOTA_EXHAUSTED` or `503 QUOTA_UNAVAILABLE`, return that error without persisting anything or calling the provider. If the reservation applied a fallback model, tell the client.
        6. Ensure the conversation exists and persist the user message and initial execution (with the execution ID) through Conversation Component.
        7. Execute the model request.
        8. Stream response events to the client using SSE.
        9. Persist the assistant response, execution status, actual provider token usage and tool execution history through Conversation Component.
        10. Close the SSE connection when the execution completes, fails or is cancelled.
        11. Publish the execution result to the [User Query Execution Result Topic](#user-query-execution-result-topic) once Conversation Component has acknowledged the final save.
    - The UI generates `conversationId` and `messageId` using UUIDv7. The assistant message ID may be generated by the UI or the Orchestration Component; the implementation must use one consistent contract.
    - If the instance crashes, the stream disconnects without a terminal event. The client then reloads the persisted conversation history and decides whether to retry or regenerate. The user message is already persisted (step 6); the [Stale execution reconciliation](#stale-execution-reconciliation) job marks the orphaned execution as failed, and the resulting failed-execution event releases or reconciles the quota reservation in Usage Component.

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
    - The instance running the execution subscribes to the channel (and checks the key between model chunks and tool calls, in case a message is missed). On a match it signals cancellation to the model provider and any active tool execution where supported, records `CANCELLED` through Conversation Component, sends `message.cancelled`, closes the stream and publishes `USER_QUERY_EXECUTION_CANCELLED`.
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

!!! note "Topic prefix"
    `paia` is the project prefix (`<project>` in the [Event Guidelines](../../guidelines/event-guidelines.md#2-event-naming-conventions)):
    **P**ersonal **AI** **A**ssistant. Always use the literal `<env>` placeholder for the environment.

#### User Query Execution Result Topic

| Attribute            | Value                                                                                 |
|----------------------|---------------------------------------------------------------------------------------|
| **Topic Name**       | `paia.user-query-execution-result.<env>.topic`                                        |
| **Owner**            | Orchestration Component                                                               |
| **Consumer Name**    | `paia.usage.user-query-execution-result.<env>.consumer` (Usage); Memory to be defined |
| **DLQ Name**         | `paia.usage.user-query-execution-result.<env>.dlq` (Usage); Memory to be defined      |
| **Idempotency**      | Yes                                                                                   |
| **Audit**            | No                                                                                    |
| **Read/Write Heavy** | Write Heavy                                                                           |
| **Batch Supported**  | No                                                                                    |
| **Key**              | User Id (So that a user's execution results are applied in order)                     |

**Event Ownership**

| Attribute                | Value                                                                                                                                                                                                               |
|--------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Event Name**           | USER_QUERY_EXECUTION_COMPLETED, USER_QUERY_EXECUTION_FAILED, USER_QUERY_EXECUTION_CANCELLED                                                                                                                         |
| **Producer**             | Orchestration Component                                                                                                                                                                                             |
| **Consumers**            | Usage Component, Memory Component                                                                                                                                                                                   |
| **Trigger**              | Conversation Component has acknowledged the final save of the execution (completed, failed or cancelled), or the [Stale execution reconciliation](#stale-execution-reconciliation) job has failed a stale execution |
| **Payload Schema**       | See the Kafka Success / Kafka Failure tabs below                                                                                                                                                                    |
| **Delivery Requirement** | At-least-once while the publishing instance is alive (idempotent producer, `acks=all`, retries); idempotent consumers                                                                                               |
| **Ordering Requirement** | Yes, per key                                                                                                                                                                                                        |
| **Retry Policy**         | Producer: 3 retries with exponential backoff. Consumers: 3 retries, exponential backoff, then DLQ                                                                                                                   |
| **Retention**            | 7 days                                                                                                                                                                                                              |
| **Sensitivity**          | Internal                                                                                                                                                                                                            |

**Partition Configuration**

| Attribute                    | Value                                                          |
|------------------------------|----------------------------------------------------------------|
| **Number of Partitions**     | 12 (estimate: consumer parallelism for 1,000 concurrent chats) |
| **Replication Factor**       | 3                                                              |
| **Minimum In-Sync Replicas** | 2                                                              |
| **Producer Acknowledgment**  | acks=all                                                       |
| **Partition Key**            | User Id                                                        |
| **Retention Period**         | 7 days                                                         |
| **Cleanup Policy**           | delete                                                         |
| **Maximum Message Size**     | 1 MB                                                           |

=== "Kafka Success"

    ```json
    {
      "headers": {
        "X-Correlation-Id": "<CorrelationId>"
      },
      "key": "<user id>",
      "value": {
        "eventId": "<UUID>",
        "eventType": "USER_QUERY_EXECUTION_COMPLETED",
        "source": "orchestration-service",
        "timestamp": "2026-12-19T08:00:05Z",
        "expiryTimestamp": null,
        "data": {
          "executionId": "<execution id>",
          "conversationId": "<conversation id>",
          "userMessageId": "<user message id>",
          "assistantMessageId": "<assistant message id>",
          "userId": "<user id>",
          "workspaceId": "<workspace id>",
          "provider": "provider-a",
          "model": "model-x",
          "status": "COMPLETED",
          "inputTokens": 11850,
          "outputTokens": 1420,
          "requestCount": 1,
          "memoryEnabled": false,
          "startedAt": "2026-12-19T08:00:00Z",
          "completedAt": "2026-12-19T08:00:05Z"
        }
      }
    }
    ```

=== "Kafka Failure"

    NA. Consumers do not publish a response event. An event that still fails after the consumer retries goes to that consumer's DLQ.

!!! note
    - One event per execution. `USER_QUERY_EXECUTION_FAILED` and `USER_QUERY_EXECUTION_CANCELLED` carry the same `data`, with `status` `FAILED` or `CANCELLED` and whatever billable tokens the provider reported (0 if none). The Usage Component uses them to reconcile or release the quota reservation.
    - The event is published only after Conversation Component acknowledges the final save, so consumers never see a result that isn't persisted. `executionId` is the ID this component generated and reserved quota with.
    - `memoryEnabled` is the workspace's `enableMemory` setting at execution time; the Memory Component stores nothing for an execution where it is `false`.
    - The payload carries no prompt, completion or tool content. `requestCount` is 1 per execution until billable requests are defined (see the [Usage Component](../usage-service/readme.md#open-questions)).
    - Without an outbox, an instance crash after the save and before the publish loses the event. The [Stale execution reconciliation](#stale-execution-reconciliation) job publishes `USER_QUERY_EXECUTION_FAILED` for executions it fails, and the Usage Component's stale-reservation recovery (the [Stale reservation recovery](../usage-service/readme.md#stale-reservation-recovery) job) counts an unreconciled reservation as used after its grace period, so quota is never silently returned.

### Scheduled Jobs

No scheduled job is required for the core synchronous execution path. The following jobs may be introduced for operational hygiene.

#### Stale execution reconciliation

| Attribute                     | Value                                                                                                                                                                                                       |
|-------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Stale execution reconciliation                                                                                                                                                                              |
| **Purpose**                   | Find executions left in `PROCESSING` due to crashes or interrupted requests and reconcile/mark them appropriately                                                                                           |
| **Description**               | Executions with status `PROCESSING` that are stale; mark them `FAILED` through Conversation Component and publish `USER_QUERY_EXECUTION_FAILED` for each. Exact staleness threshold and batch to be defined |
| **Interval / Schedule**       | Every 5 minutes                                                                                                                                                                                             |
| **Timezone**                  | UTC                                                                                                                                                                                                         |
| **Leader election required**  | Yes                                                                                                                                                                                                         |
| **Execution Mode**            | Single instance                                                                                                                                                                                             |
| **Distributed Lock Required** | Yes                                                                                                                                                                                                         |
| **Execution Timeout**         | 60 seconds                                                                                                                                                                                                  |
| **Retry Policy**              | Next scheduled run                                                                                                                                                                                          |
| **Failure Handling**          | Log and Skip                                                                                                                                                                                                |
| **Idempotency**               | Yes                                                                                                                                                                                                         |
| **Batch Size**                |                                                                                                                                                                                                             |
| **Concurrency**               | Sequential                                                                                                                                                                                                  |
| **Monitoring and Alerting**   | Success/failure metrics, reconciled record count and execution duration                                                                                                                                     |
| **Audit**                     | No                                                                                                                                                                                                          |

#### Temporary artifact cleanup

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
    Execution data retention cleanup is not owned by the Orchestration Component: Conversation Component owns the execution records and handles them through its retention policy.  Do not create duplicate cleanup ownership in the Orchestration Component.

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
    participant Usage as Usage Service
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
    Orch->>Orch: Resolve model (request, workspace default, platform default) and temperature
    Orch->>Subs: Check access to the resolved model and subscription restrictions (gRPC or trusted cache)
    Subs-->>Orch: Entitlement result
    Orch->>Orch: Generate executionId (UUIDv7)
    Orch->>Usage: Reserve quota (executionId, workspaceId, provider, model, token estimates) (gRPC)
    alt Reserved
        Usage-->>Orch: 201 CREATED / 200 OK (reservation)
    else Quota exhausted or unavailable
        Usage-->>Orch: 429 QUOTA_EXHAUSTED / 503 QUOTA_UNAVAILABLE
        Orch-->>Client: Error response (nothing persisted, provider not called)
    end
    Orch->>Conv: Ensure conversation, persist user message and initial execution with executionId (gRPC)
    Conv-->>Orch: Acknowledged
    Orch-->>Client: SSE event: message.started
    Orch->>Conv: Retrieve conversation context (gRPC)
    Conv-->>Orch: Conversation history
    Orch->>Orch: Layer platform instructions, workspace system prompt, conversation context
    Orch->>Gateway: Invoke model with temperature and the workspace's artifacts
    loop For each response chunk
        Gateway-->>Orch: Response chunk
        Orch-->>Client: SSE event: message.delta
    end
    Orch->>Conv: Persist assistant message, execution status, actual token usage and tool history (gRPC)
    Conv->>Conv: Commit records in a local transaction
    Conv-->>Orch: Acknowledged
    Orch-->>Client: SSE event: message.completed, then close the stream
    Orch->>Kafka: Publish USER_QUERY_EXECUTION_COMPLETED (paia.user-query-execution-result.<env>.topic)
```

1. The client submits the prompt with a UUIDv7 `messageId` (and `workspaceId` if the conversation is new). The request and the SSE stream share one HTTP connection, held by one instance.
2. Orchestration Component validates the access token and derives the user ID.
3. Orchestration Component reads the conversation from Conversation Component.
    - **Existing conversation:** it checks ownership and takes the conversation's `workspaceId`. A different `workspaceId` in the request is rejected.
    - **New conversation:** it uses the `workspaceId` from the request; without one the request is rejected.
4. Orchestration Component retrieves the workspace configuration and enabled artifacts from Assistant Component, which also validates the workspace.
    - **On failure:** a workspace that doesn't exist, belongs to another user or is disabled returns an error, and nothing is persisted.
5. Orchestration Component resolves the model (the request's `model`, else the workspace default, else the platform default) and the temperature, then checks model access and subscription restrictions through Subscription Component or a trusted cached result.
6. Orchestration Component generates the execution ID and reserves quota through [Usage Component](../usage-service/readme.md#reserve-quota-api).
    - **On quota exhausted or unavailable:** it returns `429` or `503` to the client; nothing is persisted and the provider is not called. A fallback model applied by the reservation is used and reported to the client.
7. Orchestration Component ensures the conversation exists and persists the user message and initial execution state, with the execution ID, through Conversation Component.
8. Orchestration Component sends `message.started` and assembles the conversation context.
9. Orchestration Component builds the instructions in a fixed order (platform system and security instructions, then the workspace system prompt, then the conversation context) and invokes the AI Model Gateway/provider.
10. Orchestration Component streams each chunk as `message.delta`.
11. Orchestration Component persists the assistant response, execution status, actual provider token usage and tool execution history through Conversation Component, which commits them with an outbox event in one local transaction.
12. Orchestration Component sends `message.completed` and closes the stream.
13. Orchestration Component publishes `USER_QUERY_EXECUTION_COMPLETED`, including `workspaceId` and token usage, to the [User Query Execution Result Topic](#user-query-execution-result-topic) for Usage Component (which reconciles the quota reservation) and Memory Component.

- **On failure:** the execution is persisted as `FAILED`, the stream ends with `message.failed`, and `USER_QUERY_EXECUTION_FAILED` is published.
- **On instance crash:** the stream disconnects without a terminal event. The client reloads the persisted history and decides whether to retry or regenerate; the [Stale execution reconciliation](#stale-execution-reconciliation) job later marks the execution left in `PROCESSING` as failed.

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
    participant Kafka as Message Broker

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
        OrchA->>Kafka: Publish USER_QUERY_EXECUTION_CANCELLED (billable tokens so far)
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
7. Instance A publishes `USER_QUERY_EXECUTION_CANCELLED` with the billable tokens reported so far, so the Usage Component reconciles or releases the reservation.

- **Already completed:** the signal is ignored and expires by TTL; the completed response stands.

!!! note "Important Considerations"

    - Cancellation is best-effort. A provider may not support immediate cancellation; the status is `CANCELLATION_REQUESTED` until the execution actually stops, then `CANCELLED`.
    - The Redis key is the fallback for a missed pub/sub message, so the executing instance must check it between chunks and tool calls.
    - Closing the stream must cancel the execution, not just stop sending output.

---

## Dependencies

### Application Components

| Attribute              | Description                                                                                                                                                                             |
|------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Conversation Component | gRPC. Read conversation (ownership and `workspaceId`), create/update conversation, persist messages, retrieve history, persist execution and tool details                               |
| Assistant Component    | Returns the workspace's configuration and enabled artifacts and validates the workspace (gRPC). Also calls this component's List Available Models to check a workspace's `defaultModel` |
| Subscription Component | gRPC. Validate subscription-based model and feature access                                                                                                                              |
| Usage Component        | gRPC. Reserve quota before every model execution (Reserve Quota API); reconciliation happens asynchronously from Conversation Component\'s execution events                             |
| Audit Component        | Receives an `AUDIT_ACTIVITY_RECORDED` event on [`paia.audit-details.<env>.topic`](../audit-service/readme.md#audit-details-topic) for every API, job and topic marked Audit = Yes       |

### Infrastructure Providers

| Attribute              | Description                                                                                                                                                   |
|------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|
| AI Model Provider      | Invoked through the AI Model Gateway (internal component / provider integration), which handles provider-specific behavior                                    |
| Message Broker         | Kafka. Publishes execution results to `paia.user-query-execution-result.<env>.topic`                                                                          |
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
- Where the [Stale execution reconciliation](#stale-execution-reconciliation) job reads `PROCESSING` executions from, since the Orchestration Component owns no database and Conversation Component owns the execution records; staleness threshold and batch size for both jobs. Leader election, lock, timeout, retry and failure-handling values for the jobs are house defaults, not source decisions.
- Whether the [Temporary artifact cleanup](#temporary-artifact-cleanup) job is needed at all (only if temporary files or generated artifacts exist).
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
