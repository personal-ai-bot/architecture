# Event Guidelines

## 1. General Event Design Principles

- Events must represent something that has already happened.
- Events must communicate business facts rather than implementation details.
- Events should be immutable after publication.
- Each event must have a clearly defined producer and owning component.
- Components must not directly access another component's database to obtain event-related information.
- Events should contain only the information required by their intended consumers.
- Avoid creating events for internal operations that do not require communication with other components.

## 2. Event Naming Conventions

- Use meaningful and descriptive event names.
- Use past-tense naming conventions.
- Follow a consistent naming convention across components.
- Event names should represent business activities rather than technical operations.
- Avoid ambiguous names such as `UserEvent`, `DataUpdated` or `ProcessCompleted`.

- Topic naming convention:
```
<project>.<event-category>.<environment>.topic
```

- Topic names do not include the producer, so every topic specification must state its **Owner** (the component accountable for the topic's schema). A topic that several components publish to, such as `send-email-notification`, is owned by its consumer (e.g. Notification Component).

- Dead Letter Queue naming convention:
```
<project>.<consumers>.<event-category>.<environment>.dlq
```

- Consumer naming convention:
```
<project>.<consumers>.<event-category>.<environment>.consumer
```

## 3. Event Structure and Standard Envelope

All events must follow a standardized envelope structure.

Recommended event structure:

```json
{
  "headers": {
    "X-Correlation-Id": "<CorrelationId>"
  },
  "key": "<PartitionOrRoutingKey>",
  "value": {
    "eventId": "<UUID>",
    "eventType": "<EventType>",
    "source": "<ProducerServiceName>",
    "timestamp": "2026-12-13T10:30:00Z",
    "expiryTimestamp": null,
    "data": {
      "...": "event-specific payload"
    },
    "errors": [
      {
        "code": "<error_code>",
        "service": "<service_name>",
        "correlationId": "<correlation_id>",
        "timestamp": "<timestamp>",
        "error": {
          "technical_error": [
            {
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
      }
    ]
  }
}
```
## Standard Event Structure

| Location | Field              | Mandatory   | Description                                                                                  |
|----------|--------------------|-------------|----------------------------------------------------------------------------------------------|
| Headers  | `X-Correlation-Id` | Yes         | Identifies the overall business workflow for distributed tracing.                            |
| Root     | `key`              | Conditional | Partitioning or routing key used by the messaging platform.                                  |
| Value    | `eventId`          | Yes         | Globally unique identifier for the event. Used for deduplication.                            |
| Value    | `eventType`        | Yes         | Name identifying the business event.                                                         |
| Value    | `source`           | Yes         | Name of the component that produced the event.                                               |
| Value    | `timestamp`        | Yes         | UTC timestamp indicating when the business event occurred.                                   |
| Value    | `expiryTimestamp`  | No          | UTC timestamp after which the event should no longer be processed, if applicable.            |
| Value    | `data`             | No          | Event-specific business payload.                                                             |
| Value    | `errors`           | No          | Present only on failure events. Each item follows the [API error format](api-guidelines.md). |


## 4. Event Payload Guidelines

- Use JSON as the default event payload format unless another format is justified.
- Use camelCase for JSON properties.
- Include only the fields required by consumers.
- Avoid including sensitive information such as passwords, access tokens, refresh tokens and OTPs.
- Do not include large binary data in event payloads. Use references to external storage where necessary.
- Use stable identifiers instead of relying on mutable attributes such as email addresses.
- Define mandatory and optional fields in the event schema.
- Use appropriate data types and consistent date/time formats.

## 5. Event Versioning and Schema Evolution

- Event schemas must be maintained and documented.
- Prefer backward-compatible schema changes.
- Adding optional fields is generally backward-compatible.
- Avoid renaming or removing existing fields without a migration strategy.
- Avoid changing the data type or meaning of an existing field.
- Breaking changes should introduce a new event type or topic instead of changing the existing one.
- Consumers should tolerate unknown optional fields.
- Maintain compatibility with events that may still be present in queues or retained in event storage.

## 6. Event Publishing Guidelines

- Events should be published only after the corresponding business transaction has been successfully committed.
- Use the Transactional Outbox Pattern when database updates and event publishing must remain consistent.
- Do not publish events before the associated database transaction commits.
- Producers must handle publishing failures.
- Events should be published with the required metadata and schema.
- Producers must not assume that a successful publish means the consumer has processed the event.
- Use asynchronous publishing where synchronous communication is not required.

## 7. Event Consumption Guidelines

- Consumers must validate incoming event structure and schema.
- Consumers must process events idempotently.
- Consumers must not assume events arrive exactly once.
- Consumers should acknowledge messages only after successful processing, according to the messaging platform's acknowledgment model.
- Consumers must handle duplicate and out-of-order events where applicable.
- Consumers should process only events relevant to their business responsibility.
- Consumers must not modify the original event.
- Consumer processing failures must be logged and monitored.

## 8. Delivery Guarantees and Idempotency

- Event processing should be designed around at-least-once delivery unless the messaging platform and use case establish another guarantee.
- Exactly-once guarantees must not be assumed across independent components and databases.
- Every event must have a unique `eventId`.
- Consumers should maintain an event processing record or equivalent idempotency mechanism.
- Duplicate events must not cause duplicate business operations.
- Idempotency records should be persisted transactionally with the corresponding business changes.
- Define an appropriate retention period for processed event identifiers.

## 9. Retry and Dead Letter Queue (DLQ)

- Transient failures should be retried automatically.
- Use exponential backoff with jitter for retries.
- Define a maximum retry count.
- Avoid retrying permanent failures indefinitely.
- Events that exceed the retry limit should be moved to a Dead Letter Queue (DLQ), where supported.
- DLQ events must be monitored and investigated.
- Define a controlled mechanism for replaying or reprocessing DLQ events.
- Reprocessing must preserve idempotency.
- Avoid silently discarding failed events.

## 10. Event Ordering and Partitioning

- Do not assume global event ordering.
- Define ordering requirements based on business needs.
- When ordering is required for a particular entity, use a stable entity identifier as the partition or ordering key.
- Consumers should handle out-of-order events where strict ordering is not guaranteed.
- Consider event timestamps or entity versions when determining whether an event is stale.
- Avoid depending solely on timestamps for ordering decisions.

## 11. Event Security

- Use authenticated and authorized communication between producers and brokers.
- Apply encryption in transit.
- Restrict publishing and consuming permissions based on component responsibilities.
- Avoid publishing sensitive or unnecessary personal information.
- Define retention and deletion policies for events containing personal data.
- Validate event source and schema where required.
- Treat all consumed event payloads as untrusted input.
- Never include credentials, tokens, passwords or OTP values in events.

## 12. Observability and Monitoring

- Propagate `X-Correlation-Id` across synchronous requests and asynchronous events.
- Use distributed tracing where supported.
- Log event ID, event type, source, processing status and relevant correlation identifiers.
- Monitor publishing failures and consumer processing failures.
- Monitor consumer lag, queue depth and DLQ size where supported.
- Track event processing duration and retry counts.
- Avoid logging complete payloads when they may contain sensitive information.

## 13. Event Ownership and Documentation

Every event must have documented ownership and usage.

Maintain the following information for each event:

| Attribute            | Description                                     |
|----------------------|-------------------------------------------------|
| Event Name           | Unique event name.                              |
| Producer             | Component responsible for publishing the event. |
| Consumers            | Components consuming the event.                 |
| Trigger              | Business operation that generates the event.    |
| Payload Schema       | Definition of event attributes and data types.  |
| Delivery Requirement | Expected delivery guarantee.                    |
| Ordering Requirement | Whether ordering is required.                   |
| Retry Policy         | Retry count and backoff strategy.               |
| Retention            | Event retention requirements.                   |
| Sensitivity          | Data classification of the payload.             |

## 14. Event Lifecycle Management

- Define event retention policies based on business and regulatory requirements.
- Define schema deprecation and retirement policies.
- Ensure consumers are migrated before removing or changing event fields.
- Maintain compatibility during producer and consumer deployments.
- Document changes to event schemas and notify affected consumers.
- Define ownership and operational responsibility for DLQ management.

## 15. Topic partition configuration template


| Attribute                                      | Description                                                                   |
|------------------------------------------------|-------------------------------------------------------------------------------|
| Number of Partitions                           | Number of partitions configured for the topic.                                |
| Replication Factor                             | Number of copies of each partition across brokers.                            |
| Minimum In-Sync Replicas (min.insync.replicas) | Minimum number of replicas that must acknowledge a write when using acks=all. |
| Producer Acknowledgment                        | Recommended: acks=all for important business events.                          |
| Partition Key                                  | Business identifier used to determine partition assignment.                   |
| Retention Period                               | Duration for which messages are retained.                                     |
| Cleanup Policy                                 | delete or compact, depending on the use case.                                 |
| Maximum Message Size                           | Maximum allowed message size.                                                 |

## Topic Partitioning and Replication Guidelines

| Attribute                | Guideline                                                                   |
|--------------------------|-----------------------------------------------------------------------------|
| Number of Partitions     | Determine based on expected throughput and required consumer parallelism.   |
| Replication Factor       | Use 3 for production environments where at least 3 brokers are available.   |
| Minimum In-Sync Replicas | Use 2 for production topics with replication factor 3.                      |
| Producer Acknowledgment  | Use `acks=all` for important business events.                               |
| Partition Key            | Use a stable business identifier when ordering is required.                 |
| Replica Distribution     | Distribute replicas across brokers and availability zones where possible.   |
| Consumer Parallelism     | Ensure the partition count supports the required consumer parallelism.      |
| Partition Distribution   | Avoid uneven message distribution and hot partitions.                       |
| Storage Capacity         | Consider retention period, message size, throughput and replication factor. |
| Monitoring               | Monitor consumer lag, under-replicated partitions and offline partitions.   |


