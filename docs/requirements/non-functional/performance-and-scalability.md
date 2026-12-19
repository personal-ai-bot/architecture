# Performance and Scalability

The following targets are proposed starting points. They should be validated against expected usage, infrastructure cost and product commitments.

| Category        | Requirement                                                                                                                          |
|-----------------|--------------------------------------------------------------------------------------------------------------------------------------|
| API Latency     | 95% of non-AI API requests should complete within 300 ms under the defined load profile.                                             |
| Chat Latency    | The first streamed response token should be delivered within 3 seconds at p95, excluding documented provider and network exceptions. |
| Scalability     | The initial platform should support a defined peak of 1,000 concurrent active chat sessions.                                         |
| Data Processing | File ingestion and media-processing workloads should support asynchronous execution and status tracking.                             |

## Scalability Clarification

The initial target of 1,000 concurrent active chat sessions should be treated as a capacity target, not a complete traffic model.

The following metrics should be defined before final capacity planning:

- Total registered users.
- Monthly active users (MAU).
- Daily active users (DAU).
- Peak concurrent logged-in users.
- Peak concurrent active chat sessions.
- Peak AI requests per second.
- Average and peak tokens per request.
- Average conversation length.
- File ingestion and media-generation throughput.
- Expected number of users and assistants.

These metrics will help determine application capacity, database sizing, queue throughput, AI provider limits and infrastructure cost.
